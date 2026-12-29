"""Compara censos posteriores e lê pares FULL já delimitados (52395)."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from

from src.fm2008.player_info import decode_date
from tools.coownership_dates import audit


def decode_list(blob, version, *, order, count):
    """Trecho lógico desde a contagem. Referências ainda não resolvidas."""
    if order not in ("<", ">") or not 0x10e <= version <= 0xffff or count not in (1, 2) or blob[:1] != bytes([count]):
        raise ValueError("Formato, versão ou contagem incompatível")
    pos = 1
    pair = []
    for _ in range(count):
        if pos >= len(blob) or blob[pos] not in (0, 5):
            raise ValueError("Esperado FULL_CONTRACT")
        kind = blob[pos]
        pos += 1
        count_pos = pos + 23 + 4 * (version < 0x46a)
        if count_pos >= len(blob) or blob[count_pos] > 127:
            raise ValueError("Lista auxiliar inválida")
        base = count_pos + 1 + 5 * blob[count_pos] + 2 * (version < 0x469) + 1
        size = 38 + (version >= 0x410)
        if base + size > len(blob):
            raise ValueError("Contrato truncado")
        person, owner_type, owner = unpack_from(order + "iBi", blob, base)
        def day_at(offset):
            day, year = unpack_from(order + "HH", blob, base + offset)
            value = decode_date(year, day)
            if value is None:
                raise ValueError("Data inválida")
            return value.isoformat()
        pair.append(dict(kind=kind, person_ref=person, owner_type=owner_type,
                         owner_ref=owner, flag60=blob[count_pos-1],
                         end=day_at(13), start=day_at(27 + (version >= 0x410))))
        pos = base + size
    if pos != len(blob) or pair[0]["person_ref"] != pair[-1]["person_ref"]:
        raise ValueError("Limites ou pessoa inconsistentes")
    return pair


def decode_pair(blob, version, *, order):
    return decode_list(blob, version, order=order, count=2)


def compare(data, other):
    result = audit(data)
    if other["build"] != data["build"] or other.get("issues") or other.get("errors"):
        raise ValueError("Controle incompatível")
    controls = {}
    for case in other["cases"]:
        for c in case["contracts"]:
            key = case["player_id"], c["club_id"]
            if key in controls:
                raise ValueError("Controle duplicado")
            controls[key] = c
    counts = Counter()
    for row in result["rows"]:
        c = controls.pop((row["player_id"], row["club_id"]), None)
        row["controle"] = None
        if c is not None:
            counts["pares_comparados"] += 1
            row["controle"] = {k: c[k] for k in ("start", "end")}
            for k in ("start", "end"):
                if c[k] != str(row[k]):
                    counts[k + "_diferente"] += 1
    counts["sem_par_no_alvo"] = len(controls)
    result["summary"]["controle_posterior"] = counts
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alvo", type=Path)
    parser.add_argument("controle", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = compare(*(json.loads(p.read_text(encoding="utf-8-sig"))
                           for p in (args.alvo, args.controle)))
        with args.save.open("x", encoding="utf-8") as f:
            json.dump(report, f, default=str, indent=2, ensure_ascii=False)
        print(json.dumps(report["summary"], indent=2))
    except (ValueError, TypeError, KeyError, OSError, IndexError) as exc:
        parser.error(str(exc))
