"""Regras disciplinares e contadores da 52395. Somente leitura."""
from struct import unpack_from
from .loader import LoadError, exact, word
from .injury import BUILD, _ptr

BOOKINGS = {0x15EC824: "base", 0x15EC83C: "points", 0x15EC854: "last_ten",
            0x15EC86C: "last_five", 0x15EC884: "last_three_seasons"}


def level(selector, n):
    """Subconjunto de DE9120. -1 antecede a primeira punição."""
    if not 0 <= n <= 127:
        raise ValueError("Contagem fora da faixa investigada")
    if selector == 0:
        return -1 if n < 3 else max(0, n-4)
    if selector in (1, 2, 13, 15):
        start, step = {1: (2, 1), 2: (3, 3), 13: (4, 1), 15: (5, 2)}[selector]
        return max(-1, (n-start)//step)
    return None


def penalty(selector, before, after, sanctions):
    if after < before:
        raise ValueError("Redução exige avaliar o zeramento separadamente")
    lo, hi = level(selector, before), level(selector, after)
    if lo is None or not sanctions:
        return None
    return sum(sanctions[min(i, len(sanctions)-1)] for i in range(lo+1, hi+1)) & 255


def reset_counts(yellow, red, threshold):
    if not (-1 <= threshold <= 127 and 0 <= yellow <= 255 and 0 <= red <= 255):
        raise ValueError("Contador ou limite inválido")
    return (0, 0) if threshold == -1 or yellow < threshold else (yellow, red)


def _array(mem, addr, tag, width=4):
    raw = exact(mem, _ptr(addr, 9), 9)
    actual, vec, size = unpack_from("<IIb", raw)
    if size < 0 or (tag is not None and actual != tag):
        raise LoadError(f"Vetor disciplinar divergente {actual:#x}, tamanho {size}")
    if not size:
        return []
    data = exact(mem, _ptr(vec, size*width), size*width)
    if width == 1:
        return list(data)
    return [_ptr(word_, 8) for word_ in unpack_from(f"<{size}I", data)]


def read_rules(mem, index, requested):
    if index.snapshot.build.name != BUILD:
        raise LoadError("Regras exigem 52395")
    root = _ptr(word(mem, 0x1B1FAB8), 0x608)
    manager = _ptr(word(mem, root+0x604), 48)
    rules = _array(mem, manager, 0x15FCF70)
    result = {}
    for key in requested:
        if not 0 <= key < len(rules):
            raise LoadError(f"Regra global ausente {key}")
        ptr = _ptr(rules[key], 34)
        raw = exact(mem, ptr, 34)
        context = _ptr(word(mem, ptr+4), 44)
        table = _ptr(word(mem, context+40), 80)
        local = _array(mem, table+68, 0x15F523C)
        if raw[0] != key or local.count(ptr) != 1:
            raise LoadError("Vínculo global/local inconsistente")
        country = word(mem, context+12)
        hits = index.resolve(country, "nacao") if country else ()
        nation = None
        if len(hits) == 1 and word(mem, country+20) == hits[0].id:
            nation = hits[0].id
        values = _array(mem, ptr+16, None, 1)
        selector = raw[13]
        result[key] = dict(local=local.index(ptr), nation=nation, yellow_switch=raw[11],
                           mode=raw[12], selector=selector, sanctions=values,
                           red_base=raw[28], red_mode=raw[29], date_mode=raw[32],
                           scope=raw[33], bytes_8_15=list(raw[8:16]),
                           bytes_28_33=list(raw[28:34]),
                           conventional_steps=[penalty(selector, n-1, n, values)
                                               for n in range(1, 16)] if raw[12] == 0 else None)
    return result


def read_bookings(mem, build, base):
    if build != BUILD:
        raise LoadError("Contadores exigem 52395")
    entries = _array(mem, _ptr(base, 225)+216, 0x15AAFDC)
    rows = []
    for ptr in entries:
        tag, key, yellow, red = unpack_from("<IBBB", exact(mem, ptr, 8))
        if tag not in BOOKINGS:
            raise LoadError(f"Contador desconhecido {tag:#x}")
        rows.append(dict(kind=BOOKINGS[tag], rule=key, yellow=yellow, red=red))
    return rows


def event_paths(switch, yellows, reds):
    """Incremento antes do modo e entrada no ramo vermelho, sem inferir punição."""
    if yellows not in (0, 1, 2) or reds not in (0, 1):
        raise ValueError("Evento fora do domínio observado")
    return (int(yellows == 1) if switch else yellows,
            bool(reds and (switch or yellows != 2)))


def local_filter(raw_33, competition_ordinal):
    """Somente a barreira inicial de DE9D5C."""
    if raw_33 == 255:
        return True
    return None if competition_ordinal is None else raw_33 == competition_ordinal
