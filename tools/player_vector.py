"""Captura somente leitura de Player, Person e vínculos de elenco."""
import argparse
import json
from pathlib import Path
from struct import pack

from src.fm2008.loader import exact, load, LoadError, word, player_capacity
from src.fm2008.entities import build_index, PROFILES
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.squad import _vector


def delta(old, new):
    if old["build"] != new["build"]:
        raise LoadError("Builds distintas")
    def slots(data):
        ids = data["ids"]
        if len(ids) != data["count"] or len(set(ids)) != len(ids) or not all(ids):
            raise LoadError("IDs inconsistentes")
        return {key: i for i, key in enumerate(ids)}
    a, b = slots(old), slots(new)
    return dict(entered=sorted(b.keys()-a.keys()), left=sorted(a.keys()-b.keys()),
                moved=sum(a[k] != b[k] for k in a.keys() & b.keys()),
                previous_capacity=old["capacity"])


def capture(source, version, private, target):
    s = load(source, version, private)
    mem = CaptureReads(source)
    capacity = player_capacity(mem, s)
    day = read_game_date(mem, s.build.name)
    idx = build_index(source, s)
    if idx.issues or idx.unmapped_players:
        raise LoadError("Índice parcial")
    ids, persons = [], {}
    for slot, ptr in enumerate(s.persons):
        if ptr:
            persons[ptr] = slot if ptr not in persons else None
    selected = None
    for i, p in enumerate(s.players):
        link = idx.hybrid_players.get(p)
        e = link.staff if link else idx.at("jogador", i)
        ref = p + (292 if link else 236)
        j = persons.get(ref)
        if (not p or not e or not e.id or j is None or word(mem, ref+20) != e.id
                or word(mem, ref+24) != j):
            raise LoadError(f"Vínculo Person inconsistente no Player {i}")
        ids.append(e.id)
        if e.id == target:
            selected = dict(id=e.id, name=e.name, role=e.role, player_slot=i,
                            person_slot=j, tag=hex(word(mem, p)), teams=[])
            base = p
    if len(set(ids)) != len(ids):
        raise LoadError("IDs Player repetidos")
    checked = 0
    if selected:
        for t in idx.entities:
            if t.kind != "equipe":
                continue
            checked += 1
            tag = PROFILES[s.build.name][0 if t.role == "clube" else 1]
            if (word(mem, t.ptr) != tag or word(mem, t.ptr+20) != t.id
                    or word(mem, t.ptr+56) != t.owner):
                raise LoadError("Identidade Team mudou")
            n = exact(mem, t.ptr+184, 1)[0]
            roster = _vector(mem, word(mem, t.ptr+180), n) if n else ()
            if base in roster:
                selected["teams"].append(dict(id=t.id, name=t.name, kind=t.role,
                    owner=word(mem, t.owner+20), team_type=exact(mem, t.ptr+60, 1)[0],
                    slots=[i for i, ptr in enumerate(roster) if ptr == base]))
    for name in ("players", "persons", "teams"):
        values = getattr(s, name)
        if exact(mem, getattr(s, name+"_vector"), len(values)*4) != pack(f"<{len(values)}I", *values):
            raise LoadError("Vetor alterado: "+name)
    mem.verify()
    s.validate(source)
    return dict(build=s.build.name, date=day.isoformat() if day else None,
                count=len(ids), capacity=capacity, person_links=len(ids),
                teams_checked=checked, tail=ids[-1], target=target, player=selected, ids=ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=int, default=2000001614)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--against", type=Path)
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        data = capture(mem, version, private, args.player)
    if args.against:
        data["delta"] = delta(json.loads(args.against.read_text(encoding="utf-8-sig")), data)
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False)
    data.pop("ids")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
