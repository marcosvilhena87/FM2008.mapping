"""Dados brutos de PlayerInfo e conversões do editor de 2008."""

from calendar import isleap
from dataclasses import dataclass
from datetime import date, timedelta
from struct import unpack
from typing import Optional

from .preferred_moves import PreferredMoves
from .loader import exact, LoadError

GAME_DATES = {
    "v8_0_0": 0x023D6564,
    "v8_0_1": 0x018FD16C,
    "v8_0_2v1": 0x0191530C,
    "v8_0_2v2": 0x0191530C,
}
RATES = {"GBP": 1.0, "EUR": 1.45, "USD": 1.93}
UI_RANGES = {
    "ca": (1, 200),
    "pa": (1, 200),
    "morale": (1, 20),
    "jadedness": (-1000, 1000),
    **{
        key: (1, 10000)
        for key in (
            "fitness",
            "match_experience",
            "home_rep",
            "current_rep",
            "world_rep",
        )
    },
}


def decode_date(year: int, day: int) -> Optional[date]:
    """O dia zero representa 1º de janeiro. Não normalizar dados inválidos."""
    if not 1 <= year <= 9999 or not 0 <= day < 365 + isleap(year):
        return None
    return date(year, 1, 1) + timedelta(days=day)


def encode_date(value: date) -> tuple[int, int]:
    return value.year, value.timetuple().tm_yday - 1


def age_on(birth: Optional[date], as_of: Optional[date], *, civil=False) -> Optional[int]:
    if not birth or not as_of or as_of < birth:
        return None
    if civil:
        return (
            as_of.year
            - birth.year
            - ((as_of.month, as_of.day) < (birth.month, birth.day))
        )
    # RIDs 110 e 1141: DateTime(diferença de ticks).Year - 1.
    return (date.min + (as_of - birth)).year - 1


def read_game_date(mem, build: str) -> Optional[date]:
    address = GAME_DATES[build]
    try:
        day, year = unpack("<hh", exact(mem, address, 4))
    except (OSError, LoadError):
        return None
    return decode_date(year, day)


def convert(amount: int, currency: str, *, to_pounds=False) -> int:
    """RIDs 1093–1096. Double, arredondamento para o par e inteiro de 32 bits."""
    if currency not in RATES:
        raise ValueError("Moeda desconhecida")
    if type(amount) is not int:
        raise TypeError("Valor monetário deve ser inteiro")
    if not -(2**31) <= amount < 2**31:
        raise OverflowError("Valor fora de Int32")
    rate = RATES[currency]
    result = round(amount / rate if to_pounds else amount * rate)
    if not -(2**31) <= result < 2**31:
        raise OverflowError("Conversão fora de Int32")
    return result


@dataclass(frozen=True)
class Prices:
    currency: str
    value: int
    asking_price: int


@dataclass(frozen=True)
class PlayerInfo:
    fitness: int
    match_experience: int
    jadedness: int
    home_rep: int
    current_rep: int
    world_rep: int
    ca: int
    pa: int
    weight: int
    height: int
    value: int
    asking_price: int
    morale: int
    preferred_moves: int
    birth_day: int
    birth_year: int
    caps: int
    youth_caps: int
    goals: int
    youth_goals: int

    @classmethod
    def read(cls, mem, p, hybrid):
        # O trecho inicial do híbrido está 292 bytes antes do trecho equivalente.
        start = p - 292 if hybrid else p
        person = p if hybrid else p + 236
        return cls(
            *unpack("<8h", exact(mem, start + 8, 16)),
            *unpack("<hh", exact(mem, start + 28, 4)),
            *unpack("<ii", exact(mem, start + 36, 8)),
            exact(mem, start + 72, 1)[0],
            PreferredMoves.from_bytes(exact(mem, start + 208, 8)).mask,
            *unpack("<hh", exact(mem, person + 72, 4)),
            *exact(mem, person + 91, 4)
        )

    @property
    def birthday(self) -> Optional[date]:
        return decode_date(self.birth_year, self.birth_day)

    def age_on(self, as_of: Optional[date], *, civil=False) -> Optional[int]:
        return age_on(self.birthday, as_of, civil=civil)

    def prices(self, currency="GBP") -> Prices:
        return Prices(
            currency,
            convert(self.value, currency),
            convert(self.asking_price, currency),
        )

    @property
    def outside_ui_ranges(self) -> tuple[str, ...]:
        return tuple(
            key
            for key, (low, high) in UI_RANGES.items()
            if not low <= getattr(self, key) <= high
        )

    @property
    def moves(self) -> PreferredMoves:
        return PreferredMoves(self.preferred_moves)

    @property
    def move_keys(self) -> tuple[str, ...]:
        return self.moves.keys
