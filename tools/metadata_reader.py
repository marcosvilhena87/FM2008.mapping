"""Fluxos e heaps de uma raiz de metadados .NET, sem dependências externas."""

from dataclasses import dataclass
from uuid import UUID

from .binary_reader import BinaryReader
from .cli_reader import CLIReader


class MetadataError(ValueError):
    """Fluxo inválido, ausente ou índice fora do heap."""


@dataclass(frozen=True)
class Stream:
    offset: int
    size: int


class MetadataReader:
    @classmethod
    def from_file(cls, path):
        return cls(CLIReader.from_file(path))

    def __init__(self, cli: CLIReader):
        self.cli = cli
        root = cli.metadata_bytes()
        self.streams = {}
        try:
            r = BinaryReader(root)
            r.seek(cli.stream_headers_offset)
            for _ in range(cli.stream_count):
                stream = Stream(r.u32(), r.u32())
                name = r.cstring(32, 'ascii')
                r.align()
                if not name or name in self.streams:
                    raise MetadataError("Nome de fluxo vazio ou duplicado")
                self.streams[name] = stream
            end = r.tell()
            self._data = {}
            for name, s in sorted(self.streams.items(), key=lambda item: item[1].offset):
                if s.offset % 4 or s.offset < end or s.offset + s.size > len(root):
                    raise MetadataError(f"Intervalo inválido para {name}")
                end = s.offset + s.size
                self._data[name] = root[s.offset:end]
            self._tables()
        except (EOFError, UnicodeDecodeError) as exc:
            raise MetadataError(f"Cabeçalho inválido: {exc}") from exc
        if len(self._data.get('#GUID', b'')) % 16:
            raise MetadataError("GUID incompleto")
        for name in ('#Strings', '#US', '#Blob'):
            if self._data.get(name, b'')[:1] not in (b'', b'\0'):
                raise MetadataError(f"Byte inicial inválido em {name}")

    def stream(self, name: str) -> bytes:
        try:
            return self._data[name]
        except KeyError:
            raise MetadataError(f"Fluxo ausente: {name}") from None

    def _tables(self):
        names = self.streams.keys() & {'#~', '#-'}
        if len(names) != 1:
            raise MetadataError("Esperado um único fluxo de tabelas")
        self.tables_name = names.pop()
        r = BinaryReader(self.stream(self.tables_name))
        r.u32()  # reservado
        self.tables_version = r.u8(), r.u8()
        self.heap_sizes = r.u8()
        r.u8()  # reservado
        self.valid_mask, self.sorted_mask = r.u64(), r.u64()
        self.row_counts = {i: r.u32() for i in range(64) if self.valid_mask & (1 << i)}
        self.extra_data = r.u32() if self.heap_sizes & 0x40 else None
        self.rows_offset = r.tell()
        self.index_sizes = {name: 4 if self.heap_sizes & bit else 2
                            for name, bit in (('#Strings', 1), ('#GUID', 2), ('#Blob', 4))}

    @staticmethod
    def _index(index):
        if type(index) is not int or index < 0:
            raise MetadataError("Índice inválido")
        return index

    def string(self, offset: int) -> str:
        if not self._index(offset):
            return ''
        data = self.stream('#Strings')
        end = data.find(b'\0', offset)
        if end < 0:
            raise MetadataError("String ausente ou sem terminador")
        try:
            return data[offset:end].decode('utf-8')
        except UnicodeDecodeError as exc:
            raise MetadataError("UTF-8 inválido") from exc

    def guid(self, index: int):
        if not self._index(index):
            return None
        data = self.stream('#GUID')
        if index > len(data) // 16:
            raise MetadataError("GUID fora do heap")
        return UUID(bytes_le=data[(index - 1) * 16:index * 16])

    def _payload(self, name, offset):
        data = self.stream(name)
        if offset >= len(data):
            raise MetadataError(f"Índice fora de {name}")
        first = data[offset]
        if first < 0x80:
            width, mask, minimum = 1, 0x7f, 0
        elif first < 0xc0:
            width, mask, minimum = 2, 0x3f, 128
        elif first < 0xe0:
            width, mask, minimum = 4, 0x1f, 16384
        else:
            raise MetadataError("Prefixo de comprimento reservado")
        start = offset + width
        if start > len(data):
            raise MetadataError("Comprimento truncado")
        size = first & mask
        for byte in data[offset + 1:start]:
            size = (size << 8) | byte
        if size < minimum or start + size > len(data):
            raise MetadataError(f"Comprimento inválido em {name}")
        return data[start:start + size]

    def blob(self, offset: int) -> bytes:
        return self._payload('#Blob', offset) if self._index(offset) else b''

    def user_string(self, offset: int) -> str:
        if not self._index(offset):
            return ''
        raw = self._payload('#US', offset)
        if len(raw) % 2 != 1 or raw[-1] not in (0, 1):
            raise MetadataError("Tamanho ou indicador final inválido em #US")
        return raw[:-1].decode('utf-16-le', errors='surrogatepass')
