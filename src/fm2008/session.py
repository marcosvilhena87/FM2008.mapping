"""Sessão de interface de uso sequencial. Sem cópia de endereços entre partidas."""
from dataclasses import dataclass
from typing import Optional

from time import perf_counter
from .settings import NODE_KEYS, Settings
from .batch import BatchResult
from .club import ClubSnapshot
from .editing import EditSession
from .entities import build_index, current_entity
from .league import LeagueSnapshot
from .loader import load, LoadError
from .nation import NationSnapshot
from .panels import identity
from .player import PlayerSnapshot
from .search import Entity
from .squad import SquadSnapshot
from .staff import StaffSnapshot


# Nomes e ordem do RID 110. As seções não implicam permissão de gravação.
NODES = {
    "jogador": ("playerDetails", "playerAttributes", "playerPositions",
                "playersPrefMoves", "playerContract", "playerRelations", "cloneCenter"),
    "tecnico": ("staffDetails", "staffAttributes", "staffContract", "staffRelations"),
    "treinador-humano": ("staffDetails", "staffAttributes", "staffContract"),
    "jogador-tecnico": ("playerAndStaffDetails", "staffAttributes",
                        "playerAndStaffAttributes", "playerAndStaffPositions",
                        "playerStaffPrefMoves", "staffContract", "playerAndStaffRelations"),
    "clube": ("clubDetails", "clubPlayers", "clubAffiliations"),
    "nacao": ("nationDetails", "clubPlayers"),
    "liga": ("leagueStandings",),
}
PANELS = {
    "playerDetails": ("jogador",), "playerAndStaffDetails": ("jogador",),
    "playerAttributes": ("atributos",), "playerAndStaffAttributes": ("atributos",),
    "playerPositions": ("posicoes",), "playerAndStaffPositions": ("posicoes",),
    "staffAttributes": ("comissao",), "clubDetails": ("clube", "financas", "equipe"),
    "nationDetails": ("nacao",), "leagueStandings": ("classificacao",),
}


@dataclass(frozen=True)
class Visit:
    entity: Entity
    node: str
    team: Optional[Entity] = None

    @property
    def nodes(self):
        e = self.entity
        return NODES[e.role if e.kind == "comissao" else e.kind]


def _row(rows, position):
    if type(position) is not int or not 0 <= position < len(rows):
        raise IndexError("Linha inválida")
    return rows[position]


