"""Coleta comparativa de bytes brutos na 52395. Sem planos de edição."""
import argparse
import json
from collections import Counter

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.player import PlayerSnapshot
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.field_probe import _hybrid_probe


def check_list(mem, block, offset, count):
    if count > 127:
        raise LoadError("contador_assinado_invalido")
    if not count:
        return
    def pointer(addr):
        ptr = word(mem, addr)
        if ptr < 65536 or ptr % 4:
            raise LoadError("ponteiro_invalido")
        return ptr
    vector = pointer(block+offset-4)
    tags = {20: (0x129ACB8, 0x129ACC4), 32: (0x15CAEFC, 0x15CAF08)}
    for i in range(count):
        if word(mem, pointer(vector+4*i)) not in tags[offset]:
            raise LoadError(f"tipo_divergente_{offset}")


def sample(source, index, entity, hybrid, verify_lists=False):
    mem = CaptureReads(source)
    if hybrid:
        entity = entity.checked(mem, index)
    shot = PlayerSnapshot.read(mem, index, entity, detailed=hybrid)
    if hybrid:
        diagnostic = _hybrid_probe(mem, shot, index.snapshot)
        if diagnostic["pointer_state"] != "candidato_nao_comprovado":
            raise LoadError(diagnostic["pointer_state"])
        block = word(mem, shot.identity.person - 244)
    else:
        block = shot.status.block
    if not block:
        raise LoadError("bloco_ausente")
    if block % 4 or not 65536 <= block <= 2**32-33:
        raise LoadError("bloco_invalido")
    if (word(mem, block+12), word(mem, block+24)) != (0x015E9848, 0x015E9884):
        raise LoadError("marcadores_divergentes")
    row = dict(id=entity.id, name=entity.name)
    for off in (20, 32):
        row[f"raw_{off}"] = exact(mem, block+off, 1)[0]
        if verify_lists:
            check_list(mem, block, off, row[f"raw_{off}"])
    mem.verify()
    return row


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
