"""FM-032 e FM-033. Evidências da captura e diferenças locais em bytes."""

from dataclasses import dataclass
from typing import Optional

from .loader import LoadError, exact, word
from .entities import read_text


@dataclass(frozen=True)
class StatusFlag:
    offset: int
    expected: int
    marker: Optional[int]
    raw: Optional[int]

    @property
    def active(self):
        return None if self.raw is None else bool(self.raw)


@dataclass(frozen=True)
class PlayerStatus:
    # None identifica o layout híbrido. Zero identifica um ponteiro nulo.
    block: Optional[int]
    injury: StatusFlag
    suspension: StatusFlag

    @classmethod
    def read(cls, mem, player_ptr, hybrid, layout, *, name_pointers=()):
        block = None if hybrid else word(mem, player_ptr + 48)
        if block and block < 0x10000:
            raise LoadError("Bloco de estados inválido")

        # O objeto de nome usa ao menos os bytes 0–39 (referência em +36).
        # Um ponteiro médico contraditório não pode transformar um nome em
        # estado médico apenas porque os marcadores coincidem.
        if block and any(ptr and block < ptr + 40 and ptr < block + 33
                         for ptr in name_pointers):
            raise LoadError("Bloco de estados sobreposto a objeto de nome")

        if block:
            def overlaps(ptr, size):
                return ptr and block < ptr + size and ptr < block + 33

            for ptr in name_pointers:
                ref = word(mem, ptr+36) if ptr else 0
                if overlaps(ref, 12):
                    raise LoadError("Bloco de estados sobreposto a referência de nome")
                addr = word(mem, ref+8) if ref else 0
                if overlaps(addr, 1024):
                    size = len(read_text(mem, addr).encode("utf-16-le")) + 2
                    if overlaps(addr, size):
                        raise LoadError("Bloco de estados sobreposto a texto de nome")

        def flag(offset, tag):
            marker = word(mem, block + offset - 8) if block else None
            raw = exact(mem, block + offset, 1)[0] if marker == tag else None
            return StatusFlag(offset, tag, marker, raw)

        suspension = flag(32, layout.suspension_tag)
        return cls(block, flag(20, layout.injury_tag), suspension)

    def describe(self, flag):
        if self.block is None:
            return "indisponível no híbrido"
        if not self.block:
            return "bloco ausente"
        if flag.raw is None:
            return "marcador divergente"
        return f"{flag.raw} → 0" if flag.active else "já inativo"

    def differences(self, preview):
        """Somente remoções verificadas, na ordem do RID 749."""
        return tuple((self.block + flag.offset, flag.raw, 0)
                     for flag, value in ((self.suspension, preview.suspension),
                                         (self.injury, preview.injury))
                     if flag.active and value == 0)
