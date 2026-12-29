"""Relaciona as cadeias CMT a Player e Person na mesma partida pausada."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date
import json
from pathlib import Path

from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD
from src.fm2008.injury_catalog import read_catalog
from src.fm2008.injury_history import history_link, read_cmt_pair, verify_marker
from src.fm2008.loader import occupied, LoadError, load, word
from src.fm2008.player_info import read_game_date
from tools.injury_cmt import audit


def annotate(chains, catalog):
    repeated, overlaps, missing, kinds = [], [], set(), set()
    for chain in chains:
        previous = {}
        end = None
        for i, row in enumerate(chain["entries"]):
            kind = row["catalog_index"]
            kinds.add(kind)
            item = catalog.get(kind)
            row["name"] = item.name if item else None
            row["type_key"] = item.type_key if item else None
            if not row["name"]:
                missing.add(kind)
            start = date.fromisoformat(row["start"])
            if end and start < end:
                overlaps.append(chain["key"])
            if kind in previous:
                j, prior = previous[kind]
                repeated.append(dict(key=chain["key"], player_id=chain["player_id"],
                                     catalog_index=kind, name=row["name"], gap=(start-prior).days,
                                     intervening=i-j-1))
            end = date.fromisoformat(row["projected_end"])
            previous[kind] = i, end
    return dict(types=len(kinds), missing_labels=sorted(missing), overlaps=overlaps,
                repeated_types=repeated)


def collect(source, index, result):
    s = index.snapshot
    if s.build.name != BUILD or str(read_game_date(source, BUILD)) != result["game_date"]:
        raise LoadError("Use a partida da coleta de referência na mesma data")
    s.validate(source)
    chains = result["chains"]
    candidates = defaultdict(list)
    states, errors, hybrids = Counter(), [], []
    slots = {ptr: i for i, ptr in occupied(s.persons) if ptr}
    players = [e for e in index.entities if e.kind == "jogador"]
    players.extend(link.staff for link in index.hybrid_players.values())
    ids = Counter(e.id for e in players)
    for entity in players:
        hybrid = entity.kind == "comissao"
        try:
            person = entity.ptr if hybrid else entity.ptr + 236
            slot = slots.get(person)
            if (ids[entity.id] != 1 or slot is None
                    or word(source, s.persons_vector + 4*slot) != person):
                raise LoadError("Person ausente ou ID ambíguo")
            key, last, state = history_link(source, index, entity)
            owner = dict(id=entity.id, name=entity.name, role=entity.role,
                         person_slot=slot, key=key, last=last, state=state)
            if hybrid:
                hybrids.append(owner)
            if key >= len(chains):
                raise LoadError("Chave fora do índice")
            states[state] += 1
            if key >= 0:
                candidates[key].append(owner)
        except (LoadError, OSError) as exc:
            errors.append(dict(id=entity.id, error=str(exc)))
    resolved, conflicts = 0, []
    for chain in chains:
        key = chain["key"]
        hits = candidates[key]
        anchor = chain["player_id"]
        chain["reference_id"] = anchor
        chain["player_id"] = None
        if (len(hits) != 1 or not chain["entries"]
                or anchor is not None and hits[0]["id"] != anchor
                or any(r["projected_end"] > result["game_date"] for r in chain["entries"])):
            conflicts.append(dict(key=key, candidates=hits))
            continue
        tail = chain["entries"][-1]
        try:
            chain["marker_state"] = verify_marker(
                source, index, hits[0]["id"], hits[0]["last"], tail["catalog_index"],
                date.fromisoformat(tail["projected_end"]), date.fromisoformat(result["game_date"]))
        except (LoadError, OSError) as exc:
            conflicts.append(dict(key=key, candidates=hits, error=str(exc)))
            continue
        chain["owner"] = hits[0]
        chain["player_id"] = hits[0]["id"]
        resolved += 1
    catalog = {}
    try:
        catalog = read_catalog(source, BUILD)
    except (LoadError, OSError) as exc:
        errors.append(dict(error=str(exc), stage="catalog"))
    s.validate(source)
    if str(read_game_date(source, BUILD)) != result["game_date"]:
        raise LoadError("Data mudou")
    result.update(errors=errors, conflicts=conflicts, hybrids=hybrids,
                  catalog=[asdict(item) for item in catalog.values()])
    result["summary"].update(players=len(players), expected_players=len(set(s.players) - {0}),
                             hybrids=len(hybrids), states=dict(states), resolved=resolved,
                             unresolved=len(conflicts), errors=len(errors), index_issues=len(index.issues),
                             catalog_count=len(catalog), **annotate(chains, catalog))
    result["summary"]["markers"] = dict(Counter(
        c["marker_state"] for c in chains if "marker_state" in c))
    result["summary"]["six"] = {i: catalog[i].name if i in catalog else None
                                for i in (20, 46, 47, 56, 73, 74)}
    return result


def main():
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    args = parser.parse_args()
    result = audit(*read_cmt_pair(args.folder), json.loads(args.capture.read_text(encoding="utf-8-sig")))
    if not result["summary"]["checked"] or result["summary"]["mismatches"]:
        raise LoadError("Referência incompatível com CMT")
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        collect(source, build_index(source, snap), result)
    with args.save.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
    print(json.dumps(dict(summary=result["summary"], errors=result["errors"][:3],
                          conflicts=result["conflicts"][:3], hybrids=result["hybrids"]),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
