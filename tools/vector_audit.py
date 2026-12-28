"""Auditoria dos seis vetores globais com a partida pausada, somente leitura."""
import argparse
import json
from pathlib import Path
from struct import iter_unpack

from src.fm2008.entities import build_index
from src.fm2008.injury import PERSON_TABLES
from src.fm2008.loader import exact, header, load, locate, LoadError, word
from src.fm2008.player_capture import CaptureReads

KINDS = dict(players="jogador", teams="equipe", leagues="liga", nations="nacao")


def terminal(mem, index, name, values):
    p = values[-1]
    slot = len(values)-1
    row = dict(slot=slot, occurrences=values.count(p))
    if not p:
        return dict(row, state="nulo")
    if row["occurrences"] > 1:
        return dict(row, state="repetido", first=values.index(p))
    row.update(state="sem_confirmacao", tag=hex(word(mem, p)))
    snap = index.snapshot
    if name == "persons":
        if snap.build.name == "v8_0_2v1":
            tables = tuple(word(mem, p+i) for i in range(0, 20, 4))
            native = PERSON_TABLES.get(tables)
            if native:
                return dict(row, state="assinatura", native=native, id=word(mem, p+20))
        entity = index.at("comissao", slot)
    elif name == "clubs":
        owners = [e for e in index.entities if e.kind == "equipe"
                  and e.role == "clube" and e.owner == p and word(mem, e.ptr+56) == p]
        return dict(row, state="vinculado" if owners else "sem_equipe_indexada",
                    teams=len(owners), raw_20=word(mem, p+20))
    else:
        entity = index.at(KINDS[name], slot)
    if name == "players":
        link = index.hybrid_players.get(p)
        if link:
            entity = link.staff
        row["person_hits"] = snap.persons.count(p+(292 if link else 236))
    if entity and (entity.ptr == p or (name == "players" and link and link.slot == slot)):
        if word(mem, entity.ptr+(256 if entity.kind == "jogador" else 20)) != entity.id:
            raise LoadError("Identidade mudou")
        row.update(state="indexado", id=entity.id)
    return row


def audit(source, version, private):
    snap = load(source, version, private, include_nations=True)
    addresses = locate(source, snap.build, True, include_clubs=True)
    index = build_index(source, snap)
    mem = CaptureReads(source)
    result = dict(build=snap.build.name, issues=len(index.issues), vectors={})
    for name in (*KINDS, "persons", "clubs"):
        if name not in addresses:
            result["vectors"][name] = dict(state="ausente")
            continue
        addr = addresses[name]
        ptr, count = header(mem, addr)
        values = tuple(x for x, in iter_unpack("<I", exact(mem, ptr, count*4)))
        if name != "clubs" and (values != getattr(snap, name)
                                or ptr != getattr(snap, name+"_vector")
                                or (addr, ptr, count) not in snap.headers):
            raise LoadError("Vetor mudou durante o índice: "+name)
        unique = set(values)-{0}
        nulls = values.count(0)
        row = dict(count=count, nulls=nulls, unique=len(unique),
                   duplicates=count-nulls-len(unique))
        if name != "players":
            row["descriptor"] = hex(word(mem, addr-4))
            raw = word(mem, addr+8)
            row["raw_12"] = raw
            if private == 52395:
                row.update(capacity=raw, capacity_ok=count <= raw <= (2**32-ptr)//4)
        if name == "clubs":
            owners = {e.ptr for e in index.entities if e.kind == "clube"}
            row.update(catalog_only=len(unique-owners), team_only=len(owners-unique))
        try:
            row["tail"] = terminal(mem, index, name, values)
        except (LoadError, OSError) as exc:
            row["tail"] = dict(slot=count-1, state="erro", detail=str(exc))
        result["vectors"][name] = row
    mem.verify()
    snap.validate(source)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as session:
        result = audit(*session)
    data = json.dumps(result, ensure_ascii=False, indent=2)
    print(data)
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            out.write(data+"\n")


if __name__ == "__main__":
    main()
