"""Player do FMRTE 2008. Leitura por identidade da mesma captura do índice."""

from dataclasses import dataclass, replace
from .coach import CoachCareer
from .preferred_moves import PreferredMoves
from .player_capture import CaptureReads, PlayerIdentity, SkillsSnapshot
from .relations import Relation, Relations
from .personality import PERSONALITY, Personality
from typing import Optional

from .contracts import second_full, Contract, LoanContract, LoanEvidence, read_contracts, read_contracts_diagnostic
from .hybrid import validate_identity
from .loader import LoadError, word
from .player_status import PlayerStatus
from .search import Entity, Index
from .player_names import PlayerNames, NamePart, preview_names
from .player_attributes import ATTRIBUTES, PlayerAttributes
from .positions import POSITIONS, Positions
from .player_info import PlayerInfo, read_game_date
from datetime import date


@dataclass(frozen=True)
class Layout:
    player_tag: int
    suspension_tag: int
    injury_tag: int
    skills: int
    hybrid_skills: int


# RIDs 754–756 e despacho em 758.
PATCH_802 = Layout(22721556, 22976660, 22976600, 204, -88)
LAYOUTS = {
    "v8_0_0": Layout(22427308, 22720460, 22720400, 200, -92),
    "v8_0_1": Layout(22585628, 22881020, 22880960, 204, -88),
    "v8_0_2v1": PATCH_802,
    "v8_0_2v2": PATCH_802,
}


