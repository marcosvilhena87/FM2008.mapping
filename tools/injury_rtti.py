"""Conferência offline e sem execução, apenas para a imagem 52395 identificada."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import unpack_from

SHA = "157f484be2ead4ab27006d1002c2c666a7228197b88b14c8d026e76f31b1d62d"


def inspect_image(image):
    if hashlib.sha256(image).hexdigest() != SHA:
        raise ValueError("Imagem diferente da 52395 analisada")
    # Nesta imagem, os RVAs usados coincidem com os offsets do arquivo.
    def u(addr):
        return unpack_from("<I", image, addr-0x400000)[0]

    def name(descriptor):
        start = descriptor-0x400000+8
        return image[start:start+100].split(b"\0")[0].decode("ascii")

    tables = {}
    for table in (0x129ACC4, 0x129ACB8, 0x1595AFC, 0x1595AE8, 0x1595AC0,
                  0x1595AB4, 0x1595A8C, 0x129ACAC, 0x129ACA0, 0x154E4C0, 0x166A398,
                  0x15329A0, 0x15328F4):
        locator = u(table-4)
        hierarchy = u(locator+16)
        bases = u(hierarchy+12)
        tables[hex(table)] = dict(name=name(u(locator+12)), offset=u(locator+4),
                                  bases=[name(u(u(bases+4*i))) for i in range(u(hierarchy+8))],
                                  first_method=hex(u(table)))
    return dict(sha256=SHA, tables=tables)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    print(json.dumps(inspect_image(parser.parse_args().exe.read_bytes()), indent=2))
