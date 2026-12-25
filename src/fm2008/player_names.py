"""Seletor de nomes existentes e prévia de referências, sem escrita no jogo."""

from dataclasses import dataclass
from typing import Optional

from .entities import read_text
from .loader import LoadError, word
from .player_capture import CaptureReads
from .search import Entity, Selection

FIELDS = ('first', 'last', 'common')
OFFSETS = (44, 48, 52)


@dataclass(frozen=True)
class NamePart:
    pointer: int
    text: str


@dataclass(frozen=True)
class PlayerNames:
    first: NamePart
    last: NamePart
    common: NamePart

    @property
    def full_name(self):
        return ' '.join(filter(None, (self.first.text, self.last.text))) or self.common.text

    @property
    def pointers(self):
        return self.first.pointer, self.last.pointer, self.common.pointer

    @classmethod
    def reload(cls, mem, first, last, common):
        """RID 748. Resolve novamente os três objetos por ponteiro."""
        def read(ptr):
            if type(ptr) is not int or (ptr and not 0x10000 <= ptr <= 0xffffffff - 39):
                raise LoadError("Ponteiro de nome inválido")
            ref = word(mem, ptr + 36) if ptr else 0
            if ref and ref < 0x10000:
                raise LoadError("Referência de texto inválida")
            address = word(mem, ref + 8) if ref else 0
            return NamePart(ptr, read_text(mem, address) if address else '')
        return cls(read(first), read(last), read(common))

    @classmethod
    def checked(cls, mem, person, entity):
        pointers = tuple(word(mem, person + off) for off in OFFSETS)
        if entity.name_pointers is not None and pointers != entity.name_pointers:
            raise LoadError("Ponteiro de nome mudou. Refaça a pesquisa.")
        names = cls.reload(mem, *pointers)
        if any(getattr(names, key).text != getattr(entity, key) for key in FIELDS):
            raise LoadError("Nome mudou. Refaça a pesquisa.")
        return names


class NameSelection(Selection):
    """RIDs 484–495 e 777–779. O resultado identifica o doador pelo slot."""
    def search(self, query, field):
        self.clear()
        if field not in FIELDS:
            raise ValueError("Componente de nome inválido")
        text = str(query).strip()
        digits = text[1:] if text[:1] in ('+', '-') else text
        if digits.isascii() and digits.isdigit():
            value = digits.lstrip('0') or '0'
            if len(value) <= 10 and int(value) <= (2147483648 if text[0] == '-' else 2147483647):
                return ()
        return super().search(text, 'jogador', field)


@dataclass(frozen=True)
class NamePreview:
    before: PlayerNames
    after: PlayerNames
    person: int

    def changed_writes(self):
        """Endereços e quatro bytes por referência alterada, sem gravar."""
        return tuple((self.person + off, new.to_bytes(4, 'little'))
                     for off, old, new in zip(OFFSETS, self.before.pointers, self.after.pointers)
                     if old != new)


def preview_names(source, index, identity, player_tag, /, *, first: Optional[Entity] = None,
                  last: Optional[Entity] = None, common: Optional[Entity] = None):
    pointers = (identity.first_ptr, identity.last_ptr, identity.common_ptr)
    return preview_references(source, index, identity.entity, identity.person, pointers,
                              player_tag, first=first, last=last, common=common)


def preview_references(source, index, target, person_base, pointers, player_tag, /,
                       *, first=None, last=None, common=None):
    mem = CaptureReads(source)
    snap = index.snapshot
    if snap is None:
        raise LoadError("Índice sem captura")
    snap.validate(mem)

    def checked(entity):
        if index.at(entity.kind, entity.slot) is not entity:
            raise LoadError("Nome de outra captura")
        normal = entity.kind == 'jogador'
        person = entity.ptr + 236 if normal else entity.ptr
        vector = snap.players_vector if normal else snap.persons_vector
        if vector and word(mem, vector + 4 * entity.slot) != entity.ptr:
            raise LoadError("Posição do jogador mudou")
        if word(mem, person + 20) != entity.id:
            raise LoadError("Identidade alterada durante a seleção")
        if normal:
            expected = player_tag
        else:
            roles = ("tecnico", "jogador-tecnico", "treinador-humano")
            if entity.kind != "comissao" or entity.role not in roles:
                raise LoadError("Destino de nome inválido")
            expected = snap.build.staff_types[roles.index(entity.role)]
        if word(mem, entity.ptr) != expected or word(mem, person + 80) != entity.nation:
            raise LoadError("O tipo ou a nacionalidade do jogador mudou")
        return PlayerNames.checked(mem, person, entity)

    before = checked(target)
    if person_base != target.ptr + (236 if target.kind == "jogador" else 0):
        raise LoadError("Base do jogador mudou")
    if before.pointers != pointers:
        raise LoadError("A captura de nomes está desatualizada")
    parts = []
    for key, donor in zip(FIELDS, (first, last, common)):
        if donor is None:
            parts.append(getattr(before, key))
            continue
        if not isinstance(donor, Entity) or donor.kind != 'jogador':
            raise ValueError("Selecione um jogador da lista original")
        part = getattr(checked(donor), key)
        if not part.pointer or not part.text:
            raise ValueError("Nome indisponível no jogador selecionado")
        parts.append(part)
    after = PlayerNames.reload(mem, *(part.pointer for part in parts))
    mem.verify()
    return NamePreview(before, after, person_base)
