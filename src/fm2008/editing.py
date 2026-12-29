"""Edição por painel com comparação otimista, releitura e recibo sem ponteiros."""

from dataclasses import asdict, dataclass
import json
from struct import error as StructError, pack
from threading import Lock
from typing import Optional

from .loader import LoadError, exact, identify
from .panels import resolve
from .memory_integrity import WriteSpan, audit_ownership, verify_captured, verify_write
from .player_capture import CaptureReads


@dataclass(frozen=True)
class Change:
    name: str
    before: int
    after: int


@dataclass(frozen=True)
class EditPlan:
    build: str
    panel: str
    key: int
    slot: Optional[int]
    identity: tuple
    changes: tuple[Change, ...]


@dataclass(frozen=True)
class SaveResult:
    plan: EditPlan
    confirmed: tuple[str, ...]
    attempted: Optional[str] = None
    error: Optional[str] = None

    @property
    def ok(self):
        return self.error is None and self.confirmed == tuple(c.name for c in self.plan.changes)

    def receipt(self):
        if not self.ok:
            raise LoadError("Gravação não confirmada")
        return json.dumps(asdict(self.plan), ensure_ascii=False)


def _unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Chave repetida no recibo")
    return obj


def _patched(blocks, address, data):
    """Atualiza a referência esperada inclusive para leituras maiores ou sobrepostas."""
    result = blocks.copy()
    for (start, size), raw in blocks.items():
        lo, hi = max(start, address), min(start + size, address + len(data))
        if lo < hi:
            result[start, size] = raw[:lo-start] + data[lo-address:hi-address] + raw[hi-start:]
    return result


