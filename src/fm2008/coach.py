"""Carreiras da comissão técnica (RIDs 1177, 1232 e 1315)."""

from dataclasses import dataclass, replace
from struct import unpack
from types import MappingProxyType
from typing import Optional

from .loader import LoadError, exact, word
from .player_attributes import multiplier, validated


# RIDs 195 e 197–202. Valores literais da tela, sem ajuste pela escala.
COACH_PROFILES = MappingProxyType({
    "legend": (20, 200, 200),
    "world-class": (16, 160, 190),
    "international": (14, 140, 170),
    "pro": (12, 120, 150),
    "average": (10, 100, 130),
    "poor": (5, 50, 100),
    "very-poor": (1, 1, 50),
})

# Início dos cinco Int16, ponteiro dos atributos e limite inferior da estrutura.
CAREER_LAYOUT = MappingProxyType({
    "tecnico": (-44, -8, -44),
    "jogador-tecnico": (-44, -16, -292),
    "treinador-humano": (-660, -624, -660),
})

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
            # RID 184 conecta 25 controles ao limite fixo de 210 e 15 ao de 189.
            limit = scale if key in SCALED else 20
            data[OFFSETS[key] - 28] = validated(value, limit) * (factor if key in SCALED else 1)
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
    def read_hybrid(cls, mem, person, skills, personality, *, index=None):
        return cls.read(mem, person, "jogador-tecnico", personality,
                        skills.pointer if skills else 0, index=index)

    @classmethod
    def read(cls, mem, person, role, personality, skills_ptr=0, *, index=None):
        start_values, link, lower = CAREER_LAYOUT[role]
        if (role == "jogador-tecnico" and index is not None
                and index.snapshot.build.name == "v8_0_2v1"):
            base = person - 292
            link_record = index.hybrid_players.get(base)
            if link_record is not None:
                link_record.checked(mem, index)
                # ACTUAL_NON_PLAYER em B+232. Cinco WORDs em +8..+16.
                start_values = 232 + 8 - 292
            elif base in index.snapshot.players:
                raise LoadError("Base híbrida sem vínculo validado")
        values = unpack("<5h", exact(mem, person + start_values, 10))
        ptr = word(mem, person + link)
        if not ptr:
            return cls(*values, 0, None)
        if ptr < 0x10000:
            raise LoadError("Ponteiro de atributos técnicos inválido")
        # Não interpretar duas vezes um intervalo esportivo ou pessoal.
        start, end = ptr + 28, ptr + 68
        limit = 264 if role == "jogador-tecnico" and start_values == -52 else 212
        if end > 2**32 or (start < person + limit and end > person + lower) or (
            skills_ptr and start < skills_ptr + 108 and end > skills_ptr + 28
        ) or (
            personality is not None and start < personality.pointer + 36
            and end > personality.pointer + 28
        ):
            raise LoadError("Bloco técnico sobreposto a outra estrutura")
        return cls(*values, ptr, CoachAttributes(exact(mem, start, 40)))

    def preview(self, values, scale=20):
        if self.attributes is None:
            raise LoadError("Atributos técnicos indisponíveis")
        return replace(self, attributes=self.attributes.with_values(values, scale))

    def profile(self, name, scale=20):
        if name not in COACH_PROFILES:
            raise ValueError("Perfil técnico desconhecido")
        level, ca, pa = COACH_PROFILES[name]
        changed = self.preview(dict.fromkeys(COACH_FIELDS, level), scale)
        return replace(changed, ca=ca, pa=pa)

    def adjust(self, step, scale=20):
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("O ajuste técnico deve ser +1 ou -1")
        if self.attributes is None:
            raise LoadError("Atributos técnicos indisponíveis")
        current = self.attributes.display(scale)
        return self.preview({k: v + step for k, v in current.items()}, scale)
