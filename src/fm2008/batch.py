"""Planos coletivos para jogadores comuns. Endereços ficam privados no editor."""
from bisect import bisect_left
from dataclasses import asdict, dataclass, replace
import json
from struct import pack
from typing import Optional

from .coach import CAREER_LAYOUT
from .editing import _patched, _unique_object
from .entities import read_text
from .loader import CONTRACT, CONTRACT_LINK, LoadError, exact, word
from .panels import ATTRIBUTES_RAW, POSITIONS_RAW
from .player import LAYOUTS, PlayerSnapshot
from .player_capture import CaptureReads
from .squad import SquadSnapshot

# Ordem do switch do RID 1085. Marcado significa excluir.
GROUPS = ("names", "common", "nation", "birth", "personality", "attributes",
          "positions", "value", "asking_price", "caps", "goals", "youth_caps",
          "youth_goals", "height", "weight")
INFO = {"weight": (28, "h"), "height": (30, "h"), "value": (36, "i"),
        "asking_price": (40, "i"), "birth": (308, "hh"), "caps": (327, "B"),
        "youth_caps": (328, "B"), "goals": (329, "B"), "youth_goals": (330, "B")}
EXTRA = ("fitness", "match_experience", "jadedness", "home_rep", "current_rep",
         "world_rep", "ca", "pa")


@dataclass(frozen=True)
class BatchChange:
    player: int
    group: str
    field: str
    before: object
    after: object


@dataclass(frozen=True)
class BatchRow:
    slot: int
    player: Optional[int]
    warning: Optional[str] = None


@dataclass(frozen=True)
class BatchPlan:
    build: str
    action: str
    source: Optional[int]
    rows: tuple
    changes: tuple
    excluded: tuple = ()
    team: Optional[int] = None
    extra_info: bool = False


@dataclass(frozen=True)
class BatchResult:
    plan: BatchPlan
    confirmed: tuple
    attempted: Optional[BatchChange] = None
    error: Optional[str] = None

    @property
    def ok(self):
        return self.error is None and self.confirmed == self.plan.changes

    def receipt(self):
        if not self.ok or not self.confirmed:
            raise LoadError("Lote sem gravação completa")
        return json.dumps({"build": self.plan.build,
                           "batch": [asdict(c) for c in self.confirmed]}, ensure_ascii=False)

    @property
    def reindex(self):
        return any(c.group in ("names", "common", "nation")
                   for c in self.confirmed + ((self.attempted,) if self.attempted else ()))


@dataclass(frozen=True)
class _Patch:
    change: BatchChange
    address: int
    old: bytes
    new: bytes
    block: str = ""


def _fields(shot, selected, extra=False):
    """Chave semântica -> endereço, representação bruta, valor para relatório, bloco."""
    p = shot.player
    base = shot.identity.sports
    info = p.info
    result = {}

    def add(group, field, address, raw, value, block=""):
        result[group, field] = address, raw, value, block

    for i, field in enumerate(("first", "last", "common")):
        group = "common" if i == 2 else "names"
        if group in selected:
            ptr = getattr(shot.identity, field + "_ptr")
            add(group, field, base+280+4*i, pack("<I", ptr), getattr(p.identity, field))
    if "nation" in selected:
        if p.identity.nation and not p.nation:
            raise LoadError("Nacionalidade sem resolução única")
        add("nation", "nation", base+316, pack("<I", p.identity.nation), shot.identity.nation_id)
    for group, (off, fmt) in INFO.items():
        if group in selected:
            values = (info.birth_day, info.birth_year) if group == "birth" else (getattr(info, group),)
            add(group, group, base+off, pack("<"+fmt, *values),
                values if len(values) > 1 else values[0])
    if "personality" in selected:
        if p.personality is None:
            raise LoadError("Personalidade ausente")
        for i, field in enumerate(p.personality):
            value = p.personality[field]
            add("personality", field, p.personality.pointer+28+i, bytes([value]), value, "personality")
    for group, layout in (("attributes", ATTRIBUTES_RAW), ("positions", POSITIONS_RAW)):
        if group in selected:
            if not shot.skills:
                raise LoadError("Habilidades ausentes")
            for field, (off, _, _) in layout.items():
                value = shot.skills.raw[off-28]
                add(group, field, shot.skills.pointer+off, bytes([value]), value, "skills")
    if extra:
        for i, field in enumerate(EXTRA):
            value = getattr(info, field)
            add("extra", field, base+8+2*i, pack("<h", value), value)
        add("extra", "morale", base+72, bytes([info.morale]), info.morale)
        add("extra", "preferred_moves", base+208, pack("<Q", info.preferred_moves),
            info.preferred_moves)
    return result