class EditSession:
    """Um plano ativo por sessão. O gravador deve devolver a contagem exata de bytes."""

    def __init__(self, source, index, version, private, *, writer=None):
        if type(private) is not int or not index.snapshot or index.snapshot.build != identify(version, private):
            raise LoadError("Build incompatível com o índice")
        self._snapshot = index.snapshot
        self._source, self._index, self._writer = source, index, writer
        self._lock = Lock()
        self._pending = self._undo = None
        self._closed = False

    def _reindex(self, index, *, keep_batch=False):
        with self._lock:
            if self._closed or self._pending or index.snapshot.build != self._snapshot.build:
                raise LoadError("Recarga incompatível")
            self._index, self._snapshot = index, index.snapshot
            if not keep_batch:
                self._undo = None

    def _prepare_batch(self, action, **options):
        from .batch import compile_batch
        with self._lock:
            if self._closed or self._pending or self._index.snapshot is not self._snapshot:
                raise LoadError("Sessão indisponível")
            self._pending = compile_batch(self, action, **options)
            return self._pending[0]

    def _capture(self, panel, key, slot):
        if self._closed or self._index.snapshot is not self._snapshot:
            raise LoadError("Sessão encerrada ou índice substituído")
        reads = CaptureReads(self._source)
        self._snapshot.validate(reads)
        view = resolve(reads, self._index, panel, key, slot)
        reads.verify()
        return view, reads.blocks

    def _owners(self, view, changes):
        audit_ownership(self._source, self._snapshot, tuple(
            WriteSpan(view.base + view.layout[c.name][0],
                      len(pack("<" + view.layout[c.name][1], c.after)),
                      view.owner, view.block) for c in changes), self._index)

    def prepare(self, panel, key, *, slot=None, **values):
        with self._lock:
            if self._pending:
                raise LoadError("Confirme ou cancele o plano ativo")
            view, blocks = self._capture(panel, key, slot)
            changes = []
            for name, value in values.items():
                before = view.get(name)
                offset, fmt, (low, high) = view.layout[name]
                if type(value) is not int or not low <= value <= high:
                    raise ValueError(f"{name} exige inteiro entre {low} e {high}")
                old = pack("<" + fmt, before)
                addr = view.base + offset
                if bytes(exact(self._source, addr, len(old))) != old:
                    raise LoadError("Valor anterior divergente")
                if value != before:
                    changes.append(Change(name, before, value))
            if not changes:
                raise ValueError("Nenhuma mudança efetiva")
            self._owners(view, changes)
            verify_captured(self._source, blocks)
            plan = EditPlan(self._snapshot.build.name, panel, key, slot, view.identity, tuple(changes))
            self._pending = plan, view.base, blocks
            return plan

    def _active(self, plan):
        if not self._pending or self._pending[0] is not plan:
            raise LoadError("Plano expirado ou de outra sessão")
        return self._pending

    def cancel(self, plan):
        with self._lock:
            self._active(plan)
            self._pending = None

    def close(self):
        with self._lock:
            self._closed = True
            self._pending = self._undo = self._writer = None

    def _check(self, plan, base, expected):
        view, blocks = self._capture(plan.panel, plan.key, plan.slot)
        if view.base != base or view.identity != plan.identity or blocks != expected:
            raise LoadError("A identidade ou os dados da captura mudaram")
        self._owners(view, plan.changes)
        # A varredura de todos os objetos pode ser demorada. Não autorizar
        # com base em identidade/vínculos locais observados antes dela.
        verify_captured(self._source, expected)
        return view

    def save(self, plan):
        with self._lock:
            from .batch import BatchPlan, apply_batch
            if isinstance(plan, BatchPlan):
                return apply_batch(self, plan)
            _, base, expected = self._active(plan)
            if self._writer is None:
                raise LoadError("Sessão somente para leitura")
            self._pending = None
            confirmed = []
            attempted = None
            try:
                for change in plan.changes:
                    view = self._check(plan, base, expected)
                    offset, fmt, _ = view.layout[change.name]
                    address = base + offset
                    data = pack("<" + fmt, change.after)
                    if exact(self._source, address, len(data)) != pack("<" + fmt, change.before):
                        raise LoadError("Valor anterior mudou")
                    attempted = change.name
                    self._undo = None  # Somente uma tentativa de escrita invalida o histórico.
                    verify_write(self._source, self._writer, address,
                                 pack("<" + fmt, change.before), data)
                    next_blocks = _patched(expected, address, data)
                    current = self._check(plan, base, next_blocks)
                    if current.get(change.name) != change.after:
                        raise LoadError("Valor da entidade divergente")
                    expected = next_blocks
                    confirmed.append(change.name)
                    attempted = None
            except Exception as exc:
                failure = SaveResult(plan, tuple(confirmed), attempted, f"{type(exc).__name__}: {exc}")
                if confirmed:
                    self._undo = failure, base, expected
                # Uma falha pode ter alterado bytes. Nunca repetir ou desfazer às cegas.
                return failure
            result = SaveResult(plan, tuple(confirmed))
            self._undo = result, base, expected
            return result

    def restore_plan(self, result):
        """Prepara a inversão exata dos campos confirmados, inclusive valores brutos legados."""
        with self._lock:
            if self._pending or not self._undo or self._undo[0] is not result:
                raise LoadError("Restauração indisponível")
            from .batch import BatchResult, reverse_batch
            if isinstance(result, BatchResult):
                return reverse_batch(self, result)
            _, base, expected = self._undo
            p = result.plan
            self._check(p, base, expected)
            prefix = p.changes[:len(result.confirmed)]
            changes = tuple(Change(c.name, c.after, c.before) for c in reversed(prefix))
            plan = EditPlan(p.build, p.panel, p.key, p.slot, p.identity, changes)
            self._pending = plan, base, expected
            return plan

    def verify(self, receipt):
        """Confere valores por ID em nova captura. O recibo nunca instrui uma escrita."""
        with self._lock:
            r = json.loads(receipt, object_pairs_hook=_unique_object)
            if not isinstance(r, dict) or set(r) != {"build", "panel", "key", "slot", "identity", "changes"}:
                raise ValueError("Recibo inválido")
            if r["build"] != self._snapshot.build.name:
                raise LoadError("Recibo de outra build")
            view, _ = self._capture(r["panel"], r["key"], r["slot"])
            identity = r["identity"]
            if (type(identity) is not list or tuple(identity) != view.identity
                    or any(type(a) is not type(b) for a, b in zip(identity, view.identity))):
                raise LoadError("Identidade divergente do recibo")
            changes = r["changes"]
            if not isinstance(changes, list) or not changes or any(
                not isinstance(c, dict) or set(c) != {"name", "before", "after"}
                or not isinstance(c["name"], str) or type(c["before"]) is not int
                or type(c["after"]) is not int or c["before"] == c["after"] for c in changes
            ):
                raise ValueError("Alterações inválidas no recibo")
            if len({c["name"] for c in changes}) != len(changes):
                raise ValueError("Recibo vazio ou duplicado")
            for change in changes:
                name = change["name"]
                view.get(name)
                fmt = "<" + view.layout[name][1]
                try:
                    for value in (change["before"], change["after"]):
                        pack(fmt, value)
                except (StructError, OverflowError) as exc:
                    raise ValueError(f"Valor incompatível com o campo {name}") from exc
            return tuple(Change(c["name"], c["after"], view.get(c["name"]))
                         for c in changes if view.get(c["name"]) != c["after"])