@dataclass(frozen=True)
class Player:
    identity: Entity
    build: str
    nation: Optional[Entity]
    info: PlayerInfo
    injury: Optional[int]
    suspension: Optional[int]
    detailed: bool
    positions: Optional[Positions] = None
    attributes: Optional[PlayerAttributes] = None
    personality: Optional[Personality] = None
    contract: Optional[Contract] = None
    loan: Optional[LoanContract] = None
    relations: Optional[Relations] = None

    game_date: Optional[date] = None

    def injury_history(self, source, index, folder):
        """Consulta opcional do par CMT da mesma partida."""
        from .injury_history import PlayerInjuryHistorySnapshot, history_link, read_cmt_pair, verify_marker
        player = self
        if player.build != "v8_0_2v1" or player.game_date != read_game_date(source, player.build):
            raise LoadError("Build ou data divergente")
        key, last, state = history_link(source, index, player.identity)
        if key < 0:
            raise LoadError(state)
        history = PlayerInjuryHistorySnapshot.from_cmt(
            player.identity.id, key, *read_cmt_pair(folder))
        if (not history.entries
                or not player.game_date or any(e.projected_end > player.game_date for e in history.entries)):
            raise LoadError("Histórico incompatível com o jogador ou a data")
        tail = history.entries[-1]
        verify_marker(source, index, player.identity.id, last, tail.catalog_index,
                      tail.projected_end, player.game_date)
        return history

    def preview_moves(self, *actions):
        moves = self.info.moves.apply(*actions)
        return replace(self, info=replace(self.info, preferred_moves=moves.mask))

    def preview_status(self, *, injured=None, banned=None):
        """RIDs 718 e 720 apenas removem um estado já ativo."""
        def update(raw, checked):
            if checked is not None and type(checked) is not bool:
                raise ValueError("Estado deve ser booleano ou None")
            return 0 if checked is False and raw else raw

        return replace(self, injury=update(self.injury, injured),
                       suspension=update(self.suspension, banned))

    def preview_relation(self, index, slot, **changes):
        """Edita uma cópia sem misturar a identidade e o índice de capturas distintas."""
        owner = self.identity
        if index.at(owner.kind, owner.slot) is not owner:
            raise LoadError("Jogador de outra captura")
        if self.relations is None:
            raise LoadError("Relações não carregadas")
        return replace(self, relations=self.relations.preview(slot, index, **changes))

    @property
    def age(self):
        return self.info.age_on(self.game_date)

    @property
    def is_injured(self):
        return None if self.injury is None else bool(self.injury)

    @property
    def is_banned(self):
        return None if self.suspension is None else bool(self.suspension)

    @classmethod
    def from_id(cls, mem, index, player_id: int, *, detailed=True):
        return cls.read(mem, index, cls._identify(index, player_id), detailed=detailed)

    @staticmethod
    def _identify(index, player_id):
        if type(player_id) is not int or not 0 <= player_id <= 0xFFFFFFFF:
            raise LoadError("ID de jogador inválido")
        candidates = index.search(player_id, "jogador") + tuple(
            e
            for e in index.search(player_id, "comissao")
            if e.role == "jogador-tecnico"
        )
        if not candidates:
            raise LoadError("Jogador não encontrado")
        if len(candidates) != 1:
            raise LoadError("ID ambíguo. Selecione a entidade no índice.")
        return candidates[0]

    @classmethod
    def read(cls, mem, index: Index, entity: Entity, *, detailed=True):
        # A API Player não expõe CoachCareer nem exige seu bloco de memória.
        return cls._capture(mem, index, entity, detailed=detailed, include_coach=False).player

    @classmethod
    def _capture(cls, source, index, entity, *, detailed, include_coach=True, diagnostic_loan=False):
        mem = CaptureReads(source)
        snapshot = index.snapshot
        if snapshot is None or index.at(entity.kind, entity.slot) is not entity:
            raise LoadError("Entidade de outra captura")
        hybrid = entity.kind == "comissao" and entity.role == "jogador-tecnico"
        if not hybrid and entity.kind != "jogador":
            raise LoadError("Esta entidade não é jogador")
        p = entity.ptr
        if hybrid:
            validate_identity(mem, index, entity)
        person = p if hybrid else p + 236
        build = snapshot.build
        layout = LAYOUTS[build.name]
        expected = build.staff_types[1] if hybrid else layout.player_tag

        def validate():
            snapshot.validate(mem)
            vector = snapshot.persons_vector if hybrid else snapshot.players_vector
            if vector and word(mem, vector + 4 * entity.slot) != p:
                raise LoadError("A posição do jogador mudou")
            if word(mem, p) != expected or word(mem, person + 20) != entity.id:
                raise LoadError("Tipo ou ID do jogador mudou")
            if word(mem, person + 80) != entity.nation:
                raise LoadError("Nacionalidade mudou. Refaça a pesquisa.")
            return PlayerNames.checked(mem, person, entity).pointers

        pointers = validate()
        status = PlayerStatus.read(mem, p, hybrid, layout, name_pointers=pointers)
        info = PlayerInfo.read(mem, p, hybrid)
        game_date = read_game_date(mem, build.name)
        nations = index.resolve(entity.nation, "nacao") if entity.nation else ()
        nation = nations[0] if len(nations) == 1 else None
        identity = PlayerIdentity(entity, person, p - 292 if hybrid else p, *pointers, nations)
        coach = None
        skills = None
        relations_ptr = None
        extra = {}
        secondary = None
        loan_evidence = None
        if detailed:
            skills = SkillsSnapshot.read(mem, p + (layout.hybrid_skills if hybrid else layout.skills))
            if skills:
                extra["positions"] = skills.positions
                extra["attributes"] = skills.attributes
            extra["personality"] = Personality.read(mem, person)
            if hybrid and include_coach:
                coach = CoachCareer.read_hybrid(mem, person, skills, extra["personality"], index=index)
            if diagnostic_loan:
                extra["contract"], extra["loan"], loan_evidence = read_contracts_diagnostic(mem, p, staff=hybrid, build=build.name)
            else:
                extra["contract"], extra["loan"] = read_contracts(mem, p, staff=hybrid, build=build.name)
            if (not hybrid and build.name == "v8_0_2v1" and not extra["loan"]
                    and (not diagnostic_loan or loan_evidence.state == "marcador_divergente")):
                secondary = second_full(mem, p, extra["contract"])
                if secondary and diagnostic_loan:
                    loan_evidence = LoanEvidence("segundo_contrato_completo")
            relations_ptr, extra["relations"] = Relations.read_vector(mem, person)
        validate()
        if read_game_date(mem, build.name) != game_date:
            raise LoadError("A data da partida mudou durante a leitura")
        mem.verify()
        player = cls(
            entity,
            build.name,
            nation,
            info,
            status.injury.raw,
            status.suspension.raw,
            detailed,
            game_date=game_date,
            **extra
        )
        return PlayerSnapshot(
            player, identity, skills, relations_ptr,
            player.contract.clubs(index) if player.contract else (),
            player.loan.clubs(index) if player.loan else (),
            tuple(r.targets(index) for r in player.relations) if detailed else None,
            status, coach, loan_evidence, secondary,
            secondary.clubs(index) if secondary else (),
        )


