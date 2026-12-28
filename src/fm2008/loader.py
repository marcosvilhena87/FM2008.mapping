"""Reconstrução dos RIDs 583–591, 607–611 e 960 do FMRTE."""

from dataclasses import dataclass
from struct import pack, unpack, iter_unpack
from typing import Iterable, Protocol


class LoadError(Exception):
    pass


class AmbiguousList(LoadError):
    pass


class Memory(Protocol):
    def read(self, address: int, size: int) -> bytes: ...
    def blocks(self) -> Iterable[tuple[int, bytes]]: ...


@dataclass(frozen=True)
class Build:
    name: str
    players: int
    teams: tuple[int, int]
    leagues: tuple[int, int]
    persons: tuple[int, int]
    staff_types: tuple[int, int, int]


# Cada par contém o marcador e o tipo esperado no descritor.
BUILDS = {
    ("8.0", 44497): Build(
        "v8_0_0",
        39714916,
        (22395148, 22399068),
        (22399872, 22400372),
        (22395140, 22403224),
        (22501220, 22721572, 22491308),
    ),
    ("8.0.1", 48774): Build(
        "v8_0_1",
        28339108,
        (22553468, 22557388),
        (22558192, 22558692),
        (22553460, 22561544),
        (22661292, 22882132, 22651372),
    ),
    ("8.0.2", 52395): Build(
        "v8_0_2v1",
        28437836,
        (22634204, 22638124),
        (22638928, 22639428),
        (22634196, 22642280),
        (22742756, 22977756, 22732836),
    ),
    ("8.0.2", 52512): Build(
        "v8_0_2v2",
        28437836,
        (22634204, 22638124),
        (22638928, 22639428),
        (22634196, 22642280),
        (22742772, 22977772, 22732852),
    ),
}

# RID 365. Deslocamentos relativos ao contrato, exceto o vínculo na pessoa.
CONTRACT_LINK = 396
CONTRACT = dict(
    player=4,
    club=8,
    salary=16,
    start_day=24,
    start_year=26,
    end_day=32,
    end_year=34,
    squad_status=37,
    transfer_loan=39,
    unhappy=40,
    happiness=48,
    number=49,
    agreed_price=56,
    appearance_bonus=72,
    goal_bonus=76,
    clean_sheet_bonus=80,
)


def identify(version, private):
    version = version.strip()
    if version == "8.0.0":
        version = "8.0"
    try:
        return BUILDS[version, private]
    except KeyError:
        raise LoadError(f"Versão não reconhecida: {version} / {private}") from None


@dataclass(frozen=True)
class Snapshot:
    build: Build
    teams: tuple[int, ...]
    leagues: tuple[int, ...]
    players: tuple[int, ...]
    persons: tuple[int, ...]
    staff_indices: tuple[int, ...]
    nations: tuple[int, ...] = ()
    headers: tuple[tuple[int, int, int], ...] = ()

    players_vector: int = 0
    persons_vector: int = 0
    teams_vector: int = 0
    nations_vector: int = 0
    leagues_vector: int = 0

    def validate(self, mem):
        for address, ptr, count in self.headers:
            if header(mem, address) != (ptr, count):
                raise LoadError("A partida mudou durante a carga")


def exact(mem, address, size):
    if address < 0x10000 or address + size > 2**32:
        raise LoadError("Endereço inválido")
    data = mem.read(address, size)
    if len(data) != size:
        raise LoadError("Leitura incompleta")
    return data


def word(mem, addr):
    return unpack("<I", exact(mem, addr, 4))[0]


def header(mem, addr):
    ptr, count = unpack("<II", exact(mem, addr, 8))
    if not 0 < count <= 2_000_000 or ptr < 0x10000 or ptr + 4 * count > 2**32:
        raise LoadError("Lista vazia ou inválida")
    return ptr, count


def occupied(values):
    """Primeira posição de cada ponteiro, sem compactar os índices."""
    seen = set()
    for slot, ptr in enumerate(values):
        if ptr and ptr not in seen:
            seen.add(ptr)
            yield slot, ptr


