"""Audita arquivos de suspension_probe e, opcionalmente, as ligas atuais."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from struct import unpack
from src.fm2008 import PlayerDisciplineAvailability
from src.fm2008.suspension import Suspension, PlayerSuspensionSnapshot
from src.fm2008.injury import BUILD, _team, _ptr
from src.fm2008.loader import load, word, exact, LoadError
from src.fm2008.entities import build_index
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.competition_discipline import METHODS

CONTROLS = (5323582, 2001652, 1394641659)


def audit(data):
    s = data["summary"]
    if s["build"] != BUILD or any(s[k] for k in ("errors", "index_issues", "unmapped", "team_errors")):
        raise ValueError("Arquivo incompatível ou incompleto")
    day = date.fromisoformat(s["date"])
    rows = []
    for p in data["players"]:
        if p["date"] != s["date"]:
            raise ValueError("Datas divergentes")
        bans = []
        for raw in p["suspensions"]:
            b = raw.copy()
            for k in ("start", "calculated_end"):
                if b[k]:
                    b[k] = date.fromisoformat(b[k])
            bans.append(Suspension(**b))
        shot = PlayerSuspensionSnapshot(p["player_id"], p["name"], p["role"], day,
                                        p["injury_count"], tuple(bans))
        for d in PlayerDisciplineAvailability.from_snapshot(shot).decisions:
            b = d.ban
            rows.append(dict(id=shot.player_id, name=shot.name, state=d.state, active=d.active,
                             scope=b.scope_code, rule=b.raw_8, start=b.start, end=b.calculated_end,
                             matches=b.matches, served=b.served, remaining=b.remaining,
                             teams=[t["team_id"] for t in p["teams"]]))
    if len(rows) != s["records"]:
        raise ValueError("Contagem divergente")
    return dict(date=s["date"], attempted=s["attempted"], states=Counter(r["state"] for r in rows),
                controls=[r for r in rows if r["id"] in CONTROLS], rows=rows)


def league(mem, index, tid):
    team, = index.search(tid, "equipe")
    p = word(mem, team.ptr+84)
    if _team(mem, index, team.ptr)[1] != tid or team.league != p:
        raise LoadError("Equipe mudou")
    if not p:
        return dict(kind="sem_liga")
    hits = index.resolve(p, "liga")
    if len(hits) != 1:
        return dict(kind="sem_indice")
    e, = hits
    if word(mem, index.snapshot.leagues_vector+4*e.slot) != p or word(mem, p+20) != e.id:
        raise LoadError("Liga mudou")
    vt = _ptr(word(mem, p), 0x2fc)
    result = dict(id=e.id, name=e.name, tag=hex(vt), kind="desconhecido")
    if vt == 0x1598194 and word(mem, vt+104) == 0xA1C3C0:
        result.update(kind="COMP", gate=False)
    elif all(word(mem, vt+k) == v for k, v in METHODS.items()):
        value, = unpack("<h", exact(mem, p+240, 2))
        result.update(kind="perfil_ACTUAL_COMP", field240=value, gate=value != -3)
    return result


def live(source, snap, report):
    if snap.build.name != BUILD or str(read_game_date(source, BUILD)) != report["date"]:
        raise LoadError("Exige mesma data e build 52395")
    index = build_index(source, snap)
    mem = CaptureReads(source)
    leagues = {}
    for row in report["rows"]:
        if row["end"] or row["id"] in CONTROLS:
            for tid in row["teams"]:
                if tid not in leagues:
                    leagues[tid] = league(mem, index, tid)
    mem.verify()
    snap.validate(source)
    if str(read_game_date(source, BUILD)) != report["date"]:
        raise LoadError("Data mudou")
    return leagues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    reports = [audit(json.loads(p.read_text(encoding="utf-8-sig"))) for p in args.archives]
    if args.live:
        from src.fm2008.windows import game
        with game() as (src, version, private):
            reports[-1]["leagues"] = live(src, load(src, version, private, include_nations=True), reports[-1])
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(reports, out, default=str, ensure_ascii=False, indent=2)
    for report in reports:
        del report["rows"]
    print(json.dumps(reports, default=str, ensure_ascii=False, indent=2))
