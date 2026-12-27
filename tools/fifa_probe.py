"""Sondagem de tabelas candidatas FIFA por ID/slot, somente leitura.

Não resolve o proprietário da tabela, não escolhe a cópia autoritativa
e não autoriza gravação. O layout observado em 52395 é uma hipótese
nas demais builds.
"""
import argparse
from collections import defaultdict
from struct import pack, unpack
import json

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date

STRIDE = 12
MIN_ROWS = 8
MAX_SEEDS = 4096
MAX_ANCHORS = 16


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


def _scan(source, anchors):
    patterns = tuple(pack("<HI", e.slot, e.id) for e in anchors)
    seeds, intervals = set(), []
    carry, last_end, scanned = b"", None, 0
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
        for pattern in patterns:
            pos = data.find(pattern)
            while pos >= 0:
                if pos + STRIDE <= len(data):
                    seeds.add(base + pos)
                    if len(seeds) > MAX_SEEDS:
                        raise LoadError("Excesso de sementes; reduza as âncoras")
                pos = data.find(pattern, pos+1)
        carry = data[-(STRIDE-1):]
        last_end = address + len(block)
    return seeds, intervals, scanned


def probe(source, index, *, anchor_ids=()):
    """Busca segmentos coerentes; mantém cópias e divergências separadas."""
    snap = index.snapshot
    by_id, by_slot = _catalog(index)
    anchors = _anchors(by_id, by_slot, anchor_ids)
    if len(anchors) < 2:
        raise LoadError("Catálogo insuficiente para validar a assinatura")
    snap.validate(source)
    seeds, intervals, scanned = _scan(source, anchors)
    capture = CaptureReads(source)
    segments = []
    covered = set()

    def read(address):
        if not any(a <= address and address+STRIDE <= b for a,b in intervals):
            return None, "fora_dos_blocos"
        try:
            raw = exact(source, address, STRIDE)
        except (OSError, LoadError):
            return None, "ilegivel"
        slot, key, rank, points = unpack("<HIHI", raw)
        e = by_id.get(key)
        if e is None:
            return None, "id_nao_resolvido"
        row = {"address": address, "slot": slot, "id": key, "name": e.name,
               "rank": rank, "points_raw_u32": points}
        if slot != e.slot:
            return row, "slot_divergente"
        if rank > len(snap.nations) or points > 0xffff:
            return None, "fora_da_faixa_diagnostica"
        row["_raw"] = raw
        return row, None

    for seed in sorted(seeds):
        if seed in covered:
            continue
        first, reason = read(seed)
        if reason:
            continue
        rows, boundaries = [first], []
        for direction in (-1, 1):
            prev = first["slot"]
            for i in range(1, len(snap.nations)+1):
                address = seed + direction*i*STRIDE
                row, reason = read(address)
                if not reason and direction*(row["slot"]-prev) <= 0:
                    row, reason = None, "ordem_de_slot_divergente"
                if reason:
                    boundary = {"direction": direction, "address": address,
                                "reason": reason}
                    if row is not None:
                        boundary["rejected"] = row
                    boundaries.append(boundary)
                    break
                rows.append(row)
                prev = row["slot"]
        if len(rows) < MIN_ROWS or len({
            (r["rank"], r["points_raw_u32"]) for r in rows if r["rank"]
        }) < 3:
            continue
        rows.sort(key=lambda r: r["address"])
        for row in rows:
            e = by_slot[row["slot"]]
            if (word(capture, snap.nations_vector + 4*e.slot) != e.ptr
                    or word(capture, e.ptr+20) != e.id
                    or exact(capture, row["address"], STRIDE) != row.pop("_raw")):
                raise LoadError("Registro FIFA ou identidade mudou durante a captura")
            covered.add(row["address"])
        segments.append({"start": rows[0]["address"], "end": rows[-1]["address"],
                         "count": len(rows), "boundaries": boundaries, "rows": rows})
    snap.validate(capture)
    capture.verify()
    copies = defaultdict(set)
    for segment in segments:
        for r in segment["rows"]:
            copies[r["id"]].add((r["rank"], r["points_raw_u32"]))
    conflicts = [{"id": key, "values": sorted(values)}
                 for key, values in sorted(copies.items()) if len(values) > 1]
    return {"build": snap.build.name, "evidence": "tabelas_candidatas_id_slot",
            "stride_candidate": STRIDE, "anchor_ids": [e.id for e in anchors],
            "bytes_scanned": scanned, "seed_count": len(seeds),
            "segments": segments, "conflicts": conflicts,
            "authoritative_table": None, "homologated": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchor", type=int, action="append", default=[])
    parser.add_argument("--full", action="store_true", help="Mostrar todos os registros")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        index = build_index(mem, snap)
        date = read_game_date(mem, snap.build.name)
        result = probe(mem, index, anchor_ids=args.anchor)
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
