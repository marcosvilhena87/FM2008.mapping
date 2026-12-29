"""Departamento atual do clube, leitura exclusiva 52395."""
from dataclasses import dataclass

from .injury import BUILD
from .injury_modifiers import coach_inputs
from .loader import LoadError, exact, word
from .player_capture import CaptureReads
from .squad import _teams, _vector
from .staff import StaffSnapshot

# Distância entre a base NonPlayer e Person e suas respectivas vftables.
LAYOUT = {
    "tecnico": (52, 0x15B09CC, 0x15B06E4),
    "jogador-tecnico": (60, 0x15E9FC4, 0x15E9CDC),
    "treinador-humano": (668, 0x15AE30C, 0x15AE024),
}


@dataclass(frozen=True)
class Practitioner:
    staff_id: int
    name: str
    role: str
    ca: int
    physio_raw: int
    physio_native: int
    physio_editor: int
    factor: int

    @property
    def score(self):
        return 100 - self.factor


@dataclass(frozen=True)
class MedicalTeam:
    team_id: int
    team_type: int
    members: tuple


@dataclass(frozen=True)
class Department:
    club_id: int
    teams: tuple

    @property
    def initial_skill(self):
        if not self.teams:
            return None
        return max([1] + [m.physio_native for m in self.teams[0].members if m])

    @property
    def candidate(self):
        # max preserva a primeira ocorrência em empates.
        return max((m for t in self.teams for m in t.members if m),
                   key=lambda m: m.score, default=None)


def _member(mem, index, ptr):
    if not ptr:
        return None
    if ptr % 4 or not 65536 <= ptr <= 2**32 - 880:
        raise LoadError("Base NonPlayer inválida")
    tag = word(mem, ptr)
    for role, (offset, expected, person_tag) in LAYOUT.items():
        if tag != expected:
            continue
        person = ptr + offset
        hits = index.resolve(person, "comissao")
        if len(hits) != 1 or hits[0].role != role or word(mem, person) != person_tag:
            raise LoadError("NonPlayer sem Person/Staff unívoco")
        entity = hits[0]
        staff = StaffSnapshot.read(mem, index, entity)
        if staff.career.pointer != word(mem, ptr+44):
            raise LoadError("Ponteiro técnico divergente")
        return Practitioner(entity.id, entity.name, role, **coach_inputs(staff.career))
    raise LoadError(f"Tipo NonPlayer desconhecido {tag:#x}")


def read_department(source, index, club_id):
    if not index.snapshot or index.snapshot.build.name != BUILD:
        raise LoadError("Departamento requer a build 52395")
    mem = CaptureReads(source)
    teams = []
    choices = _teams(mem, index, club_id)
    if len(choices) > 127:
        raise LoadError("Contagem de equipes fora do intervalo assinado")
    for choice in choices:
        ptr = choice.team.ptr
        if word(mem, ptr+164) != 0x121AE44:
            raise LoadError("Assinatura da lista médica divergente")
        size = exact(mem, ptr+172, 1)[0]
        vector = word(mem, ptr+168)
        if size > 127 or (size and (vector % 4 or vector + 4*size > 2**32)):
            raise LoadError("Vetor médico inválido")
        members = tuple(_member(mem, index, p) for p in _vector(mem, vector, size))
        teams.append(MedicalTeam(choice.team.id, choice.team_type, members))
    mem.verify()
    return Department(club_id, tuple(teams))
