"""Fase 14.5, diagnóstico somente leitura da simulação FIFA (52395).
VAs preferidas do fm.exe SHA-256
157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.

0xd9fe10 monta 0x35, chama 0x760630 e envia via 0xf66280.
0x760630 enumera via 0xc21b70/0xc21810, exige DWORD +c8 e BYTE +f8
não nulos, envia identidade via 0xc21480 e duas palavras via 0xf451b0.
+184 hex indica quantidade do histórico em +17c hex. Se houver entradas,
a variação usa o último valor menos a posição atual, senão zero.
Cliente 0x947240 -> 0x760730. Não confundir offsets de Nation e cliente.

0xe3137d chama 0xe30ed0, 0xe3138a armazena resultado não negativo
em +17a. Comparador 0xca6284 usa 16 bits com sinal. 0xe31432 chama
0xca58f0 que pode arquivar posição anterior e grava +178. Leitura
0xca90c3/0xca90d9 e saída 0xca9f74/0xca9f8d corroboram serialização
pareada. Isso não localiza bytes em arquivo nem comprova persistência.

Coleta Windows reportada em 4df7972, 52395, data do jogo 05/02/2007.
Com --panel: 208/208, zero divergências. Sem --panel após sair da tela:
mesmo SHA-256 de ID, posição e pontos ordenados por ID nas duas leituras:
5bb7f952eddf69ede294162ed97c916a9833c79be3548c9b3778393cacf8fbe6.
Ambas: 12 zeros, 21 excluídos, 230 slots, último não nulo fora da amostra.
A sonda não observa a tela ativa. Reinício e atualização ainda pendentes.
--tail examina separadamente o último slot sem alterar o cálculo do hash.

Coleta --tail de 963dab0 na mesma data e build, mesmo hash. Slot 229:
ID lido 62003815, ponteiro distinto, primeira palavra igual à de 229
outros ponteiros, ausente do ranking, +200 e +248 nulos. A entrada
não satisfaz os filtros. Contabilidade desta amostra: 208 classificados,
21 excluídos na consulta principal e 1 excluído no teste separado.
Não inferir nome, sentinela ou regra geral para o último slot.
Não alterar o limite global de indexação a partir desta observação.

Repetição do protocolo de reinício (05/02/2007): mesmo hash, contagens
e diagnóstico da cauda. A transcrição não atesta PID, reinício ou tela.
--save grava somente JSON local exclusivo. --against exige mesma build,
data posterior e hash de linhas consistente. Usar a mesma carreira.
Coleta Windows 8ffda1d de 05/02 a 05/03/2007: 208 IDs comuns, 151
alterados (68 ambos, 40 só posição, 43 só pontos), 57 iguais. Março:
e3cd9d4c303e9e03131e0cb4d76ad88f6a40353eae831073da5031353422ba5d.
Zero cabeçalhos candidatos em março. Sem comparação com painel nessa coleta.
Reteste 0cb9fe7: 6 marcadores em 318459904 bytes, nenhum cabeçalho.
Diagnóstico na mesma passagem, sem seguir referências rejeitadas.
Na coleta e9e6f0f apenas o quinto marcador apresentou 208/400 em 16 bits.
A inserção nativa 0x10db3d0 confirma WORD em +8/+12. Valores de 32 bits
são mantidos apenas para diagnóstico. Reteste 6aae6f7 em 05/03/2007: painel e Nation
208/208 sem divergências de posição ou pontos. Variação contra fevereiro
208 conferidas, zero ausentes ou divergentes. Histórico ainda não lido.
0xcad183 instala LOOP_ARRAY em Nation+380. 0x760c00 aloca 48 bytes,
0x760d40 lê palavras com índice circular módulo 24.
Usar --against com a classificação imediatamente anterior para testar
a variação. O programa não verifica continuidade da carreira ou do mês.

Comparar --panel com execução sem opção após fechar o painel, depois
reiniciar e carregar a mesma partida antes de abrir Rankings. Conferir
data, total, exclusões, erros e SHA-256. Repetir após atualização.
"""
import argparse
import hashlib
import json
from struct import pack, unpack


def last_position(read, ptr):
    raw = read(ptr+380, 13)
    tag, data, count, start = unpack("<IIB3xB", raw)
    if tag != 0x152488c or count > 24 or start >= 24:
        raise ValueError("Descritor histórico incompatível")
    if not count:
        return count, start, data, None
    if data < 65536 or data % 2 or data + 48 > 2**32:
        raise ValueError("Vetor histórico inválido")
    slot = (start + count - 1) % 24
    return count, start, data, unpack("<H", read(data + 2*slot, 2))[0]


