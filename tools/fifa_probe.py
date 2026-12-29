"""Sondagem de tabelas candidatas FIFA por ID/slot e ponteiro, somente leitura.

Não resolve o proprietário da tabela, não escolhe a cópia autoritativa
e não autoriza gravação. O layout observado em 52395 é uma hipótese
nas demais builds.
"""
import argparse
from collections import Counter, defaultdict
from struct import pack, unpack
import json

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date

STRIDE = 12
STRIDES = {"ID": 12, "PTR": 24}
MIN_ROWS = 8
MAX_SEEDS = 4096
MAX_ANCHORS = 16
MAX_REJECTED_EXAMPLES = 24


def _catalog(index):
    snap = index.snapshot
    if not snap or not snap.nations_vector:
        raise LoadError("Vetor de países indisponível")
    by_id, by_slot = {}, {}
    for e in index.entities:
        if (e.kind != "nacao" or not 0 <= e.slot < len(snap.nations)
                or e.slot > 0xffff or snap.nations[e.slot] != e.ptr):
            continue
        if len(index.search(e.id, "nacao")) != 1:
            continue
        by_id[e.id] = by_slot[e.slot] = e
    return by_id, by_slot


def _anchors(by_id, by_slot, ids):
    if ids:
        if len(ids) > MAX_ANCHORS or any(k not in by_id for k in ids):
            raise ValueError("Âncoras devem ser até 16 IDs de países do vetor")
        return tuple(by_id[k] for k in dict.fromkeys(ids))
    rows = sorted(by_slot.values(), key=lambda e: e.slot)
    if len(rows) <= MAX_ANCHORS:
        return tuple(rows)
    return tuple(rows[i*(len(rows)-1)//(MAX_ANCHORS-1)] for i in range(MAX_ANCHORS))


def _decode(raw, address, kind, by_id, by_ptr, max_rank):
    if kind == "ID":
        slot, key, rank, points = unpack("<HIHI", raw)
        e = by_id.get(key)
    else:
        pointer, rank, points = unpack("<IHI", raw[:10])
        e = by_ptr.get(pointer)
        slot = e.slot if e else None
        key = e.id if e else None
    if e is None:
        return None, "id_nao_resolvido" if kind == "ID" else "ponteiro_nao_resolvido"
    row = {"address": address, "slot": slot, "id": key, "name": e.name,
           "rank": rank, "points_raw_u32": points}
    if slot != e.slot:
        row["expected_slot"] = e.slot
        return row, "slot_divergente"
    if rank > max_rank:
        return row, "ranking_fora_da_faixa"
    if points > 0xffff:
        return row, "pontos_fora_da_faixa"
    row["_raw"] = raw
    return row, None


def _scan(source, anchors, by_ptr, max_rank, *, kinds=("ID", "PTR"), automatic=False):
    patterns = [(kind, pattern) for e in anchors for kind, pattern in (
        ("ID", pack("<HI", e.slot, e.id)), ("PTR", pack("<I", e.ptr)))
                if kind in kinds]
    seeds, intervals = set(), []
    carry, last_end, scanned = b"", None, 0

    def plausible_ptr(data, pos):
        if not 0 <= pos <= len(data)-STRIDE:
            return False
        pointer, rank, points = unpack("<IHI", data[pos:pos+10])
        return pointer in by_ptr and 0 <= rank <= max_rank and points <= 0xffff

    by_id = {e.id: e for e in by_ptr.values()}

    def plausible_id(data, pos):
        if not 0 <= pos <= len(data)-STRIDE:
            return False
        slot, key, rank, points = unpack("<HIHI", data[pos:pos+STRIDE])
        e = by_id.get(key)
        return e is not None and e.slot == slot and rank <= max_rank and points <= 0xffff

    def eligible(data, pos, kind):
        if pos + STRIDE > len(data):
            return False
        if kind == "ID":
            if not automatic:
                return True
            # A busca automática inclui IDs/slots pequenos, potencialmente
            # comuns em dados zerados. Exigir rank positivo e vizinho válido
            # apenas na seleção de sementes, não na expansão dos registros.
            rank = int.from_bytes(data[pos+6:pos+8], "little")
            return (rank > 0 and plausible_id(data, pos)
                    and (plausible_id(data, pos-STRIDE)
                         or plausible_id(data, pos+STRIDE)))
        rank = int.from_bytes(data[pos+4:pos+6], "little")
        return ((not automatic or rank > 0) and plausible_ptr(data, pos)
                and (plausible_ptr(data, pos-STRIDES["PTR"])
                     or plausible_ptr(data, pos+STRIDES["PTR"])))

    for address, block in source.blocks():
        block = bytes(block)
        if not block:
            continue
        if address != last_end:
            carry = b""
            intervals.append([address, address + len(block)])
        else:
            intervals[-1][1] = address + len(block)
        data = carry + block
        base = address - len(carry)
        scanned += len(block)
        for kind, pattern in patterns:
            pos = data.find(pattern)
            while pos >= 0:
                if eligible(data, pos, kind):
                    seeds.add((kind, base + pos))
                    if len(seeds) > MAX_SEEDS:
                        raise LoadError("Excesso de sementes; reduza as âncoras ou selecione --kind")
                pos = data.find(pattern, pos+1)
        carry = data[-(2*STRIDES["PTR"]+STRIDE):]
        last_end = address + len(block)
    return seeds, intervals, scanned


def probe(source, index, *, anchor_ids=(), kind=None):
    """Busca segmentos coerentes; mantém cópias e divergências separadas."""
    if kind is not None and kind not in STRIDES:
        raise ValueError("Formato de busca inválido")
    kinds = (kind,) if kind else tuple(STRIDES)
    automatic = not anchor_ids
    snap = index.snapshot
    by_id, by_slot = _catalog(index)
    by_ptr = {e.ptr: e for e in by_slot.values()}
    anchors = _anchors(by_id, by_slot, anchor_ids)
    if len(anchors) < 2:
        raise LoadError("Catálogo insuficiente para validar a assinatura")
    snap.validate(source)
    seeds, intervals, scanned = _scan(source, anchors, by_ptr, len(snap.nations),
                                       kinds=kinds, automatic=automatic)
    capture = CaptureReads(source)
    segments = []
    covered = set()
    outcomes = Counter()
    rejected = []

    def read(address, kind):
        if not any(a <= address and address+STRIDE <= b for a,b in intervals):
            return None, "fora_dos_blocos"
        try:
            raw = exact(source, address, STRIDE)
        except (OSError, LoadError):
            return None, "ilegivel"
        return _decode(raw, address, kind, by_id, by_ptr, len(snap.nations))

    def reject(kind, seed, reason, **detail):
        outcomes[kind, reason] += 1
        if len(rejected) < MAX_REJECTED_EXAMPLES:
            rejected.append({"kind": kind, "seed": seed, "reason": reason, **detail})

    for kind, seed in sorted(seeds):
        if (kind, seed) in covered:
            outcomes[kind, "ja_coberto"] += 1
            continue
        first, reason = read(seed, kind)
        if reason:
            reject(kind, seed, reason, observed=first)
            continue
        rows, boundaries = [first], []
        seen = {first["id"]}
        stride = STRIDES[kind]
        for direction in (-1, 1):
            prev = first["slot"]
            for i in range(1, len(snap.nations)+1):
                address = seed + direction*i*stride
                row, reason = read(address, kind)
                if not reason and row["id"] in seen:
                    row, reason = None, "id_repetido"
                if not reason and kind == "ID" and direction*(row["slot"]-prev) <= 0:
                    row, reason = None, "ordem_de_slot_divergente"
                if reason:
                    boundary = {"direction": direction, "address": address,
                                "reason": reason}
                    if row is not None:
                        boundary["rejected"] = row
                    boundaries.append(boundary)
                    break
                rows.append(row)
                seen.add(row["id"])
                prev = row["slot"]
        if len(rows) < MIN_ROWS or len({
            (r["rank"], r["points_raw_u32"]) for r in rows if r["rank"]
        }) < 3:
            reject(kind, seed, "segmento_curto_ou_sem_variacao",
                   count=len(rows), boundaries=boundaries)
            continue
        rows.sort(key=lambda r: r["address"])
        for row in rows:
            e = by_slot[row["slot"]]
            if (word(capture, snap.nations_vector + 4*e.slot) != e.ptr
                    or word(capture, e.ptr+20) != e.id
                    or exact(capture, row["address"], STRIDE) != row.pop("_raw")):
                raise LoadError("Registro FIFA ou identidade mudou durante a captura")
            covered.add((kind, row["address"]))
        outcomes[kind, "segmento_aceito"] += 1
        segments.append({"kind": kind, "stride": stride,
                         "start": rows[0]["address"], "end": rows[-1]["address"],
                         "count": len(rows), "boundaries": boundaries, "rows": rows})
    snap.validate(capture)
    capture.verify()
    copies = defaultdict(set)
    for segment in segments:
        for r in segment["rows"]:
            copies[r["id"]].add((r["rank"], r["points_raw_u32"]))
    conflicts = [{"id": key, "values": sorted(values)}
                 for key, values in sorted(copies.items()) if len(values) > 1]
    ranks = {rank for values in copies.values() for rank, _ in values if rank}
    return {"build": snap.build.name, "evidence": "tabelas_candidatas_id_slot_ptr",
            "stride_candidates": {k: STRIDES[k] for k in kinds},
            "seed_policy": "automatic_positive_neighbor" if automatic else "explicit",
            "anchor_ids": [e.id for e in anchors],
            "bytes_scanned": scanned, "seed_count": len(seeds),
            "seed_outcomes": [{"kind": k, "reason": r, "count": n}
                              for (k,r),n in sorted(outcomes.items())],
            "rejected_examples": rejected,
            "segments": segments, "conflicts": conflicts,
            "country_count": len(copies), "positive_rank_count": len(ranks),
            "authoritative_table": None, "homologated": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchor", type=int, action="append", default=[])
    parser.add_argument("--kind", choices=tuple(STRIDES), help="Limitar o formato pesquisado")
    parser.add_argument("--full", action="store_true", help="Mostrar todos os registros")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        index = build_index(mem, snap)
        date = read_game_date(mem, snap.build.name)
        result = probe(mem, index, anchor_ids=args.anchor, kind=args.kind)
        if read_game_date(mem, snap.build.name) != date:
            raise LoadError("Data do jogo mudou durante a busca")
        result["game_date"] = date.isoformat() if date else None
        result["private"] = private
        for segment in result["segments"]:
            segment["start"] = hex(segment["start"])
            segment["end"] = hex(segment["end"])
            if not args.full:
                segment["rows"] = sorted(
                    (r for r in segment["rows"] if r["rank"]),
                    key=lambda r: r["rank"])[:15]
            for row in segment["rows"]:
                row["address"] = hex(row["address"])
            for boundary in segment["boundaries"]:
                boundary["address"] = hex(boundary["address"])
                if "rejected" in boundary:
                    boundary["rejected"]["address"] = hex(boundary["rejected"]["address"])
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
