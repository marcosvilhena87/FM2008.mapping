"""Relações de pessoa. Edição apenas em cópias, sem escrita no processo."""

from dataclasses import dataclass, field, replace
from struct import Struct
import re

from .entities import read_staff_component
from .loader import LoadError, exact, word

_RECORD = Struct("<IBBBB")
_HEADER = Struct("<II")
LABELS = ("Pessoa favorita", "Não gosta da Pessoa", "Clube Favorito",
          "Não gosta do Clube", "País Favorito", "Favoured Team",
          "Outra Nacionalidade", "Desconhecido")
# RIDs 554–555. Os índices 5 e 7 não têm codificação reversível.
CODES = {0: (3, 1), 1: (3, 2), 2: (1, 3), 3: (1, 4), 4: (2, 70), 6: (2, 9)}
CHOICES = {pair: i for i, pair in CODES.items()}
KINDS = {1: ('clube',), 2: ('nacao',), 3: ('jogador', 'comissao'), 4: ('equipe',)}


def validated_value(value):
    """RID 559, somente quando o usuário edita a intensidade visível."""
    text = str(value).strip()
    if not re.fullmatch(r'[+]?[0-9]+', text):
        return 1
    digits = text.lstrip('+0')
    if len(digits) > 10:
        return 1
    number = int(digits or '0')
    return min(100, max(1, number)) if number <= 2147483647 else 1


@dataclass(frozen=True)
class Relation:
    reference: int
    type1: int
    type3: int
    value: int
    unknown5: int = field(default=0, compare=False)
    pointer: int = field(default=0, compare=False)

    def __post_init__(self):
        for key in ('reference', 'pointer', 'type1', 'type3', 'value', 'unknown5'):
            limit = 0xffffffff if key in ('reference', 'pointer') else 255
            v = getattr(self, key)
            if type(v) is not int or not 0 <= v <= limit:
                raise ValueError(f"Campo inválido: {key}")

    @classmethod
    def from_bytes(cls, raw, pointer=0):
        if len(raw) != _RECORD.size:
            raise ValueError("Registro de relação deve ter oito bytes")
        ref, first, unknown, third, value = _RECORD.unpack(raw)
        return cls(ref, first, third, value, unknown, pointer)

    def to_bytes(self):
        return _RECORD.pack(self.reference, self.type1, self.unknown5, self.type3, self.value)

    def writes(self):
        """Ordem do RID 1332, com endereços absolutos e sem tocar em +5."""
        if not 0x10000 <= self.pointer <= 0xfffffff8:
            raise ValueError("Registro sem endereço válido")
        raw = self.to_bytes()
        return tuple((self.pointer + off, raw[off:off+size])
                     for off, size in ((4, 1), (6, 1), (7, 1), (0, 4)))

    def targets(self, index):
        if index is None or self.reference in (0, 0xffffffff):
            return ()
        allowed = KINDS.get(self.type1, ())
        return tuple(e for e in index.resolve(self.reference) if e.kind in allowed)

    def choice(self, index=None):
        if self.type1 == 4 and self.type3 in (25, 72):
            teams = self.targets(index)
            if len(teams) == 1:
                return {'nacao': 4, 'clube': 5}.get(teams[0].role, 7)
        return CHOICES.get((self.type1, self.type3), 7)

    def original_changes(self, index=None):
        """Diferenças previstas ao salvar uma linha recém-carregada, sem edição."""
        choice = self.choice(index)
        if self.type1 == 4 and choice == 7 and self.type3 in (25, 72):
            # Não presumir o resultado da consulta de equipe se o índice falhou.
            return None
        text = str(self.value) if self.type1 in (1, 3) else ''
        result = self.preview_original_save(choice, text)
        return {key: (getattr(self, key), getattr(result, key))
                for key in ('type1', 'type3', 'value')
                if getattr(self, key) != getattr(result, key)}

    def preview_original_save(self, choice, text):
        """Simula os RIDs 554–557 com o texto final, após eventual validação."""
        first, third = CODES.get(choice, (0, 0))
        raw = str(text).strip()
        digits = raw.lstrip('+0')
        value = 0
        if re.fullmatch(r'[+]?[0-9]+', raw) and len(digits) <= 3:
            number = int(digits or '0')
            value = number if number <= 255 else 0
        return replace(self, type1=first, type3=third, value=value)

    def preview(self, index=None, *, choice=None, target=None, value=None):
        """Preserva códigos e intensidade oculta quando não há edição explícita."""
        first, third, ref = self.type1, self.type3, self.reference
        if choice is not None:
            if type(choice) is not int or choice not in CODES:
                raise ValueError("Opção sem conversão segura")
            first, third = CODES[choice]
            if first != self.type1 and target is None:
                raise ValueError("Mudança de categoria exige novo destino")
        if target is not None:
            if (first not in (1, 2, 3) or (first, third) not in CHOICES
                    or target.kind not in KINDS[first] or index is None
                    or index.at(target.kind, target.slot) is not target):
                raise ValueError("Destino incompatível ou de outra captura")
            ref = target.ptr + (236 if target.kind == 'jogador' else 0)
            if not 0x10000 <= target.ptr < 0xffffffff or ref >= 0xffffffff:
                raise ValueError("Referência inválida")
        if value is not None and CHOICES.get((first, third)) not in (0, 1, 2, 3):
            raise ValueError("Intensidade não disponível para este tipo")
        edited = replace(self, reference=ref, type1=first, type3=third,
                         value=self.value if value is None else validated_value(value))
        if target is not None and edited.targets(index) != (target,):
            raise ValueError("Referência ambígua no índice")
        return edited