def history_report(history, previous):
    from collections import Counter
    diff, checked = [], 0
    for country, (_, _, _, rank) in history.items():
        old = previous["rows"].get(str(country))
        if rank is None or old is None:
            continue
        checked += 1
        if rank != old[0]:
            diff.append(dict(id=country, expected=old[0], actual=rank))
    return dict(checked=checked, missing=len(history)-checked, differences=len(diff),
                examples=diff[:5], lengths=dict(Counter(v[0] for v in history.values())))


def collect(read, nations, history=None):
    rows, excluded, skipped = {}, 0, []
    for slot, ptr in enumerate(nations):
        if not ptr:
            continue
        if not 0x10000 <= ptr <= 2**32 - 380:
            raise ValueError("Ponteiro inválido no slot %d" % slot)
        if read(ptr + 200, 4) == bytes(4) or read(ptr + 248, 1) == bytes(1):
            excluded += 1
            continue
        country, = unpack("<I", read(ptr + 20, 4))
        rank, points = unpack("<HH", read(ptr + 376, 4))
        if country in rows or not country:
            raise ValueError("ID nulo ou duplicado no slot %d" % slot)
        if history is not None:
            history[country] = last_position(read, ptr)
        rows[country] = (rank, points)
        if points > 32767:
            skipped.append(country)
    return rows, excluded, skipped


def compare(rows, panel):
    expected = {r["id"]: (r["rank"], r["points_u16"]) for r in panel}
    if len(expected) != len(panel) or not expected:
        raise ValueError("Painel vazio ou ID repetido")
    diff = [dict(id=i, nation=rows.get(i), panel=expected.get(i))
            for i in sorted(rows.keys() | expected.keys())
            if rows.get(i) != expected.get(i)]
    return dict(panel_count=len(panel), differences=len(diff), examples=diff[:10])


def report(sample):
    rows, excluded, suspect = sample
    blob = b"".join(pack("<IHH", i, *rows[i]) for i in sorted(rows))
    return dict(count=len(rows), excluded=excluded, high_bit_ids=suspect,
                contiguous=bool(rows) and sorted(x[0] for x in rows.values())
                == list(range(1, len(rows)+1)),
                zero_points=sum(p == 0 for _, p in rows.values()),
                sha256=hashlib.sha256(blob).hexdigest(), homologated=False)


def tail_probe(read, slots, rows):
    ptr = slots[-1]
    if not ptr:
        return {"state": "null"}
    if ptr in slots[:-1]:
        return {"state": "duplicate_pointer", "slot": slots.index(ptr)}
    if ptr < 65536 or ptr + 380 > 2**32 or ptr % 4:
        return {"state": "invalid_pointer"}
    tag = read(ptr, 4)
    peers = {p for p in slots[:-1] if p and read(p, 4) == tag}
    if len(peers) < 2:
        return {"state": "unconfirmed_type", "peers": len(peers)}
    country, = unpack("<I", read(ptr+20, 4))
    result = dict(state="candidate", id=country, peers=len(peers),
                  id_in_ranking=country in rows,
                  filter_200=read(ptr+200, 4) != bytes(4),
                  filter_248=read(ptr+248, 1) != bytes(1))
    if result["filter_200"] and result["filter_248"]:
        result["rank"], result["points"] = unpack("<HH", read(ptr+376, 4))
    return result


def snapshot(build, day, sample):
    info = report(sample)
    if not info["contiguous"] or info["high_bit_ids"]:
        raise ValueError("Amostra fora dos critérios de comparação")
    return dict(build=build, date=day, sha256=info["sha256"],
                rows={str(k): list(v) for k, v in sample[0].items()})


def delta(old, new):
    from datetime import date
    if old["build"] != new["build"] or date.fromisoformat(old["date"]) >= date.fromisoformat(new["date"]):
        raise ValueError("Exige a mesma build e data posterior à referência")
    a, b = old["rows"], new["rows"]
    restored = {int(k): tuple(v) for k, v in a.items()}
    if snapshot(old["build"], old["date"], (restored, 0, [])) != old:
        raise ValueError("Referência inconsistente")
    common = sorted(a.keys() & b.keys(), key=int)
    changed = [k for k in common if a[k] != b[k]]
    return dict(previous_date=old["date"], changed=len(changed),
                rank_changes=sum(a[k][0] != b[k][0] for k in common),
                points_changes=sum(a[k][1] != b[k][1] for k in common),
                entered=sorted(b.keys()-a.keys()), left=sorted(a.keys()-b.keys()),
                examples=[dict(id=k, before=a[k], after=b[k]) for k in changed[:5]])


