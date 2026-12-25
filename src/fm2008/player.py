"""Player do FMRTE 2008. Leitura por identidade da mesma captura do índice."""

from dataclasses import dataclass, replace
from .relations import Relation, Relations
from .personality import PERSONALITY, Personality
from typing import Optional

from .contracts import Contract, LoanContract, read_contracts
from .loader import LoadError, exact, word
from .search import Entity, Index
from .entities import read_text
from .player_attributes import ATTRIBUTES, PlayerAttributes
from .positions import POSITIONS, Positions
from .player_info import PlayerInfo, read_game_date
from datetime import date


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


def _flag(mem, block, offset, tag):
    if not block or word(mem, block + offset - 8) != tag:
        return None
    return exact(mem, block + offset, 1)[0]


@dataclass(frozen=True)
class Player:
    identity: Entity
    build: str
    nation: Optional[Entity]
    info: PlayerInfo
    injury: Optional[int]
    suspension: Optional[int]
    detailed: bool
    positions: Optional[Positions] = None
    attributes: Optional[PlayerAttributes] = None
    personality: Optional[Personality] = None
    contract: Optional[Contract] = None
    loan: Optional[LoanContract] = None
    relations: Optional[Relations] = None

    game_date: Optional[date] = None

    def preview_relation(self, index, slot, **changes):
        """Edita uma cópia sem misturar a identidade e o índice de capturas distintas."""
        owner = self.identity
        if index.at(owner.kind, owner.slot) is not owner:
            raise LoadError("Jogador de outra captura")
        if self.relations is None:
            raise LoadError("Relações não carregadas")
        return replace(self, relations=self.relations.preview(slot, index, **changes))

    @property
    def age(self):
        return self.info.age_on(self.game_date)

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
        # No híbrido +48 é o sobrenome, mesmo se os bytes imitarem marcadores.
        block = 0 if hybrid else word(mem, p + 48)
        injury = _flag(mem, block, 20, layout.injury_tag)
        suspension = _flag(mem, block, 32, layout.suspension_tag)
        info = PlayerInfo.read(mem, p, hybrid)
        game_date = read_game_date(mem, build.name)
        nation = next(iter(index.resolve(entity.nation, "nacao")), None)
        extra = {}
        if detailed:
            skills = word(mem, p + (layout.hybrid_skills if hybrid else layout.skills))
            if skills:
                data = exact(mem, skills + 28, 80)
                extra["positions"] = Positions(data[:25])
                extra["attributes"] = PlayerAttributes(data[25:])
            extra["personality"] = Personality.read(mem, person)
            extra["contract"], extra["loan"] = read_contracts(mem, p, staff=hybrid)
            extra["relations"] = Relations.read(mem, person)
        validate()
        if read_game_date(mem, build.name) != game_date:
            raise LoadError("A data da partida mudou durante a leitura")
        return cls(
            entity,
            build.name,
            nation,
            info,
            injury,
            suspension,
            detailed,
            game_date=game_date,
            **extra
        )
