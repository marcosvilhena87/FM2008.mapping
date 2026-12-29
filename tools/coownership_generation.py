"""Modelo condicional para a coleta italiana da build 52395, sem acesso ao jogo."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import struct
import zipfile

from src.fm2008.player_info import decode_date
from tools.coownership_db800 import compare_db, read_db
from tools.coownership_dates import normalize


def scenario(end, age, day, ref):
    """Mês italiano, +58 em 0/1, sem prazo especial nem reclassificação."""
    if end != date(1900, 1, 1):
        return "explicito", end, normalize(end, ref)
    if age < 17:
        branch, generated = "dia_1_base_zero", date(1900, 1, 2)
    elif age < 21:
        branch, generated = "tres_anos", date(day.year + 3, 6, 30)
    elif age < 29:
        branch, generated = "dois_anos", date(day.year + 2, 6, 30)
    elif age < 35:
        a = normalize(date(day.year + 1, 6, 30), ref)
        b = normalize(date(day.year + 2, 6, 30), ref)
        return "um_ou_dois", None, a if a == b else None
    else:
        branch, generated = "um_ano", date(day.year + 1, 6, 30)
    return branch, generated, normalize(generated, ref)


def analyze(data, archive):
    report = compare_db(data, archive)
    day = date.fromisoformat(report["summary"]["date"])
    if day != date(2007, 7, 13):
        raise ValueError("Cenário limitado à coleta italiana de 13/07/2007")
    with zipfile.ZipFile(archive) as z:
        people = read_db(z, "people")
    states, ages = Counter(), Counter()
    for row in report["rows"]:
        src = report["sources"][row["player_id"]]
        off = src["offset"]
        state = "sem_par_de_origem"
        if off is not None and off >= 55:
            ordinal, year = struct.unpack_from("<HH", people, off-55)
            birth = decode_date(year, ordinal)
            if birth and 1950 <= year <= 1993:
                age = day.year-year-int((day.month, day.day) < (birth.month, birth.day))
                row.update(birth_candidate=birth, age_civil=age)
                if len(src["contracts"]) == 2 and row["db"]:
                    end = date.fromisoformat(row["db"]["end"])
                    branch, before, after = scenario(end, age, day, row["reference"])
                    row.update(branch=branch, modeled_before=before, modeled_after=after)
                    state = ("incerto" if after is None else
                             "compativel" if after == row["end"] else "residual")
                    if branch != "explicito":
                        band = "até 16" if age < 17 else "17-18" if age < 19 else "19-20" if age < 21 else "21+"
                        ages[band + "/" + str(row["end"])] += 1
                elif len(src["contracts"]) == 1:
                    state = "lista_unica_na_base"
                else:
                    state = "clube_sem_correspondencia"
            else:
                state = "idade_incerta"
        row["model_state"] = state
        states[state] += 1
    report["summary"].update(model=states, sentinel_by_age=ages)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--save", required=True, type=Path)
    args = parser.parse_args()
    report = analyze(json.loads(args.archive.read_text(encoding="utf-8-sig")), args.database)
    with args.save.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, default=str, ensure_ascii=False, indent=2)
    print(json.dumps(report["summary"], indent=2))
