"""Filas nativas de recuperação, somente leitura na 52395."""
from dataclasses import dataclass
from datetime import date
from struct import unpack_from, iter_unpack

from .injury import BUILD, _ptr
from .loader import LoadError, exact, word
from .player_capture import CaptureReads
from .player_info import decode_date, read_game_date

MANAGER = 0x191CCE0
CLOCK = 0x1B1EE10


def _date(raw, offset):
    ordinal, year = unpack_from("<hH", raw, offset)
    day = decode_date(year, ordinal)
    if not day or day == date(1900, 1, 1):
        raise LoadError("Data de recuperação inválida")
    return day


@dataclass(frozen=True)
class RecoveryEntry:
    queue: str
    person_slot: int
    injury_index: int
    first_date: date
    projected_end: date

    @property
    def deadline(self):
        return self.first_date if self.queue == "primeira" else self.projected_end


@dataclass(frozen=True)
class RecoverySnapshot:
    game_date: date
    manager_date: date
    entries: tuple[RecoveryEntry, ...]

    @classmethod
    def read(cls, source, index):
        if not index.snapshot or index.snapshot.build.name != BUILD:
            raise LoadError("RECOVERY requer a build 52395")
        mem = CaptureReads(source)
        if word(mem, MANAGER) != 0x15329A0:
            raise LoadError("INJURY_MANAGER não confirmado")
        day = read_game_date(mem, BUILD)
        if not day:
            raise LoadError("Data do jogo ausente")
        clock = _date(exact(mem, CLOCK, 8), 4)
        seen, entries = set(), []
        for offset, name in ((28, "primeira"), (44, "final")):
            tag, vector, n = unpack_from("<IIi", exact(mem, MANAGER+offset, 12))
            if tag != 0x15328B8 or not 0 <= n <= 100000:
                raise LoadError("Cabeçalho de RECOVERY inválido")
            if not n:
                continue
            pointers = exact(mem, _ptr(vector, n*4), n*4)
            for (ptr,) in iter_unpack("<I", pointers):
                raw = exact(mem, _ptr(ptr, 29), 29)
                if ptr in seen or unpack_from("<II", raw) != (0x152E8AC, 0x152E8A0):
                    raise LoadError("RECOVERY duplicado ou sem assinatura")
                seen.add(ptr)
                slot, pos = unpack_from("<ib", raw, 24)
                if slot < 0 or pos < 0:
                    raise LoadError("Índice de recuperação negativo")
                entries.append(RecoveryEntry(name, slot, pos, _date(raw, 12), _date(raw, 20)))
        mem.verify()
        return cls(day, clock, tuple(entries))
