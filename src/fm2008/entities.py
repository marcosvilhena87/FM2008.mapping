"""Leitura das identidades e referências do editor original."""

from functools import lru_cache
from .loader import LoadError, exact, word
from .search import Entity, Index, UnmappedPlayer

# RIDs 991–994 e 1098: tipos da equipe de clube, seleção e tela atual.
PROFILES = {
    "v8_0_0": (22478172, 22606716, 0x023DD7CC),
    "v8_0_1": (22638220, 22767268, 0x019043DC),
    "v8_0_2v1": (22715916, 22848852, 0x0191C57C),
    "v8_0_2v2": (22715916, 22848868, 0x0191C57C),
}


def read_text(mem, ptr):
    """UTF-16LE com terminador alinhado e limite de 512 unidades."""
    data = bytearray()
    while len(data) < 1024:
        # Não atravessar a fronteira de página depois do terminador.
        at = ptr + len(data)
        size = min(32, 4096 - at % 4096, 1024 - len(data))
        if at % 2:
            raise LoadError("Texto desalinhado")
        block = exact(mem, at, size)
        for j in range(0, len(block), 2):
            if block[j : j + 2] == b"\0\0":
                data.extend(block[:j])
                return data.decode("utf-16-le")
        data.extend(block)
    raise LoadError("Nome sem terminador")


def current_entity(mem, snapshot, index, *, keep_team=False):
    if index.snapshot is not snapshot:
        raise LoadError("Índice de outra captura")
    snapshot.validate(mem)
    ptr = word(mem, PROFILES[snapshot.build.name][2])
    if keep_team:
        teams = index.resolve(ptr, "equipe")
        if len(teams) > 1:
            raise LoadError("Equipe ambígua na tela atual")
        if teams:
            return teams[0]
    return index.current(ptr)


