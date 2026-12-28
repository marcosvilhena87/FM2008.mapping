"""Revisão de coorte. A ausência posterior não prova cumprimento."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path

from src.fm2008 import PlayerDisciplineSnapshot
from src.fm2008.discipline_snapshot import read_queues
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.loader import load, LoadError
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date


def review(data):
    rows = data["rows"]
    if (data["issues"] or data["missing"] or data["added"] or
            len(rows) != data["records"] or len(rows) != data["matched"] or
            len(rows) != data["booking_reads"] or not rows):
        raise LoadError("Coleta parcial")
    rules = data["rules"]
    def params(rule):
        fields = {k: v for k, v in rule.items() if k not in ("local", "bytes_8_15")}
        fields["bytes_8_13"] = rule["bytes_8_15"][:6]
        return fields

    same = params(rules["13"]) == params(rules["15"])
    cases, checked, different = [], 0, []
    for r in rows:
        b = r["ban"]
        if b["raw_8"] != r["rule"]:
            raise LoadError("Índice divergente")
        if b["reason_code"] != 2 or str(r["rule"]) not in rules:
            continue
        rule = rules[str(r["rule"])]
        if rule["red_mode"] != 0 or b["reason_value"] <= 0:
            continue
        checked += 1
        base = rule["red_base"] * b["reason_value"]
        if base != b["matches"]:
            different.append(r["id"])
        counts = [x["red"] for x in r["bookings"] if x["rule"] == r["rule"]]
        if base != b["matches"] or any(n > 1 for n in counts):
            cases.append(dict(id=r["id"], rule=r["rule"], red=counts, base=base,
                              matches=b["matches"], raw_40=b["raw_40"]))
    return dict(records=len(rows), same_observed_parameters=same, mode0_checked=checked,
                different_from_base=different, cases=cases)


def collect(source, index, data):
    mem = CaptureReads(source)
    snap = index.snapshot
    if snap.build.name != BUILD:
        raise LoadError("Exige build 52395")
    day = read_game_date(mem, BUILD)
    if not day or str(day) < data["date"]:
        raise LoadError("Data incompatível")
    appeals, future = read_queues(mem, BUILD)
    players, errors, changes = [], [], []
    for pid in sorted({r["id"] for r in data["rows"]}):
        try:
            shot = PlayerDisciplineSnapshot.from_id(mem, index, pid)
            if shot.date != day:
                raise LoadError("Data divergente")
            item = json.loads(json.dumps(asdict(shot), default=str))
            old = [r for r in data["rows"] if r["id"] == pid]
            if (item["suspensions"] != [r["ban"] for r in old] or
                    item["bookings"] != old[0]["bookings"]):
                changes.append(pid)
            players.append(item)
        except (LoadError, OSError, ValueError) as exc:
            errors.append(dict(id=pid, error=str(exc)))
    snap.validate(mem)
    mem.verify()
    return dict(date=str(day), checked=len(players), errors=errors, changed_ids=changes,
                appeals=len(appeals), future=len(future),
                appeal_states=Counter(a.state for a in appeals),
                linked_appeals=sum(len(p["appeals"]) for p in players),
                linked_future=sum(len(p["future"]) for p in players),
                players=players, queue_appeals=[asdict(a) for a in appeals],
                queue_future=[asdict(f) for f in future])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    data = json.loads(args.archive.read_text(encoding="utf-8-sig"))
    result = review(data)
    if args.live:
        if not args.save:
            parser.error("--live exige --save")
        from src.fm2008.windows import game
        with game() as (source, version, private):
            snap = load(source, version, private, include_nations=True)
            result["live"] = collect(source, build_index(source, snap), data)
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(result, out, default=str, indent=2, ensure_ascii=False)
    if args.live:
        for key in ("players", "queue_appeals", "queue_future"):
            result["live"].pop(key)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
