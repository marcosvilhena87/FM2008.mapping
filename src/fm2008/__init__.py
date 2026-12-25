"""API de leitura do Football Manager 2008."""

from .player import Player
from .player_info import PlayerInfo
from .player_attributes import PlayerAttributes
from .positions import Positions

__all__ = ["Player", "PlayerInfo", "PlayerAttributes", "Positions"]