def build_index(mem, snapshot):
    snapshot.validate(mem)
    club_type, nation_type, _ = PROFILES[snapshot.build.name]
    # Importação local: player depende dos leitores de entidades.
    from .player import LAYOUTS
    player_type = LAYOUTS[snapshot.build.name].player_tag
    from .hybrid import TAG, bind
    pending = []
    unmapped_players = []
    rows = []
    issues = []
    nations = {}
    owners = {}
    errors = (LoadError, OSError, UnicodeError)

    @lru_cache(maxsize=32768)
    def text(ref):
        if not ref:
            return ""
        address = word(mem, ref + 8)
        return read_text(mem, address) if address else ""

    @lru_cache(maxsize=32768)
    def person_name(ptr):
        return text(word(mem, ptr + 36)) if ptr else ""

    def person(kind, slot, ptr, role):
        base = ptr + 236 if kind == "jogador" else ptr
        pointers = tuple(word(mem, base + n) for n in (44, 48, 52))
        first, last, common = map(person_name, pointers)
        nation = word(mem, base + 80)
        if nation:
            nations.setdefault(nation, None)
        rows.append(
            Entity(
                kind,
                word(mem, base + 20),
                ptr,
                slot,
                " ".join(filter(None, (first, last))) or common,
                first=first,
                last=last,
                common=common,
                name_pointers=pointers,
                role=role,
                nation=nation,
            )
        )

    def attempt(kind, slot, func, *args):
        try:
            func(*args)
        except errors as exc:
            issues.append((kind, slot, str(exc)))

    def player(slot, ptr):
        tag = word(mem, ptr)
        if snapshot.build.name == "v8_0_2v1" and tag == TAG:
            pending.append(UnmappedPlayer(slot, ptr, tag))
            return
        if tag != player_type:
            unmapped_players.append(UnmappedPlayer(slot, ptr, tag))
            raise LoadError(f"Tipo de jogador não mapeado: {tag:#010x} (esperado {player_type:#010x})")
        person("jogador", slot, ptr, "jogador")

    def staff(slot, ptr):
        tag = word(mem, ptr)
        roles = ("tecnico", "jogador-tecnico", "treinador-humano")
        if tag not in snapshot.build.staff_types:
            raise LoadError("Tipo de pessoa alterado")
        person("comissao", slot, ptr, roles[snapshot.build.staff_types.index(tag)])

    def team(slot, ptr):
        tag = word(mem, ptr)
        if tag not in (club_type, nation_type):
            raise LoadError("Tipo de equipe desconhecido")
        owner = word(mem, ptr + 56)
        if not owner:
            raise LoadError("Equipe sem vínculo")
        kind = "clube" if tag == club_type else "nacao"
        if (kind, owner) not in owners:
            name = text(word(mem, owner + 40))
            short = text(word(mem, owner + 56)) if kind == "clube" else ""
            nation = word(mem, owner + 220) if kind == "clube" else 0
            if nation:
                nations.setdefault(nation, None)
            if kind == "nacao":
                nations.setdefault(owner, None)
            else:
                rows.append(
                    Entity(
                        kind,
                        word(mem, owner + 20),
                        owner,
                        slot,
                        name or short,
                        short,
                        nation=nation,
                    )
                )
            owners[kind, owner] = (name or short, short)
        name, short = owners[kind, owner]
        rows.append(
            Entity(
                "equipe",
                word(mem, ptr + 20),
                ptr,
                slot,
                name,
                short,
                role=kind,
                owner=owner,
                league=word(mem, ptr + 84),
            )
        )

    def simple(kind, slot, ptr, field):
        rows.append(
            Entity(kind, word(mem, ptr + 20), ptr, slot, text(word(mem, ptr + field)))
        )

    for i, p in enumerate(snapshot.players[:-1]):
        if p:
            attempt("jogador", i, player, i, p)
    for i in snapshot.staff_indices:
        attempt("comissao", i, staff, i, snapshot.persons[i])
    for i, p in enumerate(snapshot.teams[:-1]):
        if p:
            attempt("equipe", i, team, i, p)
    for i, p in enumerate(snapshot.leagues[:-1]):
        if p:
            attempt("liga", i, simple, "liga", i, p, 60)
    for i, p in enumerate(snapshot.nations[:-1]):
        # RID 515 devolve a primeira ocorrência. Uma referência indireta
        # ainda sem posição deve ceder lugar ao primeiro slot do vetor.
        if p and nations.get(p) is None:
            nations[p] = i
    next_slot = len(snapshot.nations)
    for p, slot in nations.items():
        if slot is None:
            slot = next_slot
            next_slot += 1
        attempt("nacao", slot, simple, "nacao", slot, p, 40)

    snapshot.validate(mem)
    if not rows and issues:
        raise LoadError("Nenhuma identidade legível: " + issues[0][2])
    index = Index(rows, issues, snapshot=snapshot, unmapped_players=unmapped_players)
    if pending:
        links, failures = bind(mem, index, pending)
        index.hybrid_players = links
        index.unmapped_players += tuple(entry for entry, _ in failures)
        index.issues += tuple(("jogador", entry.slot, reason) for entry, reason in failures)
        snapshot.validate(mem)
    return index


def read_staff_component(mem, index, entity, reader):
    snap = index.snapshot
    roles = ("tecnico", "jogador-tecnico", "treinador-humano")
    if (
        snap is None
        or entity.kind != "comissao"
        or entity.role not in roles
        or index.at("comissao", entity.slot) is not entity
    ):
        raise LoadError("Membro da comissão inválido ou de outra captura")

    def check():
        snap.validate(mem)
        if (
            word(mem, snap.persons_vector + 4 * entity.slot) != entity.ptr
            or word(mem, entity.ptr) != snap.build.staff_types[roles.index(entity.role)]
            or word(mem, entity.ptr + 20) != entity.id
        ):
            raise LoadError("Identidade da comissão alterada")

    check()
    result = reader(mem, entity.ptr)
    check()
    return result
