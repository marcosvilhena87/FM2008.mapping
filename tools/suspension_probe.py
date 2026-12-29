"""Coleta PLAYER_BAN sem gravar no processo. Usar com a partida pausada."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from src.fm2008 import PlayerSuspensionSnapshot
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, _team
from src.fm2008.loader import occupied, LoadError, load, word, exact
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.squad import _vector

BASELINE = {"0/0": 6790, "1/0": 377, "0/1": 57, "1/1": 2}


def memberships(source, index, targets):
    checked, failures = 0, []
    if targets:
        for team in index.entities:
            if team.kind != "equipe":
                continue
            mem = CaptureReads(source)
            try:
                ptr = team.ptr
                if _team(mem, index, ptr)[0] != "indexado":
                    raise LoadError("Equipe ambígua")
                n = exact(mem, ptr+184, 1)[0]
                bases = _vector(mem, word(mem, ptr+180), n) if n else ()
                found = set(bases).intersection(targets)
                if found:
                    owner = word(mem, team.owner+20)
                    kind = exact(mem, ptr+60, 1)[0]
                    for base in found:
                        row = targets[base]
                        if (word(mem, index.snapshot.players_vector+4*row["player_slot"]) != base
                                or word(mem, index.snapshot.persons_vector+4*row["person_slot"])+20
                                != base + (312 if row["role"] == "jogador-tecnico" else 256)
                                or word(mem, base + (312 if row["role"] == "jogador-tecnico" else 256))
                                != row["player_id"]):
                            raise LoadError("Jogador mudou")
                mem.verify()
            except (LoadError, OSError) as exc:
                failures.append(dict(team=team.id, error=str(exc)))
                continue
            checked += 1
            for base in found:
                targets[base]["teams"].append(dict(team_id=team.id, team_type=kind,
                    owner_id=owner, owner_kind=team.role, name=team.name))
    return checked, failures


def report(source, index, ids=None):
    snap = index.snapshot
    if not snap or snap.build.name != BUILD:
        raise LoadError("Somente build 52395")
    day = read_game_date(source, BUILD)
    if not day:
        raise LoadError("Data ausente")
    snap.validate(source)
    players = [e.id for e in index.entities if e.kind == "jogador"]
    players += [link.staff.id for link in index.hybrid_players.values()]
    keys = players if ids is None else list(dict.fromkeys(ids))
    rows, errors, targets, pairs = [], [], {}, Counter()
    slots = {p: i for i, p in occupied(snap.persons) if p}
    for key in keys:
        try:
            shot = PlayerSuspensionSnapshot.from_id(source, index, key)
            if shot.date != day:
                raise LoadError("Data mudou")
            count = len(shot.suspensions)
            if count or ids is not None:
                hybrid = shot.role == "jogador-tecnico"
                entity, = index.search(key, "comissao" if hybrid else "jogador")
                base = entity.ptr-292 if hybrid else entity.ptr
                person = entity.ptr if hybrid else base+236
                slot = slots.get(person)
                if slot is None or word(source, snap.persons_vector+4*slot) != person:
                    raise LoadError("Person divergente")
                player_slot = index.hybrid_players[base].slot if hybrid else entity.slot
                row = dict(asdict(shot), player_slot=player_slot, person_slot=slot, teams=[])
                rows.append(row)
                targets[base] = row
            pairs[f"{shot.injury_count}/{count}"] += 1
        except (LoadError, OSError, UnicodeError, ValueError) as exc:
            errors.append(dict(id=key, error=str(exc)))
    checked, team_errors = memberships(source, index, targets)
    snap.validate(source)
    if read_game_date(source, BUILD) != day:
        raise LoadError("Data mudou durante a coleta")
    bans = [b for row in rows for b in row["suspensions"]]
    summary = dict(build=BUILD, date=str(day), attempted=len(keys), errors=len(errors),
                   index_issues=len(index.issues), unmapped=len(index.unmapped_players),
                   pairs=dict(pairs), records=len(bans), teams_checked=checked,
                   team_errors=len(team_errors), fixtures=sum(bool(b["fixture"]) for b in bans),
                   competitions_resolved=sum(bool(b["competition"]) for b in bans),
                   suspended=sum(bool(r["suspensions"]) for r in rows),
                   hybrid_ids=[r["player_id"] for r in rows if r["role"] == "jogador-tecnico"
                               and r["suspensions"]])
    for field in ("reason", "scope", "mode", "view_offset"):
        summary[field] = dict(Counter(b[field] for b in bans))
    if ids is None and str(day) == "2007-03-08":
        both = sorted(r["player_id"] for r in rows if r["injury_count"])
        summary.update(both=both, baseline_match=(
            not errors and not index.issues and not index.unmapped_players
            and pairs == BASELINE and both == [736495, 22006061]))
    return dict(summary=summary, players=rows, errors=errors, team_errors=team_errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--ids", nargs="+", type=int)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        data = report(source, build_index(source, snap), args.ids)
    if args.save:
        with args.save.open("x", encoding="utf-8") as out:
            json.dump(data, out, default=str, ensure_ascii=False, indent=2)
    if args.all:
        data["players"] = [p for p in data["players"] if p["player_id"] in
                           (120517, 736495, 22006061)]
        data["errors"] = data["errors"][:4]
        data["team_errors"] = data["team_errors"][:2]
    print(json.dumps(data, default=str, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
