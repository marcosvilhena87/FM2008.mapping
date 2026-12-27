"""Seleção de equipes de clubes e prévias locais (RIDs 1053, 1078, 1138 e 1144–46)."""

from dataclasses import dataclass, field, replace
from typing import Optional

from .edits import preview_squad
from .entities import PROFILES
from .hybrid import roster_identity
from .loader import LoadError, exact, header, word
from .player import Player
from .player_capture import CaptureReads
from .search import Entity


@dataclass(frozen=True)
class _TeamSource:
    """Só os cabeçalhos e o vetor necessários para conferir uma seleção."""
    headers: tuple[tuple[int, int, int], ...]
    vector: int
    size: int
    tag: int

    def validate(self, mem):
        for address, ptr, count in self.headers:
            if header(mem, address) != (ptr, count):
                raise LoadError("A partida mudou após a seleção da equipe")


@dataclass(frozen=True)
class TeamChoice:
    club: Entity
    team: Entity
    slot: int
    team_type: int
    count: int
    _source: Optional[_TeamSource] = field(default=None, repr=False, compare=False)

    @property
    def language_key(self):
        if self.team_type == 0:
            return None
        return {10: 8001, 9: 8002, 18: 8003, 11: 8004,
                3: 8005, 13: 8006}.get(self.team_type, 8007)


def _unique(rows, label):
    if len(rows) != 1:
        raise LoadError(f"{label} ausente ou ambíguo")
    return rows[0]


def _vector(mem, ptr, count):
    if not 0 <= count < 200:
        raise LoadError("Quantidade fora do limite do editor")
    if count and ptr < 0x10000:
        raise LoadError("Vetor ausente ou inválido")
    return tuple(word(mem, ptr + i*4) for i in range(count))


def _check_id(value):
    if type(value) is not int or not 0 <= value <= 0xffffffff:
        raise LoadError("ID de clube ou equipe inválido")


def _check_team(mem, source, club, team):
    ptr = team.ptr
    if (team.kind != "equipe" or team.role != "clube" or team.owner != club.ptr
            or not 0 <= team.slot < source.size - 1
            or word(mem, source.vector + 4*team.slot) != ptr
            or word(mem, ptr) != source.tag
            or word(mem, ptr+56) != club.ptr or word(mem, ptr+20) != team.id):
        raise LoadError("Equipe inválida ou vínculo com clube alterado")


def _club_source(mem, index, club):
    snap = index.snapshot
    if word(mem, club.ptr+20) != club.id:
        raise LoadError("Identidade do clube mudou")
    # O índice do clube nasce da primeira equipe global, mesmo sem elenco.
    anchor = index.at("equipe", club.slot)
    if anchor is None:
        raise LoadError("Equipe de origem do clube ausente")
    source = _TeamSource(snap.headers, snap.teams_vector, len(snap.teams),
                         PROFILES[snap.build.name][0])
    _check_team(mem, source, club, anchor)
    return source, anchor


def _teams(mem, index, club_id):
    _check_id(club_id)
    snap = index.snapshot
    if not snap or not snap.teams_vector:
        raise LoadError("Índice sem vetor de equipes")
    snap.validate(mem)
    club = _unique(index.search(club_id, "clube"), "Clube")
    source, anchor = _club_source(mem, index, club)
    count = exact(mem, club.ptr+108, 1)[0]
    if not count:
        return ()
    pointers = _vector(mem, word(mem, club.ptr+104), count)
    if len(set(pointers)) != count:
        raise LoadError("Equipe duplicada no clube")
    choices = []
    for slot, ptr in enumerate(pointers):
        team = _unique(index.resolve(ptr, "equipe"), "Equipe")
        if team is not anchor:
            _check_team(mem, source, club, team)
        choices.append(TeamChoice(club, team, slot, exact(mem, ptr+60, 1)[0],
                                  exact(mem, ptr+184, 1)[0], source))
    return tuple(choices)


def list_teams(source, index, club_id):
    mem = CaptureReads(source)
    choices = _teams(mem, index, club_id)
    mem.verify()
    return choices


@dataclass(frozen=True)
class SquadSnapshot:
    choice: TeamChoice
    pointers: tuple[int, ...]
    players: tuple[Optional[Player], ...]
    warnings: tuple[Optional[str], ...]

    @classmethod
    def read(cls, source, index, club_id, team_id):
        mem = CaptureReads(source)
        _check_id(team_id)
        choices = _teams(mem, index, club_id)
        choice = _unique([c for c in choices if c.team.id == team_id], "ID de equipe")
        vector = word(mem, choice.team.ptr+180) if choice.count else 0
        pointers = _vector(mem, vector, choice.count)
        players, warnings = [], []
        seen = set()
        for ptr in pointers:
            player = warning = None
            if not ptr:
                warning = "Slot vazio"
            elif ptr in seen:
                warning = "Ponteiro repetido"
            else:
                seen.add(ptr)
                candidates = index.resolve(ptr, "jogador")
                if len(candidates) == 1:
                    player = Player.read(mem, index, candidates[0])
                else:
                    hybrid = roster_identity(mem, index, ptr)
                    warning = (f"{hybrid.id} | {hybrid.name} | jogador-técnico (somente leitura)"
                               if hybrid else "Sem jogador comum único no índice")
            players.append(player)
            warnings.append(warning)
        mem.verify()
        return cls(choice, pointers, tuple(players), tuple(warnings))

    def selection(self, row=None):
        """RIDs 1142–1143. A linha corresponde à grade de jogadores resolvidos."""
        rows = tuple(p.identity for p in self.players if p is not None)
        if row is None:
            return rows
        if type(row) is not int or not 0 <= row < len(rows):
            raise IndexError("Linha de jogador inválida")
        return (rows[row],)

    def preview(self, action):
        results = preview_squad(self.players, action)
        return tuple(replace(row, warning=warning) if warning else row
                     for row, warning in zip(results, self.warnings))
