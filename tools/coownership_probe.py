"""Compara os pares de contratos de 01/06/2007 com o gestor de transferências."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from datetime import date
from collections import Counter, defaultdict
from src.fm2008.player_capture import CaptureReads
from tools.player_contract_probe import anchor, probe as census

from src.fm2008.coownership import capture, decision_dates, _records, _player
from src.fm2008.entities import build_index
from src.fm2008.loader import load, LoadError

BASE = {104104: (1156, 2194), 830300: (1132, 1099), 830573: (1100, 1141),
        1400714: (1170, 1139), 1408487: (1114, 1135), 6100081: (1167, 1129),
        8152564: (1132, 1129), 14000182: (1170, 1132)}


def _by_id(report):
    if report.get("build") != "v8_0_2v1":
        raise ValueError("Build incompatível")
    cases = report["cases"]
    table = {c["player_id"]: c for c in cases}
    if len(table) != len(cases) or not cases or len({c["game_date"] for c in cases}) != 1:
        raise ValueError("Casos duplicados, vazios ou com datas diferentes")
    return table


def _club(case):
    i = case.get("roster_contract_index")
    if "current_club" in case:
        return case["current_club"]
    if i in (0, 1) and len(case["contracts"]) == 2:
        return case["contracts"][i]["club_id"]


def compare(before, after):
    a, b = _by_id(before), _by_id(after)
    if set(a) != set(b):
        raise ValueError("Compare o mesmo conjunto de jogadores")
    changes = []
    offer_checks = 0
    for pid, old in a.items():
        new = b[pid]
        if date.fromisoformat(old["game_date"]) > date.fromisoformat(new["game_date"]):
            raise ValueError("Datas invertidas")
        def signature(c):
            info = c["info"]
            return dict(club=_club(c), contracts=[(x["club_id"], x["start"], x["end"],
                                                   x["flag60"]) for x in c["contracts"]],
                        info=None if info is None else {k: v for k, v in info.items()
                                                       if k not in ("slot", "person_key")})
        left, right = signature(old), signature(new)
        if old.get("offers") is not None and new.get("offers") is not None:
            offer_checks += 1
            for out, case in ((left, old), (right, new)):
                out["offers"] = [{k: v for k, v in offer.items() if k != "slot"}
                                 for offer in case["offers"]]
        if left != right:
            changes.append(dict(player_id=pid, before=left, after=right))
    return dict(checked=len(a), offer_checks=offer_checks, changed=len(changes), changes=changes)


def schedule(report):
    result = {}
    for pid, case in _by_id(report).items():
        ref = (case["info"] or {}).get("reference_date")
        if ref:
            for d in decision_dates(date.fromisoformat(ref)):
                result.setdefault(d.isoformat(), []).append(pid)
    return result


def probe(mem, index, ids, economics=False):
    cap, rows, shots = capture(mem, index, ids, economics=economics)
    return report(index, cap, rows, shots)


def inventory(source, index, economics):
    mem = CaptureReads(source)
    cap, rows = _records(mem, index.snapshot.build.name, index)
    audit = census(mem, index, anchor(index, None), True)
    players = defaultdict(list)
    failures, shots = [], []
    from src.fm2008.loader import word
    for e in index.entities:
        if e.kind == "jogador":
            players[word(mem, e.ptr+236+24)].append(e.id)
    for row in rows:
        ids = players[row.person_key]
        if len(ids) != 1:
            failures.append(dict(key=row.person_key, ids=ids, error="Person sem jogador único"))
            continue
        try:
            shot = _player(mem, index, ids[0], rows, economics)
            shots.append(shot)
        except (LoadError, OSError) as exc:
            failures.append(dict(key=row.person_key, ids=ids, error=str(exc)))
    mem.verify()
    index.snapshot.validate(source)
    result = report(index, cap, rows, shots)
    pairs = {c["id"] for c in audit["full_cases"] if c["first"]["native"] == "FULL_CONTRACT"}
    result.update(errors=failures, census_errors=audit["errors"], pairs=audit["pairs"],
                  conventional=audit["conventional_checked"],
                  full_pair_unconfirmed=sorted(pairs - {p.player_id for p in shots}),
                  statuses=Counter(p.status for p in shots), records=[asdict(r) for r in rows])
    return result


def report(index, cap, rows, shots):
    keys = {p.person_key for p in shots}
    cases = [dict(asdict(p), same_pair=tuple(c.club_id for c in p.contracts) == BASE[p.player_id]
                  if p.player_id in BASE else None) for p in shots]
    for case, shot in zip(cases, shots):
        case["status"] = shot.status
        case["callback_slots"] = shot.callback_slots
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
                second_end_days=Counter(str(c["end_minus_reference_days"][1])
                                        for c in cases if len(c["contracts"]) == 2),
                offers_found=sum(len(p.offers or ()) for p in shots) if any(
                    p.offers is not None for p in shots) else None,
                other_keys=[r.person_key for r in rows if r.person_key not in keys],
                cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true")
    group.add_argument("--ids", nargs="+", type=int, default=list(BASE))
    parser.add_argument("--save", type=Path)
    parser.add_argument("--economics", action="store_true")
    parser.add_argument("--against", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    try:
        if args.archive:
            if args.economics or args.all:
                parser.error("--economics ou --all exige coleta ao vivo")
            result = read(args.archive)
        else:
            from src.fm2008.windows import game
            with game() as (mem, version, private):
                index = build_index(mem, load(mem, version, private))
                result = (inventory(mem, index, args.economics) if args.all else
                          probe(mem, index, args.ids, args.economics))
            result = json.loads(json.dumps(result, default=str))
        result["decision_calendar"] = schedule(result) if result["cases"] else {}
        if args.against:
            result["comparison"] = compare(read(args.against), result)
        text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        if args.save:
            with args.save.open("x", encoding="utf-8") as stream:
                stream.write(text)
        if args.all and args.save:
            print(json.dumps({k: v for k, v in result.items()
                              if k not in ("cases", "records", "decision_calendar")},
                             ensure_ascii=False, indent=2))
        else:
            print(text)
    except (LoadError, OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Falha na coleta de copropriedades — {exc}\n")


if __name__ == "__main__":
    main()