def variation_check(previous, rows):
    mismatches = []
    checked = 0
    for row in rows:
        old = previous["rows"].get(str(row["id"]))
        if old is None:
            continue
        checked += 1
        expected = old[0] - row["rank"]
        if expected != row["variation_i16"]:
            mismatches.append(dict(id=row["id"], expected=expected,
                                   actual=row["variation_i16"]))
    return dict(checked=checked, missing=len(rows)-checked,
                differences=len(mismatches), examples=mismatches[:5])


class HeaderAudit:
    """Observa blocos da sonda original sem modificar os dados ou a seleção."""
    def __init__(self, mem, marker, maximum, minimum, capacity_limit):
        self.mem = mem
        self.needle = pack("<I", marker)
        self.minimum, self.maximum = minimum, maximum
        self.capacity_limit = capacity_limit
        self.details = []

    def read(self, address, size):
        return self.mem.read(address, size)

    def blocks(self):
        carry, end = b"", None
        for address, block in self.mem.blocks():
            if block:
                if address != end:
                    carry = b""
                data = carry + bytes(block)
                base = address - len(carry)
                pos = data.find(self.needle, max(0, len(carry)-15))
                while pos >= 0 and pos + 16 <= len(data) and len(self.details) < 32:
                    if (base + pos) % 4 == 0:
                        self.record(data, pos, base + pos)
                    pos = data.find(self.needle, pos + 1)
                carry = data[-159:]
                end = address + len(block)
            yield address, block

    def record(self, data, pos, address):
        ptr, n32, cap32 = unpack("<III", data[pos+4:pos+16])
        n, cap = n32 & 65535, cap32 & 65535
        reasons = []
        if not self.minimum <= n <= self.maximum:
            reasons.append("count")
        if not n <= cap <= self.capacity_limit:
            reasons.append("capacity")
        if ptr % 4:
            reasons.append("alignment")
        if not 65536 <= ptr <= 2**32 - 4*n:
            reasons.append("vector_range")
        tables = ((0, 0x1557cf4), (16, 0x1557ce0), (20, 0x1557cb8), (24, 0x1557cac))
        matches = None
        if pos >= 144:
            matches = sum(data[pos-144+k:pos-140+k] == pack("<I", v) for k, v in tables)
        self.details.append(dict(marker=hex(address), panel_tables=matches,
                                 count32=n32, capacity32=cap32, count16=n & 65535,
                                 capacity16=cap & 65535, failed=reasons))


def test_headers():
    marker = 0x1557c70
    raw = bytearray(160)
    for off, value in [(0, 0x1557cf4), (16, 0x1557ce0), (20, 0x1557cb8), (24, 0x1557cac)]:
        raw[off:off+4] = pack("<I", value)
    raw[144:] = pack("<4I", marker, 65536, 543490256, 1629487504)
    raw.extend(pack("<4I", marker, 3, 65536+208, 0))

    class Source:
        def blocks(self):
            for i in range(0, len(raw), step):
                yield 65536+i, raw[i:i+step]

    for step in (1, 7, 16, 149, 160, 512):
        monitor = HeaderAudit(Source(), marker, 230, 8, 4096)
        list(monitor.blocks())
        a, b = monitor.details
        if a["panel_tables"] != 4 or a["failed"] or b["count16"] != 208 or len(b["failed"]) != 3:
            raise AssertionError(monitor.details)


