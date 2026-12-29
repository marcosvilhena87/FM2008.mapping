"""Validação do painel FIFA em leitura com Rankings Mundiais aberto.

fm.exe PE32 i386 base 0x400000, SHA-256
157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.
RTTI MSVC via vftable[-1], CompleteObjectLocator +12 e TypeDescriptor +8.
0x1557c70 (.rdata, RVA 0x1157c70) identifica CLIENT_FIFA_RANKING_ARRAY.
Única ocorrência literal em arquivo +0x546fc3, instrução VA 0x946fc1.
FIFA_RANKINGS_PANEL (0x9470e0) instala quatro tabelas virtuais e chama
0x946f90 em 0x94713f com this+0x90. Destruição correspondente em 0x947068.
O laço 0x947f52..0x947f92 compara 16 bits em painel+0x98. Quantidade e capacidade são palavras de 16 bits. Sem suporte a relocação. Evidência da execução Windows de ead418e,
05/02/2007 no jogo: 284319744 bytes, 6 marcadores, 1 cabeçalho, 1 painel
compatível (208 linhas), sem rejeições. A primeira falha segue sem causa
determinada. Endereços de sessão não são usados para resolução.

Correção da análise estática: 0x947fc0 pertence a FINANCE_HISTORY_PANEL
(vftable 0x1557f94 +0x14). Descartar a pista 0x947ff4 -> 0x760eb0.
FIFA_RANKINGS_PANEL (0x1557cf4 +0x14) -> 0x947240, evento 0x35,
extrai 'mesg' e chama 0x760730 em 0x94728e com this+0x90.
0x76074d/0x7607c5: resolução via 0xc2f6e0. 0x76075e pede 12 bytes
por registro cliente, independentemente do espaçamento de 24 observado.
Referência +0, leituras +4/+6/+8 via 0xf44cf0 (2 bytes, troca condicional
de ordem). Comparador 0x7605f0 usa +6 com sinal em ordem decrescente.
Isso corrobora posição/pontos/variação no cliente. +10 não identificado.
Próxima etapa: rastrear o produtor da mensagem 0x35. A origem persistente
e o formato no arquivo de partida continuam indeterminados.
"""
import argparse
import json
from struct import pack

TABLES = {0: 0x1557cf4, 16: 0x1557ce0, 20: 0x1557cb8, 24: 0x1557cac}


def check(read, base, header, vector, pointers):
    if base < 0x10000 or base % 4 or base + 160 > 2**32:
        raise ValueError("Base inválida")
    checks = [(base + off, pack("<I", ptr)) for off, ptr in TABLES.items()]
    checks.extend([(base + 144, header), (vector, pointers)])
    for sequence in (checks, reversed(checks)):
        for address, expected in sequence:
            if read(address, len(expected)) != expected:
                raise ValueError("Painel divergente ou instável em " + hex(address))


def classify(hits, headers, accepted, matches):
    if not hits:
        return "marcador_nao_observado"
    if not headers:
        return "sem_cabecalho_valido"
    if not accepted:
        return "descritores_rejeitados"
    if not matches:
        return "nenhum_painel_confirmado"
    if matches > 1:
        return "multiplos_paineis"
    if headers != 1 or accepted != 1:
        return "painel_compativel_com_outros_candidatos"
    return "painel_cliente_compativel"


def diagnose(result, read, errors):
    panels = []
    for d in result["descriptors"]:
        base = int(d["marker_address"], 16) - 0x90
        vector = int(d["vector"], 16)
        header = pack("<4I", 0x1557c70, vector, d["count"], d["capacity_candidate"])
        pointers = b"".join(pack("<I", int(r["address"], 16)) for r in d["rows"])
        item = dict(panel=hex(base), count=d["count"], compatible=False)
        try:
            raw = read(base + 144, 16)
            if len(raw) != 16 or raw[:10] != header[:10] or raw[12:14] != header[12:14]:
                raise ValueError("Cabeçalho divergente")
            check(read, base, raw, vector, pointers)
            item["compatible"] = True
        except errors as exc:
            item["reason"] = str(exc)
        panels.append(item)
    report = {k: result[k] for k in ("marker_hits", "header_candidates",
                                      "bytes_scanned", "rejected")}
    matches = sum(p["compatible"] for p in panels)
    status = classify(result["marker_hits"], result["header_candidates"],
                      len(panels), matches)
    report.update(status=status, accepted=len(panels), matches=matches,
                  panels=panels, persistent_source=None, homologated=False)
    return report


def self_test():
    base = 0x10000
    data = {base+k: pack("<I", v) for k, v in TABLES.items()}
    data[base+144] = pack("<4I", 0x1557c70, 0x20000, 0x20650001, 0x61200032)
    data[0x20000] = pack("<I", 0x30000)
    args = base, data[base+144], 0x20000, data[0x20000]
    check(lambda a, n: data[a], *args)
    for target in data:
        seen = set()

        def changing(a, n):
            if a == target and a in seen:
                return bytes(n)
            seen.add(a)
            return data[a]

        try:
            check(changing, *args)
        except ValueError:
            continue
        raise AssertionError(hex(target))
    d = dict(marker_address="0x10090", vector="0x20000", count=1,
             capacity_candidate=50, rows=[dict(address="0x30000")])
    result = dict(marker_hits=2, header_candidates=2, bytes_scanned=4096,
                  rejected={"teste": 1}, descriptors=[d])
    read = lambda a, n: data[a]
    report = diagnose(result, read, (ValueError,))
    if report["matches"] != 1 or report["status"] != "painel_compativel_com_outros_candidatos":
        raise AssertionError(report)
    data[base] = bytes(4)
    if diagnose(result, read, (ValueError,))["matches"]:
        raise AssertionError("Tabela divergente aceita")
    print("OK: painel, seis mudanças, candidatos concorrentes e divergência")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    if parser.parse_args().self_test:
        return self_test()
    from src.fm2008.entities import build_index
    from src.fm2008.loader import load, LoadError, exact
    from src.fm2008.player_info import read_game_date
    from src.fm2008.fifa import probe
    from src.fm2008.windows import game
    with game() as (mem, version, private):
        snap = load(mem, version, private, include_nations=True)
        build = snap.build.name
        if build != "v8_0_2v1":
            raise LoadError("Somente build 52395")
        date = read_game_date(mem, build)
        result = probe(mem, build_index(mem, snap))
        report = diagnose(result, lambda a, n: exact(mem, a, n),
                          (ValueError, LoadError, OSError))
        snap.validate(mem)
        if not date or date != read_game_date(mem, build):
            raise LoadError("Data indisponível ou alterada")
        report.update(build=build, date=date.isoformat())
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
