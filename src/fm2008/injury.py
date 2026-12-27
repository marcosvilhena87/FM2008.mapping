"""PLAYER_INJURY, leitura validada na imagem 52395. Sem ponteiros na saída."""
from dataclasses import dataclass
from datetime import date, timedelta
from struct import unpack_from
from typing import Optional

from .entities import read_text
from .loader import exact, LoadError, word
from .medical import read_counts
from .player import Player, PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import decode_date

BUILD = "v8_0_2v1"
TYPE_TABLES = (0x1595AFC, 0x1595AE8, 0x1595AC0, 0x1595AB4, 0x1595A8C)


def _ptr(ptr, size):
    if ptr % 4 or not 65536 <= ptr <= 2**32-size:
        raise LoadError("Ponteiro de lesão inválido")
    return ptr


def _label(mem, raw, off):
    if unpack_from("<II", raw, off) != (0x166A398, 0x166A38C):
        return None
    ref = unpack_from("<I", raw, off+8)[0]
    if not ref:
        return None
    try:
        addr = word(mem, _ptr(ref, 12)+8)
        return (read_text(mem, addr) or None) if addr else None
    except (LoadError, OSError, UnicodeError):
        return None


@dataclass(frozen=True)
class Injury:
    type_key: int
    catalog_index: int
    labels: tuple[Optional[str], Optional[str]]
    start: date
    first_days: int
    duration_days: int
    first_date: date
    projected_end: date
    remaining_calendar_days: int
    at_least_30_days: bool
    mode_23: int
    raw_20_24: tuple[int, ...]
    type_percent_73: int
    type_ranges: tuple[tuple[int, int], ...]
    ref_12: str
    view_offset: int
    ref_12_candidates: tuple[str, ...] = ()


def _candidates(mem, index, ref):
    """Compara com o índice desta captura sem desreferenciar o valor de +12."""
    candidates = []
    for entity in index.resolve(ref):
        kind = entity.kind
        if kind == "jogador":
            kind = "Player" if entity.ptr == ref else "Person.jogador"
        candidates.append(f"{kind}#{entity.id}")
    snap = index.snapshot
    for label, values, vector in (("Person", snap.persons, snap.persons_vector),
                                  ("Player", snap.players, snap.players_vector)):
        if vector and ref in values[:-1]:
            for slot, ptr in enumerate(values[:-1]):
                if ptr == ref:
                    if word(mem, vector+4*slot) != ptr:
                        raise LoadError("Slot de referência da lesão mudou")
                    candidates.append(f"{label}[{slot}]")
    return tuple(candidates)


def _read_one(mem, base, view, shot, day, index):
    raw = exact(mem, _ptr(base, 104), 104)
    if unpack_from("<II", raw) != (0x129ACC4, 0x129ACB8):
        raise LoadError("Assinatura PLAYER_INJURY divergente")
    if unpack_from("<II", raw, 28) != (0x129ACAC, 0x129ACA0):
        raise LoadError("SHORT_FIXTURE divergente")
    tag, ordinal, year = unpack_from("<IhH", raw, 96)
    start = decode_date(year, ordinal)
    if tag != 0x154E4C0 or not start or start == date(1900, 1, 1):
        raise LoadError("Data inicial ausente ou inválida")
    first, duration = unpack_from("<hh", raw, 16)
    if min(first, duration) < 0 or max(first, duration) > (date.max-start).days:
        raise LoadError("Prazo de lesão inválido")
    kind, ref = unpack_from("<II", raw, 8)
    catalog = exact(mem, _ptr(kind, 92), 92)
    if unpack_from("<5I", catalog) != TYPE_TABLES:
        raise LoadError("Assinatura INJURY divergente")
    key, idx = unpack_from("<ii", catalog, 20)
    end = start + timedelta(days=duration)
    ref_kind = {0: "nulo", shot.identity.person: "Person",
                shot.identity.sports: "Player"}.get(ref, "outro")
    return Injury(key, idx, (_label(mem, catalog, 28), _label(mem, catalog, 44)),
                  start, first, duration, start+timedelta(days=first), end,
                  (end-day).days, duration >= 30, raw[23], tuple(raw[20:25]),
                  unpack_from("<b", catalog, 73)[0],
                  tuple(unpack_from("<hh", catalog, i) for i in range(76, 92, 4)),
                  ref_kind, view, _candidates(mem, index, ref) if ref_kind == "outro" else ())


@dataclass(frozen=True)
class PlayerInjurySnapshot:
    player_id: int
    name: str
    role: str
    date: date
    injuries: tuple[Injury, ...]
    ban_count: int

    @classmethod
    def from_id(cls, source, index, player_id):
        if not index.snapshot or index.snapshot.build.name != BUILD:
            raise LoadError("PLAYER_INJURY requer a build 52395")
        entity = Player._identify(index, player_id)
        mem = CaptureReads(source)
        shot = PlayerSnapshot.read(mem, index, entity, detailed=entity.kind == "comissao")
        day = shot.player.game_date
        if not day:
            raise LoadError("Data da partida ausente")
        count, bans = read_counts(mem, index, shot, True)
        rows = []
        if count:
            block = word(mem, shot.identity.sports+48)
            vector = _ptr(word(mem, block+16), count*4)
            regions = [(block, 33), (vector, count*4),
                       (shot.identity.sports, 556 if entity.kind == "comissao" else 448)]
            for i in range(count):
                ptr = _ptr(word(mem, vector+4*i), 4)
                view = {0x129ACC4: 0, 0x129ACB8: 4}.get(word(mem, ptr))
                if view is None:
                    raise LoadError("Elemento sem RTTI PLAYER_INJURY esperado")
                base = ptr-view
                if any(base < p+n and p < base+104 for p, n in regions):
                    raise LoadError("Sobreposição na lista de lesões")
                regions.append((base, 104))
                rows.append(_read_one(mem, base, view, shot, day, index))
        mem.verify()
        return cls(entity.id, entity.name, entity.role, day, tuple(rows), bans)
