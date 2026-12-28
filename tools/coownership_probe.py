"""Compara os pares de contratos de 01/06/2007 com o gestor de transferências."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from src.fm2008.coownership import capture
from src.fm2008.entities import build_index
from src.fm2008.loader import load, LoadError

BASE = {104104: (1156, 2194), 830300: (1132, 1099), 830573: (1100, 1141),
        1400714: (1170, 1139), 1408487: (1114, 1135), 6100081: (1167, 1129),
        8152564: (1132, 1129), 14000182: (1170, 1132)}


def probe(mem, index, ids):
    cap, rows, shots = capture(mem, index, ids)
    keys = {p.person_key for p in shots}
    cases = [dict(asdict(p), same_pair=tuple(c.club_id for c in p.contracts) == BASE[p.player_id]
                  if p.player_id in BASE else None) for p in shots]
    for case, shot in zip(cases, shots):
        ref = shot.info.reference_date if shot.info else None
        case["end_minus_reference_days"] = [
            (c.end-ref).days if ref and c.end else None for c in shot.contracts]
    return dict(build=index.snapshot.build.name, issues=len(index.issues),
                count=len(rows), capacity=cap, checked=len(shots),
                matched=sum(p.info is not None for p in shots),
                same_pairs=sum(c["same_pair"] is True for c in cases),
                roster_confirmed=sum(p.roster_contract_index is not None for p in shots),
                second_plus_52_weeks=sum(c["end_minus_reference_days"][1:] == [364]
                                         for c in cases),
                other_keys=[r.person_key for r in rows if r.person_key not in keys],
                cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+", type=int, default=list(BASE))
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    from src.fm2008.windows import game
    try:
        with game() as (mem, version, private):
            result = probe(mem, build_index(mem, load(mem, version, private)), args.ids)
        text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        if args.save:
            with args.save.open("x", encoding="utf-8") as stream:
                stream.write(text)
        print(text)
    except (LoadError, OSError) as exc:
        parser.exit(1, f"Falha na coleta de copropriedades — {exc}\n")


if __name__ == "__main__":
    main()
