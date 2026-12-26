"""League e Standing. RIDs 291–327, sem escrita na partida."""
from dataclasses import dataclass, field, replace
from struct import pack_into, unpack_from
from typing import Optional

from .club import _name
from .entities import PROFILES
from .loader import LoadError, exact, word
from .player_capture import CaptureReads
from .search import Entity
from .squad import _club_source, _unique

STRIDE = 80
# RID 327. As lacunas entre os gols não pertencem aos campos editáveis.
STATS = {
    "played": (21, "B"), "wins": (22, "B"), "draws": (23, "B"),
    "losses": (24, "B"), "goals_for": (26, "B"), "goals_against": (28, "B"),
    "points": (30, "h"),
}


def _lookup(index, key, kind):
    if type(key) is not int or not 0 <= key <= 0xffffffff:
        raise LoadError("ID inválido")
    hits = index.search(key, kind)
    if kind == "liga" and hits and all(e.ptr == hits[0].ptr for e in hits):
        return hits[0]  # RID 297. Mesmo objeto em mais de um slot.
    return _unique(hits, kind)


def _team_owner(mem, index, team):
    snap = index.snapshot
    p = team.ptr
    if team.role not in ("clube", "nacao"):
        raise LoadError("Tipo de equipe desconhecido")
    club_tag, national_tag, _ = PROFILES[snap.build.name]
    tag = club_tag if team.role == "clube" else national_tag
    if (not snap.teams_vector or word(mem, snap.teams_vector + 4*team.slot) != p
            or word(mem, p) != tag or word(mem, p + 20) != team.id
            or word(mem, p + 56) != team.owner or word(mem, p + 84) != team.league):
        raise LoadError("Identidade ou vínculo da equipe mudou")
    owner = _unique(index.resolve(team.owner, team.role), "Proprietário da equipe")
    if owner.kind == "clube":
        _club_source(mem, index, owner)
        if (_name(mem, owner.ptr, 56) != owner.short
                or word(mem, owner.ptr + 220) != owner.nation):
            raise LoadError("Nome curto ou país do clube mudou")
    elif word(mem, owner.ptr + 20) != owner.id:
        raise LoadError("ID do país mudou")
    elif owner.slot < len(snap.nations) and (
            not snap.nations_vector or word(mem, snap.nations_vector + 4*owner.slot) != owner.ptr):
        raise LoadError("Posição do país mudou")
    if (_name(mem, owner.ptr, 40) or owner.short) != owner.name:
        raise LoadError("Nome do proprietário mudou")
    return owner


@dataclass(frozen=True)
class Standing:
    slot: int
    pointer: int
    team_ptr: int
    team: Optional[Entity]
    owner: Optional[Entity]
    raw_position: int
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    points: int
    warnings: tuple[str, ...]
    raw: bytes = field(repr=False)

    @property
    def position(self):
        return (self.raw_position + 1) & 0xff

    @property
    def team_name(self):
        if self.owner is None:
            return ""
        return self.owner.short or self.owner.name

    @property
    def goal_difference(self):
        return self.goals_for - self.goals_against

    @property
    def games_consistent(self):
        return self.played == self.wins + self.draws + self.losses

    def preview(self, **changes):
        for key, value in changes.items():
            if key not in STATS:
                raise ValueError(f"Campo indisponível para edição: {key}")
            lo, hi = (0, 255) if STATS[key][1] == "B" else (-32768, 32767)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{key} exige inteiro entre {lo} e {hi}")
        return replace(self, **changes)

    def encoded(self):
        """Simula o RID 327 em cópia do registro original."""
        data = bytearray(self.raw)
        for key, (offset, fmt) in STATS.items():
            pack_into("<" + fmt, data, offset, getattr(self, key))
        return bytes(data)


