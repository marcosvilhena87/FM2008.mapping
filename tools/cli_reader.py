"""Leitura estática de IMAGE_COR20_HEADER e identificação da raiz .NET."""

from enum import IntFlag

from .binary_reader import BinaryReader
from .pe_reader import Directory, PEError, PEReader


class CLIError(ValueError):
    """Imagem sem cabeçalho CLI utilizável ou com metadados inválidos."""


class CorFlags(IntFlag):
    IL_ONLY = 1
    REQUIRES_32BIT = 2
    IL_LIBRARY = 4
    STRONG_NAME_SIGNED = 8
    NATIVE_ENTRYPOINT = 0x10
    TRACK_DEBUG_DATA = 0x10000
    PREFERS_32BIT = 0x20000


class CLIReader:
    HEADER_SIZE = 72

    @classmethod
    def from_file(cls, path):
        return cls(PEReader.from_file(path))

    def __init__(self, pe: PEReader):
        self.pe = pe
        try:
            self._parse_header()
            self._identify_metadata()
        except (PEError, EOFError, UnicodeDecodeError) as exc:
            raise CLIError(f"Estrutura CLI inválida: {exc}") from exc

    def _parse_header(self):
        pe = self.pe
        self.header_offset = pe.directory_offset(pe.CLI)
        if self.header_offset is None:
            raise CLIError("Diretório CLI ausente")
        directory = pe.directories[pe.CLI]
        if directory.size < self.HEADER_SIZE:
            raise CLIError("Diretório CLI truncado")
        self.header_rva = directory.address
        r = BinaryReader(pe.read_rva(self.header_rva, self.HEADER_SIZE))
        self.cb = r.u32()
        if not self.HEADER_SIZE <= self.cb <= directory.size:
            raise CLIError("Tamanho cb incompatível com o diretório CLI")
        self.runtime_version = (r.u16(), r.u16())
        self.metadata = self._directory(r, "MetaData")
        if self.metadata is None:
            raise CLIError("Metadados ausentes")
        self.metadata_offset = pe.rva_to_offset(self.metadata.address, self.metadata.size)
        self.flags = CorFlags(r.u32())
        entry = r.u32()
        self.entry_point_rva = self.entry_point_token = None
        if entry:
            if self.flags & CorFlags.NATIVE_ENTRYPOINT:
                pe.rva_to_offset(entry)
                self.entry_point_rva = entry
            else:
                self.entry_point_token = entry
        self.resources = self._directory(r, "Resources")
        self.strong_name_signature = self._directory(r, "StrongNameSignature")
        self.code_manager_table = self._directory(r, "CodeManagerTable")
        self.vtable_fixups = self._directory(r, "VTableFixups")
        self.export_address_table_jumps = self._directory(r, "ExportAddressTableJumps")
        self.managed_native_header = self._directory(r, "ManagedNativeHeader")

    def _directory(self, r, name):
        address, size = r.u32(), r.u32()
        if not address and not size:
            return None
        if not address or not size:
            raise CLIError(f"Diretório {name} incompleto")
        self.pe.rva_to_offset(address, size)
        return Directory(address, size)

    def metadata_bytes(self) -> bytes:
        return self.pe.read_rva(self.metadata.address, self.metadata.size)

    def _identify_metadata(self):
        r = BinaryReader(self.metadata_bytes())
        if r.read(4) != b'BSJB':
            raise CLIError("Assinatura BSJB ausente")
        self.metadata_version = (r.u16(), r.u16())
        r.u32()  # Reserved
        length = r.u32()
        if not length or length % 4:
            raise CLIError("Comprimento da versão sem alinhamento de 4 bytes")
        self.version_string = BinaryReader(r.read(length)).cstring(length)
        r.u16()  # Flags da raiz
        self.stream_count = r.u16()
        self.stream_headers_offset = r.tell()  # relativo à raiz
        if self.stream_count * 12 > r.remaining:
            raise CLIError("Espaço insuficiente para os cabeçalhos dos fluxos")
