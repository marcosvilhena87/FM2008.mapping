"""PLAYER_INJURY, leitura validada na imagem 52395. Sem ponteiros na saída."""
from dataclasses import dataclass
from datetime import date, timedelta
from struct import unpack_from
from math import isfinite
from typing import Optional

from .entities import PROFILES, read_text
from .loader import exact, LoadError, word
from .medical import read_counts
from .player import Player, PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import decode_date
from .player_names import PlayerNames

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


# Vista PERSON na imagem 52395. Cinco vftables consecutivas, por classe.
PERSON_TABLES = {
    (0x121b124, 0x121b110, 0x121b0e8, 0x121b0dc, 0x121b0b4): "PERSON",
    (0x1592d64, 0x1592d54, 0x1592d2c, 0x1592d20, 0x1592cf8): "RETIRED_PERSON",
    (0x159cd64, 0x159cd54, 0x159cd2c, 0x159cd20, 0x159ccf8): "ACTUAL_PERSON",
    (0x15aa85c, 0x15aa848, 0x15aa820, 0x15aa814, 0x15aa7ec): "PLAYER",
    (0x15ab12c, 0x15ab11c, 0x15ab0f4, 0x15ab0e8, 0x15ab0c0): "ACTUAL_PLAYER",
    (0x15ae024, 0x15ae014, 0x15adfec, 0x15adfe0, 0x15adfb8): "HUMAN_NON_PLAYER",
    (0x15b010c, 0x15b00fc, 0x15b00d4, 0x15b00c8, 0x15b00a0): "NON_PLAYER",
    (0x15b06e4, 0x15b06d4, 0x15b06ac, 0x15b06a0, 0x15b0678): "ACTUAL_NON_PLAYER",
    (0x15b0b7c, 0x15b0b6c, 0x15b0b44, 0x15b0b38, 0x15b0b10): "VIRTUAL_PLAYER",
    (0x15cb4f4, 0x15cb4e0, 0x15cb4b8, 0x15cb4ac, 0x15cb484): "OFFICIAL",
    (0x15e9cdc, 0x15e9ccc, 0x15e9ca4, 0x15e9c98, 0x15e9c70): "ACTUAL_PLAYER_AND_NON_PLAYER",
    (0x15eb67c, 0x15eb66c, 0x15eb644, 0x15eb638, 0x15eb610): "CLIENT_PERSON",
}


@dataclass(frozen=True)
class VirtualLinks:
    team_state: str
    team_id: Optional[int]
    team_label: Optional[str]
    cache_state: str
    cached_name: Optional[str]


def _team(mem, index, team):
    snap = index.snapshot
    state = "fora_do_indice" if team else "nulo"
    team_id = label = None
    hits = index.resolve(team, "equipe") if team else ()
    if len(hits) == 1:
        entry = hits[0]
        if (not snap.teams_vector or word(mem, snap.teams_vector+4*entry.slot) != team
                or word(mem, team) not in PROFILES[BUILD][:2]
                or word(mem, team+20) != entry.id or word(mem, team+56) != entry.owner):
            raise LoadError("Equipe relacionada mudou")
        state, team_id, label = "indexado", entry.id, entry.name
    elif hits:
        state = "ambiguo"

    return state, team_id, label


@dataclass(frozen=True)
class FixtureEvidence:
    date_state: str
    fixture_date: Optional[date]
    same_day: Optional[bool]
    side_52: tuple[str, Optional[int], Optional[str]]
    side_56: tuple[str, Optional[int], Optional[str]]
    virtual_team_match: Optional[bool]


def _fixture(mem, index, raw, start, related):
    tag, ordinal, year = unpack_from("<IhH", raw, 36)
    day = decode_date(year, ordinal) if tag == 0x154e4c0 else None
    state = "valida" if day else "invalida"
    if day == date(1900, 1, 1):
        day, state = None, "padrao_1900"
    left, right = unpack_from("<II", raw, 80)
    sides = (_team(mem, index, left), _team(mem, index, right))
    match = None
    virtual = related.virtual if related else None
    if (virtual and virtual.team_state == "indexado" and left != right
            and all(side[0] == "indexado" for side in sides)):
        match = word(mem, index.snapshot.persons[related.slot]-32) in (left, right)
    return FixtureEvidence(state, day, day == start if day else None, *sides, match)


def _virtual_links(mem, index, ref, key):
    base = _ptr(ref-44, 76)
    if (word(mem, base), word(mem, base+4)) != (0x15B0E64, 0x15B10B0):
        raise LoadError("Base VIRTUAL_PLAYER divergente")
    state, team_id, label = _team(mem, index, word(mem, base+12))

    def result(status, name=None):
        return VirtualLinks(state, team_id, label, status, name)

    # 0x90E320 reutiliza até 200 objetos. Não provocar materialização.
    cache = word(mem, base+16)
    if not cache:
        return result("nulo")
    if cache % 4 or not 65536 <= cache <= 2**32-500:
        return result("invalido")
    if word(mem, cache) != 0x15AB414:
        return result("tipo_divergente")
    person = cache+236
    tables = tuple(word(mem, person+off) for off in range(0, 20, 4))
    if PERSON_TABLES.get(tables) != "ACTUAL_PLAYER":
        return result("tipo_divergente")
    if key in (0, 0xffffffff) or word(mem, person+20) != key:
        return result("id_divergente")
    names = PlayerNames.reload(mem, *(word(mem, person+off) for off in (44, 48, 52)))
    return result("id_confirmado", names.full_name or None)


