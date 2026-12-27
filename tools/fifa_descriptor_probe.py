"""Sonda experimental de descritor FIFA; nunca escreve nem escolhe autoridade.

O marcador anterior ao descritor foi observado apenas na build 52395.
Os limites são filtros diagnósticos, não especificação do jogo.
"""
import argparse
from collections import Counter
import json
from struct import pack, unpack

from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, exact, load, word
from src.fm2008.player_capture import CaptureReads
from src.fm2008.player_info import read_game_date
from tools.fifa_probe import _catalog

MARKERS = {"v8_0_2v1": 0x01557c70}
MIN_COUNT = 8
MAX_CAPACITY = 4096
MAX_HEADERS = 128
HEADER_SIZE = 16


def _scan(source, marker, max_count):
    needle = pack("<I", marker)
    headers, intervals = {}, []
    carry, last_end, scanned, hits = b"", None, 0, 0
    for address, block in source.blocks():
        block = bytes(block)
        if not block:
            continue
        if last_end != address:
            carry = b""
            intervals.append([address, address+len(block)])
        else:
            intervals[-1][1] = address+len(block)
        data = carry+block
        base = address-len(carry)
        scanned += len(block)
        pos = data.find(needle)
        while pos >= 0:
            at = base+pos
            if at % 4 == 0 and pos+HEADER_SIZE <= len(data):
                # Carry mantém só 15 bytes; header completo não se repete.
                hits += 1
                raw = data[pos:pos+HEADER_SIZE]
                _, ptr, count, capacity = unpack("<4I", raw)
                if (MIN_COUNT <= count <= max_count
                        and count <= capacity <= MAX_CAPACITY
                        and ptr % 4 == 0
                        and 0x10000 <= ptr <= 2**32-count*4):
                    headers[at] = raw
                    if len(headers) > MAX_HEADERS:
                        raise LoadError("Excesso de descritores FIFA candidatos")
            pos = data.find(needle, pos+1)
        carry = data[-(HEADER_SIZE-1):]
        last_end = address+len(block)
    return headers, intervals, scanned, hits


def probe(source, index):
    snap = index.snapshot
    marker = MARKERS.get(snap.build.name) if snap else None
    if marker is None:
        raise LoadError("Marcador FIFA não comprovado nesta build")
    _, by_slot = _catalog(index)
    by_ptr = {e.ptr: e for e in by_slot.values()}
    snap.validate(source)
    headers, intervals, scanned, hits = _scan(source, marker, len(snap.nations))
    rejected, results, accepted_captures = Counter(), [], []

    def bounded(capture, addr, size):
        if not (0x10000 <= addr <= 2**32-size
                and any(a <= addr and addr+size <= b for a,b in intervals)):
            raise LoadError("Intervalo fora dos blocos lidos")
        return exact(capture, addr, size)

    for address, header in sorted(headers.items()):
        capture = CaptureReads(source)
        _, vector, count, capacity = unpack("<4I", header)
        rows, seen_ids, seen_records = [], set(), set()
        try:
            if bounded(capture, address, HEADER_SIZE) != header:
                raise LoadError("Descritor alterado desde a busca")
            pointers = unpack(f"<{count}I", bounded(capture, vector, count*4))
            for rank, ptr in enumerate(pointers, 1):
                if ptr % 4 or ptr in seen_records:
                    raise LoadError("Registro desalinhado ou repetido")
                nation, actual_rank, points = unpack("<IHI", bounded(capture, ptr, 10))
                e = by_ptr.get(nation)
                if (e is None or e.id in seen_ids or rank != actual_rank
                        or points > 0xffff):
                    raise LoadError("Identidade, posição ou pontos divergentes")
                if (word(capture, snap.nations_vector+4*e.slot) != nation
                        or word(capture, nation+20) != e.id):
                    raise LoadError("Identidade Nation alterada")
                rows.append({"rank": rank, "id": e.id, "name": e.name,
                             "slot": e.slot, "points_raw_u32": points,
                             "address": hex(ptr)})
                seen_ids.add(e.id)
                seen_records.add(ptr)
        except (OSError, LoadError) as exc:
            if capture.changed:
                raise
            rejected[str(exc) if isinstance(exc, LoadError) else "Leitura inacessível"] += 1
            continue
        # Uma captura alterada nunca é publicada como válida.
        snap.validate(capture)
        capture.verify()
        accepted_captures.append(capture)
        results.append({"marker_address": hex(address),
                        "descriptor_address": hex(address+4),
                        "vector": hex(vector), "count": count,
                        "capacity_candidate": capacity, "rows": rows})
    snap.validate(source)
    for capture in accepted_captures:
        capture.verify()
    return {"build": snap.build.name, "evidence": "descritor_fifa_candidato",
            "marker_observed": hex(marker), "bytes_scanned": scanned,
            "marker_hits": hits, "header_candidates": len(headers),
            "rejected": dict(rejected), "descriptors": results,
            "authoritative_table": None, "homologated": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Mostrar todos os registros")
    args = parser.parse_args()
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        index = build_index(mem, snap)
        date = read_game_date(mem, snap.build.name)
        result = probe(mem, index)
        if read_game_date(mem, snap.build.name) != date:
            raise LoadError("Data da partida mudou")
        result.update(private=private, game_date=date.isoformat() if date else None)
        if not args.full:
            for descriptor in result["descriptors"]:
                descriptor["rows"] = descriptor["rows"][:15]
        print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
