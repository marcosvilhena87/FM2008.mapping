"""Personalidade compartilhada entre Player e Coach (RIDs 653–673)."""

from dataclasses import dataclass, replace
from typing import Mapping
import re
from .loader import LoadError, exact, word

PERSONALITY = tuple(
    "Adaptability Ambition Loyalty Pressure Professional Sportmanship Temperament Controversy".split()
)


def validated(value):
    """Entrada decimal dos controles 248 e 407, inclusive falha de Int32.TryParse."""
    text = str(value).strip()
    if not re.fullmatch(r"[+-]?[0-9]+", text):
        return 1
    digits = text.lstrip("+-0")
    if text.startswith("-") or len(digits) > 10:
        return 1
    number = int(digits or "0")
    return min(20, max(1, number)) if number <= 2147483647 else 1


@dataclass(frozen=True, eq=False)
class Personality(Mapping[str, int]):
    raw: bytes
    pointer: int

    def __post_init__(self):
        if not isinstance(self.raw, bytes) or len(self.raw) != 8:
            raise ValueError("Personalidade requer oito bytes imutáveis")
        if type(self.pointer) is not int or not 0x10000 <= self.pointer <= 2**32 - 36:
            raise ValueError("Ponteiro de personalidade inválido")

    @classmethod
    def read(cls, mem, person):
        """Base da pessoa, inclusive para comissão técnica."""
        link = person + 204
        ptr = word(mem, link)
        if ptr and not 0x10000 <= ptr <= 2**32 - 36:
            raise LoadError("Ponteiro de personalidade inválido")
        data = bytes(exact(mem, ptr + 28, 8)) if ptr else None
        if word(mem, link) != ptr:
            raise LoadError("Ponteiro de personalidade mudou durante a leitura")
        return cls(data, ptr) if ptr else None

    def __iter__(self):
        return iter(PERSONALITY)

    def __len__(self):
        return len(PERSONALITY)

    def __getitem__(self, key):
        if key not in PERSONALITY:
            raise KeyError(key)
        return self.raw[PERSONALITY.index(key)]

    def with_values(self, changes):
        data = bytearray(self.raw)
        for key, value in changes.items():
            if key not in PERSONALITY:
                raise KeyError(key)
            data[PERSONALITY.index(key)] = validated(value)
        return replace(self, raw=bytes(data))

    def clone_from(self, source: "Personality"):
        """Copia os oito bytes sem redirecionar a origem nem alterar o destino."""
        return replace(self, raw=source.raw)

    @classmethod
    def from_staff(cls, mem, index, entity):
        """Leitura independente da ficha de comissão técnica."""
        snap = index.snapshot
        roles = ("tecnico", "jogador-tecnico", "treinador-humano")
        if (
            snap is None
            or entity.kind != "comissao"
            or entity.role not in roles
            or index.at("comissao", entity.slot) is not entity
        ):
            raise LoadError("Membro da comissão inválido ou de outra captura")

        def check():
            snap.validate(mem)
            if (
                word(mem, snap.persons_vector + 4 * entity.slot) != entity.ptr
                or word(mem, entity.ptr)
                != snap.build.staff_types[roles.index(entity.role)]
                or word(mem, entity.ptr + 20) != entity.id
            ):
                raise LoadError("Identidade da comissão alterada")

        check()
        result = cls.read(mem, entity.ptr)
        check()
        return result