@dataclass(frozen=True)
class PlayerSnapshot:
    """Resultado de uma única captura. Não retém o processo nem o índice."""

    player: Player
    identity: PlayerIdentity
    skills: Optional[SkillsSnapshot]
    relations_ptr: Optional[int]
    contract_clubs: tuple[Entity, ...]
    loan_clubs: tuple[Entity, ...]
    relation_targets: Optional[tuple[tuple[Entity, ...], ...]]

    status: PlayerStatus
    coach: Optional[CoachCareer] = None
    loan_evidence: Optional[LoanEvidence] = None
    secondary_contract: Optional[Contract] = None
    secondary_clubs: tuple[Entity, ...] = ()

    def injury_history(self, source, index, folder):
        """Consulta opcional do par CMT da mesma partida."""
        return self.player.injury_history(source, index, folder)

    def preview_coach(self, values, scale=20):
        if self.coach is None:
            raise LoadError("A prévia técnica exige um jogador-técnico detalhado")
        return replace(self, coach=self.coach.preview(values, scale))

    def preview_status(self, *, injured=None, banned=None):
        """Mantém a evidência inicial mesmo após várias ações locais."""
        return replace(self, player=self.player.preview_status(injured=injured, banned=banned))

    def status_plan(self, mem, index):
        fresh = self.read(mem, index, self.player.identity, detailed=False)
        if (fresh.identity != self.identity or fresh.player.build != self.player.build
                or fresh.status != self.status):
            raise LoadError("Identidade ou estados mudaram. Refaça a captura.")
        return self.status.differences(self.player)

    @property
    def names(self) -> PlayerNames:
        identity = self.identity
        e = identity.entity
        return PlayerNames(NamePart(identity.first_ptr, e.first),
                           NamePart(identity.last_ptr, e.last),
                           NamePart(identity.common_ptr, e.common))

    def preview_names(self, mem, index, **donors):
        if index.snapshot is None or index.snapshot.build.name != self.player.build:
            raise LoadError("Versão da captura incompatível")
        if self.identity.entity is not self.player.identity:
            raise LoadError("Identidade incompatível com a ficha")
        return preview_names(mem, index, self.identity, LAYOUTS[self.player.build].player_tag, **donors)

    @property
    def moves(self) -> PreferredMoves:
        return self.player.info.moves

    def preview_moves(self, *actions):
        return replace(self, player=self.player.preview_moves(*actions))

    @classmethod
    def read(cls, mem, index, entity, *, detailed=True):
        return Player._capture(mem, index, entity, detailed=detailed)

    @classmethod
    def from_id(cls, mem, index, player_id, *, detailed=True):
        return cls.read(mem, index, Player._identify(index, player_id), detailed=detailed)

    @classmethod
    def diagnostic_from_id(cls, mem, index, player_id):
        """Captura diagnóstica; não usar como autorização de gravação."""
        return Player._capture(mem, index, Player._identify(index, player_id),
                               detailed=True, diagnostic_loan=True)
