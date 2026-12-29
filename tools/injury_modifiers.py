"""Auditoria de combinações possíveis ou leitura atual de IDs explícitos."""
import argparse
import json
from collections import Counter
from pathlib import Path

from src.fm2008.injury import BUILD, PlayerInjurySnapshot
from src.fm2008.injury_modifiers import coach_inputs, native_factor, player_inputs
from src.fm2008.loader import LoadError, load
from src.fm2008.player import PlayerSnapshot
from src.fm2008.player_capture import CaptureReads
from src.fm2008.staff import StaffSnapshot
from tools.injury_selection import audit, duration


def compatible(r):
    mode = r["mode_23"]
    if r["raw_20_24"][1] not in (1, 2) or r["raw_20_24"][4] or mode not in (1, 2, 4, 8):
        return None
    base, extra = r["type_ranges"][(1, 2, 4, 8).index(mode)]
    return [f for f in range(1, 100) if duration(base, extra, f, mode) ==
            (r["first_days"], r["duration_days"])]


def archive(data):
    audit(data)
    counts = Counter(native_factor(a, b) for a in range(201) for b in range(1, 21))
    pairs, factors, excluded = [], [], 0
    for p in data["players"]:
        for r in p["injuries"]:
            fits = compatible(r)
            if fits is None:
                excluded += 1
                continue
            pairs.append(sum(counts[f] for f in fits))
            factors.append(len(fits))
    return dict(checked=len(pairs), excluded=excluded, no_match=pairs.count(0),
                unique_pair=pairs.count(1), min_pairs=min(pairs, default=None),
                max_pairs=max(pairs, default=None), min_factors=min(factors, default=None),
                max_factors=max(factors, default=None))


def live(source, index, players, staff):
    if index.snapshot.build.name != BUILD:
        raise LoadError("Requer a build 52395")
    result = dict(players={}, staff={})
    for key in staff:
        s = StaffSnapshot.from_id(source, index, key)
        result["staff"][key] = coach_inputs(s.career)
    for key in players:
        mem = CaptureReads(source)
        p = PlayerSnapshot.from_id(mem, index, key)
        injuries = PlayerInjurySnapshot.from_id(mem, index, key)
        inputs = player_inputs(p)
        inputs["date"] = injuries.date.isoformat()
        inputs["ages_at_start_civil"] = [p.player.info.age_on(r.start, civil=True)
                                          for r in injuries.injuries]
        if p.coach is not None:
            inputs["career"] = coach_inputs(p.coach)
            if key in result["staff"] and inputs["career"] != result["staff"][key]:
                raise LoadError("Carreiras divergentes")
        mem.verify()
        result["players"][key] = inputs
    return result


def verify_tables(image):
    from struct import unpack_from
    from tools.injury_rtti import inspect_image
    digest = inspect_image(image)["sha256"]
    groups = (
        ((0x15AB414, 0x15EA0D4), {0x18: 0xCAE280, 0x168: 0xCBA2A0,
                                   0x19C: 0xCBA370, 0x1D0: 0xCAE480}),
        ((0x15E9FC4, 0x15B09CC, 0x15AE30C), {4: 0xCDB3C0, 0x18: 0xCE1AF0, 0x6C: 0xCDB510}),
        ((0x15AB12C,), {0x88: 0xCBA5B0, 0x2B0: 0x433B50}),
        ((0x15E9CDC,), {0x88: 0xCBA5B0, 0x2B0: 0xD2AA40}),
        ((0x15B06E4,), {0x88: 0xCBA5B0, 0x2B0: 0xCE5CB0}),
        ((0x15AE024,), {0x88: 0xCBA5B0, 0x2B0: 0xCDB770}),
    )
    checked = 0
    for tables, slots in groups:
        for table in tables:
            for offset, expected in slots.items():
                actual, = unpack_from("<I", image, table + offset - 0x400000)
                if actual != expected:
                    raise ValueError(f"Virtual divergente em {table:#x}+{offset:#x}")
                checked += 1
    return dict(sha256=digest, slots_checked=checked)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--players", nargs="+", type=int, default=[])
    parser.add_argument("--staff", nargs="+", type=int, default=[])
    args = parser.parse_args()
    if sum(map(bool, (args.exe, args.archive, args.players or args.staff))) != 1:
        parser.error("Use --exe, --archive ou informe IDs para leitura")
    if args.exe:
        result = verify_tables(args.exe.read_bytes())
    elif args.archive:
        result = archive(json.loads(args.archive.read_text(encoding="utf-8-sig")))
    else:
        from src.fm2008.windows import game
        from src.fm2008.entities import build_index
        with game() as (source, version, private):
            result = live(source, build_index(source, load(source, version, private,
                                                          include_nations=True)),
                          args.players, args.staff)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
