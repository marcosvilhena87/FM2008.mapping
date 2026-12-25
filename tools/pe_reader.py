"""Leitor estático de imagens PE32 e PE32+ em disco."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .binary_reader import BinaryReader


class PEError(ValueError):
    """Estrutura inválida ou intervalo sem representação no arquivo."""


@dataclass(frozen=True)
class Section:
    name: str
    virtual_size: int
    rva: int
    raw_size: int
    raw_offset: int
    characteristics: int


@dataclass(frozen=True)
class Directory:
    address: int
    size: int


class PEReader:
    SECURITY = 4
    CLI = 14

    @classmethod
    def from_file(cls, path):
        return cls(Path(path).read_bytes())

    def __init__(self, data: bytes):
        self._reader = BinaryReader(data)
        self.file_size = self._reader.remaining
        try:
            self._parse(self._reader)
        except EOFError as exc:
            raise PEError(f"Cabeçalho PE truncado: {exc}") from exc

    def _parse(self, r):
        if r.read(2) != b'MZ':
            raise PEError("Assinatura DOS inválida")
        r.seek(0x3C)
        self.pe_offset = r.u32()
        if self.pe_offset < 64 or r.read_at(self.pe_offset, 4) != b'PE\0\0':
            raise PEError("Assinatura ou posição PE inválida")
        r.seek(self.pe_offset + 4)
        self.machine = r.u16()
        count = r.u16()
        self.timestamp = r.u32()
        r.seek(r.tell() + 8)
        self.optional_size = r.u16()
        self.characteristics = r.u16()
        # Isolar o cabeçalho impede a leitura da tabela de seções como diretórios.
        opt = BinaryReader(r.read(self.optional_size))
        self.magic = opt.u16()
        if self.magic not in (0x10B, 0x20B):
            raise PEError("Formato opcional desconhecido")
        self.is_pe32_plus = self.magic == 0x20B
        opt.seek(16)
        self.entry_point_rva = opt.u32()
        opt.seek(24 if self.is_pe32_plus else 28)
        self.image_base = opt.u64() if self.is_pe32_plus else opt.u32()
        self.section_alignment = opt.u32()
        self.file_alignment = opt.u32()
        opt.seek(56)
        self.image_size = opt.u32()
        self.headers_size = opt.u32()
        if not (r.tell() + count * 40 <= self.headers_size <=
                min(self.file_size, self.image_size)):
            raise PEError("SizeOfHeaders incompatível com a tabela de seções")
        opt.seek(108 if self.is_pe32_plus else 92)
        n = opt.u32()
        if n > opt.remaining // 8:
            raise PEError("Diretórios excedem o cabeçalho opcional")
        self.directories = tuple(Directory(opt.u32(), opt.u32()) for _ in range(n))
        sections = []
        virtual = []
        raw = []
        for _ in range(count):
            name = r.read(8).split(b'\0', 1)[0].decode('ascii', 'replace')
            fields = r.u32(), r.u32(), r.u32(), r.u32()
            r.seek(r.tell() + 12)
            s = Section(name, *fields, r.u32())
            sections.append(s)
            span = max(s.virtual_size, s.raw_size)
            if span:
                virtual.append((s.rva, s.rva + span))
            if s.raw_size:
                raw.append((s.raw_offset, s.raw_offset + s.raw_size))
        for ranges, limit in ((virtual, self.image_size), (raw, self.file_size)):
            previous = self.headers_size
            for start, end in sorted(ranges):
                if start < previous or end > limit:
                    raise PEError("Seções sobrepostas ou fora dos limites")
                previous = end
        self.sections = tuple(sections)

    def rva_to_offset(self, rva: int, size: int = 1) -> int:
        """Exige um intervalo inteiro em um único bloco físico."""
        if type(rva) is not int or type(size) is not int or rva < 0 or size <= 0:
            raise PEError("RVA ou tamanho inválido")
        if rva + size <= self.headers_size:
            return rva
        for s in self.sections:
            delta = rva - s.rva
            if 0 <= delta and delta + size <= s.raw_size:
                return s.raw_offset + delta
        raise PEError(f"Intervalo sem dados físicos contíguos em RVA {rva:#x}")

    def read_rva(self, rva: int, size: int) -> bytes:
        return self._reader.read_at(self.rva_to_offset(rva, size), size)

    def directory_offset(self, index: int) -> Optional[int]:
        if type(index) is not int or index < 0:
            raise PEError("Índice inválido")
        if index >= len(self.directories):
            return None
        d = self.directories[index]
        if not d.address and not d.size:
            return None
        if not d.address or not d.size:
            raise PEError("Diretório incompleto")
        # A tabela de certificados usa posição física, inclusive fora da imagem.
        if index == self.SECURITY:
            if d.address + d.size > self.file_size:
                raise PEError("Tabela de certificados truncada")
            return d.address
        return self.rva_to_offset(d.address, d.size)
