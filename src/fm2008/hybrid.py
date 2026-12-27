"""Vínculo somente leitura entre a base Player e a identidade Staff na 52395."""
from dataclasses import dataclass

from .loader import LoadError, word
from .player_capture import CaptureReads
from .player_names import PlayerNames
from .search import Entity

TAG = 0x015EA0D4
# Vftables e vbtables instaladas pelo construtor completo 0xD2A750.
SIGNATURE = ((0, TAG), (4, 0x15EA338), (232, 0x15E9FC4), (236, 0x15EA32C),
             (292, 0x15E9CDC), (328, 0x15E9C64), (332, 0x15EA324))


@dataclass(frozen=True)
class HybridLink:
    slot: int
    base: int
    staff: Entity

    def checked(self, source, index):
        """Revalida os dois slots e o objeto compartilhado antes de expor a identidade."""
        s, e, p = index.snapshot, self.staff, self.base
        if (not s or s.build.name != "v8_0_2v1" or not s.players_vector or not s.persons_vector
                or p % 4 or not 65536 <= p <= 2**32-556
                or not 0 <= self.slot < len(s.players)-1 or s.players[self.slot] != p
                or s.players[:-1].count(p) != 1 or e.ptr != p+292
                or not 0 <= e.slot < len(s.persons)-1 or s.persons[e.slot] != e.ptr
                or s.persons[:-1].count(e.ptr) != 1 or e.slot not in s.staff_indices
                or e.kind != "comissao" or e.role != "jogador-tecnico"
                or index.at("comissao", e.slot) is not e or not e.id
                or len(index.search(e.id, "comissao")) != 1 or index.search(e.id, "jogador")
                or index.resolve(p) or index.resolve(e.ptr) != (e,)):
            raise LoadError("Vínculo híbrido ausente ou ambíguo")
        mem = CaptureReads(source)
        s.validate(mem)
        if (word(mem, s.players_vector + 4*self.slot) != p
                or word(mem, s.persons_vector + 4*e.slot) != e.ptr):
            raise LoadError("Slot Player ou Person mudou")
        for offset, expected in SIGNATURE:
            if word(mem, p+offset) != expected:
                raise LoadError(f"Assinatura híbrida divergente em +{offset}")
        if word(mem, e.ptr+20) != e.id or word(mem, e.ptr+80) != e.nation:
            raise LoadError("ID ou nacionalidade do híbrido mudou")
        if e.nation and (e.nation < 65536 or (s.nations and e.nation not in s.nations)):
            raise LoadError("País do híbrido fora do catálogo")
        PlayerNames.checked(mem, e.ptr, e)
        mem.verify()
        return e


def bind(source, index, pending):
    links = {}
    failures = []
    for entry in pending:
        try:
            hits = index.resolve(entry.pointer + 292, "comissao")
            if len(hits) != 1:
                raise LoadError(f"Person +292 com {len(hits)} correspondências Staff")
            link = HybridLink(entry.slot, entry.pointer, hits[0])
            link.checked(source, index)
            links[entry.pointer] = link
        except (LoadError, OSError, UnicodeError) as exc:
            failures.append((entry, str(exc)))
    return links, failures


def roster_identity(mem, index, ptr):
    link = index.hybrid_players.get(ptr)
    return link.checked(mem, index) if link else None


def linked_base(index, entity):
    """Inclui bases presentes que falharam na vinculação."""
    s = index.snapshot
    if s.build.name == "v8_0_2v1" and entity.role == "jogador-tecnico":
        base = entity.ptr - 292
        if base in index.hybrid_players or base in s.players:
            return base
    return None


def validate_identity(mem, index, entity):
    base = linked_base(index, entity)
    if base is not None:
        link = index.hybrid_players.get(base)
        if link is None or link.staff is not entity or link.base != base:
            raise LoadError("Base híbrida sem vínculo validado")
        link.checked(mem, index)
