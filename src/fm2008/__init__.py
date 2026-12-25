"""API de leitura do Football Manager 2008."""

from .contracts import Contract, LoanContract
from .player import Player
from .personality import Personality
from .player_info import PlayerInfo
from .player_attributes import PlayerAttributes
from .positions import Positions

__all__ = [
    "Contract",
    "LoanContract",
    "Personality",
    "Player",
    "PlayerInfo",
    "PlayerAttributes",
    "Positions",
]
