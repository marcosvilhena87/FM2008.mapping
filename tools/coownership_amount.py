"""Auditoria somente leitura de FULL_CONTRACT+64 na 52395."""
import argparse
from datetime import date
from collections import Counter
import json
from pathlib import Path
from struct import unpack

from src.fm2008.entities import build_index
from src.fm2008.loader import exact, word, load, LoadError
from src.fm2008.player_capture import CaptureReads
from src.fm2008.squad import _teams
from tools.coownership_types import check


def reset_candidate(wage, code, age, status):
    """Pré-condição de C7978F com Player e clube presentes."""
    return age >= 17 and wage < 110 and (code == 1 or (code == 5 and status == 1))


def components(rep, days, salary, world, role):
    """Componentes independentes. Não substitui o cálculo do jogo."""
    divisor = 25 if rep < 1500 else 20 if rep < 3000 else 15 if rep < 4750 else 10
    weeks = 52 if rep < 7250 else days // 7 if days is not None and days > 0 else None
    return dict(divisor=divisor, weeks=weeks,
                side_only_wage_scenario=None if weeks is None else
                salary * weeks * (0.1 + world * 0.00001),
                same_club_role_percent={1:110, 2:85, 3:75, 4:35}.get(role, 25))


def join(rows, previous):
    def key(r):
        return r["player_id"], r["club_id"], r["index"], r["end"]
    table = {key(r): r for r in previous}
    if len(table) != len(previous) or len(rows) != len(table) or set(map(key, rows)) != table.keys():
        raise ValueError("Pares ou datas divergentes")
    for r in rows:
        old = table[key(r)]
        if any(old[f] != r[f] for f in ("wage", "type58", "raw59_60")):
            raise ValueError(f"Contrato alterado em {key(r)}")


def audit(source, index, archive, previous):
    mem = CaptureReads(source)
    report = check(mem, index, archive)
    rows = report["rows"]
    join(rows, previous["rows"])
    if previous["rule"] != report["rule"]:
        raise ValueError("Regra nacional divergente")
    pairs = Counter()
    for n, case in enumerate(archive["cases"]):
        slot = case["person_slot"]
        if not 0 <= slot < len(index.snapshot.persons):
            raise LoadError("Slot Person inválido")
        person = index.snapshot.persons[slot]
        if person < 0x10000+236 or index.snapshot.persons.count(person) != 1:
            raise LoadError("Person inválida ou duplicada")
        player = person - 236
        if word(mem, player) != 0x15ab414 or word(mem, person+24) != case["person_key"]:
            raise LoadError("Player ou Person divergente")
        current, world, ca = unpack("<hhh", exact(mem, player+16, 6))
        link = word(mem, person+160)
        pair = rows[2*n:2*n+2]
        for row in pair:
            i = row["index"]
            p = word(mem, link+4*i)
            club = word(mem, p+8)
            if word(mem,p+4) != person or word(mem,club+20) != row["club_id"]:
                raise LoadError("Vínculo divergente")
            teams = _teams(mem,index,row["club_id"])
            rep = unpack("<h",exact(mem,teams[0].team.ptr+112,2))[0] if teams else 1500
            role = exact(mem,p+37,1)[0]
            status = exact(mem,club+234,1)[0]
            amount = unpack("<i",exact(mem,p+64,4))[0]
            start = case["contracts"][i]["start"]
            days = (date.fromisoformat(row["end"])-date.fromisoformat(start)).days if start and row["end"] else None
            row.update(raw64=amount, role37=role, club_status=status, team_rep=rep,
                       current_rep=current, world_rep=world, ca=ca, start=start, days=days,
                       roster_side=case.get("roster_contract_index")==i,
                       **components(rep, days, row["wage"], world, role))
            if row["player_id"] == 43000106 and case["game_date"] == "2007-07-13" and (
                    i, row["club_id"]) in ((0,1129),(1,1176)):
                row["reset_scenario"] = reset_candidate(103, (5,1)[i], 18, status)
        pairs["iguais" if pair[0]["raw64"] == pair[1]["raw64"] else "distintos"] += 1
    mem.verify()
    index.snapshot.validate(source)
    report.update(pairs=pairs, zero=sum(r["raw64"]==0 for r in rows),
                  negative=sum(r["raw64"]<0 for r in rows),
                  carcuro=[r for r in rows if r["player_id"]==43000106])
    return report


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("types",type=Path)
    parser.add_argument("--save",required=True,type=Path)
    args = parser.parse_args()
    inputs = [json.loads(f.read_text(encoding="utf-8-sig")) for f in (args.archive,args.types)]
    with game() as (source,version,private):
        snap = load(source,version,private,include_nations=True)
        result = audit(source,build_index(source,snap),*inputs)
    with args.save.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
