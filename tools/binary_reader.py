"""Leitura estática little-endian para arquivos PE, CLI e CIL."""

from pathlib import Path
from struct import Struct


class BinaryReader:
    """Cursor em uma cópia imutável. Falhas de leitura preservam a posição."""

    def __init__(self, data: bytes):
        self._data = memoryview(data).tobytes()
        self._pos = 0

    @classmethod
    def from_file(cls, path):
        return cls(Path(path).read_bytes())

    def tell(self) -> int:
        return self._pos

    @property
    def remaining(self) -> int:
        return len(self._data) - self._pos

    def _check(self, offset: int, size: int) -> None:
        if type(offset) is not int or type(size) is not int:
            raise TypeError("Posição e tamanho devem ser inteiros")
        if offset < 0 or size < 0:
            raise ValueError("Posição ou tamanho negativo")
        if offset + size > len(self._data):
            raise EOFError(f"Leitura em {offset:#x} de {size} bytes excede "
                           f"o limite de {len(self._data)} bytes")

    def seek(self, offset: int) -> None:
        self._check(offset, 0)
        self._pos = offset

    def align(self, boundary: int = 4) -> None:
        if type(boundary) is not int or boundary <= 0:
            raise ValueError("Alinhamento deve ser inteiro positivo")
        self.seek(self._pos + (-self._pos % boundary))

    def read_at(self, offset: int, size: int) -> bytes:
        self._check(offset, size)
        return self._data[offset:offset + size]

    def read(self, size: int) -> bytes:
        result = self.read_at(self._pos, size)
        self._pos += size
        return result

    def cstring(self, limit: int, encoding: str = "utf-8") -> str:
        """Texto terminado por um byte zero, com limite incluindo o terminador."""
        if type(limit) is not int or limit < 0:
            raise ValueError("Limite deve ser inteiro não negativo")
        end = self._data.find(b"\0", self._pos, self._pos + limit)
        if end < 0:
            raise EOFError("Terminador ausente no intervalo")
        result = self._data[self._pos:end].decode(encoding)
        self._pos = end + 1
        return result

    def _number(self, fmt: Struct):
        self._check(self._pos, fmt.size)
        value, = fmt.unpack_from(self._data, self._pos)
        self._pos += fmt.size
        return value

    def u8(self) -> int:
        return self._number(Struct("<B"))

    def i8(self) -> int:
        return self._number(Struct("<b"))

    def u16(self) -> int:
        return self._number(Struct("<H"))

    def i16(self) -> int:
        return self._number(Struct("<h"))

    def u32(self) -> int:
        return self._number(Struct("<I"))

    def i32(self) -> int:
        return self._number(Struct("<i"))

    def u64(self) -> int:
        return self._number(Struct("<Q"))

    def i64(self) -> int:
        return self._number(Struct("<q"))

    def f32(self) -> float:
        return self._number(Struct("<f"))

    def f64(self) -> float:
        return self._number(Struct("<d"))