def locate(mem, build, include_nations=False, *, include_clubs=False):
    signatures = {
        pack("<I", marker): (name, tag)
        for name, (marker, tag) in (
            ("teams", build.teams),
            ("leagues", build.leagues),
            ("persons", build.persons),
        )
    }
    if include_clubs:
        # RID 969. Catálogo independente dos proprietários de Team.
        signatures[pack("<I", build.teams[0] - 16)] = ("clubs", build.teams[1] - 60)
    if include_nations:
        # RID 505. Nas quatro builds a assinatura fica 56 após a das ligas.
        signatures[pack("<I", build.leagues[0] + 56)] = (
            "nations",
            build.leagues[1] + 420,
        )
    found = {}
    tail, end = b"", None
    for start, block in mem.blocks():
        if end != start:
            tail = b""
        data = tail + block
        base = start - len(tail)
        for sig, (name, tag) in signatures.items():
            pos = data.find(sig)
            while pos >= 0:
                try:
                    desc = word(mem, base + pos + 4)
                    if word(mem, desc) == tag:
                        header(mem, desc + 4)
                        if name in found and found[name] != desc + 4:
                            raise AmbiguousList(f"Descritores ambíguos: {name}")
                        found[name] = desc + 4
                except AmbiguousList:
                    raise
                except (OSError, LoadError):
                    pass
                pos = data.find(sig, pos + 1)
        tail, end = data[-3:], start + len(block)
    missing = {"teams", "leagues", "persons"} - found.keys()
    if missing:
        raise LoadError("Listas ausentes: " + ", ".join(sorted(missing)))
    return dict(found, players=build.players)


def load(
    mem: Memory,
    version: str,
    private: int,
    progress=lambda step, name: None,
    *,
    include_nations=False,
) -> Snapshot:
    build = identify(version, private)
    addresses = locate(mem, build, include_nations)
    initial = {name: header(mem, addr) for name, addr in addresses.items()}
    groups = {}
    staff = []
    for step, name in enumerate(("teams", "leagues", "players", "persons"), 1):
        ptr, count = initial[name]
        raw = exact(mem, ptr, count * 4)
        values = tuple(x for x, in iter_unpack("<I", raw))
        if not any(values):
            raise LoadError(f"Lista sem entidades: {name}")
        groups[name] = values
        if name == "persons":
            for i, p in occupied(values):
                if word(mem, p) in build.staff_types:
                    staff.append(i)
        if step < 4:
            progress(step, name)
    if "nations" in initial:
        ptr, count = initial["nations"]
        groups["nations"] = tuple(
            x for x, in iter_unpack("<I", exact(mem, ptr, count * 4))
        )
    result = Snapshot(
        build,
        staff_indices=tuple(staff),
        players_vector=initial["players"][0],
        persons_vector=initial["persons"][0],
        teams_vector=initial["teams"][0],
        leagues_vector=initial["leagues"][0],
        nations_vector=initial["nations"][0] if "nations" in initial else 0,
        headers=tuple((addr, *initial[name]) for name, addr in addresses.items()),
        **groups,
    )
    if exact(mem, result.players_vector, 4*len(result.players)) != pack(
            f"<{len(result.players)}I", *result.players):
        raise LoadError("Slots Player mudaram na carga")
    result.validate(mem)
    progress(4, "persons")
    return result


def player_capacity(mem, snapshot):
    """Capacidade do STEP_ARRAY embutido. Só a imagem 52395 foi verificada."""
    if snapshot.build.name != "v8_0_2v1":
        return None
    addr = snapshot.build.players
    if addr != 0x1B1ED4C or word(mem, addr-0x7c) != 0x15982EC:
        raise LoadError("DATABASE divergente")
    tag, ptr, count, capacity = unpack("<4I", exact(mem, addr-4, 16))
    if (tag != 0x154E4F8 or ptr != snapshot.players_vector
            or count != len(snapshot.players) or not 0 < count <= capacity
            or ptr < 0x10000 or ptr+4*capacity > 2**32):
        raise LoadError("Descritor Player divergente")
    return capacity
