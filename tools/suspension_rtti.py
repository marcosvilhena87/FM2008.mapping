"""Confere assinaturas e chamadas no arquivo 52395 sem executá-lo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
from tools.injury_rtti import SHA


def inspect_image(image):
    if sha256(image).hexdigest() != SHA:
        raise ValueError("Executável diferente da imagem 52395")

    def word(addr):
        return unpack_from("<I", image, addr-0x400000)[0]

    def name(desc):
        pos = desc + 8 - 0x400000
        return image[pos:pos+128].split(b"\0")[0].decode("ascii")

    tables = {}
    for table in (0x15CAF08, 0x15CAEFC, 0x15E9884, 0x129ACAC, 0x154E4C0):
        loc = word(table-4)
        tree = word(loc+16)
        bases = word(tree+12)
        tables[hex(table)] = dict(name=name(word(loc+12)), offset=word(loc+4),
            bases=[name(word(word(bases+4*i))) for i in range(word(tree+8))],
            methods=[hex(word(table+i)) for i in (0, 4)])
    for addr, target in ((0xD204DE, 0xD034B0), (0xD20503, 0xD03550),
                         (0xD20C66, 0xD036A0), (0xD03493, 0xD02ED0),
                         (0xDEBAF1, 0xDE9CC0), (0xDEBB41, 0xDE86A0),
                         (0xDEBB50, 0xCB53B0), (0xCB53C0, 0xD20330),
                         (0xD0386A, 0x5296F0), (0xD03D7F, 0xF49020)):
        op, rel = unpack_from("<Bi", image, addr-0x400000)
        if op != 232 or addr+5+rel != target:
            raise ValueError(hex(addr))
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    print(json.dumps(inspect_image(parser.parse_args().exe.read_bytes()), indent=2))
