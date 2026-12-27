"""Audita o par CMT de uma partida pausada usando as chaves já coletadas."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import date
import json
from pathlib import Path

from src.fm2008.injury_history import INDEX, NODE, PlayerInjuryHistorySnapshot, cmt_streams
from src.fm2008.injury import BUILD


def audit(id_cmt, dt_cmt, capture):
    if capture["build"] != BUILD:
        raise ValueError("Build incompatível")
    day = date.fromisoformat(capture["game_date"])
    offsets, data = cmt_streams(id_cmt, dt_cmt)
    owners, players = {}, set()
    for row in capture["rows"]:
        key, pid = row["key"], row["player_id"]
        if (type(key) is not int or not 0 <= key < len(offsets) // INDEX.size
                or key in owners or pid in players or type(pid) is not int or not 0 <= pid < 2**32):
            raise ValueError("Chave ou jogador ausente, inválido ou duplicado")
        owners[key] = row
        players.add(pid)
    seen, chains, matches = set(), [], []
    sizes, origins = Counter(), Counter()
    for key, (pos, _) in enumerate(INDEX.iter_unpack(offsets)):
        owner = owners.get(key)
        pid = owner["player_id"] if owner else None
        entries = PlayerInjuryHistorySnapshot.read_chain(key, offsets, data)
        sizes[len(entries)] += 1
        records = []
        for entry in entries:
            if pos in seen:
                raise ValueError("Nó compartilhado entre chaves")
            seen.add(pos)
            pos = NODE.unpack_from(data, pos)[-1]
            origins[entry.origin_code] += 1
            records.append(dict(asdict(entry), start=str(entry.start)))
        if owner:
            expected = owner["expected"]
            if (records.count(expected) == 1 and records[-1] == expected
                    and owner["last"] == expected["catalog_index"]
                    and str(entries[-1].projected_end) == owner["projected_end"]
                    and entries[-1].projected_end <= day):
                matches.append(pid)
        for record, entry in zip(records, entries):
            record["projected_end"] = str(entry.projected_end)
        chains.append(dict(key=key, player_id=pid, entries=records))
    summary = dict(keys=len(chains), reachable=len(seen),
                   unreferenced=len(data)//NODE.size-len(seen), lengths=dict(sizes),
                   origins=dict(origins), checked=len(players), matched_last=len(matches),
                   mismatches=sorted(players-set(matches)))
    return dict(summary=summary, game_date=str(day), build=BUILD, chains=chains)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    raw = [(args.folder / ("injury_histories_" + suffix + ".cmt")).read_bytes()
           for suffix in ("id", "dt")]
    report = audit(*raw, json.loads(args.capture.read_text(encoding="utf-8-sig")))
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(report, out, indent=2)
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
