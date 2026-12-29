"""Modelo offline 52395. Recebe resultados dos sorteios, sem simular a partida."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from math import isfinite
from pathlib import Path
from struct import Struct
from statistics import median

from src.fm2008.injury import BUILD
from src.fm2008.injury_modifiers import native_factor

FLOAT = Struct("<f")


def f32(x):
    return FLOAT.unpack(FLOAT.pack(x))[0]


def bands(score, field_37, field_47, draw):
    """Após o filtro de categoria 7. draw(n) devolve um inteiro em [0,n)."""
    if score <= 10:
        return None
    if score < 35:
        if field_37 and field_47 == 0 and draw(4):
            return None
        lo, hi = 4, 5
    elif score < 70:
        lo, hi = (4, 5) if draw(5) else (3, 3)
    else:
        lo, hi = (3, 3) if draw(5) else (1, 2)
    return (max(lo, 4), max(hi, 4)) if field_47 <= 0 else (lo, hi)


def weight(key, fields, category, bounds, match, attr0, attr13, value88,
           previous=False):
    """Peso relativo em 0x7C9B00. previous indica a mesma entrada já validada."""
    c = fields.category_57
    if match and category == 7 and attr0 < 15:
        return 0.0
    if (category == -2 or bounds is None or c == 12 or 77 <= key <= 83
            or (match and fields.flag_65 == 3) or category not in (-1, c)
            or not bounds[0] <= fields.band_69 <= bounds[1] or fields.base_60 == 0):
        return 0.0
    a, b = fields.share_70, fields.share_71
    share = 100 - max(0, a) - max(0, b)
    if attr0 >= 15 and a >= 0:
        share = a
    if attr13 >= 15 and b >= 0:
        share = b
    split = fields.split_64
    if not 0 <= share <= 100 or not 0 <= split <= 100 or fields.base_60 < 0:
        raise ValueError("Peso fora do domínio modelado")
    w = fields.base_60 * share / 100
    if fields.flag_66 == 1:
        w *= 2 if value88 > 28 else 0.3
    return w * (split if match else 100 - split) / 100 + int(previous and c == category)


def choose(candidates, draw):
    """Pares (índice, peso) em ordem do catálogo. Aproximação sem x87."""
    total, limits = 0.0, []
    for index, w in candidates:
        if not isfinite(w) or w < 0:
            raise ValueError("Peso inválido")
        total = f32(total + w)
        limits.append((index, total))
    size = int(total * 100000)
    if not size:
        return -1
    tick = draw(size)
    if not 0 <= tick < size:
        raise ValueError("Sorteio inválido")
    point = f32(tick * 0.00001)
    return next((idx for idx, limit in limits if limit > point), -1)


def treatment_factor(value04, value6c):
    """0xD07510, domínio positivo usual das duas consultas virtuais."""
    if not (0 <= value04 <= 200 and 0 <= value6c <= 20):
        raise ValueError("Entradas fora do domínio modelado")
    return native_factor(value04, value6c)


def duration(base, extra, factor, mode, adjustment=0):
    """Somente ramo de recálculo, sem estouro de int16."""
    if mode not in (1, 2, 4, 8) or not 1 <= factor <= 99 or min(base, extra) < 0:
        raise ValueError("Parâmetros fora do modelo")
    if mode == 4 and adjustment:
        raise ValueError("Modo 4 sem parcela adicional")
    days = base + extra * factor // 100
    first = days if mode == 8 else days * 85 // 100
    return first + adjustment, days + adjustment


def observed_fields(data):
    """Separa tipos e episódios. Não estima chances a partir da prevalência."""
    rows = [r for p in data["players"] for r in p["injuries"]]
    observed = [r for r in rows if r.get("selection") is not None]
    bands = {}
    conflicts = []
    for r in observed:
        f = r["selection"]
        band = f["band_69"]
        origin = r["raw_20_24"][1]
        group = bands.setdefault(band, dict(types=set(), origins=Counter(), days=[]))
        group["types"].add(r["type_key"])
        group["origins"][origin] += 1
        if origin in (1, 2):
            group["days"].append(r["duration_days"])
        if origin == 1 and (f["flag_65"] == 3 or not f["base_60"]
                            or f["category_57"] == 12 or not 1 <= band <= 5
                            or 77 <= r["type_key"] <= 83):
            conflicts.append(r["type_key"])
    for g in bands.values():
        days = g.pop("days")
        g["types"] = sorted(g["types"])
        g["median_days_origins_1_2"] = median(days) if days else None
        g["long_origins_1_2"] = sum(d >= 30 for d in days)
    return dict(missing=len(rows)-len(observed), by_band=bands,
                category_records=Counter(r["selection"]["category_57"] for r in observed),
                match_filter_conflicts=conflicts)


def audit(data):
    summary = data["summary"]
    if summary["build"] != BUILD or data["errors"] or summary["errors"]:
        raise ValueError("Coleta incompatível ou incompleta")
    groups, catalog, mismatches = {}, {}, []
    for player in data["players"]:
        for r in player["injuries"]:
            origin, mode = r["raw_20_24"][1], r["mode_23"]
            group = groups.setdefault(f"{origin}/{mode}", Counter())
            group["records"] += 1
            first, days = r["first_days"], r["duration_days"]
            start = date.fromisoformat(r["start"])
            end = start + timedelta(days=days)
            if (str(start + timedelta(days=first)) != r["first_date"]
                    or str(end) != r["projected_end"]
                    or (end-date.fromisoformat(player["date"])).days != r["remaining_calendar_days"]):
                raise ValueError("Datas divergentes")
            if r.get("selection") is not None:
                key = r["type_key"]
                if catalog.setdefault(key, r["selection"]) != r["selection"]:
                    raise ValueError("Catálogo instável")
            if origin == 0:
                expected = max(days - 30, days * r["type_percent_73"] // 100)
                group["initial_match"] += int(first == expected)
                if first != expected:
                    mismatches.append(player["player_id"])
            elif origin in (1, 2) and mode in (1, 2, 4, 8) and not r["raw_20_24"][4]:
                base, extra = r["type_ranges"][(1, 2, 4, 8).index(mode)]
                fits = sum(duration(base, extra, f, mode) == (first, days) for f in range(1, 100))
                group["compatible"] += int(fits > 0)
                group["unique_factor"] += int(fits == 1)
                if not fits:
                    mismatches.append(player["player_id"])
            else:
                group["unmodeled"] += 1
    if sum(g["records"] for g in groups.values()) != summary["records"]:
        raise ValueError("Contagem divergente")
    return dict(groups=groups, mismatches=mismatches, types_with_fields=len(catalog),
                observed=observed_fields(data),
                categories=Counter(f["category_57"] for f in catalog.values()),
                bands=Counter(f["band_69"] for f in catalog.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    print(json.dumps(audit(json.loads(parser.parse_args().snapshot.read_text(encoding="utf-8-sig"))),
                     indent=2))
