"""Histórico 52395. Fluxos lógicos descompactados, sem cabeçalho."""
from dataclasses import dataclass
from datetime import date, timedelta
from struct import Struct

from .injury import BUILD, _ptr
from .loader import LoadError, word, exact
from .medical import read_counts
from .player import Player, PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import decode_date

INDEX = Struct("<ii")
NODE = Struct("<iBhHhi")


@dataclass(frozen=True)
class InjuryHistoryEntry:
    catalog_index: int
    origin_code: int
    start: date
    duration_days: int

    @property
    def projected_end(self):
        return self.start + timedelta(days=self.duration_days)


@dataclass(frozen=True)
class PlayerInjuryHistorySnapshot:
    player_id: int
    history_key: int
    entries: tuple[InjuryHistoryEntry, ...]

    @staticmethod
    def locate(source, index, player_id):
        if not index.snapshot or index.snapshot.build.name != BUILD:
            raise LoadError("Histórico requer a build 52395")
        mem = CaptureReads(source)
        entity = Player._identify(index, player_id)
        shot = PlayerSnapshot.read(mem, index, entity, detailed=entity.kind == "comissao")
        read_counts(mem, index, shot, True)
        block = _ptr(word(mem, shot.identity.sports + 48), 33)
        aux = _ptr(word(mem, block), 36)
        key = word(mem, aux + 24)
        last = word(mem, aux + 32)
        mem.verify()
        if key >= 2**31 and key != 0xffffffff:
            raise LoadError("Chave inválida")
        return (key if key != 0xffffffff else -1, last if last != 0xffffffff else -1)

    @classmethod
    def from_id(cls, source, index, player_id, offsets, data):
        key, _ = cls.locate(source, index, player_id)
        return cls.from_streams(player_id, key, offsets, data)

    @classmethod
    def from_streams(cls, player_id, key, offsets, data):
        """Exige chave do mesmo jogador e fluxos da mesma sessão."""
        if type(player_id) is not int or not 0 <= player_id < 2**32:
            raise LoadError("ID inválido")
        return cls(player_id, key, cls.read_chain(key, offsets, data))

    @staticmethod
    def read_chain(key, offsets, data):
        if not isinstance(offsets, bytes) or not isinstance(data, bytes):
            raise LoadError("Use cópias imutáveis dos fluxos")
        if len(offsets) % INDEX.size or len(data) % NODE.size:
            raise LoadError("Fluxo truncado ou encapsulado")
        if type(key) is not int or not 0 <= key < len(offsets) // INDEX.size:
            raise LoadError("Chave ausente ou fora do índice")
        pos, tail = INDEX.unpack_from(offsets, key * INDEX.size)
        if (pos == -1) != (tail == -1):
            raise LoadError("Extremos incompatíveis")
        seen, rows = set(), []
        while pos != -1:
            if pos in seen or len(seen) >= 4096 or not 0 <= pos < len(data) or pos % NODE.size:
                raise LoadError("Cadeia cíclica, excessiva ou deslocamento inválido")
            seen.add(pos)
            catalog, origin, day, year, days, nxt = NODE.unpack_from(data, pos)
            start = decode_date(year, day)
            if (not start or start == date(1900, 1, 1) or catalog < 0
                    or not 0 <= days <= (date.max - start).days):
                raise LoadError("Registro histórico inválido")
            if (nxt == -1) != (pos == tail):
                raise LoadError("Cauda divergente")
            rows.append(InjuryHistoryEntry(catalog, origin, start, days))
            pos = nxt
        return tuple(rows)

    @classmethod
    def from_cmt(cls, player_id, key, id_cmt, dt_cmt):
        """Chave obtida na mesma partida. Valida a cadeia selecionada."""
        return cls.from_streams(player_id, key, *cmt_streams(id_cmt, dt_cmt))


CMT_HEADER = bytes.fromhex("02 01 74 6d 63 2e 01 00 00")


def cmt_streams(id_cmt, dt_cmt):
    for raw in (id_cmt, dt_cmt):
        if not isinstance(raw, bytes) or not raw.startswith(CMT_HEADER):
            raise LoadError("Cabeçalho CMT desconhecido")
    offsets, data = id_cmt[len(CMT_HEADER):], dt_cmt[len(CMT_HEADER):]
    if len(offsets) % INDEX.size or len(data) % NODE.size:
        raise LoadError("CMT truncado")
    return offsets, data


def history_link(source, index, entity):
    """Ausência de bloco ou auxiliar difere de erro de leitura."""
    mem = CaptureReads(source)
    s = index.snapshot
    if not s or s.build.name != BUILD or index.at(entity.kind, entity.slot) is not entity:
        raise LoadError("Identidade ou build incompatível")
    if entity.kind == "jogador":
        base = entity.ptr
        person = base + 236
        if (word(mem, s.players_vector + 4*entity.slot) != base
                or word(mem, base) != 0x15AB414 or word(mem, person) != 0x15AB12C):
            raise LoadError("Assinatura de jogador divergente")
    else:
        person = entity.ptr
        base = person - 292
        link = index.hybrid_players.get(base)
        if not link or link.checked(mem, index) is not entity:
            raise LoadError("Híbrido sem vínculo")
    if word(mem, person + 20) != entity.id:
        raise LoadError("ID de Person divergente")
    block = word(mem, base + 48)
    key, last = -1, -1
    state = "sem_bloco"
    if block:
        _ptr(block, 33)
        if (word(mem, block+12), word(mem, block+24)) != (0x15E9848, 0x15E9884):
            raise LoadError("Bloco médico divergente")
        aux = word(mem, block)
        state = "sem_auxiliar"
        if aux:
            _ptr(aux, 36)
            key, last = (int.from_bytes(exact(mem, aux+i, 4), "little", signed=True)
                         for i in (24, 32))
            if key < -1:
                raise LoadError("Chave histórica inválida")
            state = "sem_chave" if key == -1 else "com_chave"
    mem.verify()
    return key, last, state


def read_cmt_pair(folder):
    from pathlib import Path
    paths = [Path(folder) / f"injury_histories_{suffix}.cmt" for suffix in ("id", "dt")]
    return tuple(path.read_bytes() for path in paths)


def active_matches(last, tail_end, today, injuries):
    """Exige uma única lesão ativa compatível, sem sobreposição temporal."""
    if len(injuries) != 1:
        return False
    active = injuries[0]
    return (active.catalog_index == last
            and tail_end <= active.start <= today <= active.projected_end)


def verify_marker(source, index, player_id, last, tail_index, tail_end, today):
    from .injury import PlayerInjurySnapshot
    if last == tail_index:
        return "cauda_compativel"
    shot = PlayerInjurySnapshot.from_id(source, index, player_id)
    if shot.date == today and active_matches(last, tail_end, today, shot.injuries):
        return "ativa_confirmada"
    raise LoadError("Campo +32 incompatível com a cauda e a lesão ativa")
