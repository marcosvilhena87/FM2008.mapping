"""Player do FMRTE 2008. Leitura por identidade da mesma captura do índice."""

from dataclasses import dataclass, fields
from struct import unpack, iter_unpack
from types import MappingProxyType
from typing import Mapping, Optional

from .loader import CONTRACT, CONTRACT_LINK, LoadError, exact, word
from .search import Entity, Index
from .entities import read_text


@dataclass(frozen=True)
class Layout:
    player_tag: int
    suspension_tag: int
    injury_tag: int
    skills: int
    hybrid_skills: int


# RIDs 754–756 e despacho em 758.
PATCH_802 = Layout(22721556, 22976660, 22976600, 204, -88)
LAYOUTS = {
    "v8_0_0": Layout(22427308, 22720460, 22720400, 200, -92),
    "v8_0_1": Layout(22585628, 22881020, 22880960, 204, -88),
    "v8_0_2v1": PATCH_802,
    "v8_0_2v2": PATCH_802,
}

# RIDs 844, 958 e 672. Grafia original. O byte 70 não é um atributo.
POSITIONS = """PosGK PosSweeper PosDefender PosDefMid PosMidfielder PosAtcMid PosAtacker
PosWingBack PosFreeRole PosRightSide PosLeftSide PosCenterSide NewPosLeftDefender
NewPosCenterDefender NewPosRightDefender NewPosDefCM NewPosMidLeft NewPosMidCenter
NewPosMidRight NewPosAtcMidLeft NewPosAtcMidCenter NewPosAtcMidRight NewPosAtcCenter
NewPosWingBL NewPosWingBR""".split()
ATTRIBUTES = (
    """Crossing Dribling Finishing Heading LongShots Marking OffTheBall Passing Penalty
Tackling Creativity GkHandling GkAerialAbility GkCmdOfArea GkCommunication GkKicking
GkThrowing - Anticipation Decision GkOneOnOnes Positioning GkReflexes FirstTouch
Technique LeftFoot RightFoot Flair Corner TeamWork WorkRate LongThrows GkEccentricity
GkRushingOut GkTendencyToPunch Acceleration SetPieces Strength Stamia Pace Jumping
Influence Dirtiness Balance Bravery Consistency Aggression Agility ImpMatch InjuryProne
Versatility NaturalFitness Determination Composure Concentration""".split()
)
PERSONALITY = "Adaptability Ambition Loyalty Pressure Professional Sportmanship Temperament Controversy".split()


@dataclass(frozen=True)
class PlayerInfo:
    fitness: int
    match_experience: int
    jadedness: int
    home_rep: int
    current_rep: int
    world_rep: int
    ca: int
    pa: int
    weight: int
    height: int
    value: int
    asking_price: int
    morale: int
    preferred_moves: int
    birth_day: int
    birth_year: int
    caps: int
    youth_caps: int
    goals: int
    youth_goals: int

    @classmethod
    def read(cls, mem, p, hybrid):
        # O trecho inicial do híbrido está 292 bytes antes do trecho equivalente.
        start = p - 292 if hybrid else p
        person = p if hybrid else p + 236
        return cls(
            *unpack("<8h", exact(mem, start + 8, 16)),
            *unpack("<hh", exact(mem, start + 28, 4)),
            *unpack("<ii", exact(mem, start + 36, 8)),
            exact(mem, start + 72, 1)[0],
            unpack("<Q", exact(mem, start + 208, 8))[0],
            *unpack("<hh", exact(mem, person + 72, 4)),
            *exact(mem, person + 91, 4)
        )


@dataclass(frozen=True)
class Relation:
    reference: int
    type1: int
    type3: int
    value: int


@dataclass(frozen=True)
class Contract:
    pointer: int
    player: int
    club: int
    salary: int
    start_day: int
    start_year: int
    end_day: int
    end_year: int
    number: int
    squad_status: int
    transfer_loan: int
    unhappy: int
    happiness: int
    appearance_bonus: int
    goal_bonus: int
    clean_sheet_bonus: int


@dataclass(frozen=True)
class LoanContract:
    pointer: int
    player: int
    club: int
    salary: int
    start_day: int
    start_year: int
    end_day: int
    end_year: int
    agreed_price: int


def _contract(mem, p, loan=False):
    if not p:
        return None
    if loan and word(mem, p) != 22335388:
        return None
    kind = LoanContract if loan else Contract

    def field(name):
        addr = p + CONTRACT[name]
        if name in ("player", "club"):
            return word(mem, addr)
        if name in ("number", "squad_status", "transfer_loan", "happiness"):
            return exact(mem, addr, 1)[0]
        if name == "unhappy":
            return unpack("<Q", exact(mem, addr, 8))[0]
        if name.endswith(("_day", "_year")):
            return unpack("<h", exact(mem, addr, 2))[0]
        return unpack("<i", exact(mem, addr, 4))[0]

    return kind(
        pointer=p,
        **{f.name: field(f.name) for f in fields(kind) if f.name != "pointer"}
    )


