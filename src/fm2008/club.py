"""Club e Team do FMRTE 2008. Apenas leitura e prévias imutáveis."""
from dataclasses import dataclass, replace
from datetime import date
from struct import calcsize, unpack
from typing import Optional

from .entities import read_text
from .loader import LoadError, exact, word
from .player_capture import CaptureReads
from .player_info import convert, decode_date, encode_date
from .search import Entity
from .squad import TeamChoice, _check_id, _check_team, _teams, _unique, _vector

FINANCE_TAGS = {
    "v8_0_0": 0x0155EEDC, "v8_0_1": 0x01585954,
    "v8_0_2v1": 0x015994B4, "v8_0_2v2": 0x015994B4,
}
STATUS = {1: "Profissional", 2: "Semiprofissional", 3: "Amador"}
TEAM_TYPES = {0: "Principal", 10: "Sub-21", 9: "Sub-23", 18: "Sub-20",
              11: "Sub-19", 3: "B", 13: "C"}
BENEFITS = {0: "Transferência gratuita", 1: "Empréstimo", 2: "Preferência",
            3: "Amistosos", 8: "Pagamento anual", 9: "Instalações", 11: "Marketing"}
PRIMARY = {33: "Empréstimo local", 65: "Empréstimo nacional", 261: "Preferência",
           389: "Licença de trabalho", 513: "Financeiro", 1025: "Empréstimo internacional"}
KNOWN_MASK = sum(1 << bit for bit in BENEFITS)

# RID 967 e 991–994. Limites da interface quando há evento Validated.
I32 = (-2**31, 2**31 - 1)
CLUB = {
    "academy": (224, "B", (0, 1)), "youth": (225, "B", (1, 20)),
    "morale": (232, "h", (1, 20)), "status": (234, "B", (1, 3)),
    "facilities": (235, "B", (1, 20)), "average": (244, "i", (1, 200000)),
    "minimum": (248, "i", (1, 200000)), "maximum": (252, "i", (1, 200000)),
}
TEAM = {"reputation": (112, "h", (-32768, 32767)), "last_position": (96, "B", (0, 255))}
STADIUM = {
    "capacity": (56, "i", I32), "seating": (60, "i", I32),
    "used": (64, "i", I32), "expansion": (68, "i", I32),
    "length": (78, "B", (0, 255)), "width": (80, "B", (0, 255)),
}
FINANCES = {
    "cash": (4, "i", I32), "remaining": (64, "i", I32),
    "transfer_budget": (68, "i", I32), "percentage": (72, "B", (1, 100)),
    "wage_budget": (184, "i", I32), "wage_used": (192, "i", I32),
}


def _number(mem, ptr, offset, fmt):
    if ptr < 0x10000:
        raise LoadError("Endereço de objeto inválido")
    return unpack("<" + fmt, exact(mem, ptr + offset, calcsize("<" + fmt)))[0]


def _fields(mem, ptr, layout):
    return {name: _number(mem, ptr, off, fmt) for name, (off, fmt, _) in layout.items()}


def _preview(obj, layout, changes):
    for key, value in changes.items():
        if key not in layout:
            raise ValueError(f"Campo indisponível para prévia: {key}")
        low, high = layout[key][2]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{key} exige inteiro entre {low} e {high}")
    return replace(obj, **changes)


def _name(mem, ptr, offset):
    ref = _number(mem, ptr, offset, "I") if ptr else 0
    addr = _number(mem, ref, 8, "I") if ref else 0
    return read_text(mem, addr) if addr else ""


@dataclass(frozen=True)
class Finances:
    ptr: int
    cash: int
    remaining: int
    transfer_budget: int
    percentage: int
    wage_budget: int
    wage_used: int

    def amounts(self, currency="GBP"):
        return {k: convert(getattr(self, k), currency) for k in FINANCES if k != "percentage"}

    def preview(self, *, currency="GBP", original=False, **changes):
        values = {k: v if k == "percentage" else convert(v, currency, to_pounds=True)
                  for k, v in changes.items()}
        result = _preview(self, FINANCES, values)
        return replace(result, wage_used=self.wage_used) if original else result


