"""Componentes imutáveis e verificação das leituras de uma captura de Player."""

from dataclasses import dataclass
from typing import Optional

from .loader import LoadError, exact, word
from .player_attributes import PlayerAttributes
from .positions import Positions
from .search import Entity


class CaptureReads:
    """Registra bytes observados sem substituir as releituras dos componentes."""

    def __init__(self, source):
        self.source = source
        self.blocks = {}
        self.changed = False

    def read(self, address, size):
        raw = bytes(self.source.read(address, size))
        if len(raw) == size:
            key = address, size
            if self.blocks.setdefault(key, raw) != raw:
                self.changed = True
                raise LoadError(f"Dados da ficha mudaram em {address:#x}")
        return raw

    def verify(self):
        if self.changed:
            raise LoadError("Dados divergiram durante a captura")
        # Os primeiros intervalos lidos incluem cabeçalhos, slot e identidade.
        for (address, size), raw in reversed(self.blocks.items()):
            if exact(self.source, address, size) != raw:
                raise LoadError(f"Dados da ficha mudaram em {address:#x}")


@dataclass(frozen=True)
class PlayerIdentity:
    entity: Entity
    person: int
    sports: int
    first_ptr: int
    last_ptr: int
    common_ptr: int
    nations: tuple[Entity, ...]

    @property
    def nation_id(self) -> Optional[int]:
        return self.nations[0].id if len(self.nations) == 1 else None


@dataclass(frozen=True)
class SkillsSnapshot:
    pointer: int
    positions: Positions
    attributes: PlayerAttributes

    @staticmethod
    def read_pointer(mem, address):
        """Valida todo o intervalo +28..+107, mesmo na ficha técnica."""
        pointer = word(mem, address)
        if pointer and not 0x10000 <= pointer <= 2**32 - 108:
            raise LoadError("Ponteiro de habilidades inválido")
        return pointer

    @classmethod
    def read(cls, mem, address):
        pointer = cls.read_pointer(mem, address)
        if not pointer:
            return None
        data = exact(mem, pointer + 28, 80)
        return cls(pointer, Positions(data[:25]), PlayerAttributes(data[25:]))

    @property
    def raw(self):
        return self.positions.block + self.attributes.block
