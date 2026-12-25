"""Carreira técnica do jogador-técnico (RIDs 1177, 1232 e 1315)."""

from dataclasses import dataclass, replace
from struct import unpack
from types import MappingProxyType
from typing import Optional

from .loader import LoadError, exact, word
from .player_attributes import multiplier, validated


# Ordem dos bytes +28 a +67. Technique e Technical são campos distintos.
COACH_FIELDS = tuple(("Coach" + name) for name in """
AttackTrend Business Technique Directness Discipline FreeRoles Interference
Marking Offside Patience Pressing Resources Youngsters Determination BuyingPlayer
MindGames SittingBack Playmaker UseOfSubs Depth Flamboyancy Flexibility TrainHard
Rotation Tempo Width Outfield Goalkeepers JudgingCA JudgingPA ManHandle Motivating
Physio Tactics Attacking Defending Fitness Mental Technical Tactical
""".split())
OFFSETS = MappingProxyType({name: i for i, name in enumerate(COACH_FIELDS, 28)})
SCALED = frozenset(("CoachDetermination", *COACH_FIELDS[26:]))


@dataclass(frozen=True)
class CoachAttributes:
    block: bytes

    def __post_init__(self):
        if len(self.block) != len(COACH_FIELDS):
            raise ValueError("Bloco técnico deve conter 40 bytes")
        object.__setattr__(self, "block", bytes(self.block))

    def __getitem__(self, key):
        return self.block[OFFSETS[key] - 28]

    def display(self, scale=20):
        factor = multiplier(scale)
        return MappingProxyType({
            key: self[key] // factor if key in SCALED else self[key]
            for key in COACH_FIELDS
        })

    def with_values(self, values, scale=20):
        factor = multiplier(scale)
        data = bytearray(self.block)
        for key, value in values.items():
            data[OFFSETS[key] - 28] = validated(value, scale) * (factor if key in SCALED else 1)
        return CoachAttributes(bytes(data))


@dataclass(frozen=True)
class CoachCareer:
    home_rep: int
    current_rep: int
    world_rep: int
    ca: int
    pa: int
    pointer: int
    attributes: Optional[CoachAttributes]

    @classmethod
    def read_hybrid(cls, mem, person, skills, personality):
        values = unpack("<5h", exact(mem, person - 44, 10))
        ptr = word(mem, person - 16)
        if not ptr:
            return cls(*values, 0, None)
        if ptr < 0x10000:
            raise LoadError("Ponteiro de atributos técnicos inválido")
        # Não interpretar duas vezes um intervalo esportivo ou pessoal.
        start, end = ptr + 28, ptr + 68
        if (start < person + 212 and end > person - 292) or (
            skills and start < skills.pointer + 108 and end > skills.pointer + 28
        ) or (
            personality is not None and start < personality.pointer + 36
            and end > personality.pointer + 28
        ):
            raise LoadError("Bloco técnico sobreposto ao jogador")
        return cls(*values, ptr, CoachAttributes(exact(mem, start, 40)))

    def preview(self, values, scale=20):
        if self.attributes is None:
            raise LoadError("Atributos técnicos indisponíveis")
        return replace(self, attributes=self.attributes.with_values(values, scale))
