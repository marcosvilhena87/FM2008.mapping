"""Sonda experimental de descritor FIFA; nunca escreve nem escolhe autoridade.

O marcador anterior ao descritor foi observado apenas na build 52395.
Os limites são filtros diagnósticos, não especificação do jogo.
"""
from collections import Counter
from struct import pack, unpack

from .loader import LoadError, exact, word
from .player_capture import CaptureReads
from .player_info import read_game_date
from dataclasses import dataclass
from datetime import date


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


MARKERS = {"v8_0_2v1": 0x01557c70}
MIN_COUNT = 8
MAX_CAPACITY = 4096
MAX_HEADERS = 128
HEADER_SIZE = 16
# 52395: 0x10db3d5/0x10db3d9 comparam WORDs e 0x10db401 incrementa
# somente +8. Preservar os 16 bytes integrais nas releituras de estabilidade.
HEADER_FORMAT = "<IIH2xH2x"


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
                _, ptr, count, capacity = unpack(HEADER_FORMAT, raw)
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


def probe(source, index, *, diagnose=False):
    snap = index.snapshot
    marker = MARKERS.get(snap.build.name) if snap else None
    if marker is None:
        raise LoadError("Marcador FIFA não comprovado nesta build")
    _, by_slot = _catalog(index)
    by_ptr = {e.ptr: e for e in by_slot.values()}
    snap.validate(source)
    headers, intervals, scanned, hits = _scan(source, marker, len(snap.nations))
    rejected, results, accepted_captures = Counter(), [], []
    diagnostics = []

    def bounded(capture, addr, size):
        if not (0x10000 <= addr <= 2**32-size
                and any(a <= addr and addr+size <= b for a,b in intervals)):
            raise LoadError("Intervalo fora dos blocos lidos")
        return exact(capture, addr, size)

    def inspect_rejected(address, header, strict_reason):
        # Captura separada, explicitamente diagnóstica; nunca promove o candidato.
        capture = CaptureReads(source)
        _, vector, count, capacity = unpack(HEADER_FORMAT, header)
        report = {"descriptor_address": hex(address+4), "vector": hex(vector),
                  "count": count, "capacity_candidate": capacity,
                  "strict_rejection": strict_reason, "rows": []}
        seen_ids, seen_records, seen_previous, reasons = set(), set(), set(), Counter()
        last_points = None
        try:
            if bounded(capture, address, HEADER_SIZE) != header:
                raise LoadError("Descritor alterado desde a busca")
            pointers = unpack(f"<{count}I", bounded(capture, vector, count*4))
        except (OSError, LoadError) as exc:
            if capture.changed:
                raise
            report["diagnostic_error"] = str(exc) if isinstance(exc, LoadError) else "Leitura inacessível"
            return report
        for rank, ptr in enumerate(pointers, 1):
            item = {"expected_rank": rank, "address": hex(ptr)}
            issues = []
            if ptr % 4 or ptr in seen_records:
                issues.append("registro_desalinhado_ou_repetido")
            if ptr % 4 == 0:
                try:
                    raw = bounded(capture, ptr, 16)
                    nation, actual_rank, points, variation = unpack("<IHHh", raw[:10])
                    previous_rank = actual_rank+variation
                    item.update(nation_ptr=hex(nation), actual_rank=actual_rank,
                                points_raw_u32=int.from_bytes(raw[6:10], "little"),
                                points_u16=points, variation_i16=variation,
                                previous_rank_candidate=previous_rank,
                                word_6_u16=int.from_bytes(raw[6:8], "little"),
                                word_8_u16=int.from_bytes(raw[8:10], "little"),
                                word_10_u16=int.from_bytes(raw[10:12], "little"),
                                word_12_u16=int.from_bytes(raw[12:14], "little"),
                                word_14_u16=int.from_bytes(raw[14:16], "little"),
                                raw_hex=raw.hex(" "))
                    e = by_ptr.get(nation)
                    if e is None:
                        issues.append("nation_nao_resolvida")
                    else:
                        item.update(id=e.id, name=e.name, slot=e.slot)
                        if e.id in seen_ids:
                            issues.append("id_repetido")
                        seen_ids.add(e.id)
                        if (word(capture, snap.nations_vector+4*e.slot) != nation
                                or word(capture, nation+20) != e.id):
                            issues.append("identidade_nation_alterada")
                    if rank != actual_rank:
                        issues.append("ordem_divergente")
                    if not 1 <= previous_rank <= count:
                        issues.append("posicao_anterior_fora_da_faixa")
                    elif previous_rank in seen_previous:
                        issues.append("posicao_anterior_repetida")
                    seen_previous.add(previous_rank)
                    if last_points is not None and points > last_points:
                        issues.append("pontos_fora_de_ordem")
                    last_points = points
                except (OSError, LoadError):
                    if capture.changed:
                        raise
                    issues.append("leitura_ilegivel_ou_fora_dos_blocos")
            seen_records.add(ptr)
            item["issues"] = issues
            reasons.update(issues)
            report["rows"].append(item)
        snap.validate(capture)
        capture.verify()
        accepted_captures.append(capture)
        report["issue_counts"] = dict(reasons)
        report["stable_diagnostic"] = True
        return report

    for address, header in sorted(headers.items()):
        capture = CaptureReads(source)
        _, vector, count, capacity = unpack(HEADER_FORMAT, header)
        rows, seen_ids, seen_records, seen_previous = [], set(), set(), set()
        last_points = None
        try:
            if bounded(capture, address, HEADER_SIZE) != header:
                raise LoadError("Descritor alterado desde a busca")
            pointers = unpack(f"<{count}I", bounded(capture, vector, count*4))
            for rank, ptr in enumerate(pointers, 1):
                if ptr % 4 or ptr in seen_records:
                    raise LoadError("Registro desalinhado ou repetido")
                raw = bounded(capture, ptr, 10)
                nation, actual_rank, points, variation = unpack("<IHHh", raw)
                e = by_ptr.get(nation)
                previous_rank = actual_rank+variation
                if e is None or e.id in seen_ids or rank != actual_rank:
                    raise LoadError("Identidade ou posição divergente")
                # A captura longitudinal 52395 confirmou uma permutação das
                # posições anteriores. Manter filtro conservador para novas
                # carreiras/entradas no ranking ainda não investigadas.
                if not 1 <= previous_rank <= count or previous_rank in seen_previous:
                    raise LoadError("Posição anterior inválida ou repetida")
                if last_points is not None and points > last_points:
                    raise LoadError("Pontuação fora da ordem decrescente")
                seen_previous.add(previous_rank)
                last_points = points
                if (word(capture, snap.nations_vector+4*e.slot) != nation
                        or word(capture, nation+20) != e.id):
                    raise LoadError("Identidade Nation alterada")
                rows.append({"rank": rank, "id": e.id, "name": e.name,
                             "slot": e.slot, "points_u16": points,
                             "variation_i16": variation,
                             "previous_rank_candidate": previous_rank,
                             # Compatibilidade com relatórios históricos.
                             # Não é uma pontuação de 32 bits.
                             "points_raw_u32": int.from_bytes(raw[6:10], "little"),
                             "address": hex(ptr)})
                seen_ids.add(e.id)
                seen_records.add(ptr)
        except (OSError, LoadError) as exc:
            if capture.changed:
                raise
            reason = str(exc) if isinstance(exc, LoadError) else "Leitura inacessível"
            rejected[reason] += 1
            if diagnose:
                diagnostics.append(inspect_rejected(address, header, reason))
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
            "record_layout": "nation_u32_rank_u16_points_u16_variation_i16",
            "points_raw_u32_semantics": "palavra_bruta_sobreposta_legado",
            "marker_hits": hits, "header_candidates": len(headers),
            "rejected": dict(rejected), "descriptors": results,
            "candidate_diagnostics": diagnostics,
            "authoritative_table": None, "homologated": False}