def _standings(mem, index, league, table):
    count = exact(mem, table - 4, 1)[0]
    data = exact(mem, table, count * STRIDE) if count else b""
    seen = set()
    positions = set()
    rows = []
    for slot in range(count):
        start = slot * STRIDE
        raw = data[start:start + STRIDE]
        ptr, position = unpack_from("<IB", raw)
        team = owner = None
        warnings = []
        hits = index.resolve(ptr, "equipe") if ptr else ()
        if len(hits) == 1:
            team = hits[0]
            owner = _team_owner(mem, index, team)
            if team.league != league.ptr:
                warnings.append("Vínculo +84 diferente desta competição")
        else:
            warnings.append("Equipe ausente ou ambígua no índice")
        if ptr and ptr in seen:
            warnings.append("Equipe repetida")
        seen.add(ptr)
        if position >= count:
            warnings.append(f"Posição bruta {position} fora de 0 a {count-1}")
        if position in positions:
            warnings.append("Posição repetida")
        positions.add(position)
        values = {k: unpack_from("<" + fmt, raw, off)[0] for k, (off, fmt) in STATS.items()}
        rows.append(Standing(slot, table + start, ptr, team, owner, position,
                             warnings=tuple(warnings), raw=raw, **values))
    return tuple(rows)


def _table(mem, ptr):
    # RID 305. Os dois primeiros acessos são indireções diferentes.
    for offset in (208, 0, 52):
        if ptr < 0x10000:
            raise LoadError("Ponteiro inválido na cadeia de classificação")
        ptr = word(mem, ptr + offset)
        if not ptr:
            return 0
    return ptr


@dataclass(frozen=True)
class LeagueSnapshot:
    build: str
    league: Entity
    table_ptr: int
    standings: tuple[Standing, ...]

    @classmethod
    def from_id(cls, source, index, league_id):
        return cls.read(source, index, _lookup(index, league_id, "liga"))

    @classmethod
    def from_team_id(cls, source, index, team_id):
        return cls.read(source, index, _lookup(index, team_id, "equipe"))

    @classmethod
    def read(cls, source, index, entity):
        snap = index.snapshot
        if (not snap or not snap.leagues_vector or entity.kind not in ("liga", "equipe")
                or index.at(entity.kind, entity.slot) is not entity):
            raise LoadError("Liga ou equipe de outra captura")
        mem = CaptureReads(source)
        snap.validate(mem)
        if entity.kind == "equipe":
            _team_owner(mem, index, entity)
            if not entity.league:
                raise LoadError("Equipe sem liga vinculada")
            p = entity.league
        else:
            p = entity.ptr
            if word(mem, snap.leagues_vector + 4*entity.slot) != p:
                raise LoadError("Posição de origem da liga mudou")
        leagues = index.resolve(p, "liga")
        if not leagues:
            raise LoadError("Liga ausente do índice")
        league = leagues[0]  # RID 297 também na entrada por entidade.
        if any((e.id, e.name) != (league.id, league.name) for e in leagues):
            raise LoadError("Identidades divergentes para o mesmo ponteiro de liga")
        if (word(mem, snap.leagues_vector + 4*league.slot) != p
                or word(mem, p + 20) != league.id or _name(mem, p, 60) != league.name):
            raise LoadError("Identidade da liga mudou")
        table = _table(mem, p)
        rows = _standings(mem, index, league, table) if table else ()
        mem.verify()
        return cls(snap.build.name, league, table, rows)

    @property
    def balance_warnings(self):
        """Conferência condicional para tabelas fechadas, sem impor regras de pontos."""
        rows = self.standings
        warnings = []
        played = sum(r.played for r in rows)
        wins = sum(r.wins for r in rows)
        losses = sum(r.losses for r in rows)
        draws = sum(r.draws for r in rows)
        scored = sum(r.goals_for for r in rows)
        conceded = sum(r.goals_against for r in rows)
        if played % 2:
            warnings.append(f"Soma de jogos ímpar ({played})")
        if wins != losses:
            warnings.append(f"Vitórias ({wins}) diferentes das derrotas ({losses})")
        if draws % 2:
            warnings.append(f"Soma de empates ímpar ({draws})")
        if scored != conceded:
            warnings.append(f"Gols marcados ({scored}) diferentes dos sofridos ({conceded})")
        return tuple(warnings)

    def preview(self, slot, **changes):
        if type(slot) is not int or not 0 <= slot < len(self.standings):
            raise ValueError("Linha da classificação inválida")
        row = self.standings[slot].preview(**changes)
        return replace(self, standings=self.standings[:slot] + (row,) + self.standings[slot+1:])

    def encoded(self):
        """RID 306. Devolve somente as linhas contíguas, sem o cabeçalho."""
        return b"".join(row.encoded() for row in self.standings)
