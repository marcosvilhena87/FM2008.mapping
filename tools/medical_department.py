"""Compara o departamento atual com episódios exportados. Somente leitura."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path

from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, PlayerInjurySnapshot
from src.fm2008.loader import LoadError, word, exact, load
from src.fm2008.medical_department import read_department
from src.fm2008.player import Player
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.injury_modifiers import compatible
from tools.injury_selection import audit


def current_club(source, index, key, rows):
    mem = CaptureReads(source)
    snapshot = PlayerInjurySnapshot.from_id(mem, index, key)

    def signature(row):
        return (row["type_key"], str(row["start"]), row["duration_days"],
                row["first_days"], row["mode_23"], tuple(row["raw_20_24"]),
                tuple(map(tuple, row["type_ranges"])))

    if Counter(signature(r) for r in rows) != Counter(signature(asdict(i)) for i in snapshot.injuries):
        raise LoadError("Episódio mudou")
    e = Player._identify(index, key)
    person = e.ptr if e.kind == "comissao" else e.ptr + 236
    team = word(mem, person + 112)
    club_id = None
    if team:
        teams = index.resolve(team, "equipe")
        if len(teams) != 1 or word(mem, team+20) != teams[0].id:
            raise LoadError("Equipe de Person+112 sem confirmação")
        if not exact(mem, team+64, 1)[0]:
            owner = word(mem, team+56)
            clubs = index.resolve(owner, "clube")
            if teams[0].owner != owner or len(clubs) != 1:
                raise LoadError("Clube de Team+56 sem confirmação")
            club_id = clubs[0].id
    mem.verify()
    return club_id


def describe(d):
    best = d.candidate
    return dict(**asdict(d), initial_skill=d.initial_skill,
                candidate=best.staff_id if best else None,
                score=best.score if best else None)


def report(source, index, data):
    audit(data)
    day = read_game_date(source, BUILD)
    if not day or str(day) != data["summary"]["date"] or index.snapshot.build.name != BUILD:
        raise LoadError("Data ou build diferente do arquivo")
    departments, failures, cases, counts = {}, {}, [], Counter()
    for player in data["players"]:
        key, rows = player["player_id"], player["injuries"]
        if not rows:
            continue
        club = None
        try:
            club = current_club(source, index, key, rows)
            if club is not None and club not in departments and club not in failures:
                try:
                    departments[club] = read_department(source, index, club)
                except (LoadError, OSError, UnicodeError) as exc:
                    failures[club] = str(exc)
            if club in failures:
                raise LoadError(failures[club])
        except (LoadError, OSError, UnicodeError) as exc:
            counts["erro"] += len(rows)
            cases.append(dict(player_id=key, club=club, error=str(exc)))
            continue
        best = departments[club].candidate if club is not None else None
        for r in rows:
            fits = compatible(r)
            if fits is None:
                state = "fora_do_recalculo"
            elif club is None:
                state = "sem_clube"
            elif not best:
                state = "sem_candidato_local"
            else:
                state = "compativel" if best.factor in fits else "divergente"
            counts[state] += 1
            cases.append(dict(player_id=key, type_key=r["type_key"], club=club, state=state))
    if day != read_game_date(source, BUILD):
        raise LoadError("Data mudou")
    members = {m.staff_id: m for d in departments.values() for t in d.teams for m in t.members if m}
    return dict(summary=dict(date=str(day), records=sum(counts.values()), outcomes=counts,
                             clubs=len(departments), failed_clubs=len(failures), staff=len(members),
                             rounding_differences=sum(m.physio_editor != m.physio_native
                                                      for m in members.values())),
                departments=[describe(d) for d in departments.values()],
                failures=failures, cases=cases)


def verify(image):
    from struct import unpack_from
    from tools.injury_rtti import inspect_image
    result = inspect_image(image)
    def u(addr):
        return unpack_from("<I", image, addr - 0x400000)[0]

    descriptor = u(u(0x121AE44 - 4) + 12)
    start = descriptor + 8 - 0x400000
    name = image[start:start+100].split(b"\0")[0].decode("ascii")
    if "ARRAY@PAVNON_PLAYER" not in name or u(0x121AE44+44) != 0x50E1A0:
        raise ValueError("Vetor NonPlayer divergente")
    calls = {0xC62E47: 0xD06A70, 0xC62E56: 0xD06A70, 0x7CD9F5: 0xC62DE0,
             0x7D29B6: 0xC62DE0, 0x7CDA2D: 0x6588D0, 0x6581CB: 0x7CED90,
             0x65820F: 0x7D2BD0, 0x65828F: 0x7D16E0, 0x65824E: 0x7D15D0}
    for site, target in calls.items():
        op, delta = unpack_from("<Bi", image, site - 0x400000)
        if op != 0xE8 or site + 5 + delta != target:
            raise ValueError(f"Chamada divergente em {site:#x}")
    return dict(sha256=result["sha256"], array=name, calls=len(calls))


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--exe", type=Path)
    group.add_argument("--archive", type=Path)
    group.add_argument("--club", type=int)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.exe:
        print(json.dumps(verify(args.exe.read_bytes()), indent=2))
        return
    from src.fm2008.windows import game
    with game() as (source, version, private):
        snapshot = load(source, version, private, include_nations=True)
        if snapshot.build.name != BUILD:
            raise LoadError("Requer a build 52395")
        index = build_index(source, snapshot)
        if args.archive:
            result = report(source, index, json.loads(args.archive.read_text(encoding="utf-8-sig")))
        else:
            result = describe(read_department(source, index, args.club))
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
    if args.archive:
        result = dict(summary=result["summary"], examples=result["departments"][:2],
                      errors=[c for c in result["cases"] if "error" in c][:3])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