class Relations(tuple):
    """Coleção imutável compatível com a tupla original de Player."""
    __slots__ = ()

    def __new__(cls, items=()):
        result = super().__new__(cls, items)
        if len(result) >= 200 or any(not isinstance(r, Relation) for r in result):
            raise ValueError("Coleção de relações inválida")
        return result

    @classmethod
    def from_bytes(cls, data, pointer=0):
        if len(data) % 8 or len(data) >= 1600 or not 0 <= pointer <= 2**32 - len(data):
            raise ValueError("Bloco de relações inválido")
        return cls(Relation.from_bytes(data[i:i+8], pointer+i) for i in range(0, len(data), 8))

    @classmethod
    def read(cls, mem, person):
        return cls.read_vector(mem, person)[1]

    @classmethod
    def read_vector(cls, mem, person):
        """Retém a base até quando o vetor existe e a contagem é zero."""
        desc = word(mem, person + 208)
        if not desc:
            if word(mem, person + 208):
                raise LoadError("Descritor de relações apareceu durante a leitura")
            return None, cls()
        if desc < 0x10000:
            raise LoadError("Descritor de relações inválido")
        header = exact(mem, desc + 4, 8)
        ptr, count = _HEADER.unpack(header)
        if count >= 200:
            raise LoadError("Quantidade de relações inválida")
        data = exact(mem, ptr, 8 * count) if count else b''
        if count and exact(mem, ptr, 8 * count) != data:
            raise LoadError("Conteúdo das relações mudou durante a leitura")
        if exact(mem, desc + 4, 8) != header or word(mem, person + 208) != desc:
            raise LoadError("Lista de relações mudou durante a leitura")
        return ptr, cls.from_bytes(data, ptr)

    @classmethod
    def from_staff(cls, mem, index, entity):
        reader = cls.read if entity.role != 'treinador-humano' else lambda mem, ptr: None
        return read_staff_component(mem, index, entity, reader)

    def writes(self):
        if self and any(item.pointer != self[0].pointer + i * _RECORD.size
                        for i, item in enumerate(self)):
            raise ValueError("Vetor de relações fora de ordem ou não contíguo")
        return tuple(write for item in self for write in item.writes())

    def changed_writes(self, original):
        """Plano diferencial para duas cópias do mesmo vetor, sem acesso ao processo."""
        if not isinstance(original, Relations) or len(original) != len(self):
            raise ValueError("Quantidade de relações alterada")
        for before, after in zip(original, self):
            if before.pointer != after.pointer or before.unknown5 != after.unknown5:
                raise ValueError("Endereço ou byte reservado alterado")
        return tuple(new for old, new in zip(original.writes(), self.writes()) if new != old)

    def preview(self, slot, index=None, **changes):
        if type(slot) is not int or not 0 <= slot < len(self):
            raise IndexError("Posição de relação inválida")
        item = self[slot].preview(index, **changes)
        return Relations(self[:slot] + (item,) + self[slot+1:])

    def to_bytes(self):
        return b''.join(item.to_bytes() for item in self)
