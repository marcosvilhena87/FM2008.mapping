"""Sonda experimental de descritor FIFA (somente leitura)."""
import argparse
import json

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, load
from src.fm2008.player_info import read_game_date
from src.fm2008.fifa import MARKERS, probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnose", action="store_true", help="Detalhar candidatos rejeitados sem aprová-los")
    parser.add_argument("--full", action="store_true", help="Mostrar todos os registros")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        index = build_index(mem, snap)
        date = read_game_date(mem, snap.build.name)
        result = probe(mem, index, diagnose=args.diagnose)
        if read_game_date(mem, snap.build.name) != date:
            raise LoadError("Data da partida mudou")
        result.update(private=private, game_date=date.isoformat() if date else None)
        if not args.full:
            for descriptor in result["descriptors"]:
                descriptor["rows"] = descriptor["rows"][:15]
            for diagnostic in result["candidate_diagnostics"]:
                diagnostic["rows"] = [r for r in diagnostic["rows"] if r["issues"]][:15]
        print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
