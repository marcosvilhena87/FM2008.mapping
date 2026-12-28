"""Cruza PLAYER_BAN, regras e contadores sem alterar a partida."""
import argparse
from collections import Counter
import json
from pathlib import Path

from src.fm2008.discipline import read_bookings, read_rules
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.loader import LoadError, load, word, exact
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools import suspension_context, suspension_probe


def audit(data, context):
    s = data["summary"]
    if s["build"] != BUILD or any(s[k] for k in ("errors", "team_errors", "index_issues", "unmapped")):
        raise LoadError("Build ou cobertura incompatível")
    if context["errors"]:
        raise LoadError("Contexto incompleto")
    cases = {c["id"]: c for c in context["cases"]}
    groups, links, rows = Counter(), Counter(), []
    fixtures = set()
    for player in data["players"]:
        pid = player["player_id"]
        if player["date"] != s["date"]:
            raise LoadError("Datas divergentes")
        for b in player["suspensions"]:
            rule = b["raw_8"]
            groups[f"{rule}/{b['reason_code']}/{b['raw_33']}/{b['raw_40']}"] += 1
            nation = None
            if b["scope_code"] in (5, 6, 10) and b["scope_index"] >= 0:
                nation = context["nations"][str(b["scope_index"])]["id"]
            f = b["fixture"]
            link = None
            if f:
                if pid in fixtures or pid not in cases:
                    raise LoadError("Partida ambígua ou sem contexto")
                fixtures.add(pid)
                c = cases[pid]
                team, owner = [], []
                for i in (52, 56):
                    state, tid, _ = f[f"side_{i}"]
                    if state != "indexado" or not b["start"] or f["fixture_date"] != b["start"]:
                        raise LoadError("Equipe ou data divergente")
                    if any(t["team_id"] == tid for t in player["teams"]):
                        team.append(i)
                    if any([t["owner_kind"], t["owner_id"]] == c["owners"][str(i)]
                           for t in player["teams"]):
                        owner.append(i)
                if team != c["team"] or owner != c["owner"]:
                    raise LoadError("Vínculos divergentes")
                link = f"{rule}/{team}/{owner}"
                links[link] += 1
            rows.append(dict(id=pid, rule=rule, nation=nation, link=link,
                             competition=b["competition"], ban=b))
    if (len(rows) != s["records"] or fixtures != set(cases)
            or len(fixtures) != s["fixtures"] or len(fixtures) != context["checked"]
            or len(fixtures) != len(context["cases"])):
        raise LoadError("Totais divergentes")
    return dict(date=s["date"], records=len(rows), groups=groups, links=links, rows=rows)


def signature(result):
    return Counter((r["id"], json.dumps({k: v for k, v in r["ban"].items()
                                         if k not in ("reason", "scope")}, sort_keys=True),
                    r["nation"], r["link"]) for r in result["rows"])


def live(source, index, baseline):
    snap = index.snapshot
    if snap.build.name != BUILD or str(read_game_date(source, BUILD)) != baseline["date"]:
        raise LoadError("Exige a mesma build e data")
    data = json.loads(json.dumps(suspension_probe.report(source, index), default=str))
    ctx = json.loads(json.dumps(suspension_context.report(source, index, data)))
    current = audit(data, ctx)
    old, new = signature(baseline), signature(current)
    current.update(matched=sum((old & new).values()), missing=[k[0] for k in (old-new).elements()],
                   added=[k[0] for k in (new-old).elements()], rules={}, issues=[])
    mem = CaptureReads(source)
    for key in (13, 15):
        try:
            current["rules"].update(read_rules(mem, index, [key]))
        except (OSError, LoadError) as exc:
            current["issues"].append(dict(rule=key, error=str(exc)))
    for r, player in zip_rows(current, data):
        base = word(mem, snap.players_vector+4*player["player_slot"])
        person = word(mem, snap.persons_vector+4*player["person_slot"])
        if (person != base+(292 if player["role"] == "jogador-tecnico" else 236)
                or word(mem, person+20) != r["id"]):
            raise LoadError("Identidade alterada")
        try:
            r["bookings"] = read_bookings(mem, BUILD, base)
            f = r["ban"]["fixture"]
            if f:
                r["categories"] = {}
                for i in (52, 56):
                    tid = f[f"side_{i}"][1]
                    suspension_context.owner(mem, index, tid)
                    team, = index.search(tid, "equipe")
                    r["categories"][i] = exact(mem, team.ptr+60, 1)[0]
        except (LoadError, OSError) as exc:
            current["issues"].append(dict(id=r["id"], error=str(exc)))
    mem.verify()
    snap.validate(source)
    if str(read_game_date(source, BUILD)) != baseline["date"]:
        raise LoadError("Data mudou")
    current["booking_reads"] = sum("bookings" in r for r in current["rows"])
    return current


def zip_rows(current, data):
    return zip(current["rows"], (p for p in data["players"] for _ in p["suspensions"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("archive", "context", "save"):
        parser.add_argument("--"+field, type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    result = audit(*(json.loads(p.read_text(encoding="utf-8-sig"))
                     for p in (args.archive, args.context)))
    if args.live:
        from src.fm2008.windows import game
        with game() as (source, version, private):
            snap = load(source, version, private, include_nations=True)
            result = live(source, build_index(source, snap), result)
    with args.save.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
    result.pop("rows")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
