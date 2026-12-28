"""Compara RECOVERY com a lista atual de lesões e o arquivo da mesma data."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
from struct import unpack_from

from src.fm2008 import PlayerInjurySnapshot, RecoverySnapshot
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.loader import LoadError, load, word
from src.fm2008.player import Player
from src.fm2008.player_capture import CaptureReads
from tools.injury_rtti import inspect_image


def verify(image):
    inspect_image(image)

    def u(addr):
        return unpack_from("<I", image, addr-0x400000)[0]

    names = []
    for table in (0x15329A0, 0x152E8AC, 0x15328B8, 0x15E9848):
        start = u(u(table-4)+12)+8-0x400000
        names.append(image[start:start+100].split(b"\0")[0].decode("ascii"))
    calls = {0x11FE8A5: 0x7D5F50, 0x7D605A: 0x7D2240, 0x7CE348: 0xF49020,
             0x7CE38E: 0xF49020, 0x7D273B: 0x7D1840, 0x7D1904: 0xCAED10,
             0xCAED28: 0xD207E0, 0x529843: 0xC89340, 0x529857: 0xF56250}
    for va, target in calls.items():
        op, delta = unpack_from("<Bi", image, va-0x400000)
        if op != 232 or va+5+delta != target:
            raise ValueError(hex(va))
    if (u(0x15E9848+12), u(0x15E9848+52), u(0x129ACC4)) != (0x9226D0, 0xF4E8F0, 0x529840):
        raise ValueError("Despacho divergente")
    return dict(rtti=names, calls=len(calls))


def report(source, index, archive):
    meta = archive["summary"]
    if meta["build"] != BUILD or meta["errors"] or archive["errors"]:
        raise LoadError("Arquivo incompatível ou incompleto")
    mem = CaptureReads(source)
    shot = RecoverySnapshot.read(mem, index)
    if str(shot.game_date) != meta["date"]:
        raise LoadError("Data do arquivo divergente")
    by_key = defaultdict(list)
    queues, due = Counter(), Counter()
    for entry in shot.entries:
        by_key[entry.person_slot, entry.injury_index].append(entry)
        queues[entry.queue] += 1
        if entry.deadline <= shot.manager_date:
            due[entry.queue] += 1
    rows, seen = [], set()
    for player in archive["players"]:
        key = player["player_id"]
        if key in seen:
            raise LoadError("Jogador duplicado")
        seen.add(key)
        entity = Player._identify(index, key)
        person = entity.ptr if entity.kind == "comissao" else entity.ptr+236
        slot = word(mem, person+24)
        snap = index.snapshot
        if not (snap.persons_vector and 0 <= slot < len(snap.persons) and snap.persons[slot] == person
                and word(mem, snap.persons_vector+4*slot) == person and word(mem, person+20) == key):
            raise LoadError(f"Person não confirmado para {key}")
        current = PlayerInjurySnapshot.from_id(mem, index, key)
        if current.date != shot.game_date or len(current.injuries) != len(player["injuries"]):
            raise LoadError(f"Lista alterada para {key}")
        for i, item in enumerate(current.injuries):
            old = player["injuries"][i]
            if (item.type_key, str(item.start), item.first_days, item.duration_days) != (
                    old["type_key"], old["start"], old["first_days"], old["duration_days"]):
                raise LoadError(f"Episódio alterado para {key}")
            hits = by_key[slot, i]
            if item.injury_index != i:
                state = "indice_divergente"
            elif not hits:
                state = "ausente"
            elif len(hits) != 1:
                state = "ambiguo"
            elif (hits[0].first_date, hits[0].projected_end) != (item.first_date, item.projected_end):
                state = "datas_divergentes"
            else:
                state = hits[0].queue
            rows.append(dict(id=key, type_key=item.type_key, slot=slot, position=i,
                             calendar=item.calendar_state, state=state,
                             entries=[asdict(e) for e in hits]))
    if len(rows) != meta["records"]:
        raise LoadError("Contagem do arquivo divergente")
    mem.verify()
    return dict(summary=dict(game_date=shot.game_date, manager_date=shot.manager_date,
                             queues=queues, due=due, checked=len(rows),
                             states=Counter(r["state"] for r in rows),
                             zero=Counter(r["state"] for r in rows if r["calendar"]=="no_prazo_final")),
                rows=rows)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--archive", type=Path)
    group.add_argument("--exe", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.exe:
        print(json.dumps(verify(args.exe.read_bytes()), indent=2))
        return
    from src.fm2008.windows import game
    data = json.loads(args.archive.read_text(encoding="utf-8-sig"))
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        if snap.build.name != BUILD:
            raise LoadError("Requer 52395")
        result = report(source, build_index(source, snap), data)
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, default=str, indent=2)
    print(json.dumps(result["summary"], default=str, indent=2))


if __name__ == "__main__":
    main()
