"""Coleta comparativa de bytes brutos na 52395. Sem planos de edição."""
import argparse
import json
from collections import Counter

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, load
from src.fm2008.player import PlayerSnapshot
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from src.fm2008.medical import check_list, read_counts


def sample(source, index, entity, hybrid, verify_lists=False):
    mem = CaptureReads(source)
    if hybrid:
        entity = entity.checked(mem, index)
    shot = PlayerSnapshot.read(mem, index, entity, detailed=hybrid)
    injury, ban = read_counts(mem, index, shot, verify_lists)
    mem.verify()
    return dict(id=entity.id, name=entity.name, raw_20=injury, raw_32=ban)


def report(mem, index, ids=(), *, all_players=False):
    snap = index.snapshot
    if snap.build.name != "v8_0_2v1":
        raise LoadError("Somente build 52395")
    day = read_game_date(mem, snap.build.name)
    if not day:
        raise LoadError("Data ausente")
    controls = [e for e in index.entities if e.kind == "jogador"]
    if ids:
        controls = []
        for key in dict.fromkeys(ids):
            hits = index.search(key, "jogador")
            if len(hits) != 1:
                raise LoadError(f"Controle ausente ou ambíguo para ID {key}")
            controls.append(hits[0])
    elif not all_players:
        controls = controls[:200]
    hybrids, examples, counts, failures = [], [], Counter(), Counter()
    for hybrid, group in ((True, index.hybrid_players.values()), (False, controls)):
        for obj in group:
            try:
                row = sample(mem, index, obj, hybrid, all_players)
            except (LoadError, OSError, UnicodeError) as exc:
                if hybrid:
                    hybrids.append(dict(id=obj.staff.id, error=str(exc)))
                else:
                    failures[str(exc)] += 1
                continue
            if hybrid:
                hybrids.append(row)
            else:
                pair = f'{row["raw_20"]}/{row["raw_32"]}'
                counts[pair] += 1
                if ids or counts[pair] <= 2:
                    examples.append(row)
    snap.validate(mem)
    if read_game_date(mem, snap.build.name) != day:
        raise LoadError("Data mudou")
    return dict(verified_lists=all_players, build=snap.build.name, date=day.isoformat(), hybrids=hybrids,
                unmapped=len(index.unmapped_players), controls=len(controls),
                pairs_20_32=dict(counts), examples=examples, failures=dict(failures))


if __name__ == "__main__":
    from src.fm2008.windows import game
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Todos os comuns e validação dos elementos das duas listas")
    group.add_argument("--ids", nargs="+", type=int, help="IDs de jogadores comuns")
    args = parser.parse_args()
    with game() as (source, version, private):
        snapshot = load(source, version, private, include_nations=True)
        data = report(source, build_index(source, snapshot), args.ids, all_players=args.all)
        print(json.dumps(data, ensure_ascii=False, indent=2))
