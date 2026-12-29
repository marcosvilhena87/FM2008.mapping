"""PLAYER_BAN da 52395. Consulta sem modificar contadores ou elegibilidade."""
from dataclasses import dataclass, replace
from datetime import date, timedelta
from struct import unpack_from
from typing import Optional

from .injury import BUILD, FixtureEvidence, _ptr, _team
from .loader import exact, word, LoadError
from .medical import read_counts
from .player import Player, PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import decode_date

TAGS = (0x15CAF08, 0x15CAEFC)
REASONS = {-1: "nao_especificado", 0: "cartoes_amarelos", 1: "pontos", 2: "expulsao",
           3: "tres_advertencias_em_dez_jogos", 4: "indisciplina"}
SCOPES = {1: "competicao", 5: "copa_nacional", 6: "liga_nacional", 10: "nacional",
          15: "continental", 20: "internacional", 25: "global", 26: "futebol_de_clubes"}


def _day(raw, offset):
    tag, ordinal, year = unpack_from("<IhH", raw, offset)
    value = decode_date(year, ordinal)
    if tag != 0x154E4C0 or not value:
        raise LoadError("SI_SHORT_DATE inválida na suspensão")
    return None if value == date(1900, 1, 1) else value


@dataclass(frozen=True)
class Suspension:
    reason_code: int
    reason: str
    reason_value: int
    scope_code: int
    scope: str
    scope_index: int
    start: Optional[date]
    days: int
    calculated_end: Optional[date]
    matches: int
    served: int
    remaining: Optional[int]
    mode: str
    raw_8: int
    raw_33: int
    raw_40: int
    view_offset: int
    competition: Optional[tuple] = None
    fixture: Optional[FixtureEvidence] = None


def decode_ban(raw, view=0):
    if len(raw) != 44 or view not in (0, 4) or unpack_from("<II", raw) != TAGS:
        raise LoadError("Assinatura PLAYER_BAN divergente")
    total, served = unpack_from("<bb", raw, 9)
    days, reason, value = unpack_from("<hbxh", raw, 12)
    start = _day(raw, 20)
    scope_index, scope = unpack_from("<ib", raw, 28)
    mode = ("misto" if total >= 0 and days >= 0 else "dias" if days >= 0
            else "partidas" if total >= 0 else "indeterminado")
    end = None
    if start and days >= 0:
        if days > (date.max-start).days:
            raise LoadError("Prazo de suspensão fora do calendário")
        end = start + timedelta(days=days)
    remaining = total-served if 0 <= served <= total else None
    return Suspension(reason, REASONS.get(reason, "desconhecido"), value,
                      scope, SCOPES.get(scope, "desconhecido"), scope_index,
                      start, days, end, total, served, remaining, mode,
                      raw[8], raw[33], raw[40], view)


def _competition(mem, index, ban):
    slot = ban.scope_index
    if ban.scope_code != 1 or slot < 0:
        return None
    table = _ptr(word(mem, 0x1B1ECD0 + 20), 28)
    main = _ptr(word(mem, table + 4), 12)
    split, size = word(mem, table+24), word(mem, main+8)
    if not 0 <= split <= size <= 100000 or slot >= size:
        return None
    array = table+16 if slot < split else main
    vector = _ptr(word(mem, array+4), size*4)
    ptr = word(mem, vector+slot*4)
    hits = index.resolve(ptr, "liga") if ptr else ()
    if len(hits) != 1:
        return None
    e = hits[0]
    if (word(mem, index.snapshot.leagues_vector+4*e.slot) != ptr
            or word(mem, ptr+20) != e.id or word(mem, ptr+24) != slot):
        raise LoadError("Competição divergente")
    return e.id, e.name


def _read_list(mem, index, block, count, sports):
    if not count:
        return ()
    if not 1 <= count <= 127:
        raise LoadError("Contagem de suspensões inválida")
    vector = _ptr(word(mem, block+28), 4*count)
    regions = [(block, 49), (sports, 448)]
    rows = []

    def reserve(ptr, size):
        _ptr(ptr, size)
        if any(ptr < p+n and p < ptr+size for p, n in regions):
            raise LoadError("Sobreposição na lista de suspensões")
        regions.append((ptr, size))

    reserve(vector, 4*count)
    for i in range(count):
        ptr = _ptr(word(mem, vector+4*i), 4)
        tag = word(mem, ptr)
        if tag not in TAGS:
            raise LoadError("Elemento não é PLAYER_BAN")
        view = TAGS.index(tag)*4
        base = ptr-view
        reserve(base, 44)
        raw = exact(mem, base, 44)
        ban = decode_ban(raw, view)
        ref = unpack_from("<I", raw, 36)[0]
        fixture = None
        if ref:
            reserve(ref, 68)
            data = exact(mem, ref, 68)
            if unpack_from("<II", data) != (0x129ACAC, 0x129ACA0):
                raise LoadError("SHORT_FIXTURE divergente")
            day = _day(data, 8)
            left, right = unpack_from("<II", data, 52)
            fixture = FixtureEvidence("valida" if day else "padrao_1900", day,
                                      day == ban.start if day and ban.start else None,
                                      _team(mem, index, left), _team(mem, index, right), None)
        rows.append(replace(ban, fixture=fixture, competition=_competition(mem, index, ban)))
    return tuple(rows)


@dataclass(frozen=True)
class PlayerSuspensionSnapshot:
    player_id: int
    name: str
    role: str
    date: date
    injury_count: int
    suspensions: tuple[Suspension, ...]

    @classmethod
    def from_id(cls, source, index, player_id):
        if not index.snapshot or index.snapshot.build.name != BUILD:
            raise LoadError("PLAYER_BAN requer a build 52395")
        mem = CaptureReads(source)
        entity = Player._identify(index, player_id)
        shot = PlayerSnapshot.read(mem, index, entity, detailed=entity.kind == "comissao")
        today = shot.player.game_date
        if not today:
            raise LoadError("Data da partida ausente")
        injuries, count = read_counts(mem, index, shot, True)
        base = shot.identity.sports
        block = _ptr(word(mem, base+48), 49)
        rows = _read_list(mem, index, block, count, base)
        mem.verify()
        return cls(player_id, entity.name, entity.role, today, injuries, rows)
