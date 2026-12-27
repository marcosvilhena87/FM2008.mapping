"""País e seleções nacionais. RIDs 504–515, 518–520, 540–541 e 1159–1162."""
from dataclasses import dataclass, replace
from typing import Optional
from struct import unpack

from .club import Stadium, _fields, _name, _preview
from .entities import PROFILES, read_staff_component
from .hybrid import roster_identity
from .loader import LoadError, exact, word
from .player import LAYOUTS
from .player_capture import CaptureReads
from .player_names import PlayerNames
from .search import Entity
from .squad import _unique, _vector

DEVELOPMENT = ("Desenvolvido", "Em desenvolvimento", "Terceiro Mundo")
EU = ("Não pertence à UE", "Pertence à UE")
IMPORTANCE = ("Muito importante", "Importante", "Desnecessário", "Desnecessário")
# O painel usa SelectedIndex + 1. Os campos numéricos usam o tipo do acessor.
INDICATORS = {
    "development": (244, "B", (1, len(DEVELOPMENT))),
    "eu_member": (245, "B", (1, len(EU))),
    "importance": (246, "B", (1, len(IMPORTANCE))),
    "league_standard": (247, "B", (0, 255)),
    "economic_factor": (249, "B", (0, 255)),
    "reputation": (268, "h", (-32768, 32767)),
}


def _by_id(index, value, kind):
    if type(value) is not int or not 0 <= value <= 0xffffffff:
        raise LoadError("ID de país ou seleção inválido")
    hits = index.search(value, kind)
    if kind == "equipe":
        return _unique([e for e in hits if e.role == "nacao"], "Seleção")
    return _unique(hits, "País")


@dataclass(frozen=True)
class NationalSlot:
    pointer: int
    player: Optional[Entity]
    warning: Optional[str] = None


def _roster(mem, index, team):
    # O limite de 200 no RID 1078 é do elenco, não do vetor do RID 519.
    count = exact(mem, team.ptr + 184, 1)[0]
    if not count:
        return ()
    pointers = _vector(mem, word(mem, team.ptr + 180), count)
    result = []
    seen = set()
    for ptr in pointers:
        if not ptr or ptr in seen:
            result.append(NationalSlot(ptr, None, "Repetido" if ptr else "Vazio"))
            continue
        seen.add(ptr)
        hits = index.resolve(ptr, "jogador")
        if len(hits) != 1 or hits[0].ptr != ptr:
            hybrid = roster_identity(mem, index, ptr)
            label = (f"{hybrid.id} | {hybrid.name} | jogador-técnico (somente leitura)"
                     if hybrid else "Sem jogador comum único no índice")
            result.append(NationalSlot(ptr, None, label))
            continue
        player = hits[0]
        # O país primário do convocado pode diferir da seleção.
        _linked_country(mem, index, player)
        result.append(NationalSlot(ptr, player))
    return tuple(result)


@dataclass(frozen=True)
class NationalTeam:
    entity: Entity
    slot: Optional[int]
    team_type: int
    stadium: Optional[Stadium]
    roster: tuple[NationalSlot, ...]


def _selections(mem, index, nation):
    snap = index.snapshot
    count = exact(mem, nation.ptr + 108, 1)[0]
    vector = word(mem, nation.ptr + 104) if count else 0
    if count and vector < 0x10000:
        raise LoadError("Vetor nacional inválido")
    slots = {}
    for slot in range(count):
        ptr = word(mem, vector + 4*slot)
        if not ptr or ptr in slots:
            raise LoadError("Seleção ausente ou repetida")
        slots[ptr] = slot
    # A equipe usada para abrir o painel pode não constar da lista interna.
    ordered = list(slots)
    ordered.extend(t.ptr for t in index.teams(nation.ptr) if t.ptr not in slots)
    result = []
    for ptr in ordered:
        team = _unique(index.resolve(ptr, "equipe"), "Seleção")
        if (team.role != "nacao" or team.owner != nation.ptr
                or not snap.teams_vector or word(mem, snap.teams_vector + 4*team.slot) != ptr
                or word(mem, ptr) != PROFILES[snap.build.name][1]
                or word(mem, ptr + 56) != nation.ptr or word(mem, ptr + 20) != team.id
                or word(mem, ptr + 84) != team.league):
            raise LoadError("Identidade ou vínculo da seleção mudou")
        result.append(NationalTeam(team, slots.get(ptr), exact(mem, ptr + 60, 1)[0],
                                   Stadium._from_team(mem, ptr), _roster(mem, index, team)))
    return tuple(result)


