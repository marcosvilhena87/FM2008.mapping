"""API de leitura e edição do Football Manager 2008."""

from .coach import CoachAttributes, CoachCareer
from .contracts import Contract, LoanContract
from .player import Player, PlayerSnapshot
from .player_status import PlayerStatus, StatusFlag
from .player_names import NamePart, PlayerNames, NameSelection, NamePreview
from .player_capture import PlayerIdentity, SkillsSnapshot
from .relations import Relation, Relations
from .personality import Personality
from .player_info import PlayerInfo
from .player_attributes import PlayerAttributes
from .positions import Positions
from .preferred_moves import PreferredMoves

from .staff import StaffSnapshot, StaffInfo, ManagerIndicators
from .squad import SquadSnapshot, TeamChoice, list_teams

from .club import ClubSnapshot, TeamSnapshot, ClubLink, Affiliation, Stadium, Finances

from .nation import NationFifaSnapshot, NationSnapshot, NationalTeam, NationalSlot

from .league import LeagueSnapshot, Standing

from .editing import Change, EditPlan, EditSession, SaveResult

from .session import EditorSession, Visit

from .batch import BatchPlan, BatchResult, BatchChange, BatchRow, GROUPS as CLONE_GROUPS
from .settings import Preferences, Language, Settings, ConfigError

from .injury import Injury, PlayerInjurySnapshot
from .suspension import PlayerSuspensionSnapshot, Suspension
from .discipline_snapshot import PlayerDisciplineSnapshot
from .discipline_availability import PlayerDisciplineAvailability
from .recovery import RecoveryEntry, RecoverySnapshot
from .injury_history import PlayerInjuryHistorySnapshot, InjuryHistoryEntry

from .coownership import PlayerCoOwnershipSnapshot

__all__ = [
    "PlayerCoOwnershipSnapshot",
    "PlayerDisciplineSnapshot",
    "PlayerDisciplineAvailability",
    "PlayerSuspensionSnapshot", "Suspension",
    "Injury", "PlayerInjurySnapshot", "RecoveryEntry", "RecoverySnapshot",
    "PlayerInjuryHistorySnapshot", "InjuryHistoryEntry",
    "Preferences", "Language", "Settings", "ConfigError",
    "BatchPlan", "BatchResult", "BatchChange", "BatchRow", "CLONE_GROUPS",
    "EditorSession", "Visit",
    "Change", "EditPlan", "EditSession", "SaveResult",
    "LeagueSnapshot", "Standing",
    "NationFifaSnapshot", "NationSnapshot", "NationalTeam", "NationalSlot",
    "ClubSnapshot", "TeamSnapshot", "ClubLink", "Affiliation", "Stadium", "Finances",
    "StaffSnapshot",
    "StaffInfo",
    "ManagerIndicators",
    "SquadSnapshot",
    "TeamChoice",
    "list_teams",
    "CoachAttributes",
    "CoachCareer",
    "Contract",
    "LoanContract",
    "Personality",
    "Player",
    "NamePart",
    "PlayerNames",
    "NameSelection",
    "NamePreview",
    "PlayerIdentity",
    "PlayerSnapshot",
    "PlayerStatus",
    "StatusFlag",
    "SkillsSnapshot",
    "Relation",
    "Relations",
    "PlayerInfo",
    "PlayerAttributes",
    "Positions",
    "PreferredMoves",
]
