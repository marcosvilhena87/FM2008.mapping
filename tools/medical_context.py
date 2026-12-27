"""Contexto atual do substituto, sem atribuir episódios históricos."""
import json
from struct import unpack

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, load, word, exact
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.medical_fallback import BUILD, SLOT, STYLE, global_staff, secondary


def style(raw):
    return tuple(max(1, min(100, x)) for x in unpack("<13b", raw))


def link(mem, index, ptr, kind):
    if not ptr:
        return dict(state="nulo")
    hits = index.resolve(ptr, kind)
    if len(hits) != 1 or word(mem, ptr+20) != hits[0].id:
        return dict(state="nao_confirmado")
    e = hits[0]
    return dict(state="indexado", id=e.id, name=e.name)


def matches(g, rep):
    m = secondary(rep, g["raw"])
    return all(m[k] == g[k] for k in ("ca", "pa", "reputations"))


def report(source, index):
    mem = CaptureReads(source)
    g = global_staff(mem, index)
    p = word(mem, SLOT)
    if word(mem, p+48):
        raise LoadError("Ajuste de Person inesperado")
    person = p+52
    nation = word(mem, person+80)
    attrs = exact(mem, word(mem, p+44)+28, 40)
    expected = tuple(attrs[i] for i in STYLE)
    result = dict(build=BUILD, date=str(read_game_date(mem, BUILD)), global_data=g,
                  nation=link(mem, index, nation, "nacao"), style_matches=[], checked=0)
    snap = index.snapshot
    snap.validate(mem)
    for slot, ptr in enumerate(snap.nations[:-1]):
        if not ptr:
            continue
        if not snap.nations_vector or word(mem, snap.nations_vector+4*slot) != ptr:
            raise LoadError("Vetor nacional mudou")
        n = link(mem, index, ptr, "nacao")
        if n["state"] != "indexado":
            continue
        result["checked"] += 1
        if style(exact(mem, ptr+156, 13)) == expected:
            result["style_matches"].append(n["id"])
    if result["nation"]["state"] == "indexado":
        rep, = unpack("<h", exact(mem, nation+268, 2))
        result["nation"].update(rep=rep, profile_match=matches(g, rep),
                                style_match=style(exact(mem, nation+156, 13)) == expected)
    for offset, kind in [(96, "nacao"), (112, "clube")]:
        team = word(mem, person+offset)
        row = result[str(offset)] = link(mem, index, team, "equipe")
        if row["state"] != "indexado":
            continue
        owner = word(mem, team+56)
        row["owner"] = link(mem, index, owner, kind)
        if row["owner"]["state"] != "indexado":
            continue
        count = exact(mem, owner+108, 1)[0]
        first = 0 < count <= 127 and word(mem, word(mem, owner+104)) == team
        context = word(mem, owner+220) if kind == "clube" else owner
        rep, = unpack("<h", exact(mem, team+112 if kind == "clube" else owner+268, 2))
        row.update(first=first, nation_match=bool(nation and context == nation),
                   rep=rep, profile_match=matches(g, rep))
    mem.verify()
    return result


if __name__ == "__main__":
    from src.fm2008.windows import game
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        if snap.build.name != BUILD:
            raise LoadError("Requer 52395")
        print(json.dumps(report(source, build_index(source, snap)), indent=2, ensure_ascii=False))