def _relations(mem, desc):
    if not desc:
        return ()
    ptr, count = unpack("<II", exact(mem, desc + 4, 8))
    if count >= 200:
        raise LoadError("Quantidade de relações inválida")
    if not count:
        return ()
    return tuple(
        Relation(*row) for row in iter_unpack("<IBxBB", exact(mem, ptr, 8 * count))
    )


def _flag(mem, block, offset, tag):
    if not block or word(mem, block + offset - 8) != tag:
        return None
    return exact(mem, block + offset, 1)[0]


def _fields(names, data):
    return MappingProxyType({key: n for key, n in zip(names, data) if key != "-"})


@dataclass(frozen=True)
class Player:
    identity: Entity
    build: str
    nation: Optional[Entity]
    info: PlayerInfo
    injury: Optional[int]
    suspension: Optional[int]
    detailed: bool
    positions: Optional[Mapping[str, int]] = None
    attributes: Optional[Mapping[str, int]] = None
    personality: Optional[Mapping[str, int]] = None
    contract: Optional[Contract] = None
    loan: Optional[LoanContract] = None
    relations: Optional[tuple[Relation, ...]] = None

    @property
    def is_injured(self):
        return None if self.injury is None else bool(self.injury)

    @property
    def is_banned(self):
        return None if self.suspension is None else bool(self.suspension)

    @classmethod
    def from_id(cls, mem, index, player_id: int, *, detailed=True):
        if type(player_id) is not int or not 0 <= player_id <= 0xFFFFFFFF:
            raise LoadError("ID de jogador inválido")
        candidates = index.search(player_id, "jogador") + tuple(
            e
            for e in index.search(player_id, "comissao")
            if e.role == "jogador-tecnico"
        )
        if not candidates:
            raise LoadError("Jogador não encontrado")
        if len(candidates) != 1:
            raise LoadError("ID ambíguo. Selecione a entidade no índice.")
        return cls.read(mem, index, candidates[0], detailed=detailed)

    @classmethod
    def read(cls, mem, index: Index, entity: Entity, *, detailed=True):
        snapshot = index.snapshot
        if snapshot is None or index.at(entity.kind, entity.slot) is not entity:
            raise LoadError("Entidade de outra captura")
        hybrid = entity.kind == "comissao" and entity.role == "jogador-tecnico"
        if not hybrid and entity.kind != "jogador":
            raise LoadError("Esta entidade não é jogador")
        p = entity.ptr
        person = p if hybrid else p + 236
        build = snapshot.build
        layout = LAYOUTS[build.name]
        expected = build.staff_types[1] if hybrid else layout.player_tag

        def validate():
            snapshot.validate(mem)
            vector = snapshot.persons_vector if hybrid else snapshot.players_vector
            if vector and word(mem, vector + 4 * entity.slot) != p:
                raise LoadError("A posição do jogador mudou")
            if word(mem, p) != expected or word(mem, person + 20) != entity.id:
                raise LoadError("Tipo ou ID do jogador mudou")
            if word(mem, person + 80) != entity.nation:
                raise LoadError("Nacionalidade mudou. Refaça a pesquisa.")
            for offset, old in zip(
                (44, 48, 52), (entity.first, entity.last, entity.common)
            ):
                name = word(mem, person + offset)
                ref = word(mem, name + 36) if name else 0
                addr = word(mem, ref + 8) if ref else 0
                if (read_text(mem, addr) if addr else "") != old:
                    raise LoadError("Nome mudou. Refaça a pesquisa.")

        validate()
        block = word(mem, p + 48)
        # Em perfil híbrido +48 também é o sobrenome. Exigir os marcadores originais.
        injury = _flag(mem, block, 20, layout.injury_tag)
        suspension = _flag(mem, block, 32, layout.suspension_tag)
        info = PlayerInfo.read(mem, p, hybrid)
        nation = next(iter(index.resolve(entity.nation, "nacao")), None)
        extra = {}
        if detailed:
            skills = word(mem, p + (layout.hybrid_skills if hybrid else layout.skills))
            if skills:
                data = exact(mem, skills + 28, 80)
                extra["positions"] = _fields(POSITIONS, data[:25])
                extra["attributes"] = _fields(ATTRIBUTES, data[25:])
            traits = word(mem, person + 204)
            if traits:
                extra["personality"] = _fields(PERSONALITY, exact(mem, traits + 28, 8))
            link = word(mem, p + (160 if hybrid else CONTRACT_LINK))
            if link:
                extra["contract"] = _contract(mem, word(mem, link))
                if not hybrid:
                    extra["loan"] = _contract(mem, word(mem, link + 4), True)
            extra["relations"] = _relations(mem, word(mem, person + 208))
        validate()
        return cls(
            entity, build.name, nation, info, injury, suspension, detailed, **extra
        )
