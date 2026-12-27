"""52395. Auditoria offline e amostragem limitada do substituto em leitura."""
import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
from struct import unpack_from
from time import monotonic, sleep

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, load, word, exact
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.medical_context import link, style
from tools.medical_fallback import BUILD, SLOT, STYLE, global_staff, inspect, secondary


def tables(image):
    inspect(image)
    out = {}
    for name, addr, target in (("TEAM_CONTAINER", 0x159A804, 0xC6FCA0),
                               ("CLUB", 0x15996C4, 0xC62410),
                               ("LEAGUE_BODY_CLUB", 0x15EB544, 0xC62410),
                               ("NATION", 0x15AA73C, 0xCA7F10)):
        def u(va):
            return unpack_from("<I", image, va-0x400000)[0]
        start = u(u(addr-4)+12)+8-0x400000
        if not image.startswith(f".?AV{name}@@\0".encode(), start) or u(addr+116) != target:
            raise ValueError(name)
        out[name] = hex(target)
    return out


def audit_context(data, repeats=5000):
    rows = [r for r in data["rows"] if not r["best"]]
    g = data["global"]
    if (len(rows) != data["counts"]["sem_candidato_local"] or
            len({r["player_id"] for r in rows}) != len(rows)):
        raise ValueError("Coleta incompleta ou duplicada")
    factors = []
    for r in rows:
        m = r["club_model"]
        f = secondary(m["rep"], g["raw"])["factor"]
        if f != m["factor"]:
            raise ValueError("Modelo de clube alterado")
        factors.append(f)
    missing = [i for i, r in enumerate(rows) if g["factor"] not in r["factors"]
               and factors[i] not in r["factors"]]
    peers = {i: [j for j, r in enumerate(rows) if r["club"] != rows[i]["club"]
                 and factors[j] in rows[i]["factors"]] for i in missing}
    dates = [r["start"] for r in rows]

    def hits(days):
        return sum(any(days[i] == days[j] for j in js) for i, js in peers.items())

    observed = hits(dates)
    rng = Random(52395)
    counts = []
    for _ in range(repeats):
        rng.shuffle(dates)
        counts.append(hits(dates))
    counts.sort()
    return dict(missing=len(missing), external_any_date=sum(map(bool, peers.values())),
                same_day=observed, permutations=repeats, mean=sum(counts)/repeats,
                central_95=[counts[int(p*repeats)] for p in (.025, .975)],
                at_least_observed=sum(n >= observed for n in counts),
                local=[dict(id=r["player_id"], feasible_global=any(
                    55 <= f <= 95 for f in r["factors"]),
                    alternatives=[m["staff_id"] for m in r["alternatives"]])
                       for r in data["rows"] if r["best"]])


def sample(source, index):
    mem = CaptureReads(source)
    day = read_game_date(mem, BUILD)
    if day is None:
        raise LoadError("Data indisponível")
    g = global_staff(mem, index)
    p = word(mem, SLOT)
    if word(mem, p+48):
        raise LoadError("Ajuste de Person")
    state = dict(date=str(day), ca=g["ca"], pa=g["pa"], raw=g["raw"],
                 factor=g["factor"], reps=g["reputations"], signature=g["secondary_signature"])
    for key, offset, kind in (("nation", 80, "nacao"), ("selection", 96, "equipe"),
                              ("team", 112, "equipe")):
        ptr = word(mem, p+52+offset)
        row = state[key] = link(mem, index, ptr, kind)
        if row["state"] == "indexado" and key == "nation":
            attrs = exact(mem, word(mem, p+44)+28, 40)
            row["style_match"] = style(exact(mem, ptr+156, 13)) == tuple(attrs[i] for i in STYLE)
    mem.verify()
    return state


def watch(source, index, seconds, interval, stream):
    start = monotonic()
    last = None
    totals = Counter()
    print("Monitor ativo. Não recarregue a partida.", flush=True)
    while monotonic()-start < seconds:
        t = monotonic()
        try:
            row = sample(source, index)
        except (LoadError, OSError):
            totals["rejected"] += 1
            row = {"state": "leitura_indisponivel"}
        else:
            totals["accepted"] += 1
        if row != last:
            stream.write(json.dumps(dict(ms=round((t-start)*1000), **row))+"\n")
            stream.flush()
            totals["events"] += 1
            last = row
        sleep(max(0, interval-(monotonic()-t)))
    return dict(totals)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--exe", type=Path)
    group.add_argument("--context", type=Path)
    group.add_argument("--save", type=Path)
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--ms", type=int, default=100)
    args = parser.parse_args()
    if args.exe:
        result = tables(args.exe.read_bytes())
    elif args.context:
        result = audit_context(json.loads(args.context.read_text(encoding="utf-8-sig")))
    else:
        if not 1 <= args.seconds <= 600 or not 50 <= args.ms <= 5000:
            parser.error("Duração 1..600 s, intervalo 50..5000 ms")
        from src.fm2008.windows import game
        with game() as (source, version, private):
            snap = load(source, version, private, include_nations=True)
            if snap.build.name != BUILD:
                raise LoadError("Requer 52395")
            index = build_index(source, snap)
            sample(source, index)
            with args.save.open("x", encoding="utf-8") as stream:
                result = watch(source, index, args.seconds, args.ms/1000, stream)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
