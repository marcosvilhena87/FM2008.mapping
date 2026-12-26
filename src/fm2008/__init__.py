"""API de leitura do Football Manager 2008."""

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

from .nation import NationSnapshot, NationalTeam, NationalSlot

from .league import LeagueSnapshot, Standing

__all__ = [
    "LeagueSnapshot", "Standing",
    "NationSnapshot", "NationalTeam", "NationalSlot",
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
