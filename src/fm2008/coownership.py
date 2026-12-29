"""Cruzamento somente leitura do TRANSFER_MANAGER com Person e Player."""
from dataclasses import dataclass
from datetime import date, timedelta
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


def contract_label(code):
    return {0: "parcial", 1: "integral", 2: "amador", 3: "juvenil",
            4: "indeterminado", 5: "sem_rotulo", 6: "non_contract",
            7: "developmental", 8: "senior"}.get(code, "outro")


def italian_youth_wage(age, club_status, national_value=0):
    """52395, regra italiana carregada. Idade de A60B70, sem Player usa 18."""
    if age is None:
        age = 18
    if type(age) is not int or not 0 <= age <= 127:
        raise ValueError("Idade inválida")
    if club_status == 3:
        return 0
    amount = 55 if 15 <= age <= 18 else 90
    if national_value > 0:
        amount = min(amount, national_value // 2)
    return amount if club_status in (None, 1) else amount // 2


@dataclass(frozen=True)
class ContractSide:
    club_id: int
    name: str
    start: Optional[date]
    end: Optional[date]
    flag60: int
    raw_68_71: tuple[int, ...]
    percentage: Optional[int] = None
    type58: Optional[int] = None
    wage: Optional[int] = None

    @property
    def classification(self):
        return None if self.type58 is None else contract_label(self.type58)


def _side(mem, index, person, contract):
    p = contract.pointer
    clubs = index.resolve(contract.club, "clube")
    if (word(mem, p) != 0x12A7F74 or word(mem, p+4) != person
            or word(mem, p+8) != contract.club or len(clubs) != 1
            or word(mem, contract.club+20) != clubs[0].id):
        raise LoadError("Contrato ou clube divergente")
    return ContractSide(clubs[0].id, clubs[0].name, contract.start, contract.end,
                        exact(mem, p+60, 1)[0], tuple(exact(mem, p+68, 4)),
                        type58=exact(mem, p+58, 1)[0], wage=contract.salary)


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
class OfferEvidence:
    slot: int
    tag: str
    state: int
    amount_raw: int
    bidder_team: Optional[int]
    bidder_club: Optional[int]
    cached_team: Optional[int]
    cached_club: Optional[int]
    option_raw: Optional[int]
    periods: Optional[int]


def _owner(mem, index, ptr):
    team_id = _team_id(mem, index, ptr)
    if team_id is None:
        return None, None
    team, = index.resolve(ptr, "equipe")
    if team.role != "clube" or exact(mem, ptr+64, 1)[0]:
        return team_id, None
    clubs = index.resolve(team.owner, "clube")
    if (len(clubs) != 1 or word(mem, ptr+56) != team.owner
            or word(mem, team.owner+20) != clubs[0].id):
        raise LoadError("Clube da proposta divergente")
    return team_id, clubs[0].id


def _offers(mem, index, person):
    # Person virtual +0x1A8 → CBA9B0 → C885F0. Preservar o cursor nativo.
    if word(mem, person) != 0x15AB12C or word(mem, person-4) != 0:
        raise LoadError("Subobjeto Person não validado para propostas")
    tag, data, n, cap = unpack("<4I", exact(mem, MANAGER+8, 16))
    if (tag != 0x154EBE0 or not n <= cap <= 1000000
            or (cap and not 65536 <= data <= 2**32-4*cap)):
        raise LoadError("Vetor de propostas inválido")
    node = word(mem, person+0xD8)
    seen, slots, offers = set(), set(), []
    while node:
        if node in seen or len(seen) >= 4096 or not 65536 <= node <= 2**32-8:
            raise LoadError("Lista de propostas inválida")
        seen.add(node)
        ref, node = unpack("<II", exact(mem, node, 8))
        if not 65536 <= ref <= 2**32-4:
            raise LoadError("Índice de proposta inválido")
        slot = word(mem, ref)
        if slot >= n or slot in slots:
            raise LoadError("Slot de proposta ausente ou repetido")
        slots.add(slot)
        p = word(mem, data+4*slot)
        if not 65536 <= p <= 2**32-108 or word(mem, p+4) != person:
            raise LoadError("Proposta não pertence à pessoa")
        vt = word(mem, p)
        state = exact(mem, p+36, 1)[0]
        if vt != 0x12A924C and state != 0x17:
            continue
        if vt not in (0x1578FD4, 0x12A924C):
            raise LoadError(f"Classe de lance desconhecida {vt:#x}")
        bidder = _owner(mem, index, word(mem, p+8))
        cached = _owner(mem, index, word(mem, p+12))
        option, periods = (unpack("<ib", exact(mem, p+100, 5))
                           if vt == 0x12A924C else (None, None))
        offers.append(OfferEvidence(slot, hex(vt), state, unpack("<i", exact(mem, p+20, 4))[0],
                                    *bidder, *cached, option, periods))
    return tuple(offers)


def select_bid(bids, current_club):
    """Pares (clube, valor já normalizado), elegíveis, na ordem da lista."""
    best, high = None, None
    for i, (club, value) in enumerate(bids):
        if type(club) is not int or type(value) is not int or not -2**31 <= value < 2**31:
            raise ValueError("Lance inválido")
        if best is None or value > high or (value == high and club == current_club):
            best, high = i, value
    return best


def capped_half(value, limit):
    """Ramo 00904439, com truncamento para zero."""
    if any(type(x) is not int or not -2**31 <= x < 2**31 for x in (value, limit)):
        raise ValueError("Valor fora de i32")
    return min(limit, value // 2 if value >= 0 else -((-value) // 2))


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

    offers: Optional[tuple[OfferEvidence, ...]] = None
    current_club: Optional[int] = None

    @property
    def callback_slots(self):
        """Presença de referências sem inferir o sentido da decisão."""
        if not self.info:
            return ()
        r = self.info
        return tuple((offset, team) for offset, present, team in
                     ((24, r.has_ref24, r.team24), (28, r.has_ref28, r.team28)) if present)

    @property
    def status(self):
        if not self.info:
            return "par_sem_registro" if self.contracts else "sem_registro"
        if (len(self.contracts) != 2 or len({c.club_id for c in self.contracts}) != 2
                or not all(c.flag60 & 1 for c in self.contracts)
                or self.roster_contract_index not in (0, 1)
                or self.current_club != self.contracts[self.roster_contract_index].club_id):
            return "registro_sem_confirmacao_completa"
        return "registro_e_par_confirmados"

    @property
    def decision_dates(self):
        if not self.info or not self.info.reference_date:
            return ()
        return decision_dates(self.info.reference_date)

    @classmethod
    def from_id(cls, source, index, player_id, *, economics=False):
        return capture(source, index, (player_id,), economics=economics)[2][0]


def _player(mem, index, pid, rows, economics):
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
    offers = _offers(mem, index, person) if economics else None
    club = _owner(mem, index, word(mem, e.ptr+348))[1] if team is not None else None
    return PlayerCoOwnershipSnapshot(pid, e.name, shot.player.game_date, slot, key,
                                    found[0] if found else None, sides, team, side, offers, club)


def capture(source, index, ids, *, economics=False):
    mem = CaptureReads(source)
    s = index.snapshot
    if s is None:
        raise LoadError("Índice sem captura")
    cap, rows = _records(mem, s.build.name, index)
    s.validate(mem)
    shots = tuple(_player(mem, index, pid, rows, economics) for pid in ids)
    if len({p.person_key for p in shots}) != len(shots):
        raise LoadError("Chaves Person repetidas")
    mem.verify()
    s.validate(source)
    return cap, rows, shots


def decision_dates(ref):
    """Datas de busca em 00906B20, sem garantia de execução da decisão."""
    return (ref-timedelta(weeks=52), ref) if ref.toordinal() > 364 else (ref,)
