"""Conferência offline do fm.exe 52395 conhecido. Não executa o binário."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json

HASH = "157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d"


def inspect(image):
    if sha256(image).hexdigest() != HASH:
        raise ValueError("Executável diferente da amostra 52395")
    # Neste PE as seções consultadas têm offset de arquivo igual ao RVA.
    def u(addr):
        return unpack_from("<I", image, addr-0x400000)[0]

    def name(td):
        at = td-0x400000+8
        return image[at:image.index(0, at)].decode("ascii")

    def describe(table):
        locator = u(table-4)
        hierarchy = u(locator+16)
        bases = []
        for i in range(u(hierarchy+8)):
            entry = u(u(hierarchy+12)+4*i)
            kind = name(u(entry))
            if kind.startswith((".?AVACTUAL_", ".?AVPERSON@", ".?AVPLAYER@", ".?AVNON_PLAYER@")):
                bases.append(dict(type=kind, contained=u(entry+4),
                                  pmd=unpack_from("<iii", image, entry+8-0x400000)))
        return dict(name=name(u(locator+12)), offset=u(locator+4), bases=bases)

    result = {}
    for v in (0x15ab414, 0x15ea0d4, 0x15e9fc4, 0x15e9cdc, 0x15e9c64):
        result[hex(v)] = describe(v)
    result["vbtable"] = unpack_from("<iii", image, 0x15ea338-0x400000)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    print(json.dumps(inspect(parser.parse_args().exe.read_bytes()), indent=2))