def _clone(source, dest, groups, extra):
    donor = _fields(source, groups, extra)
    for key, (addr, old, before, block) in _fields(dest, groups, extra).items():
        _, new, after, _ = donor[key]
        if old != new:
            change = BatchChange(dest.player.identity.id, *key, before, after)
            yield _Patch(change, addr, old, new, block)


def _operation(shot, preview, action):
    p = shot.player
    key = p.identity.id
    if action in ("heal", "unban"):
        field = "injury" if action == "heal" else "suspension"
        for addr, old, new in shot.status.differences(preview):
            yield _Patch(BatchChange(key, action, field, old, new), addr,
                         bytes([old]), bytes([new]), "status")
        return
    for field, offset, fmt in (("fitness", 8, "h"), ("match_experience", 10, "h"),
                               ("morale", 72, "B")):
        old, new = getattr(p.info, field), getattr(preview.info, field)
        if old != new:
            yield _Patch(BatchChange(key, action, field, old, new), p.identity.ptr+offset,
                         pack("<"+fmt, old), pack("<"+fmt, new))
    if action == "inspire" and p.contract:
        if p.contract.player != p.identity.ptr:
            raise LoadError("Contrato não pertence ao jogador")
        for field, fmt in (("happiness", "B"), ("unhappy", "Q")):
            old, new = getattr(p.contract, field), getattr(preview.contract, field)
            if old != new:
                yield _Patch(BatchChange(key, action, field, old, new),
                             p.contract.pointer+CONTRACT[field], pack("<"+fmt, old),
                             pack("<"+fmt, new), "contract")


def _owners(mem, snapshot, patches, shots):
    """Confere os intervalos escritos contra os blocos conhecidos da partida."""
    if not patches:
        return
    for vector, entries in ((snapshot.players_vector, snapshot.players),
                            (snapshot.persons_vector, snapshot.persons)):
        if not vector or exact(mem, vector, 4*len(entries)) != pack(f"<{len(entries)}I", *entries):
            raise LoadError("Vetor de jogadores ou pessoas mudou")

    # Um endereço inicial diferente também pode atingir os mesmos bytes.
    writes = {}
    for patch in patches:
        shot = shots[patch.change.player]
        owner = shot.identity.sports
        for addr in range(patch.address, patch.address+len(patch.new)):
            writes[addr] = (owner, patch.block)
    addresses = sorted(writes)

    def check(ptr, size, owner, kind):
        if not ptr:
            return
        start = bisect_left(addresses, ptr)
        end = bisect_left(addresses, ptr+size)
        for i in range(start, end):
            if writes[addresses[i]] != (owner, kind):
                raise LoadError(f"Bloco compartilhado ou sobreposto: {kind or 'jogador'}")

    layout = LAYOUTS[snapshot.build.name]

    def contracts(link, owner):
        if link:
            check(link, 8, None, "link")
            check(word(mem, link), 84, owner, "contract")
            if owner is not None:
                check(word(mem, link+4), 60, None, "loan")

    def names(person):
        for off in (44, 48, 52):
            ptr = word(mem, person + off)
            if ptr:
                check(ptr, 40, None, "nome")
                ref = word(mem, ptr+36)
                check(ref, 12, None, "referência de nome")
                if ref:
                    addr = word(mem, ref+8)
                    # Só ler texto se algum byte de escrita puder interceptá-lo.
                    # 1024 é o limite do leitor, não o tamanho do objeto.
                    i = bisect_left(addresses, addr)
                    if addr and i < len(addresses) and addresses[i] < addr+1024:
                        size = len(read_text(mem, addr).encode("utf-16-le")) + 2
                        check(addr, size, None, "texto de nome")

    for p in snapshot.players[:-1]:
        if p:
            check(p, 448, p, "")
            names(p+236)
            check(word(mem, p+layout.skills), 108, p, "skills")
            check(word(mem, p+440), 36, p, "personality")
            check(word(mem, p+48), 33, p, "status")
            contracts(word(mem, p+CONTRACT_LINK), p)
    for i in snapshot.staff_indices:
        p = snapshot.persons[i]
        roles = ("tecnico", "jogador-tecnico", "treinador-humano")
        tag = word(mem, p)
        if tag not in snapshot.build.staff_types:
            raise LoadError("Tipo de comissão mudou")
        role = roles[snapshot.build.staff_types.index(tag)]
        _, link, lower = CAREER_LAYOUT[role]
        check(p+lower, 212-lower, None, "staff")
        names(p)
        check(word(mem, p+link), 68, None, "atributos técnicos")
        contracts(word(mem, p+160), None)
        check(word(mem, p+204), 36, None, "personality")
        if role == "jogador-tecnico":
            check(word(mem, p+layout.hybrid_skills), 108, None, "skills")


