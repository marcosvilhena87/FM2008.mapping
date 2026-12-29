"""Índices locais de uma única partida, sem acesso à memória durante a busca."""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional
import unicodedata

KINDS = ("jogador", "comissao", "clube", "equipe", "nacao", "liga")
MAIN = ("jogador", "clube", "comissao")


def normalize(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join(text.split())


@dataclass(frozen=True)
class Entity:
    kind: str
    id: int
    ptr: int
    slot: int
    name: str
    short: str = ""
    first: str = ""
    last: str = ""
    common: str = ""
    role: str = ""
    owner: int = 0
    nation: int = 0
    league: int = 0
    name_pointers: Optional[tuple[int, int, int]] = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class UnmappedPlayer:
    slot: int
    pointer: int
    tag: int


class Index:
    def __init__(self, entities, issues=(), *, snapshot=None, unmapped_players=()):
        self.snapshot = snapshot
        self.entities = tuple(entities)
        self.issues = tuple(issues)
        self.hybrid_players = {}  # base esportiva -> HybridLink, fora dos destinos comuns
        self.unmapped_players = tuple(unmapped_players)
        self._ptr = defaultdict(list)
        self._id = defaultdict(list)
        self._names = defaultdict(list)
        self._teams = defaultdict(list)
        self._slots = {}
        for i, e in enumerate(self.entities):
            self._ptr[e.ptr].append(i)
            self._id[e.id].append(i)
            self._slots[e.kind, e.slot] = i
            if e.kind == "jogador":
                self._ptr[e.ptr + 236].append(i)
            if e.kind == "equipe":
                self._teams[e.owner].append(i)
            for value in {e.name, e.first, e.last, e.common, e.short}:
                if value:
                    self._names[normalize(value)].append(i)
        self._keys = sorted(self._names)

    def resolve(self, ptr, kind=None):
        return tuple(
            self.entities[i]
            for i in self._ptr.get(ptr, ())
            if not kind or self.entities[i].kind == kind
        )

    def at(self, kind, slot):
        i = self._slots.get((kind, slot))
        return None if i is None else self.entities[i]

    def teams(self, owner):
        return tuple(self.entities[i] for i in self._teams.get(owner, ()))

    def current(self, ptr):
        for kind in ("equipe", "jogador", "nacao", "liga", "clube", "comissao"):
            for e in self.resolve(ptr, kind):
                if kind == "equipe":
                    return next(iter(self.resolve(e.owner, e.role)), e)
                return e
        return None

    def _prefix(self, q):
        pos = bisect_left(self._keys, q)
        while pos < len(self._keys) and self._keys[pos].startswith(q):
            yield from self._names[self._keys[pos]]
            pos += 1

    def search(self, query, kind=None, field=None):
        if kind is not None and kind not in KINDS:
            raise ValueError("Tipo inválido")
        if field not in (None, "first", "last", "common"):
            raise ValueError("Campo inválido")
        q = normalize(str(query))
        if not q:
            return ()
        scope = (kind,) if kind else MAIN
        numeric = (
            not field
            and q.isascii()
            and q.lstrip("+-").isdigit()
            and q.count("+") + q.count("-") <= 1
        )
        if numeric:
            if len(q) > 16:
                return ()
            hits = set(self._id.get(int(q), ()))
            if kind is None:
                # A janela principal consulta o ID da equipe, não o da sede.
                hits = {i for i in hits if self.entities[i].kind != "clube"}
                for i in tuple(hits):
                    e = self.entities[i]
                    if e.kind == "equipe" and e.role == "clube":
                        hits.update(
                            j
                            for j in self._ptr.get(e.owner, ())
                            if self.entities[j].kind == "clube"
                        )
        else:
            hits = set(self._prefix(q))
            if " " in q and not field:
                first, rest = q.split(" ", 1)
                for i in self._prefix(first):
                    e = self.entities[i]
                    if normalize(e.first).startswith(first) and normalize(
                        e.last
                    ).replace(" ", "").startswith(rest.replace(" ", "")):
                        hits.add(i)
            if field:
                hits = {
                    i
                    for i in hits
                    if normalize(getattr(self.entities[i], field)).startswith(q)
                }
        ordered = sorted(hits)
        return tuple(
            self.entities[i]
            for k in scope
            for i in ordered
            if self.entities[i].kind == k
        )


class Selection:
    """Estado do seletor auxiliar, separado dos índices."""

    def __init__(self, index):
        self.index = index
        self.clear()

    def clear(self):
        self.results = ()
        self.selected = None

    def search(self, *args, **kwargs):
        self.clear()
        self.results = self.index.search(*args, **kwargs)
        return self.results

    def choose(self, position):
        if not 0 <= position < len(self.results):
            raise IndexError("Resultado inválido")
        self.selected = self.results[position]
        return self.selected

    def confirm(self):
        if self.selected is None:
            raise ValueError("Selecione um resultado")
        value = self.selected
        self.clear()
        return value

    cancel = clear