class EditorSession:
    """Uma partida, duas listas e um único plano pendente por vez."""

    def __init__(self, source, index, version, private, *, writer=None, config_dir="."):
        self._options = Settings(config_dir)
        self._timings = {}
        self._source, self._index = source, index
        self._version, self._private = version, private
        self._snapshot = index.snapshot
        self._edit = EditSession(source, index, version, private, writer=writer)
        self._closed = False
        self._reset()

    def _reset(self):
        self._donor, self._targets = None, ()
        self._results = self._items = ()
        self._history = []
        self._displayed = None
        self._grid = None
        self._cursor = -1
        self._plan = None

    def close(self):
        self._options.cancel()
        self._edit.close()
        self._closed = True
        self._reset()

    def _check(self, *, moving=False):
        if self._closed:
            raise LoadError("Sessão encerrada")
        try:
            if self._index.snapshot is not self._snapshot:
                raise LoadError("Índice substituído")
            self._snapshot.validate(self._source)
        except Exception:
            self.close()
            raise
        if moving and self._options.draft is not None:
            raise LoadError("Confirme ou cancele as opções")
        if moving and self._plan is not None:
            raise LoadError("Salve ou cancele antes de mudar de ficha ou seção")

    def reload(self):
        self._check(moving=True)
        self._reset()
        try:
            snapshot = load(self._source, self._version, self._private, include_nations=True)
            index = build_index(self._source, snapshot)
            self._edit._reindex(index)
            self._snapshot, self._index = snapshot, index
        except Exception:
            self.close()
            raise

    @property
    def results(self):
        self._check()
        return self._results

    @property
    def items(self):
        self._check()
        return self._items

    @property
    def history(self):
        self._check()
        return tuple(self._history)

    @property
    def active(self):
        self._check()
        return self._history[self._cursor] if self._cursor >= 0 else None

    def search(self, query, kind=None, field=None):
        self._check()
        self._results = ()
        self._results = self._timed("pesquisa", self._index.search, query, kind, field)
        return self._results

    def add(self, *positions):
        """Acumula resultados na ordem solicitada, inclusive repetições."""
        self._check()
        rows = tuple(_row(self._results, i) for i in positions)
        self._items += rows
        return rows

    def clear(self):
        self._check()
        self._results = self._items = ()

    def _unique(self, entity):
        hits = self._index.search(entity.id, entity.kind)
        if len(hits) != 1 or hits[0] is not entity:
            raise LoadError("Entidade ausente, ambígua ou de outro índice")
        return entity

    def _timed(self, name, fn, *args):
        if not self.preferences.debug:
            return fn(*args)
        start = perf_counter()
        try:
            return fn(*args)
        finally:
            self._timings[name] = perf_counter() - start

    def _read(self, visit):
        return self._timed("ficha", self._read_card, visit)

    def _read_card(self, visit):
        e = self._unique(visit.entity)
        m, idx = self._source, self._index
        if e.kind == "jogador" or (e.role == "jogador-tecnico" and visit.node != "staffAttributes"):
            shot = PlayerSnapshot.read(m, idx, e)
        elif e.kind == "comissao":
            shot = StaffSnapshot.read(m, idx, e)
        elif e.kind == "liga":
            shot = LeagueSnapshot.read(m, idx, e)
        else:
            cls = ClubSnapshot if e.kind == "clube" else NationSnapshot
            shot = cls.from_id(m, idx, e.id)
            if visit.team is not None:
                team = self._unique(visit.team)
                if not any((t.choice.team if e.kind == "clube" else t.entity) is team
                           for t in shot.teams):
                    raise LoadError("Equipe fora da ficha")
        return shot

    def card(self):
        visit = self.active
        if visit is None:
            raise LoadError("Nenhuma ficha aberta")
        self._displayed = self._read(visit)
        return self._displayed

    def _open(self, entity, node=None, team=None):
        self._check(moving=True)
        if entity.kind == "equipe":
            team = entity
            owners = self._index.resolve(team.owner, team.role)
            if len(owners) != 1:
                raise LoadError("Proprietário da equipe ambíguo ou ausente")
            entity = owners[0]
        nodes = Visit(entity, "").nodes
        if node is None:
            old = self.active
            node = old.node if old and old.node in nodes else nodes[0]
        if node not in nodes:
            raise ValueError("Seção indisponível")
        visit = Visit(entity, node, team)
        shot = self._read(visit)
        if visit != self.active:
            self._grid = None
            self._history[self._cursor+1:] = [visit]
            self._cursor += 1
        self._displayed = shot
        return shot

    def open_item(self, position):
        return self._open(_row(self.items, position))

    def open_current(self):
        self._check(moving=True)
        entity = current_entity(self._source, self._snapshot, self._index, keep_team=True)
        return None if entity is None else self._open(entity)

    def section(self, node):
        visit = self.active
        if not visit:
            raise LoadError("Nenhuma ficha aberta")
        return self._open(visit.entity, node, visit.team)

    def step(self, direction):
        self._check(moving=True)
        v = self.active
        if type(direction) is not int or direction not in (-1, 1):
            raise ValueError("Use -1 ou 1")
        if v:
            i = v.nodes.index(v.node) + direction
            if 0 <= i < len(v.nodes):
                return self.section(v.nodes[i])
        return None

    def _move(self, delta):
        self._check(moving=True)
        target = self._cursor + delta
        if not 0 <= target < len(self._history):
            return None
        shot = self._read(self._history[target])
        self._grid = None
        self._displayed = shot
        self._cursor = target
        return shot

    def back(self):
        return self._move(-1)

    def forward(self):
        return self._move(1)

    def links(self):
        return self._links(self.card())

    def _links(self, shot):
        v = self.active
        idx = self._index
        links = {}

        def add(name, targets):
            if len(targets) == 1:
                e = targets[0]
                hits = idx.search(e.id, e.kind)
                if len(hits) == 1 and hits[0] is e:
                    links[name] = e

        if v.entity.nation:
            add("nacao", idx.resolve(v.entity.nation, "nacao"))
        if isinstance(shot, PlayerSnapshot):
            add("clube", shot.contract_clubs)
            add("emprestimo", shot.loan_clubs)
        elif isinstance(shot, StaffSnapshot):
            add("clube", shot.clubs)
        elif isinstance(shot, LeagueSnapshot):
            for i, row in enumerate(shot.standings):
                if row.team and row.owner and row.team.league == v.entity.ptr:
                    add(f"equipe:{i}", (row.team,))
        else:
            for t in shot.teams:
                e = t.choice.team if isinstance(shot, ClubSnapshot) else t.entity
                add(f"equipe:{e.id}", (e,))
                if e.league:
                    add(f"liga:{e.id}", idx.resolve(e.league, "liga"))
        return links

    def follow(self, name):
        self._check(moving=True)
        visit = self.active
        if not visit:
            raise LoadError("Nenhuma ficha aberta")
        target = self._links(self._displayed).get(name)
        if target is None:
            raise ValueError("Vínculo indisponível")
        if self._links(self._read(visit)).get(name) is not target:
            raise LoadError("Destino mudou. Atualize os vínculos")
        return self._open(target)

    def _roster(self):
        shot = self.card()
        v = self.active
        if v.node != "clubPlayers" or v.team is None:
            raise LoadError("Escolha uma equipe e a seção clubPlayers")
        if isinstance(shot, NationSnapshot):
            return next(t.roster for t in shot.teams if t.entity is v.team)
        return SquadSnapshot.read(self._source, self._index, v.entity.id, v.team.id)

    def roster(self):
        roster = self._roster()
        self._grid = self._rows(roster)
        return roster

    @staticmethod
    def _rows(roster):
        if isinstance(roster, SquadSnapshot):
            return roster.selection()
        return tuple(s.player for s in roster if s.player is not None)

    def add_roster(self, row=None):
        rows = self._rows(self._roster())
        if self._grid is not None and rows != self._grid:
            raise LoadError("Elenco mudou. Atualize a grade antes de selecionar")
        if row is not None:
            rows = (_row(rows, row),)
        for e in rows:
            self._unique(e)
        self._items += rows
        return rows

    def _target(self, panel):
        v = self.active
        if not v or panel not in PANELS.get(v.node, ()):
            raise LoadError("Painel incompatível com a seção")
        self._read(v)
        target = v.team if panel == "equipe" else v.entity
        if target is None:
            raise LoadError("Selecione a equipe")
        return target.id

    def prepare(self, panel, *, slot=None, **values):
        self._check(moving=True)
        key = self._target(panel)
        expected = None
        if panel == "classificacao":
            shot = self._displayed
            if type(slot) is not int or not 0 <= slot < len(shot.standings):
                raise ValueError("Linha inválida")
            row = shot.standings[slot]
            if not row.team or not row.owner:
                raise LoadError("Equipe não identificada na linha exibida")
            expected = identity(shot.league) + identity(row.team) + identity(row.owner)
        plan = self._edit.prepare(panel, key, slot=slot, **values)
        if expected is not None and plan.identity != expected:
            self._edit.cancel(plan)
            raise LoadError("Equipe da linha mudou. Atualize a classificação")
        self._plan = plan
        return self._plan

    def cancel(self, plan):
        self._check()
        self._edit.cancel(plan)
        self._plan = None

    def save(self, plan):
        self._check()
        if self._plan is not plan or plan is None:
            raise LoadError("Plano inativo")
        result = self._edit.save(plan)
        self._plan = None
        if isinstance(result, BatchResult) and result.reindex:
            # As chaves textuais do índice anterior já não representam a partida.
            self._reset()
            try:
                index = build_index(self._source, self._snapshot)
                self._edit._reindex(index, keep_batch=True)
                self._index = index
            except Exception as exc:
                from dataclasses import replace
                self.close()
                return replace(result, error=f"{result.error or ''} Falha de reindexação: {exc}")
        return result

    def restore_plan(self, result):
        self._check(moving=True)
        if isinstance(result, BatchResult):
            self._plan = self._edit.restore_plan(result)
            return self._plan
        if self._target(result.plan.panel) != result.plan.key:
            raise LoadError("Restauração de outra ficha")
        self._plan = self._edit.restore_plan(result)
        return self._plan

    def verify(self, receipt):
        self._check()
        return self._edit.verify(receipt)

    @property
    def clone_list(self):
        self._check()
        return self._donor, self._targets

    def select_source(self):
        self._check(moving=True)
        v = self.active
        if not v or v.node != "cloneCenter":
            raise LoadError("Abra cloneCenter na ficha de um jogador")
        self.card()
        if self._donor is not v.entity:
            self._donor, self._targets = v.entity, ()
        return self._donor

    def add_targets(self, *positions):
        self._check(moving=True)
        if self._donor is None:
            raise LoadError("Escolha a origem")
        targets = list(self._targets)
        for pos in positions:
            entity = self._unique(_row(self._items, pos))
            if entity.kind != "jogador" or entity is self._donor:
                raise ValueError("Destino inválido")
            if entity not in targets:
                targets.append(entity)
        self._targets = tuple(targets)
        return self._targets

    def remove_target(self, position):
        self._check(moving=True)
        entity = _row(self._targets, position)
        self._targets = tuple(e for e in self._targets if e is not entity)
        return entity

    def clear_clone(self):
        self._check(moving=True)
        self._donor, self._targets = None, ()

    def prepare_clone(self, *, exclude=(), extra_info=False):
        self._check(moving=True)
        v = self.active
        if not v or v.node != "cloneCenter" or v.entity is not self._donor:
            raise LoadError("Volte à central da origem selecionada")
        self._plan = self._edit._prepare_batch("clone", source=self._donor,
                                               targets=self._targets, excluded=exclude,
                                               extra=extra_info)
        return self._plan

    def prepare_squad(self, action):
        self._check(moving=True)
        v = self.active
        if (not v or v.node != "clubPlayers" or not v.team or v.team.role != "clube"
                or action not in ("heal", "unban", "recover", "inspire")):
            raise LoadError("Escolha uma equipe de clube e uma operação coletiva")
        self._plan = self._edit._prepare_batch(action, team=v.team, grid=self._grid)
        return self._plan

    def verify_batch(self, receipt):
        from .batch import verify_batch
        self._check()
        return verify_batch(self._source, self._index, receipt)

    @property
    def preferences(self):
        return self._options.current

    @property
    def languages(self):
        return self._options.languages

    @property
    def diagnostics(self):
        return dict(self._timings) if self.preferences.debug else {}

    def label(self, key, default=""):
        return self._options.label(key, default)

    def sections(self):
        v = self.active
        return {n: self.label(NODE_KEYS[n], n) for n in v.nodes} if v else {}

    def preview_options(self, **values):
        self._check()
        if self._plan is not None:
            raise LoadError("Resolva o plano antes de mudar as opções")
        return self._options.preview(**values)

    def cancel_options(self):
        self._check()
        return self._options.cancel()

    def _refresh_options(self, fn):
        self._check()
        if self._plan is not None:
            raise LoadError("Resolva o plano antes de mudar as opções")
        visit = self.active
        shot = self._read(visit) if visit else None
        prefs = fn()
        self._displayed = shot
        self._timings.clear()
        return prefs

    def confirm_options(self):
        return self._refresh_options(self._options.confirm)

    def reload_options(self):
        return self._refresh_options(self._options.reload)

    def displayed_values(self, panel, *, slot=None):
        """Valores de apresentação. A API prepare continua recebendo dados brutos."""
        return self._presentation(panel, slot)[1]

    def _presentation(self, panel, slot):
        from .panels import resolve
        from .player_capture import CaptureReads
        key = self._target(panel)
        mem = CaptureReads(self._source)
        view = resolve(mem, self._index, panel, key, slot)
        mem.verify()
        result = {}
        for name in view.layout:
            raw = view.get(name)
            unit = self._unit(panel, name)
            if unit == "money":
                result[name] = self.preferences.money(raw)
            elif unit == "scaled":
                result[name] = raw // self.preferences.multiplier
            else:
                result[name] = raw
        return view, result

    @staticmethod
    def _unit(panel, name):
        from .coach import SCALED
        if ((panel == "financas" and name != "percentage")
                or (panel == "jogador" and name in ("value", "asking_price"))):
            return "money"
        if panel == "atributos" or (panel == "comissao" and name in SCALED):
            return "scaled"
        return "raw"

    def prepare_displayed(self, panel, *, slot=None, **values):
        self._check(moving=True)
        view, shown = self._presentation(panel, slot)
        raw = {}
        for name, value in values.items():
            if name not in shown or type(value) is not int:
                raise ValueError("Campo ou valor inválido")
            if shown[name] == value:
                continue
            unit = self._unit(panel, name)
            if unit == "scaled":
                value *= self.preferences.multiplier
            elif unit == "money":
                value = self.preferences.money(value, to_pounds=True)
            raw[name] = value
        plan = self.prepare(panel, slot=slot, **raw)
        if (plan.identity != view.identity
                or any(c.before != view.get(c.name) for c in plan.changes)):
            self.cancel(plan)
            raise LoadError("Ficha alterada durante a conversão. Atualize os valores")
        return plan
