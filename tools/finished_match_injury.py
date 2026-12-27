"""Auditoria offline 52395. Não lê o processo nem atribui responsabilidade."""
import argparse
import json
from pathlib import Path
from struct import Struct, unpack_from

from tools.injury_rtti import inspect_image

EVENT = Struct("<8xiibb2x")
ENTRY = Struct("<IiII")
CALLS = {
    0xB46AE0: (0x6D6CA3, 0xBAD7A0, 0xBAF248, 0xBB4B72, 0xBB4C20),
    0xB322E0: (0xB46B8C, 0xB46C26, 0xB46C9D, 0xB46D4C, 0xB46D97,
               0xB46E41, 0xB4712E, 0xB4740F, 0xB47585),
    0x6D7820: (0xB3230D, 0xB3233C),
    0xAD6760: (0xB32348,),
    0x7CD170: (0x8707E9, 0x8A6C12, 0x8A713D),
    0xC21650: (0x7CD220, 0x7CD5EA, 0x7CA312),
    0x7C9B00: (0x7CD5D1, 0x7CA33D),
    0xF479E0: (0x7CD5F5, 0x7CA34A),
    0x7CA2E0: (0xAB0D72,),
    0x7D5E20: (0x7E9FF1, 0x8A6C26, 0x8A7151),
    0x7D4530: (0x7D5EC3,),
    0x5297C0: (0x7D469A,),
    0xD8EC60: (0x7D46D2,),
    0xF47700: (0x4C93DC,),
}


def select_event(data, person_slot):
    """Reproduz só a seleção anterior aos filtros de tipo e sorteios."""
    if len(data) % EVENT.size or len(data) > 100 * EVENT.size or person_slot < 0:
        raise ValueError("Eventos ou índice inválidos")
    best = None
    for i, (slot, other, code, score) in enumerate(EVENT.iter_unpack(data)):
        if slot == person_slot and score > 10 and (best is None or score >= best["score"]):
            best = dict(index=i, related_slot=other if other >= 0 else None,
                        raw_code=code, score=score)
    return best


def decode_entry(data):
    """Campos brutos, sem seguir ponteiros transitórios."""
    if len(data) != ENTRY.size:
        raise ValueError("Entrada deve ter 16 bytes")
    return dict(zip(("player_ptr", "type_index", "team_ptr", "related_person_ptr"),
                    ENTRY.unpack(data)))


def audit(image):
    info = inspect_image(image)
    if "FINISHED_MATCH_INJURY" not in info["tables"]["0x15328f4"]["name"]:
        raise ValueError("Vetor divergente")
    for target, sites in CALLS.items():
        for site in sites:
            op, delta = unpack_from("<Bi", image, site - 0x400000)
            if op != 0xE8 or site + 5 + delta != target:
                raise ValueError(f"Chamada divergente em {site:#x}")
    methods = {hex(off): hex(unpack_from("<I", image, 0x11328F4 + off)[0])
               for off in (0, 12, 44, 52)}
    if methods != {"0x0": "0x7d1b60", "0xc": "0xc26d80",
                   "0x2c": "0xf9a0d0", "0x34": "0x4c93d0"}:
        raise ValueError("Métodos do vetor divergentes")
    return dict(sha256=info["sha256"], event_stride=EVENT.size, entry_size=ENTRY.size,
                vector_methods=methods, calls_checked=sum(map(len, CALLS.values())),
                responsibility="indeterminada")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    print(json.dumps(audit(parser.parse_args().exe.read_bytes()), indent=2))
