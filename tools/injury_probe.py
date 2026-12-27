"""Detalhes individuais ou conferência integral em leitura, build 52395."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, PlayerInjurySnapshot
from src.fm2008.loader import load, LoadError
from src.fm2008.player_info import read_game_date


def report(mem, index, ids=None, *, resolve_refs=False):
    snap = index.snapshot
    if not snap or snap.build.name != BUILD:
        raise LoadError("Somente build 52395")
    day = read_game_date(mem, BUILD)
    if not day:
        raise LoadError("Data ausente")
    keys = list(dict.fromkeys(ids)) if ids else (
        [e.id for e in index.entities if e.kind == "jogador"] +
        [link.staff.id for link in index.hybrid_players.values()])
    rows, errors, modes, views, labels = [], [], Counter(), Counter(), Counter()
    types, distinct = set(), set()
    pairs, references = Counter(), Counter()
    controls = {20: "0/0", 21: "0/0", 352: "1/0", 838: "1/0", 120517: "1/1",
                301896: "0/1", 302074: "0/1", 736495: "1/1"}
    observed = {}
    long_cases = 0
    for key in keys:
        try:
            shot = PlayerInjurySnapshot.from_id(mem, index, key, resolve_refs=resolve_refs)
        except (LoadError, OSError, UnicodeError) as exc:
            errors.append(dict(id=key, error=str(exc)))
            continue
        if shot.date != day:
            raise LoadError("Data mudou durante a coleta")
        pair = f"{len(shot.injuries)}/{shot.ban_count}"
        pairs[pair] += 1
        if key in controls:
            observed[key] = pair
        if shot.injuries or ids:
            rows.append(asdict(shot))
        for item in shot.injuries:
            types.add(item.type_key)
            long_cases += int(item.at_least_30_days)
            references[item.ref_12] += 1
            distinct.add(key)
            modes[item.mode_23] += 1
            views[item.view_offset] += 1
            labels[bool(any(item.labels))] += 1
    snap.validate(mem)
    if read_game_date(mem, BUILD) != day:
        raise LoadError("Data mudou durante a coleta")
    total = sum(modes.values())
    summary = dict(build=BUILD, date=day, attempted=len(keys), errors=len(errors),
                   unmapped=len(index.unmapped_players), index_issues=len(index.issues),
                   players_with_records=len(distinct), records=total,
                   pairs_including_hybrids=dict(pairs), ref_12=dict(references),
                   at_least_30_days=long_cases, types=len(types), modes=dict(modes), views=dict(views),
                   with_label=labels[True], without_label=labels[False])
    if not ids and day.isoformat() == "2007-03-05":
        summary["example_mismatches"] = [k for k, v in controls.items() if observed.get(k) != v]
        summary["baseline_totals_match"] = (
            pairs == {"0/0": 6796, "1/0": 374, "0/1": 53, "1/1": 3} and
            len(keys) == len(set(keys)) == 7226 and total == len(distinct) == 377
            and not errors and not index.unmapped_players and not index.issues)
    return dict(summary=summary, errors=errors, players=rows)


def main():
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--ids", nargs="+", type=int)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--refs", action="store_true", help="Resumo de referências +12 no console")
    args = parser.parse_args()
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        data = report(source, build_index(source, snap), args.ids, resolve_refs=args.refs)
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False, default=str)
    if args.refs:
        data["players"] = [dict(id=p["player_id"], type_key=i["type_key"],
                                ref=i["ref_12"], candidates=i["ref_12_candidates"],
                                person=i["related_person"], start=i["start"], fixture=i["fixture"])
                           for p in data["players"] for i in p["injuries"]]
    elif args.all:
        data["errors"] = data["errors"][:5]
        data["players"] = [p for p in data["players"] if p["player_id"] in (352, 120517)]
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
