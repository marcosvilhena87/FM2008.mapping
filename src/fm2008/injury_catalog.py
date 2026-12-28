"""Catálogo INJURY da 52395. Não executa métodos do jogo."""
from dataclasses import dataclass
from struct import unpack_from

from .injury import BUILD, TYPE_TABLES, _ptr, _label
from .loader import LoadError, word, exact
from .player_capture import CaptureReads


@dataclass(frozen=True)
class InjuryType:
    catalog_index: int
    type_key: int
    labels: tuple

    @property
    def name(self):
        return next((v for v in self.labels if v), None)


def read_catalog(source, build):
    if build != BUILD:
        raise LoadError("Catálogo de lesões requer a build 52395")
    mem = CaptureReads(source)
    table = _ptr(word(mem, 0x1B1ECD0 + 32), 28)
    main = _ptr(word(mem, table + 4), 12)
    n = word(mem, main + 8)
    split = word(mem, table + 24)
    if not 0 < n <= 4096 or split > n:
        raise LoadError(f"Limites do catálogo inválidos ({split}/{n})")
    result = {}
    for i in range(n):
        array = table + 16 if i < split else main
        vector = _ptr(word(mem, array + 4), 4*n)
        ptr = word(mem, vector + 4*i)
        if not ptr:
            continue
        raw = exact(mem, _ptr(ptr, 92), 92)
        key, slot = unpack_from("<ii", raw, 20)
        if unpack_from("<5I", raw) != TYPE_TABLES or slot != i:
            raise LoadError(f"INJURY inconsistente no índice {i}, campo +24={slot}")
        result[i] = InjuryType(i, key, tuple(_label(mem, raw, off) for off in (28, 44)))
    mem.verify()
    return result
