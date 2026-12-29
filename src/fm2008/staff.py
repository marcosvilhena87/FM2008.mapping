"""Captura integrada de Staff, PlayerStaff e Gamer. RIDs 1177 e 1232–1233."""

from dataclasses import dataclass, replace
from datetime import date
from struct import unpack
from typing import Optional

from .coach import CoachCareer
from .contracts import Contract, read_contracts
from .entities import read_staff_component
from .hybrid import validate_identity
from .loader import LoadError, exact, word
from .personality import Personality, validated
from .player import LAYOUTS
from .player_capture import CaptureReads, SkillsSnapshot
from .player_info import age_on, decode_date, encode_date, read_game_date
from .player_names import PlayerNames, preview_references
from .relations import Relations
from .search import Entity


@dataclass(frozen=True)
class StaffInfo:
    birth_day: int
    birth_year: int
    caps: int
    youth_caps: int
    goals: int
    youth_goals: int

    @property
    def birthday(self):
        return decode_date(self.birth_year, self.birth_day)

    def with_birthday(self, value):
        if not isinstance(value, date):
            raise TypeError("Data inválida")
        year, day = encode_date(value)
        return replace(self, birth_year=year, birth_day=day)


@dataclass(frozen=True)
class ManagerIndicators:
    financial_control: int
    squad_discipline: int
    loyalty: int
    tactical_consistency: int
    domestic_player_bias: int
    hands_on_approach: int


@dataclass(frozen=True)
class StaffSnapshot:
    identity: Entity
    build: str
    names: PlayerNames
    nations: tuple[Entity, ...]
    info: StaffInfo
    career: CoachCareer
    manager: Optional[ManagerIndicators]
    personality: Optional[Personality]
    contract: Optional[Contract]
    clubs: tuple[Entity, ...]
    relations: Optional[Relations]
    relation_targets: Optional[tuple[tuple[Entity, ...], ...]]
    game_date: Optional[date]

    @property
    def age(self):
        return age_on(self.info.birthday, self.game_date)

    @classmethod
    def from_id(cls, mem, index, staff_id):
        if type(staff_id) is not int or not 0 <= staff_id <= 0xffffffff:
            raise LoadError("ID de comissão inválido")
        hits = index.search(staff_id, "comissao")
        if len(hits) != 1:
            raise LoadError("Membro da comissão ausente ou ambíguo")
        return cls.read(mem, index, hits[0])

    @classmethod
    def read(cls, source, index, entity):
        reads = CaptureReads(source)

        def capture(mem, p):
            build = index.snapshot.build.name
            validate_identity(mem, index, entity)
            game_date = read_game_date(mem, build)
            if word(mem, p+80) != entity.nation:
                raise LoadError("Nacionalidade da comissão alterada")
            nations = index.resolve(entity.nation, "nacao") if entity.nation else ()
            names = PlayerNames.checked(mem, p, entity)
            info = StaffInfo(*unpack("<hh", exact(mem, p+72, 4)), *exact(mem, p+91, 4))
            personality = Personality.read(mem, p)
            skills = 0
            if entity.role == "jogador-tecnico":
                skills = SkillsSnapshot.read_pointer(mem, p + LAYOUTS[build].hybrid_skills)
            career = CoachCareer.read(mem, p, entity.role, personality, skills, index=index)
            contract, _ = read_contracts(mem, p, staff=True)
            clubs = contract.clubs(index) if contract else ()
            manager = relations = targets = None
            if entity.role == "treinador-humano":
                manager = ManagerIndicators(*exact(mem, p-32, 6))
            else:
                # No híbrido as relações pertencem ao lado Player (747).
                relations = Relations.read(mem, p)
                targets = tuple(r.targets(index) for r in relations)
            if game_date != read_game_date(mem, build):
                raise LoadError("A data da partida mudou durante a leitura")
            return cls(entity, build, names, nations, info, career, manager,
                       personality, contract, clubs, relations, targets, game_date)

        result = read_staff_component(reads, index, entity, capture)
        reads.verify()
        return result

    def preview_names(self, mem, index, **donors):
        if not index.snapshot or index.snapshot.build.name != self.build:
            raise LoadError("Versão da captura incompatível")
        return preview_references(mem, index, self.identity, self.identity.ptr,
                                  self.names.pointers, LAYOUTS[self.build].player_tag, **donors)

    def preview(self, *, profile=None, step=None, values=None, scale=20):
        if profile is not None and step is not None:
            raise ValueError("Escolha perfil ou ajuste")
        career = self.career
        if profile is not None:
            career = career.profile(profile, scale)
        if step is not None:
            career = career.adjust(step, scale)
        if values:
            career = career.preview(values, scale)
        return replace(self, career=career)

    def preview_manager(self, **changes):
        if self.manager is None:
            raise LoadError("Indicadores exclusivos do treinador humano")
        if not changes.keys() <= vars(self.manager).keys():
            raise ValueError("Indicador desconhecido")
        updated = replace(self.manager, **{k: validated(v) for k, v in changes.items()})
        return replace(self, manager=updated)

    def preview_info(self, *, birthday=None, **changes):
        allowed = {"home_rep", "current_rep", "world_rep", "ca", "pa",
                   "caps", "goals", "youth_caps", "youth_goals"}
        info = self.info if birthday is None else self.info.with_birthday(birthday)
        career = self.career
        for key, value in changes.items():
            if key not in allowed or type(value) is not int:
                raise ValueError("Campo ou valor inválido")
            if hasattr(info, key):
                if not 0 <= value <= 255:
                    raise ValueError("Contagem fora do intervalo de um byte")
                info = replace(info, **{key: value})
            else:
                limit = 200 if key in ("ca", "pa") else 10000
                career = replace(career, **{key: min(limit, max(1, value))})
        return replace(self, info=info, career=career)
