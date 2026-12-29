"""Campos editáveis por painel. Sempre resolve a identidade antes de obter a base."""

from dataclasses import dataclass

from .club import CLUB, TEAM, FINANCES, ClubSnapshot
from .coach import OFFSETS, SCALED
from .league import STATS, LeagueSnapshot
from .hybrid import linked_base
from .loader import LoadError, word
from .nation import INDICATORS, NationSnapshot
from .player import Player, PlayerSnapshot
from .player_attributes import INDEX as ATTRIBUTES
from .player_info import UI_RANGES
from .positions import INDEX as POSITIONS
from .staff import StaffSnapshot


@dataclass(frozen=True)
class Panel:
    identity: tuple
    base: int
    layout: dict
    values: object
    owner: int
    block: str

    def get(self, key):
        if key not in self.layout:
            raise ValueError(f"Campo não editável neste painel: {key}")
        if isinstance(self.values, dict):
            return self.values[key]
        return getattr(self.values, key)


# RID 716. Dados pessoais e marcadores médicos ficam fora do bloco esportivo.
SPORT = {k: (8 + 2*i, "h", UI_RANGES[k]) for i, k in enumerate((
    "fitness", "match_experience", "jadedness", "home_rep", "current_rep",
    "world_rep", "ca", "pa"))}
SPORT.update(morale=(72, "B", UI_RANGES["morale"]),
             value=(36, "i", (0, 2**31-1)), asking_price=(40, "i", (0, 2**31-1)))
STANDING = {k: (off, fmt, (0, 255) if fmt == "B" else (-32768, 32767))
            for k, (off, fmt) in STATS.items()}
POSITIONS_RAW = {k: (28 + i, "B", (1, 20)) for k, i in POSITIONS.items()}
ATTRIBUTES_RAW = {k: (53 + i, "B", (1, 100)) for k, i in ATTRIBUTES.items()}
COACH_RAW = {k: (off, "B", (1, 100 if k in SCALED else 20))
             for k, off in OFFSETS.items()}
BUDGET = {k: field for k, field in FINANCES.items() if k != "wage_used"}


def identity(entity):
    return entity.kind, entity.id, entity.name, entity.role


def resolve(mem, index, panel, key, slot):
    if type(key) is not int or not 0 <= key <= 0xffffffff:
        raise ValueError("ID inválido")
    if panel == "classificacao":
        league = LeagueSnapshot.from_id(mem, index, key)
        if type(slot) is not int or not 0 <= slot < len(league.standings):
            raise ValueError("Linha inválida")
        row = league.standings[slot]
        if (row.team is None or row.owner is None or row.team.league != league.league.ptr
                or sum(r.team_ptr == row.team_ptr for r in league.standings) != 1):
            raise LoadError("Equipe da linha ausente, repetida ou incompatível")
        tag = identity(league.league) + identity(row.team) + identity(row.owner)
        return Panel(tag, row.pointer, STANDING, row, league.league.ptr, "classificacao")
    if slot is not None:
        raise ValueError("Somente a classificação aceita linha")
    if panel == "nacao":
        n = NationSnapshot.from_id(mem, index, key)
        return Panel(identity(n.nation), n.nation.ptr, INDICATORS, n, n.nation.ptr, "nacao")
    if panel == "equipe":
        club = ClubSnapshot.from_team_id(mem, index, key)
        team = club.team(key)
        e = team.choice.team
        return Panel(identity(club.club) + identity(e), e.ptr, TEAM, team, e.ptr, "equipe")
    if panel in ("clube", "financas"):
        c = ClubSnapshot.from_id(mem, index, key)
        if panel == "clube":
            return Panel(identity(c.club), c.club.ptr, CLUB, c, c.club.ptr, "clube")
        if c.finances is None:
            raise LoadError("Finanças ausentes ou de outra build")
        # A reciprocidade em F+8 foi investigada apenas na 52395.
        if index.snapshot.build.name == "v8_0_2v1":
            if word(mem, c.finances.ptr + 8) != c.club.ptr:
                raise LoadError("Proprietário financeiro divergente")
        return Panel(identity(c.club), c.finances.ptr, BUDGET, c.finances, c.club.ptr, "financas")
    if panel == "comissao":
        s = StaffSnapshot.from_id(mem, index, key)
        if linked_base(index, s.identity) is not None:
            raise LoadError("Híbrido vinculado disponível somente para leitura")
        attrs = s.career.attributes
        if attrs is None:
            raise LoadError("Bloco técnico ausente")
        return Panel(identity(s.identity), s.career.pointer, COACH_RAW,
                     {k: attrs[k] for k in COACH_RAW}, s.identity.ptr, "atributos técnicos")
    if panel in ("jogador", "posicoes", "atributos"):
        entity = Player._identify(index, key)
        if linked_base(index, entity) is not None:
            raise LoadError("Híbrido vinculado disponível somente para leitura")
        shot = PlayerSnapshot.read(mem, index, entity)
        tag = identity(shot.player.identity)
        if panel == "jogador":
            return Panel(tag, shot.identity.sports, SPORT, shot.player.info, shot.player.identity.ptr, "")
        if not shot.skills:
            raise LoadError("Habilidades ausentes")
        if panel == "posicoes":
            return Panel(tag, shot.skills.pointer, POSITIONS_RAW, dict(shot.skills.positions), shot.player.identity.ptr, "skills")
        return Panel(tag, shot.skills.pointer, ATTRIBUTES_RAW, dict(shot.skills.attributes), shot.player.identity.ptr, "skills")
    raise ValueError("Painel não disponível para edição")
