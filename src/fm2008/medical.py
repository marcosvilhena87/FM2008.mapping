"""Contagens nativas da build 52395. Sem autorização de escrita."""
from dataclasses import dataclass
from .entities import PROFILES
from .loader import LoadError, exact, word
from .player import LAYOUTS, PlayerSnapshot
from .player_capture import CaptureReads
from .player_info import GAME_DATES


def _optional(fn):
    try:
        return fn()
    except (LoadError, OSError):
        return None


def _hybrid_probe(mem, shot, snapshot):
    """P-244 corresponde a B+48. A sonda preserva o diagnóstico bruto."""
    p = shot.identity.person
    addr = _optional(lambda: word(mem, p-244))
    report = {"offset": -244, "evidence": "hipotese", "pointer_state": "ilegivel",
              "injury_marker": None, "suspension_marker": None}
    if addr is None:
        return report
    if not addr:
        report["pointer_state"] = "nulo"
        return report
    if addr % 4 or not 0x10000 <= addr <= 2**32-33:
        report["pointer_state"] = "invalido"
        return report

    # Não seguir ponteiros que atingem estruturas próprias identificadas.
    known = [(p-292, 556),
             (GAME_DATES[snapshot.build.name], 4),
             (PROFILES[snapshot.build.name][2], 4)]
    # Inclui descritores e vetores globais já carregados, sem varredura
    # de regiões arbitrárias nem alegação de propriedade global.
    for header, vector, count in snapshot.headers:
        known.append((header, 8))
        if header != snapshot.build.players:
            known.append((header-4, 4))
        known.append((vector, 4*count))
    for offset, size in ((160, 8), (208, 12)):
        descriptor = word(mem, p+offset)
        if descriptor:
            known.append((descriptor, size))
    for nation in shot.identity.nations:
        known.append((nation.ptr, 393))
    for name in shot.names.pointers:
        if name:
            known.append((name, 40))
            ref = word(mem, name+36)
            if ref:
                known.append((ref, 12))
                text = word(mem, ref+8)
                if text:
                    # Janela conservadora de leitura, não tamanho de alocação.
                    known.append((text, 1024))
    for component, size in ((shot.skills, 108), (shot.coach, 68),
                            (shot.player.personality, 36), (shot.player.contract, 84),
                            (shot.player.loan, 60)):
        if component and component.pointer:
            known.append((component.pointer, size))
    if shot.relations_ptr and shot.player.relations:
        known.append((shot.relations_ptr, 8*len(shot.player.relations)))
    if any(addr < base+size and base < addr+33 for base, size in known):
        report["pointer_state"] = "sobreposicao_conhecida"
        return report

    layout = LAYOUTS[shot.player.build]
    report["pointer_state"] = "candidato_nao_comprovado"
    for name, off, expected in (("injury_marker", 12, layout.injury_tag),
                                 ("suspension_marker", 24, layout.suspension_tag)):
        marker = _optional(lambda: word(mem, addr+off))
        report[name] = {"raw": marker, "matches": None if marker is None else marker == expected}
        if marker is not None and snapshot.build.name == "v8_0_2v1":
            native = {12: 0x015E9848, 24: 0x015E9884}[off]
            report[name]["native_matches"] = marker == native
    # Não interpretar os bytes +20/+32 como estados, nem fornecer plano.
    return report


def check_list(mem, block, offset, count):
    if count > 127:
        raise LoadError("contador_assinado_invalido")
    if not count:
        return
    def pointer(addr):
        ptr = word(mem, addr)
        if ptr < 65536 or ptr % 4:
            raise LoadError("ponteiro_invalido")
        return ptr
    vector = pointer(block+offset-4)
    tags = {20: (0x129ACB8, 0x129ACC4), 32: (0x15CAEFC, 0x15CAF08)}
    for i in range(count):
        if word(mem, pointer(vector+4*i)) not in tags[offset]:
            raise LoadError(f"tipo_divergente_{offset}")


@dataclass(frozen=True)
class MedicalCounts:
    injuries: int
    bans: int

    @classmethod
    def from_id(cls, source, index, player_id):
        mem = CaptureReads(source)
        shot = PlayerSnapshot.from_id(mem, index, player_id)
        counts = cls._read(mem, index, shot)
        mem.verify()
        return counts

    @classmethod
    def _read(cls, mem, index, shot):
        return cls(*read_counts(mem, index, shot, True))


def read_counts(mem, index, shot, verify_lists):
    if shot.player.build != "v8_0_2v1":
        raise LoadError("Somente build 52395")
    if shot.player.identity.role == "jogador-tecnico":
        link = index.hybrid_players.get(shot.identity.sports)
        if link is None or link.checked(mem, index) is not shot.player.identity:
            raise LoadError("Vínculo híbrido ausente")
        diagnostic = _hybrid_probe(mem, shot, index.snapshot)
        if diagnostic["pointer_state"] != "candidato_nao_comprovado":
            raise LoadError(diagnostic["pointer_state"])
        block = word(mem, shot.identity.person - 244)
    else:
        block = shot.status.block
    if not block:
        raise LoadError("bloco_ausente")
    if block % 4 or not 65536 <= block <= 2**32-33:
        raise LoadError("bloco_invalido")
    if (word(mem, block+12), word(mem, block+24)) != (0x015E9848, 0x015E9884):
        raise LoadError("marcadores_divergentes")
    counts = tuple(exact(mem, block+off, 1)[0] for off in (20, 32))
    if verify_lists:
        for off, count in zip((20, 32), counts):
            check_list(mem, block, off, count)
    return counts
