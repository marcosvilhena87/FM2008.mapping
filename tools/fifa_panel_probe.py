"""Validação do painel FIFA em leitura com Rankings Mundiais aberto.

fm.exe PE32 i386 base 0x400000, SHA-256
157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d.
RTTI MSVC via vftable[-1], CompleteObjectLocator +12 e TypeDescriptor +8.
0x1557c70 (.rdata, RVA 0x1157c70) identifica CLIENT_FIFA_RANKING_ARRAY.
Única ocorrência literal em arquivo +0x546fc3, instrução VA 0x946fc1.
FIFA_RANKINGS_PANEL (0x9470e0) instala quatro tabelas virtuais e chama
0x946f90 em 0x94713f com this+0x90. Destruição correspondente em 0x947068.
O laço 0x947f52..0x947f92 compara 16 bits em painel+0x98. Conservamos
o filtro de 32 bits de fifa.probe. Sem suporte a relocação. Investigar
a chamada 0x947ff4 para 0x760eb0 com this+0x90 e repetir após recarga.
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


def self_test():
    base = 0x10000
    data = {base+k: pack("<I", v) for k, v in TABLES.items()}
    data[base+144] = pack("<4I", 0x1557c70, 0x20000, 1, 50)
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
    print("OK: painel sintético e seis mudanças detectadas")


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
        if result["header_candidates"] != 1 or len(result["descriptors"]) != 1:
            raise LoadError("Painel ausente ou ambíguo. Confira Rankings Mundiais.")
        d = result["descriptors"][0]
        base = int(d["marker_address"], 16) - 0x90
        vector = int(d["vector"], 16)
        header = pack("<4I", 0x1557c70, vector, d["count"], d["capacity_candidate"])
        pointers = b"".join(pack("<I", int(r["address"], 16)) for r in d["rows"])
        check(lambda a, n: exact(mem, a, n), base, header, vector, pointers)
        snap.validate(mem)
        if not date or date != read_game_date(mem, build):
            raise LoadError("Data indisponível ou alterada")
        print(json.dumps(dict(panel=hex(base), build=build, date=date.isoformat(),
                              count=d["count"], evidence="painel_cliente_compativel",
                              persistent_source=None), indent=2))


if __name__ == "__main__":
    main()