@dataclass(frozen=True)
class PersonReference:
    slot: int
    native_class: Optional[str]
    database_id: Optional[int]
    indexed_name: Optional[str]
    virtual: Optional[VirtualLinks] = None


def _person_reference(mem, index, ref):
    snap = index.snapshot
    if not snap.persons_vector or snap.persons.count(ref) != 1:
        return None
    slot = snap.persons.index(ref)
    if word(mem, snap.persons_vector+4*slot) != ref:
        raise LoadError("Slot Person da lesão mudou")
    _ptr(ref, 24)
    tables = tuple(word(mem, ref+off) for off in range(0, 20, 4))
    native = PERSON_TABLES.get(tables)
    if native is None:
        return PersonReference(slot, None, None, None)
    key = word(mem, ref+20)
    name = None
    hits = index.resolve(ref)
    if len(hits) == 1:
        target = hits[0]
        if target.kind == "jogador" and target.ptr+236 == ref:
            if (native != "ACTUAL_PLAYER" or target.id != key or
                    word(mem, snap.players_vector+4*target.slot) != target.ptr):
                raise LoadError("Player relacionado divergente")
            name = PlayerNames.checked(mem, ref, target).full_name
    virtual = _virtual_links(mem, index, ref, key) if native == "VIRTUAL_PLAYER" else None
    return PersonReference(slot, native, key, name, virtual)


@dataclass(frozen=True)
class SelectionFields:
    category_57: int
    base_60: float
    split_64: int
    flag_65: int
    flag_66: int
    band_69: int
    share_70: int
    share_71: int

    @classmethod
    def from_catalog(cls, block):
        value = cls(*unpack_from("<b2xfbbb2xbbb", block, 57))
        if not isfinite(value.base_60):
            raise LoadError("Peso de lesão não finito")
        return value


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
    related_person: Optional[PersonReference] = None
    fixture: Optional[FixtureEvidence] = None
    selection: Optional[SelectionFields] = None

    @property
    def injury_index(self):
        """Índice bruto em +20. 255 representa o sentinela."""
        return self.raw_20_24[0] if self.raw_20_24[0] < 128 else None

    @property
    def calendar_state(self):
        """Posição no calendário, independente da disponibilidade em campo."""
        days = self.remaining_calendar_days
        return "antes" if days > 0 else "no_prazo_final" if days == 0 else "apos"

    @property
    def origin_code(self):
        return self.raw_20_24[1]

    @property
    def origin_path(self):
        """Ramo compatível com +21. Não informa causa clínica nem culpa."""
        return {0: "inicializacao", 1: "com_partida",
                2: "sem_contexto_de_partida"}.get(self.origin_code, "desconhecido")

    @property
    def match_context(self):
        """Evidência conjunta da 52395. None indica consulta sem SHORT_FIXTURE."""
        f = self.fixture
        if f is None:
            return None
        complete = (f.same_day is True and f.side_52[0] == f.side_56[0] == "indexado"
                    and f.side_52[1] != f.side_56[1])
        if self.origin_code == 1 and complete:
            return "partida_associada"
        if complete or self.origin_code == 1:
            return "revisar"
        return "indeterminado"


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
        if vector and ref in values:
            for slot, ptr in enumerate(values):
                if ptr == ref:
                    if word(mem, vector+4*slot) != ptr:
                        raise LoadError("Slot de referência da lesão mudou")
                    candidates.append(f"{label}[{slot}]")
                    break  # Primeira referência. A resolução exige unicidade.
    return tuple(candidates)


def _read_one(mem, base, view, shot, day, index, resolve_refs):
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
    related = _person_reference(mem, index, ref) if resolve_refs and ref_kind == "outro" else None
    return Injury(key, idx, (_label(mem, catalog, 28), _label(mem, catalog, 44)),
                  start, first, duration, start+timedelta(days=first), end,
                  (end-day).days, duration >= 30, raw[23], tuple(raw[20:25]),
                  unpack_from("<b", catalog, 73)[0],
                  tuple(unpack_from("<hh", catalog, i) for i in range(76, 92, 4)),
                  ref_kind, view, _candidates(mem, index, ref) if ref_kind == "outro" else (),
                  related, _fixture(mem, index, raw, start, related) if resolve_refs else None,
                  SelectionFields.from_catalog(catalog))


@dataclass(frozen=True)
class PlayerInjurySnapshot:
    player_id: int
    name: str
    role: str
    date: date
    injuries: tuple[Injury, ...]
    ban_count: int

    @classmethod
    def from_id(cls, source, index, player_id, *, resolve_refs=False):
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
                rows.append(_read_one(mem, base, view, shot, day, index, resolve_refs))
        mem.verify()
        return cls(entity.id, entity.name, entity.role, day, tuple(rows), bans)