@dataclass(frozen=True)
class NationSnapshot:
    build: str
    nation: Entity
    teams: tuple[NationalTeam, ...]
    selected: Optional[NationalTeam]
    development: int
    eu_member: int
    importance: int
    league_standard: int
    economic_factor: int
    reputation: int

    @classmethod
    def from_id(cls, source, index, nation_id):
        return cls.read(source, index, _by_id(index, nation_id, "nacao"))

    @classmethod
    def from_team_id(cls, source, index, team_id):
        return cls.read(source, index, _by_id(index, team_id, "equipe"))

    @classmethod
    def read(cls, source, index, entity):
        """Aceita o país, a seleção ou uma entidade do índice com país vinculado."""
        snap = index.snapshot
        if not snap or index.at(entity.kind, entity.slot) is not entity:
            raise LoadError("Entidade de outra captura")
        mem = CaptureReads(source)
        snap.validate(mem)
        selected = None
        if entity.kind == "nacao":
            nation = entity
        else:
            if entity.kind == "equipe" and entity.role == "nacao":
                selected = entity
                ptr = entity.owner
            elif entity.kind in ("clube", "jogador", "comissao"):
                ptr = _linked_country(mem, index, entity)
            else:
                raise LoadError("Entidade sem vínculo nacional direto")
            nation = _unique(index.resolve(ptr, "nacao"), "País")
        p = nation.ptr
        if nation.slot < len(snap.nations):
            if (not snap.nations_vector or snap.nations[nation.slot] != p
                    or word(mem, snap.nations_vector + 4*nation.slot) != p):
                raise LoadError("País removido do vetor nacional")
        elif entity.kind == "nacao" and not index.teams(p):
            # Sem vetor nem seleção, o país só existe no índice por um vínculo.
            origin = next((e for e in index.entities if e.nation == p
                           and e.kind in ("jogador", "comissao", "clube")), None)
            if origin is None:
                raise LoadError("País sem origem no índice")
            _linked_country(mem, index, origin)
        if word(mem, p + 20) != nation.id or _name(mem, p, 40) != nation.name:
            raise LoadError("Identidade do país mudou")
        teams = _selections(mem, index, nation)
        if selected is not None:
            selected = _unique([t for t in teams if t.entity is selected], "Seleção")
        result = cls(snap.build.name, nation, teams, selected, **_fields(mem, p, INDICATORS))
        mem.verify()
        return result

    @property
    def panel_indices(self):
        """Índices calculados no RID 1161, inclusive -1 para ausência de opção."""
        return self.development - 1, self.eu_member - 1, self.importance - 1

    def preview_panel(self, *, development, eu_member, importance):
        """RID 1162. Recebe índices das três caixas, não os códigos de memória."""
        changes = {}
        for key, value in (("development", development), ("eu_member", eu_member),
                           ("importance", importance)):
            if type(value) is not int or not -1 <= value < INDICATORS[key][2][1]:
                raise ValueError(f"Índice inválido para {key}")
            changes[key] = value + 1
        return replace(self, **changes)

    def preview(self, **changes):
        """Cópia dos seis campos gravados no RID 541, sem modificar a partida."""
        return _preview(self, INDICATORS, changes)


def _linked_country(mem, index, entity):
    snap = index.snapshot
    p = entity.ptr
    if entity.kind == "clube":
        team = index.at("equipe", entity.slot)
        if (not team or team.role != "clube" or team.owner != p
                or word(mem, snap.teams_vector + 4*team.slot) != team.ptr
                or word(mem, team.ptr) != PROFILES[snap.build.name][0]
                or word(mem, team.ptr + 56) != p or word(mem, team.ptr + 20) != team.id):
            raise LoadError("Clube sem equipe de origem válida")
        short = _name(mem, p, 56)
        if short != entity.short or (_name(mem, p, 40) or short) != entity.name:
            raise LoadError("Nome do clube mudou")
        offset = 220
    elif entity.kind == "comissao":
        ptr = read_staff_component(mem, index, entity, lambda m, addr: word(m, addr + 80))
        if ptr != entity.nation:
            raise LoadError("País da comissão mudou")
        PlayerNames.checked(mem, p, entity)
        return ptr
    else:
        if (not snap.players_vector or word(mem, snap.players_vector + 4*entity.slot) != p
                or word(mem, p) != LAYOUTS[snap.build.name].player_tag):
            raise LoadError("Jogador divergente da pesquisa")
        p += 236
        offset = 80
    if word(mem, p + 20) != entity.id or word(mem, p + offset) != entity.nation:
        raise LoadError("Identidade ou país de origem mudou")
    if entity.kind == "jogador":
        PlayerNames.checked(mem, p, entity)
    return entity.nation


