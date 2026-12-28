"""Cruza o arquivo de suspensões com Nation e proprietários atuais das equipes."""
import argparse
from collections import Counter
import json
from pathlib import Path
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, _ptr, _team
from src.fm2008.loader import load, word, exact, LoadError
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.squad import _vector


def nation(mem, index, slot):
    table = _ptr(word(mem, 0x1B1ECD0+48), 28)
    main = _ptr(word(mem, table+4), 12)
    split, count = word(mem, table+24), word(mem, main+8)
    if not 0 <= split <= count <= 4096 or not 0 <= slot < count:
        raise LoadError("Limites do catálogo de nações divergentes")
    arr = table+16 if slot < split else main
    vector = _ptr(word(mem, arr+4), 4*count)
    ptr = _ptr(word(mem, vector+4*slot), 28)
    hits = index.resolve(ptr, "nacao")
    if len(hits) != 1 or word(mem, ptr+24) != slot or word(mem, ptr+20) != hits[0].id:
        raise LoadError("Nation não confirmada")
    return dict(id=hits[0].id, name=hits[0].name)


def owner(mem, index, team_id, player_base=None):
    hits = index.search(team_id, "equipe")
    if len(hits) != 1 or _team(mem, index, hits[0].ptr)[0] != "indexado":
        raise LoadError("Team não confirmada")
    team = hits[0]
    if player_base is not None:
        count = exact(mem, team.ptr+184, 1)[0]
        if not count or player_base not in _vector(mem, word(mem, team.ptr+180), count):
            raise LoadError("Vínculo atual mudou")
    return team.role, word(mem, team.owner+20)


def report(source, index, archive):
    s = archive["summary"]
    snap = index.snapshot
    if (snap.build.name != BUILD or s["build"] != BUILD or s["errors"] or s["team_errors"]
            or str(read_game_date(source, BUILD)) != s["date"]):
        raise LoadError("Exige a mesma data, build e coleta sem erros")
    snap.validate(source)
    countries, checks, issues = {}, [], []
    for row in archive["players"]:
        for ban in row["suspensions"]:
            slot = ban["scope_index"]
            if ban["scope_code"] in (5, 6, 10) and slot >= 0 and slot not in countries:
                mem = CaptureReads(source)
                try:
                    item = nation(mem, index, slot)
                    mem.verify()
                    countries[slot] = item
                except (OSError, LoadError) as exc:
                    countries[slot] = None
                    issues.append(dict(slot=slot, error=str(exc)))
            f = ban["fixture"]
            if not f:
                continue
            mem = CaptureReads(source)
            try:
                base = word(mem, snap.players_vector+4*row["player_slot"])
                person = word(mem, snap.persons_vector+4*row["person_slot"])
                if (person != base+(292 if row["role"] == "jogador-tecnico" else 236)
                        or word(mem, person+20) != row["player_id"]):
                    raise LoadError("Jogador mudou")
                current = {t["team_id"]: owner(mem, index, t["team_id"], base) for t in row["teams"]}
                sides = {i: f["side_"+str(i)][1] for i in (52, 56)}
                if not all(sides.values()):
                    raise LoadError("Partida sem equipes indexadas")
                owners = {i: owner(mem, index, t) for i, t in sides.items()}
                mem.verify()
                checks.append(dict(id=row["player_id"], owners=owners,
                                   team=[i for i, t in sides.items() if t in current],
                                   owner=[i for i, o in owners.items() if o in current.values()]))
            except (OSError, LoadError) as exc:
                issues.append(dict(id=row["player_id"], error=str(exc)))
    snap.validate(source)
    if str(read_game_date(source, BUILD)) != s["date"]:
        raise LoadError("Data mudou")
    return dict(nations=countries, checked=len(checks), errors=issues,
                matches=dict(Counter(str(c["team"])+" / "+str(c["owner"]) for c in checks)),
                cases=checks)


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    args = parser.parse_args()
    archive = json.loads(args.archive.read_text(encoding="utf-8-sig"))
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        result = report(source, build_index(source, snap), archive)
    with args.save.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
    result.pop("cases")
    print(json.dumps(result, indent=2, ensure_ascii=False))
