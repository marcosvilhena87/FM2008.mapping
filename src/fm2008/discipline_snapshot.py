"""Visão disciplinar somente leitura. Imagem 52395."""
from dataclasses import dataclass
from datetime import date
from struct import unpack_from
from typing import Optional

from .discipline import read_bookings
from .injury import BUILD, _ptr
from .loader import LoadError, exact, word
from .player import Player
from .player_capture import CaptureReads
from .suspension import PlayerSuspensionSnapshot, Suspension, _day, decode_ban


@dataclass(frozen=True)
class Booking:
    kind: str
    rule: int
    yellow: int
    red: int


@dataclass(frozen=True)
class BanAppeal:
    person_key: int
    ban_slot: int
    day: Optional[date]
    state: int
    adjustment: int


@dataclass(frozen=True)
class FutureBan:
    person_key: int
    day: Optional[date]
    ban: Suspension


def _queue(mem, address, expected):
    tag, vector, size = unpack_from("<IIh", exact(mem, address, 10))
    if tag != expected or not 0 <= size <= 4096:
        raise LoadError("Fila disciplinar inconsistente")
    if not size:
        return ()
    raw = exact(mem, _ptr(vector, size*4), size*4)
    refs = unpack_from(f"<{size}I", raw)
    if len(set(refs)) != size:
        raise LoadError("Referência duplicada na fila")
    return refs


def read_queues(mem, build):
    if build != BUILD:
        raise LoadError("Filas exigem a build 52395")
    root = _ptr(word(mem, 0x1B1FAB8), 0x608)
    mgr = _ptr(word(mem, root+0x604), 48)
    if word(mem, mgr) != 0x15FCF70:
        raise LoadError("Gerenciador disciplinar divergente")
    appeals, future = [], []
    for p in _queue(mem, mgr+16, 0x15FD364):
        raw = exact(mem, _ptr(p, 28), 28)
        if unpack_from("<II", raw) != (0x1601258, 0x160124C):
            raise LoadError("BAN_APPEAL divergente")
        key, slot = unpack_from("<ib", raw, 8)
        appeals.append(BanAppeal(key, slot, _day(raw, 16), raw[24],
                                 unpack_from("<h", raw, 26)[0]))
    for p in _queue(mem, mgr+32, 0x15FD3A0):
        raw = exact(mem, _ptr(p, 20), 20)
        key, ref = unpack_from("<iI", raw)
        ban = decode_ban(exact(mem, _ptr(ref, 44), 44))
        future.append(FutureBan(key, _day(raw, 12), ban))
    return tuple(appeals), tuple(future)


@dataclass(frozen=True)
class PlayerDisciplineSnapshot:
    player_id: int
    name: str
    role: str
    date: date
    person_key: int
    suspensions: tuple[Suspension, ...]
    bookings: tuple[Booking, ...]
    appeals: tuple[BanAppeal, ...]
    future: tuple[FutureBan, ...]

    @classmethod
    def from_id(cls, source, index, player_id):
        mem = CaptureReads(source)
        shot = PlayerSuspensionSnapshot.from_id(mem, index, player_id)
        entity = Player._identify(index, player_id)
        hybrid = entity.role == "jogador-tecnico"
        base = entity.ptr-292 if hybrid else entity.ptr
        person = entity.ptr if hybrid else base+236
        key = word(mem, person+24)
        snap = index.snapshot
        if (not 0 <= key < len(snap.persons) or snap.persons[key] != person
                or word(mem, snap.persons_vector+4*key) != person
                or word(mem, person+20) != player_id):
            raise LoadError("Chave de Person não confirmada")
        bookings = tuple(Booking(**b) for b in read_bookings(mem, snap.build.name, base))
        appeals, future = read_queues(mem, snap.build.name)
        snap.validate(mem)
        mem.verify()
        return cls(player_id, shot.name, shot.role, shot.date, key, shot.suspensions,
                   bookings, tuple(a for a in appeals if a.person_key == key),
                   tuple(f for f in future if f.person_key == key))


def dismissal_path(yellows, reds, event_35, event_36, event_48):
    """Somente o ramo brasileiro com switch 1 e evento completo, antes de filtros."""
    if yellows not in (0, 1, 2) or reds not in (0, 1):
        raise ValueError("Contagens fora do domínio")
    if not all(0 <= v <= 255 for v in (event_35, event_36, event_48)):
        raise ValueError("Exige bytes brutos do evento")
    if not reds:
        return None
    incident = event_36 if yellows or not event_48 else event_35
    return ("segundo_amarelo" if yellows == 2 else "vermelho_direto",
            3 if 0 < incident < 128 else 0)


def appeal_score_delta(raw_40):
    """Parcela aditiva de DEA64E, sem estimar a probabilidade do recurso."""
    return {0: -6000, 1: -4000, 2: -2000, 3: 0}.get(raw_40)