@dataclass(frozen=True)
class NationFifaSnapshot:
    """Leitura opcional da simulação 52395, independente do painel.

    Coleta Windows dab4ad4 em 05/03/2007: 208 países com duas entradas.
    A última coincidiu com 05/02 para todos. Zero divergências no painel
    em posição, pontos e variação. O primeiro registro não foi confrontado.
    Nenhuma data é inferida para o histórico. Sem edição ou persistência.
    """
    nation_id: int
    rank: int
    points: int
    previous_rank: Optional[int]
    history_count: int
    history: Optional[tuple[int, ...]] = None

    @property
    def variation(self) -> Optional[int]:
        return None if self.previous_rank is None else self.previous_rank - self.rank

    @classmethod
    def from_team_id(cls, source, index, team_id, *, full_history=False):
        """Segue apenas seleções nacionais e revalida o vínculo ao concluir."""
        mem = CaptureReads(source)
        team = _by_id(index, team_id, "equipe")
        snap = index.snapshot
        if (not snap or snap.build.name != "v8_0_2v1" or not snap.teams_vector
                or not 0 <= team.slot < len(snap.teams)
                or snap.teams[team.slot] != team.ptr
                or word(mem, snap.teams_vector + 4*team.slot) != team.ptr
                or word(mem, team.ptr) != PROFILES[snap.build.name][1]
                or word(mem, team.ptr + 20) != team_id
                or word(mem, team.ptr + 56) != team.owner):
            raise LoadError("Seleção FIFA ou vínculo nacional inválido")
        country = _unique(index.resolve(team.owner, "nacao"), "País")
        if _by_id(index, country.id, "nacao").ptr != team.owner:
            raise LoadError("Identidade nacional ambígua")
        result = cls.from_id(mem, index, country.id, full_history=full_history)
        mem.verify()
        return result

    @classmethod
    def from_id(cls, source, index, nation_id, *, full_history=False) -> Optional["NationFifaSnapshot"]:
        """None para país filtrado. Histórico opcional do mais antigo ao recente."""
        snap = index.snapshot
        if not snap or snap.build.name != "v8_0_2v1":
            raise LoadError("Leitura direta FIFA disponível apenas na build 52395")
        n = _by_id(index, nation_id, "nacao")
        mem = CaptureReads(source)
        snap.validate(mem)
        p = n.ptr
        if (not snap.nations_vector or not 0 <= n.slot < len(snap.nations)-1
                or snap.nations[n.slot] != p or not 65536 <= p <= 2**32-393
                or word(mem, snap.nations_vector + n.slot*4) != p
                or word(mem, p+20) != nation_id):
            raise LoadError("Identidade Nation divergente ou fora do vetor validado")
        if not word(mem, p+200) or exact(mem, p+248, 1) == b"\0":
            mem.verify()
            return None
        rank, points, tag, data, count, start = unpack(
            "<HHIIB3xB", exact(mem, p+376, 17))
        if (not 1 <= rank <= len(snap.nations) or points > 32767
                or tag != 0x152488c or count > 24 or start >= 24):
            raise LoadError("Campos FIFA ou histórico incompatíveis")
        previous = None
        history = () if full_history else None
        if count:
            if not 65536 <= data <= 2**32-48 or data % 2:
                raise LoadError("Vetor histórico FIFA inválido")
            if data < p+393 and p < data+48:
                raise LoadError("Histórico sobreposto ao país")
            first = 0 if full_history else count - 1
            values = tuple(unpack("<H", exact(mem, data + 2*((start+i) % 24), 2))[0]
                           for i in range(first, count))
            previous = values[-1]
            if full_history:
                history = values
            if any(not 1 <= value <= len(snap.nations) for value in values):
                raise LoadError("Posição histórica inválida")
        mem.verify()
        return cls(nation_id, rank, points, previous, count, history)
