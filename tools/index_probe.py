"""Diagnóstico somente leitura das entradas não mapeadas do vetor Player."""
import json
from src.fm2008.entities import build_index
from src.fm2008.loader import load
from src.fm2008.player import LAYOUTS


def report(index):
    snapshot = index.snapshot
    return {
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
        print(json.dumps(report(build_index(mem, snapshot)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
