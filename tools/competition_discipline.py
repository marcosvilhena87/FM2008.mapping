"""Catálogo disciplinar de competições. Não determina a próxima partida."""
import argparse
from collections import Counter
import json
from pathlib import Path

from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, _ptr, _team
from src.fm2008.loader import load, word, exact, LoadError
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.discipline import read_rules

METHODS = {0x68: 0xD6D380, 0x88: 0xD6D140, 0x8C: 0xD6D170,
           0x90: 0xD6D120, 0xCC: 0xD6D3E0, 0x2F8: 0xD670C0}


def flags(code, national):
    return dict(v88=national and code in (0, 1, 14), v8c=national and code in (2, 3, 4, 5),
                v90=national and code == 5, vcc=code in (8, 23), d6d1a0=code == 26)


def report(source, index, archive, discipline):
    snap = index.snapshot
    day = str(read_game_date(source, BUILD)) if snap.build.name == BUILD else None
    if (not day or archive["summary"]["build"] != BUILD or day != archive["summary"]["date"]
            or day != discipline["date"] or discipline["issues"] or discipline["missing"]
            or discipline["added"] or archive["summary"]["records"] != discipline["matched"]):
        raise LoadError("Exige coletas completas na mesma data e build 52395")
    snap.validate(source)
    mem = CaptureReads(source)
    rules = read_rules(mem, index, [13, 15])
    if any(rules[k][field] != discipline["rules"][str(k)][field]
           for k in rules for field in rules[k] if field != "bytes_8_15"):
        raise LoadError("Configuração divergente")
    brasil, = index.search(1651, "nacao")
    if word(mem, brasil.ptr+20) != 1651 or word(mem, brasil.ptr+24) != 189:
        raise LoadError("Nation divergente")
    rows, skipped, seen, teams, errors = {}, Counter(), set(), [], []
    for e in index.entities:
        if e.kind != "liga" or e.ptr in seen:
            continue
        seen.add(e.ptr)
        p = _ptr(e.ptr, 234)
        if word(mem, snap.leagues_vector+4*e.slot) != p or word(mem, p+20) != e.id:
            raise LoadError("Competição mudou")
        vt = _ptr(word(mem, p), 0x2FC)
        if any(word(mem, vt+k) != v for k, v in METHODS.items()):
            skipped[hex(vt)] += 1
            continue
        if word(mem, p+100) != brasil.ptr:
            continue
        code = exact(mem, p+233, 1)[0]
        local = exact(mem, p+176, 1)[0]
        f = flags(code, True)
        rows[p] = dict(id=e.id, name=e.name, vtable=hex(vt), local=local, code=code,
                       context_present=bool(word(mem, p+220)), flags=f,
                       scope6_type=f["v88"] or f["v90"])
    for player in archive["players"]:
        for ban in player["suspensions"]:
            if ban["scope_code"] != 6:
                continue
            refs = {t["team_id"] for t in player["teams"]}
            if ban["fixture"]:
                refs.add(ban["fixture"]["side_52"][1])
            for tid in sorted(refs):
                hits = index.search(tid, "equipe")
                if len(hits) != 1 or _team(mem, index, hits[0].ptr)[1] != tid:
                    errors.append(dict(player=player["player_id"], team=tid))
                    continue
                t = hits[0]
                league = word(mem, t.ptr+84)
                if league != t.league:
                    raise LoadError("Liga da equipe mudou")
                teams.append(dict(player=player["player_id"], team=tid, rule=ban["raw_8"],
                                  category=exact(mem, t.ptr+60, 1)[0],
                                  linked_league=rows.get(league)))
    mem.verify()
    snap.validate(source)
    if day != str(read_game_date(source, BUILD)):
        raise LoadError("Data mudou")
    return dict(date=day, distinct=len(seen), unsupported=sum(skipped.values()),
                brazil=len(rows), codes=Counter(r["code"] for r in rows.values()),
                scope6_type=sum(r["scope6_type"] for r in rows.values()),
                team_links=len(teams), resolved=sum(t["linked_league"] is not None for t in teams),
                errors=errors, skipped=skipped, competitions=list(rows.values()), teams=teams)


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "discipline", "save"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    data = [json.loads(p.read_text(encoding="utf-8-sig")) for p in (args.archive, args.discipline)]
    with game() as (src, version, private):
        snapshot = load(src, version, private, include_nations=True)
        result = report(src, build_index(src, snapshot), *data)
    with args.save.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in result.items() if k not in ("competitions", "teams", "skipped")},
                     indent=2, ensure_ascii=False))
