"""Consulta offline e ao vivo de regras, equipes e candidatos FIXTURE da 52395."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import date, timedelta
import json
from pathlib import Path
from struct import unpack_from, pack

from src.fm2008 import PlayerDisciplineSnapshot
from src.fm2008.discipline import _array, read_rules
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, _ptr, _team
from src.fm2008.loader import exact, load, LoadError, word
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import decode_date, read_game_date
from src.fm2008.suspension import _day
from tools.competition_discipline import METHODS, flags

CONTROLS = (19050795, 316209)
PARENTS = (0x15F4D2C, 0x166839C)
CHILDREN = (0x1610AC4, 0x161117C)
FIXTURE = pack("<II", 0x152CFD0, 0x152CEA8)


def baseline(archive, catalog):
    s = archive["summary"]
    if (s["build"] != BUILD or s["date"] != catalog["date"] or catalog["errors"]
            or any(s[k] for k in ("errors", "index_issues", "team_errors", "unmapped"))):
        raise LoadError("Arquivos incompatíveis")
    links = catalog["teams"]
    if len(links) != catalog["team_links"]:
        raise LoadError("Vínculos incompletos")
    missing = [r for r in links if r["linked_league"] is None]
    controls = {}
    for pid in CONTROLS:
        p, = [x for x in archive["players"] if x["player_id"] == pid]
        b, = p["suspensions"]
        teams = sorted({x["team_id"] for x in p["teams"]} | {b["fixture"]["side_52"][1]})
        if set(teams) != {x["team"] for x in links if x["player"] == pid}:
            raise LoadError("Equipes de controle divergentes")
        controls[pid] = dict(name=p["name"], teams=teams, start=b["start"],
                             opponent=b["fixture"]["side_56"][1], remaining=b["remaining"])
    return dict(date=s["date"], unresolved=len(missing), targets=sorted({r["team"] for r in missing}),
                controls=controls)


def calendar_blocks(mem, p):
    tag, vec, count = unpack_from("<IIh", exact(mem, p+252, 10))
    if tag != 0x15A9D28 or not 0 <= count <= 512:
        raise LoadError("TEAM_FIXTURE_BLOCK divergente")
    if not count:
        return []
    buf = exact(mem, _ptr(vec, count*4), count*4)
    rows = []
    for ptr in unpack_from(f"<{count}I", buf):
        raw = exact(mem, _ptr(ptr, 20), 20)
        key, a, b = unpack_from("<hBB", raw, 16)
        rows.append(dict(start=_day(raw, 0), end=_day(raw, 8), key=key, raw18=a, raw19=b))
    return rows


def fixture(raw):
    if len(raw) < 64 or raw[:8] != FIXTURE:
        return None
    if any(unpack_from("<I", raw, off)[0] != tag for off, tag in
           ((24, 0x150B260), (36, 0x150B260), (56, 0x121A5BC))):
        return None
    ordinal, year = unpack_from("<hH", raw, 60)
    day = decode_date(year, ordinal)
    left, right = unpack_from("<I", raw, 28)[0], unpack_from("<I", raw, 40)[0]
    if not day or not left or not right or left == right:
        return None
    return day, unpack_from("<I", raw, 8)[0], left, right


def scan(source, mem, targets, teams, comps, start, end):
    stats, found = Counter(), Counter()
    for base, block in source.blocks():
        stats["bytes"] += len(block)
        i = block.find(FIXTURE[:4])
        while i >= 0:
            pos = base+i
            raw = block[i:i+64]
            i = block.find(FIXTURE[:4], i+4)
            if pos % 4:
                continue
            stats["markers"] += 1
            if len(raw) < 64:
                try:
                    raw = exact(source, pos, 64)
                except (LoadError, OSError):
                    stats["boundary_errors"] += 1
                    continue
            f = fixture(raw)
            if not f:
                continue
            stats["valid_layout"] += 1
            day, comp, left, right = f
            if not start <= day <= end or not targets.intersection((left, right)):
                continue
            if left not in teams or right not in teams:
                stats["unknown_side"] += 1
                continue
            if exact(mem, pos, 64) != raw:
                raise LoadError("FIXTURE mudou")
            for ptr in (left, right):
                if word(mem, ptr+20) != teams[ptr]:
                    raise LoadError("Participante mudou")
            found[day, comp, left, right] += 1
    rows = []
    for (day, comp, l, r), copies in sorted(found.items()):
        item = comps.get(comp, {})
        rows.append(dict(date=day, teams=[teams[l], teams[r]], competition=item.get("id"),
                         name=item.get("name"), rule=item.get("global_rule"),
                         scope6_type=item.get("scope6_type"), copies=copies))
    return dict(stats=stats, candidates=rows)


def catalog_rows(mem, index, brasil):
    root = _ptr(word(mem, 0x1B1FAB8), 0x608)
    mgr = _ptr(word(mem, root+0x604), 48)
    global_rules = _array(mem, mgr, 0x15FCF70)
    rows = {}
    snap = index.snapshot
    for e in index.entities:
        if e.kind != "liga" or e.ptr in rows:
            continue
        ptr = e.ptr
        if word(mem, snap.leagues_vector+4*e.slot) != ptr or word(mem, ptr+20) != e.id:
            raise LoadError("Catálogo mudou")
        tag = word(mem, ptr)
        row = rows[ptr] = dict(id=e.id, name=e.name, tag=hex(tag), state="unknown")
        if tag == 0x1598194:
            row["state"] = "COMP"
            continue
        if any(word(mem, _ptr(tag, 0x2FC)+k) != v for k, v in METHODS.items()):
            continue
        country = word(mem, ptr+100)
        nation = index.resolve(country, "nacao") if country else ()
        row.update(state="actual_other", nation=nation[0].id if len(nation) == 1 else None)
        if country != brasil:
            continue
        code = exact(mem, ptr+233, 1)[0]
        f = flags(code, True)
        local = exact(mem, ptr+176, 1)[0]
        ctx = word(mem, ptr+220)
        row.update(state="actual_brazil", local=local, code=code, global_rule=None,
                   scope6_type=f["v88"] or f["v90"])
        if not ctx or local >= 128:
            continue
        table = _ptr(word(mem, _ptr(ctx, 44)+40), 80)
        rules = _array(mem, table+68, 0x15F523C)
        if local < len(rules):
            p = rules[local]
            key = exact(mem, p, 1)[0]
            if key < len(global_rules) and global_rules[key] == p and word(mem, p+4) == ctx:
                row["global_rule"] = key
    return rows


def hierarchy(mem, comps):
    rows = []
    for ptr, c in comps.items():
        if int(c["tag"], 16) not in CHILDREN or c["state"] != "actual_brazil":
            continue
        parent = word(mem, ptr+576)
        p = comps.get(parent, {})
        ok = False
        if p and int(p["tag"], 16) in PARENTS:
            ok = _array(mem, parent+576, 0x15F4B44).count(ptr) == 1
        rows.append(dict(child=c["id"], parent=p.get("id"), reciprocal=ok))
    return rows


def competition_slot(mem, comps, slot):
    if slot < 0:
        return None
    table = _ptr(word(mem, 0x1B1ECD0+20), 28)
    main = _ptr(word(mem, table+4), 12)
    split, size = word(mem, table+24), word(mem, main+8)
    if not 0 <= split <= size <= 100000 or slot >= size:
        return None
    arr = table+16 if slot < split else main
    vec = _ptr(word(mem, arr+4), size*4)
    ptr = word(mem, vec+slot*4)
    if ptr in comps and word(mem, ptr+24) == slot:
        return comps[ptr]
    return None


def origins(mem, index, comps, archive, issues):
    from src.fm2008.suspension import TAGS
    rows = []
    for p in archive["players"]:
        if not any(b["fixture"] for b in p["suspensions"]):
            continue
        pid = p["player_id"]
        try:
            shot = PlayerDisciplineSnapshot.from_id(mem, index, pid)
            if len(shot.suspensions) != 1:
                raise LoadError("Quantidade de penas mudou")
            b, = shot.suspensions
            if json.loads(json.dumps(asdict(b), default=str)) != p["suspensions"][0]:
                raise LoadError("Pena mudou")
            e, = index.search(pid, "jogador")
            block = _ptr(word(mem, e.ptr+48), 49)
            vec = _ptr(word(mem, block+28), 4)
            ptr = _ptr(word(mem, vec)-b.view_offset, 44)
            if word(mem, ptr) != TAGS[0]:
                raise LoadError("PLAYER_BAN divergente")
            short = _ptr(word(mem, ptr+36), 68)
            raw = exact(mem, short, 68)
            if unpack_from("<II", raw) != (0x129ACAC, 0x129ACA0) or _day(raw, 8) != b.start:
                raise LoadError("SHORT_FIXTURE divergente")
            slot = unpack_from("<i", raw, 16)[0]
            comp = competition_slot(mem, comps, slot)
            rows.append(dict(player=pid, slot=slot, ban_rule=b.raw_8, competition=comp))
        except (ValueError, OSError, LoadError) as exc:
            issues.append(dict(player=pid, error=str(exc)))
    return rows


def live(source, index, base, archive):
    snap = index.snapshot
    if snap.build.name != BUILD:
        raise LoadError("Exige 52395")
    mem = CaptureReads(source)
    snap.validate(mem)
    day = read_game_date(mem, BUILD)
    if not day or day < date.fromisoformat(base["date"]):
        raise LoadError("Data incompatível")
    brasil, = index.search(1651, "nacao")
    if word(mem, brasil.ptr+20) != 1651 or word(mem, brasil.ptr+24) != 189:
        raise LoadError("Nation mudou")
    rules = read_rules(mem, index, (13, 14, 15))
    comps = catalog_rows(mem, index, brasil.ptr)
    tree = hierarchy(mem, comps)
    teams = {e.ptr: e.id for e in index.entities if e.kind == "equipe"}
    ids = {t for c in base["controls"].values() for t in c["teams"]}
    targets, links, blocks, issues = set(), [], {}, []
    for tid in sorted(ids.union(base["targets"])):
        hits = index.search(tid, "equipe")
        if len(hits) != 1 or _team(mem, index, hits[0].ptr)[1] != tid:
            issues.append(dict(team=tid, error="Team não confirmada"))
            continue
        t = hits[0]
        ptr = word(mem, t.ptr+84)
        if ptr != t.league:
            raise LoadError("Liga mudou")
        league = comps.get(ptr, dict(state="outside_index" if ptr else "null"))
        links.append(dict(team=tid, name=t.name, league=league))
        if tid in ids:
            targets.add(t.ptr)
            try:
                blocks[tid] = calendar_blocks(mem, t.ptr)
            except (OSError, LoadError) as exc:
                issues.append(dict(team=tid, error=str(exc)))
    evidence = origins(mem, index, comps, archive, issues) if str(day) == base["date"] else []
    players = [asdict(PlayerDisciplineSnapshot.from_id(mem, index, pid)) for pid in CONTROLS]
    start = min(date.fromisoformat(c["start"]) for c in base["controls"].values())
    calendar = scan(source, mem, targets, teams, comps, start, day+timedelta(days=60))
    monitor = {}
    for pid, c in base["controls"].items():
        matches = [r for r in calendar["candidates"] if set(c["teams"]).intersection(r["teams"])]
        monitor[pid] = dict(count=len(matches), origin=[r for r in matches if
                            r["date"].isoformat() == c["start"] and c["opponent"] in r["teams"]],
                            next_candidates=[r for r in matches if r["date"] > day][:3])
    snap.validate(mem)
    mem.verify()
    brazil = [r for r in comps.values() if r["state"] == "actual_brazil"]
    return dict(day=day, rule14=rules[14], mapping=Counter(
        f'{r["code"]}/{r["local"]}/{r["global_rule"]}' for r in brazil),
        hierarchy=tree, links=links, monitor=monitor, issues=issues, stats=calendar["stats"],
        origin_checked=len(evidence), origin_resolved=sum(r["competition"] is not None for r in evidence),
                origin_rules=Counter(str((r["ban_rule"], (r["competition"] or {}).get("global_rule")))
                                     for r in evidence),
                details=dict(origins=evidence, calendar=calendar["candidates"], blocks=blocks, players=players,
                     competitions=brazil, rules=rules))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("suspensoes_2007-03-14.json"))
    parser.add_argument("--catalog", type=Path, default=Path("competicoes_disciplina_2007-03-14.json"))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    archive, catalog = [json.loads(p.read_text(encoding="utf-8-sig")) for p in (args.archive, args.catalog)]
    result = baseline(archive, catalog)
    if args.live:
        if not args.save:
            parser.error("--live exige --save")
        from src.fm2008.windows import game
        with game() as (src, version, private):
            snap = load(src, version, private, include_nations=True)
            result["live"] = live(src, build_index(src, snap), result, archive)
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(result, out, default=str, ensure_ascii=False, indent=2)
    if args.live:
        result["live"].pop("details")
    print(json.dumps(result, default=str, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
