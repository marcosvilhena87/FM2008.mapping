"""Cruzamento somente leitura do TRANSFER_MANAGER com Person e Player."""
from dataclasses import dataclass
from datetime import date
from struct import unpack
from typing import Optional

from .loader import LoadError, exact, word
from .player import PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import decode_date
from .squad import _vector

MANAGER = 0x1923EA8
VECTOR = MANAGER + 0x4A0


@dataclass(frozen=True)
class CoOwnInfo:
    slot: int
    person_key: int
    counter: int
    reference_date: Optional[date]
    amount_raw: int
    state_raw: int
    has_ref24: bool
    has_ref28: bool
    team24: Optional[int]
    team28: Optional[int]


def _team_id(mem, index, ptr):
    if not ptr or index is None:
        return None
    teams = index.resolve(ptr, "equipe")
    if len(teams) != 1:
        return None
    t = teams[0]
    if (word(mem, index.snapshot.teams_vector+4*t.slot) != ptr
            or word(mem, ptr+20) != t.id):
        raise LoadError("Referência Team alterada")
    return t.id


def _records(mem, build, index=None):
    if build != "v8_0_2v1":
        raise LoadError("COOWN_INFO disponível apenas na 52395")
    if word(mem, MANAGER) != 0x154EF14:
        raise LoadError("TRANSFER_MANAGER divergente")
    tag, data, n, cap = unpack("<4I", exact(mem, VECTOR, 16))
    if (tag != 0x154ED48 or not n <= cap <= 100000
            or (cap and not 65536 <= data <= 2**32-4*cap)):
        raise LoadError("Descritor de copropriedades inválido")
    addresses = unpack(f"<{n}I", exact(mem, data, 4*n)) if n else ()
    if len(set(addresses)) != n:
        raise LoadError("COOWN_INFO repetido")
    rows = []
    for slot, ptr in enumerate(addresses):
        if not 65536 <= ptr <= 2**32-32:
            raise LoadError("Endereço de copropriedade inválido")
        key, years, vt, day, year, amount, state, a, b = unpack(
            "<ib3xIhhiB3xII", exact(mem, ptr, 32))
        if vt != 0x154E4C0 or key < -1:
            raise LoadError(f"COOWN_INFO incompatível no slot {slot}")
        rows.append(CoOwnInfo(slot, key, years, decode_date(year, day),
                              amount, state, bool(a), bool(b),
                              _team_id(mem, index, a), _team_id(mem, index, b)))
    return cap, tuple(rows)


@dataclass(frozen=True)
class ContractSide:
    club_id: int
    name: str
    start: Optional[date]
    end: Optional[date]
    flag60: int
    raw_68_71: tuple[int, ...]
    percentage: Optional[int] = None


def _side(mem, index, person, contract):
    p = contract.pointer
    clubs = index.resolve(contract.club, "clube")
    if (word(mem, p) != 0x12A7F74 or word(mem, p+4) != person
            or word(mem, p+8) != contract.club or len(clubs) != 1
            or word(mem, contract.club+20) != clubs[0].id):
        raise LoadError("Contrato ou clube divergente")
    return ContractSide(clubs[0].id, clubs[0].name, contract.start, contract.end,
                        exact(mem, p+60, 1)[0], tuple(exact(mem, p+68, 4)))


def _team(mem, index, player, contracts):
    t = word(mem, player+348)
    teams = index.resolve(t, "equipe") if t else ()
    if len(teams) != 1:
        return None, None
    team, s = teams[0], index.snapshot
    if (not 0 <= team.slot < len(s.teams) or s.teams[team.slot] != t
            or word(mem, s.teams_vector+4*team.slot) != t
            or word(mem, t+20) != team.id or word(mem, t+56) != team.owner):
        raise LoadError("Equipe divergente")
    if team.role != "clube" or exact(mem, t+64, 1)[0]:
        return team.id, None
    members = _vector(mem, word(mem, t+180), exact(mem, t+184, 1)[0])
    sides = [i for i, c in enumerate(contracts) if c.club == team.owner]
    return team.id, sides[0] if len(sides) == 1 and members.count(player) == 1 else None


@dataclass(frozen=True)
class PlayerCoOwnershipSnapshot:
    player_id: int
    name: str
    game_date: Optional[date]
    person_slot: int
    person_key: int
    info: Optional[CoOwnInfo]
    contracts: tuple[ContractSide, ...]
    team_id: Optional[int]
    roster_contract_index: Optional[int]

    @classmethod
    def from_id(cls, source, index, player_id):
        return capture(source, index, (player_id,))[2][0]


def _player(mem, index, pid, rows):
    s = index.snapshot
    shot = PlayerSnapshot.from_id(mem, index, pid)
    e = shot.player.identity
    if e.kind != "jogador":
        raise LoadError("Layout de jogador convencional necessário")
    person = e.ptr+236
    key = word(mem, person+24)
    if s.persons.count(person) != 1 or key >= 0x80000000:
        raise LoadError("Person ausente ou chave inválida")
    slot = s.persons.index(person)
    if word(mem, s.persons_vector+4*slot) != person:
        raise LoadError("Slot Person alterado")
    found = [r for r in rows if r.person_key == key]
    if len(found) > 1:
        raise LoadError("Chave de copropriedade ambígua")
    contracts = ()
    if shot.secondary_contract:
        contracts = (shot.player.contract, shot.secondary_contract)
        if not contracts[0] or contracts[0].pointer == contracts[1].pointer:
            raise LoadError("Par de contratos inválido")
    sides = tuple(_side(mem, index, person, c) for c in contracts)
    team, side = _team(mem, index, e.ptr, contracts)
    return PlayerCoOwnershipSnapshot(pid, e.name, shot.player.game_date, slot, key,
                                    found[0] if found else None, sides, team, side)


def capture(source, index, ids):
    mem = CaptureReads(source)
    s = index.snapshot
    if s is None:
        raise LoadError("Índice sem captura")
    cap, rows = _records(mem, s.build.name, index)
    s.validate(mem)
    shots = tuple(_player(mem, index, pid, rows) for pid in ids)
    if len({p.person_key for p in shots}) != len(shots):
        raise LoadError("Chaves Person repetidas")
    mem.verify()
    s.validate(source)
    return cap, rows, shots
