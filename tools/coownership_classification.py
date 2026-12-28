"""Auditoria offline do tipo e salário de origem na DB 800 italiana."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import struct
import zipfile

from tools.coownership_generation import analyze, read_db
from tools.coownership_source import decode_list
from tools.coownership_dates import normalize

LABELS = {0: "parcial", 1: "integral", 2: "amador", 3: "juvenil",
          4: "indeterminado", 5: "sem_rotulo", 6: "non_contract", 7: "developmental"}


def fields(blob, offset, contracts, version=0x475):
    if not contracts:
        return []
    if offset is None or offset < 0:
        raise ValueError("Segmento ausente")
    pos = offset + 1
    out = []
    for _ in contracts:
        if pos + 25 > len(blob):
            raise ValueError("Cabeçalho incompleto")
        base = pos + 26 + 5 * blob[pos + 24]
        if base + 39 > len(blob):
            raise ValueError("Corpo incompleto")
        code = blob[pos + 1]
        out.append(dict(tag_offset=pos, type58=code, label=LABELS.get(code, "outro"),
                        raw59=blob[pos+2], wage_raw=struct.unpack_from("<i", blob, base+9)[0]))
        pos = base + 39
    check = decode_list(blob[offset:pos], version, order="<", count=len(contracts))
    if any(any(c[k] != v for k, v in d.items()) for c, d in zip(contracts, check)):
        raise ValueError("Segmento inconsistente")
    return out


def juvenile(age, wage, end, limit):
    """Cenário exploratório ajustado à amostra, sem ler a data final."""
    return 17 <= age <= 18 and 0 <= wage < limit and (
        wage > 0 or end == "1900-01-01")


def classify(report, people, limit=125):
    version = 0x477 if report["summary"].get("database")==802 else 0x475
    states, types = Counter(), Counter()
    for source in report["sources"].values():
        contracts = source["contracts"]
        for c, extra in zip(contracts, fields(people, source["offset"], contracts, version)):
            c.update(extra)
            types[extra["type58"]] += 1
    for row in report["rows"]:
        state = row["model_state"]
        if state in ("compativel", "residual"):
            c = row["db"]
            change = juvenile(row["age_civil"], c["wage_raw"], c["end"], limit)
            predicted = normalize(date(1900, 1, 2), row["reference"]) if change else row["modeled_after"]
            row.update(juvenile_scenario=change, scenario_end=predicted)
            state = "coincide" if predicted == row["end"] else "diverge"
        row["scenario_state"] = state
        states[state] += 1
    report["summary"].update(source_types=types, exploratory_limit=limit, scenario=states,
                             warning="Ajuste na própria amostra. Conversão individual não observada.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=125)
    args = parser.parse_args()
    result = analyze(json.loads(args.archive.read_text(encoding="utf-8-sig")), args.database)
    with zipfile.ZipFile(args.database) as z:
        classify(result, read_db(z, "people"), args.limit)
    with args.save.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, default=str, indent=2)
    print(json.dumps(result["summary"], indent=2))