@dataclass(frozen=True)
class FifaRankingRow:
    rank: int
    id: int
    name: str
    points: int
    variation: int


@dataclass(frozen=True)
class FifaRankingSnapshot:
    build: str
    game_date: date
    rows: tuple[FifaRankingRow, ...]

    @classmethod
    def read(cls, source, index):
        snap = index.snapshot
        if not snap or snap.build.name not in MARKERS:
            raise LoadError("Marcador FIFA não comprovado nesta build")
        before = read_game_date(source, snap.build.name)
        if before is None:
            raise LoadError("Data da partida indisponível")
        result = probe(source, index)
        if read_game_date(source, snap.build.name) != before:
            raise LoadError("Data da partida mudou")
        descriptors = result["descriptors"]
        if not descriptors:
            raise LoadError("Ranking FIFA indisponível ou inválido; abra Campeonato do Mundo > Rankings Mundiais e tente novamente")
        if len(descriptors) != 1 or result["header_candidates"] != 1:
            raise LoadError("Descritores FIFA ambíguos; consulta recusada")
        rows = tuple(FifaRankingRow(r["rank"], r["id"], r["name"],
                                    r["points_u16"], r["variation_i16"])
                     for r in descriptors[0]["rows"])
        return cls(snap.build.name, before, rows)
