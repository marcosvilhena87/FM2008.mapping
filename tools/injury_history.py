"""Confronta saídas das listas com chaves e fluxos históricos da 52395."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import date
import json
from pathlib import Path

from src.fm2008 import PlayerInjuryHistorySnapshot as History, InjuryHistoryEntry
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, _ptr
from src.fm2008.loader import LoadError, load, word
from src.fm2008.player_info import read_game_date
from src.fm2008.recovery import MANAGER


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def closed(archives):
    previous, rows, dates = {}, [], []
    for archive in archives:
        s = archive["summary"]
        day = date.fromisoformat(s["date"])
        if (s["build"] != BUILD or any(s[k] for k in ("errors", "unmapped", "index_issues"))
                or (dates and day <= dates[-1])):
            raise ValueError("Build, cobertura ou cronologia inválida")
        current = {}
        for p in archive["players"]:
            for r in p["injuries"]:
                k = p["player_id"], r["type_key"], r["start"]
                if k in current or p["date"] != s["date"]:
                    raise ValueError("Episódio ambíguo")
                current[k] = r
        if len(current) != s["records"]:
            raise ValueError("Arquivo incompleto")
        for k in sorted(previous.keys() - current.keys()):
            r = previous[k]
            entry = InjuryHistoryEntry(r["catalog_index"], r["origin_code"],
                                       date.fromisoformat(k[2]), r["duration_days"])
            rows.append(dict(player_id=k[0], expected=asdict(entry),
                             projected_end=entry.projected_end, absent_on=day))
        previous = current
        dates.append(day)
    return dates, rows


def capture(source, index, rows, streams):
    if index.snapshot.build.name != BUILD or word(source, MANAGER) != 0x15329A0:
        raise LoadError("INJURY_MANAGER incompatível")
    store = _ptr(word(source, MANAGER + 24), 132)
    if word(source, store + 60) != 11:
        raise LoadError("Tamanho histórico divergente")
    day = read_game_date(source, BUILD)
    if not day or day < max(r["absent_on"] for r in rows):
        raise LoadError("Data anterior à última saída")
    keys, histories = {}, {}
    for row in rows:
        pid = row["player_id"]
        key, last = History.locate(source, index, pid)
        if key >= 0 and keys.setdefault(key, pid) != pid:
            raise LoadError("Chave compartilhada")
        row.update(key=key, last=last, last_matches=last == row["expected"]["catalog_index"])
        if streams and key >= 0:
            shot = History.from_streams(pid, key, *streams)
            histories[str(pid)] = [asdict(e) for e in shot.entries]
            row["matches"] = histories[str(pid)].count(row["expected"])
    if day != read_game_date(source, BUILD) or word(source, MANAGER + 24) != store:
        raise LoadError("Sessão mudou")
    return dict(game_date=day, histories=histories, dirty_byte=source.read(store+128, 1)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--streams", nargs=2, type=Path, metavar=("ID", "DT"))
    parser.add_argument("--against", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    dates, rows = closed(map(read, args.archives))
    if not rows or ((args.streams or args.against) and not args.live):
        parser.error("Informe coletas com saídas e use --live para confrontar o jogo")
    summary = dict(exits=len(rows), players=len({r["player_id"] for r in rows}),
                   projected=Counter(str(r["projected_end"]) for r in rows))
    result = dict(build=BUILD, dates=dates, summary=summary, rows=rows)
    if args.live:
        from src.fm2008.windows import game
        streams = [p.read_bytes() for p in args.streams] if args.streams else None
        with game() as (source, version, private):
            snap = load(source, version, private, include_nations=True)
            result.update(capture(source, build_index(source, snap), rows, streams))
        summary.update(keys=sum(r["key"] >= 0 for r in rows),
                       last_matches=sum(r["last_matches"] for r in rows),
                       dirty_byte=result["dirty_byte"])
        if streams:
            summary["unique_matches"] = sum(r.get("matches") == 1 for r in rows)
    result = json.loads(json.dumps(result, default=str))
    if args.against:
        old = read(args.against)
        if (any(old[k] != result[k] for k in ("build", "dates", "game_date"))
                or [(r["player_id"], r["expected"]) for r in old["rows"]] !=
                [(r["player_id"], r["expected"]) for r in result["rows"]]):
            raise ValueError("Comparação exige mesma data e mesmos episódios")
        report = result["summary"]
        report["same_key_last"] = sum(a["key"] >= 0 and (a["key"], a["last"]) ==
                                       (b["key"], b["last"]) for a, b in zip(old["rows"], rows))
        report["same_nonempty_histories"] = sum(bool(v) and old["histories"].get(k) == v
                                                for k, v in result["histories"].items())
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, ensure_ascii=False)
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