@dataclass(frozen=True)
class Stadium:
    ptr: int
    name: str
    capacity: int
    seating: int
    used: int
    expansion: int
    length: int
    width: int

    @classmethod
    def _from_team(cls, mem, team_ptr):
        ptr = word(mem, team_ptr + 108)
        return cls(ptr, _name(mem, ptr, 36), **_fields(mem, ptr, STADIUM)) if ptr else None

    def preview(self, **changes):
        return _preview(self, STADIUM, changes)


@dataclass(frozen=True)
class TeamSnapshot:
    choice: TeamChoice
    league: str
    stadium: Optional[Stadium]
    reputation: int
    last_position: int

    @classmethod
    def read(cls, mem, choice):
        """Revalida uma seleção anterior de list_teams antes de abrir a ficha."""
        reads = CaptureReads(mem)
        source = choice._source
        if source is None:
            raise LoadError("Selecione a equipe pelo índice da partida")
        source.validate(reads)
        club, ptr = choice.club, choice.team.ptr
        _check_team(reads, source, club, choice.team)
        count = exact(reads, club.ptr + 108, 1)[0]
        vector = word(reads, club.ptr + 104)
        if (word(reads, club.ptr + 20) != club.id or not 0 <= choice.slot < count < 200
                or vector < 0x10000 or word(reads, vector + 4 * choice.slot) != ptr
                or exact(reads, ptr + 60, 1)[0] != choice.team_type
                or exact(reads, ptr + 184, 1)[0] != choice.count):
            raise LoadError("Seleção de equipe desatualizada")
        team = cls._read(reads, choice)
        reads.verify()
        return team

    @classmethod
    def _read(cls, mem, choice):
        ptr = choice.team.ptr
        league = word(mem, ptr + 84)
        if league != choice.team.league:
            raise LoadError("Liga da equipe mudou")
        stadium = Stadium._from_team(mem, ptr)
        return cls(choice, _name(mem, league, 60), stadium, **_fields(mem, ptr, TEAM))

    def preview(self, **changes):
        return _preview(self, TEAM, changes)


@dataclass(frozen=True)
class ClubLink:
    ptr: int
    id: Optional[int]
    short: str

    @classmethod
    def read(cls, mem, ptr):
        return cls(ptr, _number(mem, ptr, 20, "I") if ptr else None, _name(mem, ptr, 56))

    def check(self, index):
        # Algumas contrapartes não têm equipe no índice global.
        matches = index.resolve(self.ptr, "clube") if self.ptr else ()
        if matches:
            club = _unique(matches, "Clube de filiação")
            if (club.id, club.short) != (self.id, self.short):
                raise LoadError("Clube da filiação divergiu do índice")

    @classmethod
    def select(cls, source, index, club_id):
        mem = CaptureReads(source)
        choices = _teams(mem, index, club_id)
        if not choices:
            raise LoadError("Clube sem equipe para seleção")
        link = cls.read(mem, choices[0].club.ptr)
        link.check(index)
        mem.verify()
        return link


