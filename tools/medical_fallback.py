"""Auditoria somente leitura do substituto médico da build 52395."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from struct import unpack, unpack_from

from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.injury_modifiers import native_factor, native_skill
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.medical_department import _member, read_department
from src.fm2008.player import Player
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.staff import StaffSnapshot
from tools.injury_modifiers import compatible
from tools.injury_selection import audit
from tools.medical_department import current_club, describe, verify

SLOT = 0x1B1ECD0 + 0x13C
DEFAULT = native_factor(80, native_skill(50))


def inspect(image):
    result = verify(image)

    def u(va):
        return unpack_from("<I", image, va - 0x400000)[0]

    for table, offset, name in [(0x15B09CC, 0, "ACTUAL_NON_PLAYER"),
                                (0x15B06E4, 52, "ACTUAL_NON_PLAYER"),
                                (0x1510144, 0, "NON_PLAYING_DATA")]:
        col = u(table-4)
        pos = u(col+12)+8-0x400000
        if u(col+4) != offset or not image.startswith(f".?AV{name}@@\0".encode(), pos):
            raise ValueError("RTTI divergente")
    for va, value in [(0xCE4821, "66c7460e5000"), (0xCE4827, "66c74610c800"),
                      (0xCE4867, "b928000000b232"), (0xC62E89, "a10ceeb101")]:
        if not image.startswith(bytes.fromhex(value), va-0x400000):
            raise ValueError(hex(va))
    return dict(sha256=result["sha256"], native_class="ACTUAL_NON_PLAYER",
                data="NON_PLAYING_DATA", ca=80, pa=200, raw=50, factor=DEFAULT)


def pointer(p, size):
    if p < 65536 or p % 4 or p + size > 2**32:
        raise LoadError("Ponteiro inválido")
    return p


def global_staff(mem, index):
    if index.snapshot.build.name != BUILD:
        raise LoadError("Build incompatível")
    p = pointer(word(mem, SLOT), 316)
    if (word(mem, p), word(mem, p+4), word(mem, p+52)) != (0x15B09CC, 0x15B0ADC, 0x15B06E4):
        raise LoadError("Assinatura global divergente")
    q = pointer(word(mem, p+44), 68)
    if word(mem, q) != 0x1510144:
        raise LoadError("NON_PLAYING_DATA divergente")
    ca, pa = unpack("<hh", exact(mem, p+14, 4))
    attrs = exact(mem, q+28, 40)
    skill = native_skill(attrs[32])
    if not 0 <= ca <= 200:
        raise LoadError("CA inválida")
    hits = index.resolve(p+52, "comissao")
    return dict(ca=ca, pa=pa, raw=attrs[32], skill=skill, factor=native_factor(ca, skill),
                all_50=attrs == bytes([50])*40, staff_hits=len(hits),
                staff_id=_member(mem, index, p).staff_id if hits else None)


def alternate(mem, index, key, global_data):
    e = Player._identify(index, key)
    person = e.ptr if e.kind == "comissao" else e.ptr+236
    team = word(mem, person+96)
    if not team:
        return dict(state="sem_vinculo")
    hits = index.resolve(team, "equipe")
    if len(hits) != 1 or word(mem, team+20) != hits[0].id:
        return dict(state="equipe_nao_confirmada")
    if word(mem, team+164) != 0x121AE44:
        raise LoadError("Lista alternativa inválida")
    n = exact(mem, team+172, 1)[0]
    if n > 127:
        raise LoadError("Contagem inválida")
    ptr = word(mem, pointer(word(mem, team+168), n*4)) if n else 0
    if ptr and ptr == word(mem, SLOT):
        return dict(state="global", team=hits[0].id, factor=global_data["factor"])
    first = _member(mem, index, ptr)
    return dict(state="primeiro" if first else "sem_primeiro", team=hits[0].id,
                member=asdict(first) if first else None, factor=first.factor if first else None)


def compare(data, dep):
    audit(data)
    players = {p["player_id"]: p for p in data["players"] if p["injuries"]}
    clubs = {d["club_id"]: d for d in dep["departments"]}
    cases = dep["cases"]
    if (data["summary"]["date"] != dep["summary"]["date"] or dep["summary"]["failed_clubs"]
            or len(clubs) != len(dep["departments"]) or len(cases) != len(players)
            or len(cases) != data["summary"]["records"] or len(cases) != dep["summary"]["records"]
            or set(players) != {c["player_id"] for c in cases}):
        raise ValueError("Arquivos incompatíveis ou episódios repetidos")
    rows, counts, coverage = [], Counter(), Counter()
    for c in cases:
        p = players[c["player_id"]]
        r, = p["injuries"]
        fs = compatible(r)
        d = clubs[c["club"]] if c["club"] is not None else {"teams": []}
        members = [m for t in d["teams"] for m in t["members"] if m]
        for m in members:
            if m["factor"] != native_factor(m["ca"], native_skill(m["physio_raw"])):
                raise ValueError("Fator inconsistente")
        best = min(members, key=lambda m: m["factor"], default=None)
        state = ("fora_do_recalculo" if fs is None else "sem_candidato_local" if not best
                 else "compativel" if best["factor"] in fs else "divergente")
        if (state != c["state"] or r["type_key"] != c["type_key"]
                or d.get("candidate") != (best and best["staff_id"])):
            raise ValueError("Classificação divergente")
        counts[state] += 1
        if state not in ("divergente", "sem_candidato_local"):
            continue
        if not best:
            coverage.update(fs)
        rows.append(dict(**c, start=r["start"], mode=r["mode_23"], factors=fs,
                         default_match=DEFAULT in fs, best=best,
                         alternatives=[m for m in members if m["factor"] in fs]))
    return dict(counts=counts, default_factor=DEFAULT, default_matches=coverage[DEFAULT],
                coverage=coverage, rows=rows)


def live(source, index, data, dep, result):
    mem = CaptureReads(source)
    if str(read_game_date(mem, BUILD)) != dep["summary"]["date"]:
        raise LoadError("Data divergente")
    g = result["global"] = global_staff(mem, index)
    players = {p["player_id"]: p for p in data["players"]}
    clubs = {d["club_id"]: d for d in dep["departments"]}
    seen, contracts, states = set(), {}, Counter()
    for row in result["rows"]:
        key, club = row["player_id"], row["club"]
        if current_club(mem, index, key, players[key]["injuries"]) != club:
            raise LoadError("Clube mudou")
        if club is not None and club not in seen:
            d = read_department(mem, index, club)
            if json.loads(json.dumps(describe(d))) != clubs[club]:
                raise LoadError("Departamento mudou")
            seen.add(club)
        if row["best"]:
            for t in clubs[club]["teams"]:
                for m in t["members"]:
                    if m:
                        sid = m["staff_id"]
                        c = StaffSnapshot.from_id(mem, index, sid).contract
                        contracts[sid] = [m["name"], str(c.start), str(c.end)] if c else None
        try:
            a = alternate(mem, index, key, g)
        except LoadError as exc:
            a = dict(state="erro", reason=str(exc))
        row["alternate"] = a
        states[a["state"]] += 1
        if a.get("factor") is not None:
            a["compatible"] = a["factor"] in row["factors"]
    mem.verify()
    result.update(contracts=contracts, alternate_states=states,
                  live_matches=result["coverage"][g["factor"]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--departments", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.exe:
        print(json.dumps(inspect(args.exe.read_bytes()), indent=2))
        return
    if not args.archive or not args.departments:
        parser.error("Informe --archive e --departments")
    data, dep = [json.loads(p.read_text(encoding="utf-8-sig"))
                 for p in (args.archive, args.departments)]
    result = compare(data, dep)
    if args.live:
        from src.fm2008.windows import game
        with game() as (source, version, private):
            snapshot = load(source, version, private, include_nations=True)
            if snapshot.build.name != BUILD:
                raise LoadError("Requer 52395")
            live(source, build_index(source, snapshot), data, dep, result)
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
    result.pop("coverage")
    result["divergent_ids"] = [r["player_id"] for r in result.pop("rows") if r["best"]]
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
