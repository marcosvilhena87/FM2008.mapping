"""Diagnóstico somente leitura das entradas não mapeadas do vetor Player."""
import json
from src.fm2008.entities import build_index
from src.fm2008.loader import load, word, exact, LoadError
from src.fm2008.player_capture import CaptureReads
from src.fm2008.entities import PROFILES
from src.fm2008.squad import _vector
from src.fm2008.player import LAYOUTS


def memberships(source, index):
    """Busca por base exata. Ausência de vínculo não invalida a identidade."""
    snap = index.snapshot
    links = index.hybrid_players
    found = {p: [] for p in links}
    failures = 0
    if not links:
        return found, failures
    snap.validate(source)
    for team in index.entities:
        if team.kind != "equipe":
            continue
        mem = CaptureReads(source)
        try:
            p = team.ptr
            tag = PROFILES[snap.build.name][0 if team.role == "clube" else 1]
            if (word(mem, snap.teams_vector+4*team.slot) != p or word(mem, p) != tag
                    or word(mem, p+20) != team.id or word(mem, p+56) != team.owner):
                raise LoadError("Equipe mudou")
            count = exact(mem, p+184, 1)[0]
            if not count:
                continue
            pointers = _vector(mem, word(mem, p+180), count)
            matches = set(pointers).intersection(links)
            if not matches:
                continue
            owner_id = word(mem, team.owner+20)
            for base in matches:
                links[base].checked(mem, index)
            mem.verify()
            for base in matches:
                found[base].append(dict(team=team.id, owner_kind=team.role,
                                        owner_id=owner_id, occurrences=pointers.count(base)))
        except (LoadError, OSError, UnicodeError):
            failures += 1
    snap.validate(source)
    return found, failures


def report(index, source=None):
    snapshot = index.snapshot
    found, failures = memberships(source, index) if source is not None else ({}, None)
    hybrids = []
    for link in index.hybrid_players.values():
        staff = link.checked(source, index) if source is not None else link.staff
        hybrids.append(dict(player_slot=link.slot, person_slot=staff.slot,
                            id=staff.id, name=staff.name, teams=found.get(link.base)))
    return {
        "hybrid_count": len(hybrids),
        "hybrids": hybrids,
        "team_read_failures": failures,
        "build": snapshot.build.name,
        "expected_player_tag": f"{LAYOUTS[snapshot.build.name].player_tag:#010x}",
        "player_vector_length": len(snapshot.players),
        "nation_vector_length": len(snapshot.nations),
        "indexed_players": sum(row.kind == "jogador" for row in index.entities),
        "unmapped_players": [
            {"slot": entry.slot, "tag": f"{entry.tag:#010x}"}
            for entry in index.unmapped_players
        ],
        "invalid_nation_refs": [
            {"kind": row.kind, "id": row.id, "slot": row.slot, "nation": f"{row.nation:#010x}"}
            for row in index.entities if 0 < row.nation < 0x10000
        ],
        "issues": [list(item) for item in index.issues],
        "homologated": False,
    }


def main():
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snapshot = load(mem, version, private, include_nations=True)
        print(json.dumps(report(build_index(mem, snapshot), mem), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