@dataclass(frozen=True)
class Affiliation:
    ptr: int
    main: ClubLink
    other: ClubLink
    mask: int
    primary: int
    day: int
    year: int
    payment: int

    @classmethod
    def read(cls, mem, ptr):
        return cls(ptr, ClubLink.read(mem, word(mem, ptr)),
                   ClubLink.read(mem, word(mem, ptr + 4)), word(mem, ptr + 12),
                   _number(mem, ptr, 16, "h"), _number(mem, ptr, 24, "h"),
                   _number(mem, ptr, 26, "h"), _number(mem, ptr, 44, "i"))

    @property
    def start(self):
        return decode_date(self.year, self.day)

    @property
    def benefits(self):
        return tuple(bit for bit in BENEFITS if self.mask & (1 << bit))

    def preview(self, *, main=None, other=None, benefits=None, primary=None,
                start=None, payment=None, currency="GBP", original=False):
        changes = {}
        for key, link in (("main", main), ("other", other)):
            if link is not None:
                if not isinstance(link, ClubLink) or not link.ptr or link.id is None:
                    raise ValueError("Selecione um clube válido")
                changes[key] = link
        if start is not None:
            if not isinstance(start, date):
                raise ValueError("Data inválida")
            changes["year"], changes["day"] = encode_date(start)
        if payment is not None:
            changes["payment"] = convert(payment, currency, to_pounds=True)
        if primary is not None:
            if type(primary) is not int or (primary not in PRIMARY and primary != self.primary):
                raise ValueError("Benefício principal desconhecido")
            changes["primary"] = primary
        if benefits is not None or original:
            mask = 0 if original else self.mask & ~KNOWN_MASK
            for bit in self.benefits if benefits is None else benefits:
                if type(bit) is not int or bit not in BENEFITS:
                    raise ValueError("Benefício adicional desconhecido")
                mask |= 1 << bit
            changes["mask"] = mask
        return replace(self, **changes)


@dataclass(frozen=True)
class ClubSnapshot:
    club: Entity
    long_name: str
    nation: str
    teams: tuple[TeamSnapshot, ...]
    finances: Optional[Finances]
    finance_ptr: int
    finance_tag: Optional[int]
    affiliations: tuple[Affiliation, ...]
    academy: int
    youth: int
    morale: int
    status: int
    facilities: int
    average: int
    minimum: int
    maximum: int

    @classmethod
    def from_team_id(cls, source, index, team_id):
        """Caminho do RID 997 seguido pelo construtor 1052."""
        _check_id(team_id)
        team = _unique(index.search(team_id, "equipe"), "Equipe")
        if team.role != "clube":
            raise LoadError("Seleção nacional sem ficha de clube")
        club = _unique(index.resolve(team.owner, "clube"), "Clube")
        shot = cls.from_id(source, index, club.id)
        if shot.team(team_id).choice.team != team:
            raise LoadError("Equipe divergente da pesquisa")
        return shot

    @classmethod
    def from_id(cls, source, index, club_id):
        mem = CaptureReads(source)
        choices = _teams(mem, index, club_id)
        club = _unique(index.search(club_id, "clube"), "Clube")
        ptr = club.ptr
        long_name, short = _name(mem, ptr, 40), _name(mem, ptr, 56)
        nation = word(mem, ptr + 220)
        if (long_name or short, short, nation) != (club.name, club.short, club.nation):
            raise LoadError("Dados do clube divergiram do índice")
        f = word(mem, ptr + 284)
        tag = word(mem, f) if f else None
        finances = None
        if tag == FINANCE_TAGS[index.snapshot.build.name]:
            finances = Finances(f, **_fields(mem, f, FINANCES))
        count = exact(mem, ptr + 312, 1)[0]
        links = _vector(mem, word(mem, ptr + 308), count) if count else ()
        if len(set(links)) != count or 0 in links:
            raise LoadError("Filiação ausente ou duplicada")
        shot = cls(club, long_name, _name(mem, nation, 40),
                   tuple(TeamSnapshot._read(mem, c) for c in choices),
                   finances, f, tag, tuple(Affiliation.read(mem, p) for p in links),
                   **_fields(mem, ptr, CLUB))
        for link in shot.affiliations:
            link.main.check(index)
            link.other.check(index)
        mem.verify()
        return shot

    def team(self, team_id):
        _check_id(team_id)
        return _unique([t for t in self.teams if t.choice.team.id == team_id], "Equipe")

    def preview(self, *, original=False, **changes):
        result = _preview(self, CLUB, changes)
        return replace(result, morale=self.morale) if original else result