def compile_batch(editor, action, *, source=None, targets=(), excluded=(), extra=False,
                  team=None, grid=None):
    mem = CaptureReads(editor._source)
    idx = editor._index
    snapshot = editor._snapshot
    snapshot.validate(mem)
    rows, patches, shots = [], [], {}
    protected = set()

    def capture(entity):
        if (entity.kind != "jogador" or idx.at("jogador", entity.slot) is not entity
                or len(idx.search(entity.id, "jogador")) != 1 or entity.id in shots):
            raise LoadError("Jogador inválido, repetido ou ambíguo")
        shot = PlayerSnapshot.read(mem, idx, entity)
        shots[entity.id] = shot
        return shot

    if action == "clone":
        if not targets or type(extra) is not bool or isinstance(excluded, str):
            raise ValueError("Seleção de clonagem inválida")
        omitted = frozenset(excluded)
        if omitted.difference(GROUPS):
            raise ValueError("Grupo desconhecido")
        donor = capture(source)
        # Inclui todas as leituras do doador, mesmo que um bloco de destino
        # tenha outra base mas interseção parcial com uma faixa protegida.
        for addr, size in mem.blocks:
            protected.update(range(addr, addr+size))
        for i, target in enumerate(targets):
            shot = capture(target)
            rows.append(BatchRow(i, target.id))
            patches.extend(_clone(donor, shot, set(GROUPS)-omitted, extra))
        excluded = tuple(k for k in GROUPS if k in omitted)
    else:
        if action not in ("heal", "unban", "inspire", "recover") or not team or team.role != "clube":
            raise ValueError("Ação ou equipe inválida")
        owners = idx.resolve(team.owner, "clube")
        if len(owners) != 1:
            raise LoadError("Clube ambíguo")
        squad = SquadSnapshot.read(mem, idx, owners[0].id, team.id)
        if squad.choice.team is not team or (grid is not None and grid != squad.selection()):
            raise LoadError("Elenco mudou. Atualize a grade")
        for player, result in zip(squad.players, squad.preview(action)):
            rows.append(BatchRow(result.slot, player.identity.id if player else None, result.warning))
            if player:
                shot = capture(player.identity)
                patches.extend(_operation(shot, result.player, action))
    mem.verify()
    used = set()
    for patch in patches:
        span = set(range(patch.address, patch.address+len(patch.old)))
        if protected & span:
            raise LoadError("Campo sobreposto a dados da origem")
        if used & span or exact(mem, patch.address, len(patch.old)) != patch.old:
            raise LoadError("Campos sobrepostos ou valor anterior divergente")
        used.update(span)
    mem.verify()
    _owners(editor._source, snapshot, patches, shots)
    plan = BatchPlan(snapshot.build.name, action, source.id if source else None, tuple(rows),
                     tuple(p.change for p in patches), excluded, team.id if team else None, extra)
    return plan, tuple(patches), mem.blocks, shots


def _check(editor, blocks, patches, shots):
    if editor._closed or editor._index.snapshot is not editor._snapshot:
        raise LoadError("Sessão expirada")
    _owners(editor._source, editor._snapshot, patches, shots)
    _verify(editor._source, blocks)


def _verify(source, blocks):
    for (addr, size), raw in blocks.items():
        if exact(source, addr, size) != raw:
            raise LoadError("Dados do lote mudaram")