def self_test():
    test_headers()
    for n in range(25):
        for start in range(24):
            data = pack("<IIB3xB", 0x152488c, 65536, n, start)
            values = list(range(1, 25))
            expected = (values[start:]+values[:start])[n-1] if n else None
            def reader(address, size):
                return data if size == 13 else pack("<H", values[(address-65536)//2])
            if last_position(reader, 0x20000)[3] != expected:
                raise AssertionError("Histórico circular")
    mem = {}
    for i in range(4):
        p = 65536 + i*512
        mem[p+200] = pack("<I", i != 2)
        mem[p+248] = bytes([i != 3])
        mem[p+20] = pack("<I", i+1)
        mem[p+376] = pack("<HH", i+1, 120 if not i else 0)
    ptrs = [65536, 66048, 66560, 67072, 0]
    read = lambda a, n: mem[a][:n]
    sample = collect(read, ptrs)
    if sample != ({1: (1, 120), 2: (2, 0)}, 2, []):
        raise AssertionError(sample)
    panel = [dict(id=1, rank=1, points_u16=120), dict(id=2, rank=2, points_u16=0)]
    if compare(sample[0], panel)["differences"] or report(sample) != report(collect(read, reversed(ptrs))):
        raise AssertionError("Ordem ou comparação")
    panel[1]["points_u16"] = 1
    if compare(sample[0], panel)["differences"] != 1:
        raise AssertionError("Divergência")
    for p in ptrs[:-1]:
        mem[p] = pack("<I", 42)
    if tail_probe(read, ptrs, {})["state"] != "null":
        raise AssertionError("Nulo")
    if tail_probe(read, ptrs[:-1], {})["filter_248"]:
        raise AssertionError("Filtro final")
    if tail_probe(read, ptrs+[65536], {})["slot"] != 0:
        raise AssertionError("Duplicação")
    if tail_probe(read, ptrs[1:4]+[65536], sample[0])["points"] != 120:
        raise AssertionError("Elegível")
    old = snapshot("test", "2007-02-05", sample)
    new = snapshot("test", "2007-03-05", ({1: (2, 100), 2: (1, 120)}, 0, []))
    if delta(old, new)["rank_changes"] != 2:
        raise AssertionError("Comparação")
    test_rows = [dict(id=1, rank=2, variation_i16=-1),
                 dict(id=2, rank=1, variation_i16=1)]
    if variation_check(old, test_rows)["differences"]:
        raise AssertionError("Sinal")
    test_rows[0]["variation_i16"] = 0
    if variation_check(old, test_rows)["differences"] != 1:
        raise AssertionError("Variação")
    print("OK: histórico circular, cabeçalhos, filtros, zero, ordem, divergência e último slot")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--tail", action="store_true")
    parser.add_argument("--save", metavar="JSON")
    parser.add_argument("--against", metavar="JSON")
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()
    if args.history and not args.against:
        parser.error("--history requer --against")
    if args.self_test:
        return self_test()
    from src.fm2008.loader import load, exact, LoadError
    from src.fm2008.player_info import read_game_date
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        build = snap.build.name
        if build != "v8_0_2v1":
            raise LoadError("Somente 52395")
        date = read_game_date(mem, build)
        read = lambda a, n: exact(mem, a, n)
        def capture():
            size = len(snap.nations)
            if size < 2:
                raise LoadError("Vetor Nation vazio")
            current = unpack(f"<{size}I", read(snap.nations_vector, size * 4))
            if current != snap.nations:
                raise LoadError("Vetor Nation mudou")
            # Mesmo limite de entities.build_index. Registrar a cauda para auditoria.
            hist = {} if args.history else None
            return collect(read, current[:-1], hist), hist

        first, history = capture()
        result = report(first)
        def audit_tail():
            try:
                return tail_probe(read, snap.nations, first[0])
            except (LoadError, OSError):
                return {"state": "unreadable"}

        if args.tail:
            result["tail"] = audit_tail()
        panel_rows = None
        if args.panel:
            from src.fm2008.entities import build_index
            from src.fm2008.fifa import probe
            from src.fm2008.fifa import MARKERS, MIN_COUNT, MAX_CAPACITY
            audit = HeaderAudit(mem, MARKERS[build], len(snap.nations), MIN_COUNT, MAX_CAPACITY)
            panel = probe(audit, build_index(mem, snap))
            if panel["header_candidates"] == 1 and len(panel["descriptors"]) == 1:
                panel_rows = panel["descriptors"][0]["rows"]
                result.update(compare(first[0], panel_rows))
            else:
                result.update(panel_unavailable=True, headers=audit.details, marker_hits=panel["marker_hits"],
                              bytes_scanned=panel["bytes_scanned"], rejected=panel["rejected"],
                              candidates=panel["header_candidates"])
        if (first, history) != capture():
            raise LoadError("Leituras divergentes")
        if args.tail and result["tail"] != audit_tail():
            result["tail"] = {"state": "unstable"}
        snap.validate(mem)
        if not date or date != read_game_date(mem, build):
            raise LoadError("Data ausente ou instável")
        result.update(build=build, date=date.isoformat(), slots=len(snap.nations),
                      tail_nonzero=bool(snap.nations[-1]))
    if args.save or args.against:
        current = snapshot(build, date.isoformat(), first)
        if args.against:
            with open(args.against, encoding="utf-8") as stream:
                previous = json.load(stream)
            result["delta"] = delta(previous, current)
            if args.history:
                result["history"] = history_report(history, previous)
            if panel_rows is not None and result["differences"] == 0:
                result["variation"] = variation_check(previous, panel_rows)
        if args.save:
            with open(args.save, "x", encoding="utf-8") as stream:
                json.dump(current, stream, sort_keys=True)
            result["saved"] = args.save
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
