"""Detalhes individuais ou conferência integral em leitura, build 52395."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from src.fm2008.entities import build_index
from src.fm2008.injury import BUILD, PlayerInjurySnapshot
from src.fm2008.loader import load, LoadError
from src.fm2008.player_info import read_game_date


def report(mem, index, ids=None, *, resolve_refs=False):
    snap = index.snapshot
    if not snap or snap.build.name != BUILD:
        raise LoadError("Somente build 52395")
    day = read_game_date(mem, BUILD)
    if not day:
        raise LoadError("Data ausente")
    keys = list(dict.fromkeys(ids)) if ids else (
        [e.id for e in index.entities if e.kind == "jogador"] +
        [link.staff.id for link in index.hybrid_players.values()])
    rows, errors, modes, views, labels = [], [], Counter(), Counter(), Counter()
    types, distinct = set(), set()
    pairs, references = Counter(), Counter()
    controls = {20: "0/0", 21: "0/0", 352: "1/0", 838: "1/0", 120517: "1/1",
                301896: "0/1", 302074: "0/1", 736495: "1/1"}
    observed = {}
    long_cases = 0
    for key in keys:
        try:
            shot = PlayerInjurySnapshot.from_id(mem, index, key, resolve_refs=resolve_refs)
        except (LoadError, OSError, UnicodeError) as exc:
            errors.append(dict(id=key, error=str(exc)))
            continue
        if shot.date != day:
            raise LoadError("Data mudou durante a coleta")
        pair = f"{len(shot.injuries)}/{shot.ban_count}"
        pairs[pair] += 1
        if key in controls:
            observed[key] = pair
        if shot.injuries or ids:
            row = asdict(shot)
            for record, injury in zip(row["injuries"], shot.injuries):
                record.update(origin_code=injury.origin_code, origin_path=injury.origin_path,
                              match_context=injury.match_context)
            rows.append(row)
        for item in shot.injuries:
            types.add(item.type_key)
            long_cases += int(item.at_least_30_days)
            references[item.ref_12] += 1
            distinct.add(key)
            modes[item.mode_23] += 1
            views[item.view_offset] += 1
            labels[bool(any(item.labels))] += 1
    snap.validate(mem)
    if read_game_date(mem, BUILD) != day:
        raise LoadError("Data mudou durante a coleta")
    total = sum(modes.values())
    summary = dict(build=BUILD, date=day, attempted=len(keys), errors=len(errors),
                   unmapped=len(index.unmapped_players), index_issues=len(index.issues),
                   players_with_records=len(distinct), records=total,
                   pairs_including_hybrids=dict(pairs), ref_12=dict(references),
                   at_least_30_days=long_cases, types=len(types), modes=dict(modes), views=dict(views),
                   with_label=labels[True], without_label=labels[False])
    if not ids and day.isoformat() == "2007-03-05":
        summary["example_mismatches"] = [k for k, v in controls.items() if observed.get(k) != v]
        summary["baseline_totals_match"] = (
            pairs == {"0/0": 6796, "1/0": 374, "0/1": 53, "1/1": 3} and
            len(keys) == len(set(keys)) == 7226 and total == len(distinct) == 377
            and not errors and not index.unmapped_players and not index.issues)
    return dict(summary=summary, errors=errors, players=rows)


def _current_sides(source, index, player, item):
    """Elencos da captura, sem inferir escalação histórica."""
    from src.fm2008.injury import _team
    from src.fm2008.loader import exact, word
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.squad import _vector

    mem = CaptureReads(source)
    f, person = item["fixture"], item["related_person"]
    sides = (f["side_52"], f["side_56"])
    if any(s[0] != "indexado" for s in sides) or sides[0][1] == sides[1][1]:
        return {"state": "equipes_indeterminadas"}
    rosters, owners = {}, {}
    for offset, side in zip((52, 56), sides):
        hits = index.search(side[1], "equipe")
        if len(hits) != 1 or _team(mem, index, hits[0].ptr) != tuple(side):
            return {"state": "equipe_ambigua"}
        entry = hits[0]
        ptr = entry.ptr
        owners[offset] = dict(kind=entry.role, id=word(mem, entry.owner+20),
                              team_type=exact(mem, ptr+60, 1)[0])
        count = exact(mem, ptr+184, 1)[0]
        rosters[offset] = _vector(mem, word(mem, ptr+180), count) if count else ()

    def matches(key):
        hits = index.search(key, "jogador")
        if len(hits) != 1:
            return None
        e = hits[0]
        if (word(mem, index.snapshot.players_vector+4*e.slot) != e.ptr
                or word(mem, e.ptr+256) != key):
            raise LoadError("Identidade do atleta mudou")
        return [off for off, roster in rosters.items() if e.ptr in roster]

    injured = matches(player["player_id"])
    related = None
    if person and person["native_class"] == "ACTUAL_PLAYER" and person["indexed_name"]:
        related = matches(person["database_id"])
    elif person and person["virtual"] and f["virtual_team_match"] is not None:
        related = [off for off, side in zip((52, 56), sides)
                   if side[1] == person["virtual"]["team_id"]]
    opposite = None
    if injured and related and len(injured) == len(related) == 1:
        opposite = injured != related
    mem.verify()
    return dict(state="consultado", owners=owners, injured=injured, related=related, opposite=opposite)


def other_memberships(source, index, keys):
    """Vínculos atuais adicionais. Não altera o resultado histórico ou opposite."""
    from src.fm2008.injury import _team
    from src.fm2008.loader import exact, word
    from src.fm2008.player_capture import CaptureReads
    from src.fm2008.squad import _vector

    targets, rows = {}, {}
    for key in sorted(keys):
        hits = index.search(key, "jogador")
        if len(hits) != 1:
            continue
        targets[hits[0].ptr] = hits[0]
        rows[key] = []
    errors = checked = 0
    if targets:
        for team in index.entities:
            if team.kind != "equipe":
                continue
            mem = CaptureReads(source)
            try:
                p = team.ptr
                if _team(mem, index, p)[0] != "indexado":
                    raise LoadError("Equipe ambígua")
                n = exact(mem, p+184, 1)[0]
                roster = _vector(mem, word(mem, p+180), n) if n else ()
                found = set(roster).intersection(targets)
                for base in found:
                    e = targets[base]
                    if (word(mem, index.snapshot.players_vector+4*e.slot) != base
                            or word(mem, base+256) != e.id):
                        raise LoadError("Jogador mudou")
                if found:
                    owner = word(mem, team.owner+20)
                    team_type = exact(mem, p+60, 1)[0]
                mem.verify()
            except (LoadError, OSError):
                errors += 1
                continue
            checked += 1
            for base in found:
                rows[targets[base].id].append(dict(team_id=team.id, name=team.name,
                                                   owner_kind=team.role, owner_id=owner, team_type=team_type))
    return dict(teams_checked=checked, team_errors=errors, memberships=rows)


def _club_sides(case, extra):
    """Só relaciona IDs de clubes distintos. Preserva os lados por equipe."""
    current = case["current"]
    owners = current.get("owners", {})
    if len(owners) != 2 or any(v["kind"] != "clube" or not v["id"] for v in owners.values()):
        return None
    if owners[52]["id"] == owners[56]["id"]:
        return None

    def side(role, key):
        direct = current[role]
        if direct is None or len(direct) > 1:
            return None
        if direct:
            return direct[0]
        if extra["team_errors"]:
            return None
        clubs = {m["owner_id"] for m in extra["memberships"].get(key, ())
                 if m["owner_kind"] == "clube"}
        if len(clubs) == 1:
            return next((n for n, owner in owners.items() if owner["id"] in clubs), None)
        return None

    a = side("injured", case["id"])
    b = side("related", case["related_id"])
    return dict(injured=a, related=b, opposite=a != b if a and b else None)


def fixture_audit(source, index, data):
    groups = {}
    cases = []
    missing, contexts = set(), Counter()
    for player in data["players"]:
        for item in player["injuries"]:
            fixture = item["fixture"]
            contexts[item["match_context"]] += 1
            code = item["raw_20_24"][1]
            group = f"+21={code}, +12={item['ref_12']}"
            totals = groups.setdefault(group, dict(records=0, same_day=0, two_teams=0, both=0))
            sides = fixture["side_52"], fixture["side_56"]
            teams = all(s[0] == "indexado" for s in sides) and sides[0][1] != sides[1][1]
            same = fixture["same_day"] is True
            totals["records"] += 1
            totals["same_day"] += int(same)
            totals["two_teams"] += int(teams)
            totals["both"] += int(same and teams)
            if item["ref_12"] == "outro":
                try:
                    current = _current_sides(source, index, player, item)
                except (LoadError, OSError) as exc:
                    current = dict(state="erro", error=str(exc))
                if current.get("injured") == []:
                    missing.add(player["player_id"])
                person = item["related_person"]
                if current.get("related") == [] and person and person["native_class"] == "ACTUAL_PLAYER":
                    missing.add(person["database_id"])
                cases.append(dict(id=player["player_id"], date=fixture["fixture_date"],
                                  related_id=person.get("database_id") if person else None,
                                  teams=[s[1] for s in sides], current=current))
    extra = other_memberships(source, index, missing)
    for case in cases:
        case["current_club_sides"] = _club_sides(case, extra)
    index.snapshot.validate(source)
    if read_game_date(source, BUILD) != data["summary"]["date"]:
        raise LoadError("Data mudou durante a conferência dos elencos")
    return dict(groups=groups, cases=cases, contexts=dict(contexts), other_current=extra)


def main():
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--ids", nargs="+", type=int)
    parser.add_argument("--save", type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--fixtures", action="store_true", help="Comparar datas, equipes e referências por grupo")
    output.add_argument("--refs", action="store_true", help="Resumo de referências +12 no console")
    args = parser.parse_args()
    with game() as (source, version, private):
        snap = load(source, version, private, include_nations=True)
        snap_index = build_index(source, snap)
        data = report(source, snap_index, args.ids, resolve_refs=args.refs or args.fixtures)
        if args.fixtures:
            data["fixtures"] = fixture_audit(source, snap_index, data)
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False, default=str)
    if args.fixtures:
        data.pop("players")
        data["errors"] = data["errors"][:5]
    elif args.refs:
        data["players"] = [dict(id=p["player_id"], type_key=i["type_key"],
                                ref=i["ref_12"], candidates=i["ref_12_candidates"],
                                person=i["related_person"], start=i["start"], fixture=i["fixture"])
                           for p in data["players"] for i in p["injuries"]]
    elif args.all:
        data["errors"] = data["errors"][:5]
        data["players"] = [p for p in data["players"] if p["player_id"] in (352, 120517)]
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