def apply_batch(editor, plan):
    _, patches, blocks, shots = editor._active(plan)
    if editor._writer is None:
        raise LoadError("Sessão somente para leitura")
    editor._pending = None
    confirmed = []
    attempted = error = None
    try:
        _check(editor, blocks, patches, shots)
        previous = None
        for patch in patches:
            boundary = patch.change.player, patch.block
            if previous is not None and boundary != previous:
                _owners(editor._source, editor._snapshot, patches, shots)
            previous = boundary
            _verify(editor._source, blocks)
            attempted = patch.change
            editor._undo = None
            count = editor._writer(patch.address, patch.new)
            if type(count) is not int or count != len(patch.new):
                raise LoadError("Contagem de gravação incorreta")
            updated = _patched(blocks, patch.address, patch.new)
            _verify(editor._source, updated)
            blocks = updated
            confirmed.append(attempted)
            attempted = None
        _check(editor, blocks, patches, shots)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    result = BatchResult(plan, tuple(confirmed), attempted, error)
    if confirmed:
        editor._undo = result, patches[:len(confirmed)], blocks, shots
    return result


def reverse_batch(editor, result):
    _, patches, blocks, shots = editor._undo
    _check(editor, blocks, patches, shots)
    reverse = tuple(_Patch(replace(p.change, before=p.change.after, after=p.change.before),
                           p.address, p.new, p.old, p.block) for p in reversed(patches))
    plan = replace(result.plan, action="restore", changes=tuple(p.change for p in reverse))
    editor._pending = plan, reverse, blocks, shots
    return plan


def _valid_value(change, value):
    group, field = change.group, change.field
    if group in ("names", "common"):
        return type(value) is str
    if group == "birth":
        return (type(value) is list and len(value) == 2
                and all(type(n) is int and -32768 <= n <= 32767 for n in value))
    if group == "nation":
        return value is None or (type(value) is int and 0 <= value <= 0xffffffff)
    if type(value) is not int:
        return False
    if field in ("preferred_moves", "unhappy"):
        return 0 <= value < 2**64
    if field in ("value", "asking_price"):
        return -2**31 <= value < 2**31
    if field in EXTRA or field in ("height", "weight"):
        return -32768 <= value <= 32767
    return 0 <= value <= 255


def verify_batch(mem, index, receipt):
    """Compara valores lógicos após reabrir. Nenhuma referência de memória no JSON."""
    doc = json.loads(receipt, object_pairs_hook=_unique_object)
    if (type(doc) is not dict or set(doc) != {"build", "batch"}
            or doc["build"] != index.snapshot.build.name
            or type(doc["batch"]) is not list or not doc["batch"]):
        raise ValueError("Recibo coletivo inválido ou de outra build")
    reads = CaptureReads(mem)
    seen, groups, rows = set(), {}, []
    for item in doc["batch"]:
        if type(item) is not dict or set(item) != {"player", "group", "field", "before", "after"}:
            raise ValueError("Campo inválido no recibo")
        c = BatchChange(**item)
        if type(c.player) is not int or type(c.group) is not str or type(c.field) is not str:
            raise ValueError("Tipo inválido no recibo")
        if not 0 <= c.player <= 0xffffffff or not all(
                _valid_value(c, value) for value in (c.before, c.after)):
            raise ValueError("Valor incompatível com o campo do recibo")
        key = c.player, c.group, c.field
        if key in seen:
            raise ValueError("Campo duplicado")
        seen.add(key)
        groups.setdefault(c.player, set()).add(c.group)
        rows.append(c)
    values = {}
    for pid, selected in groups.items():
        hits = index.search(pid, "jogador")
        if len(hits) != 1:
            raise LoadError("Destino não identificado")
        shot = PlayerSnapshot.read(reads, index, hits[0])
        p = shot.player
        data = {k: v[2] for k, v in _fields(shot, selected, "extra" in selected).items()}
        data["heal", "injury"] = p.injury
        data["unban", "suspension"] = p.suspension
        for name in ("fitness", "match_experience", "morale"):
            data["inspire", name] = getattr(p.info, name)
            if name != "morale":
                data["recover", name] = getattr(p.info, name)
        for name in ("happiness", "unhappy"):
            data["inspire", name] = getattr(p.contract, name) if p.contract else None
        values[pid] = data
    reads.verify()
    differences = []
    for c in rows:
        if (c.group, c.field) not in values[c.player]:
            raise ValueError("Campo desconhecido")
        actual = values[c.player][c.group, c.field]
        if isinstance(actual, tuple):
            actual = list(actual)
        if json.dumps(actual) != json.dumps(c.after):
            differences.append(replace(c, before=c.after, after=actual))
    return tuple(differences)
