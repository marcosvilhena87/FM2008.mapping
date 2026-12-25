"""PlayerAttributes — bytes originais, exibição e simulações locais."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Optional

ATTRIBUTES = tuple(
    """Crossing Dribling Finishing Heading LongShots Marking OffTheBall Passing Penalty
Tackling Creativity GkHandling GkAerialAbility GkCmdOfArea GkCommunication GkKicking
GkThrowing - Anticipation Decision GkOneOnOnes Positioning GkReflexes FirstTouch
Technique LeftFoot RightFoot Flair Corner TeamWork WorkRate LongThrows GkEccentricity
GkRushingOut GkTendencyToPunch Acceleration SetPieces Strength Stamia Pace Jumping
Influence Dirtiness Balance Bravery Consistency Aggression Agility ImpMatch InjuryProne
Versatility NaturalFitness Determination Composure Concentration""".split()
)
INDEX = MappingProxyType({k: i for i, k in enumerate(ATTRIBUTES) if k != "-"})
GROUPS = MappingProxyType(
    {
        "tecnicos": tuple(
            "Crossing Dribling Finishing Corner Heading Penalty LongShots SetPieces LongThrows Passing Marking Tackling FirstTouch Technique".split()
        ),
        "mentais": tuple(
            "Determination Versatility Creativity TeamWork Anticipation WorkRate Decision Consistency Positioning Bravery OffTheBall Aggression ImpMatch Concentration Composure Flair Influence Dirtiness".split()
        ),
        "fisicos": tuple(
            "Acceleration Strength Stamia Pace RightFoot Jumping InjuryProne Balance NaturalFitness Agility LeftFoot".split()
        ),
        "goleiro": tuple(
            "GkHandling GkAerialAbility GkCmdOfArea GkCommunication GkOneOnOnes GkKicking GkEccentricity GkThrowing GkRushingOut GkTendencyToPunch GkReflexes".split()
        ),
    }
)


@dataclass(frozen=True)
class Profile:
    level: int
    ca: int
    pa: int
    injury: Optional[int] = None


PROFILES = MappingProxyType(
    {
        "legend": Profile(20, 200, 200, 1),
        "world-class": Profile(16, 160, 190, 2),
        "international": Profile(14, 140, 170, 3),
        "pro": Profile(12, 120, 150, 4),
        "average": Profile(10, 100, 130, 4),
        "poor": Profile(5, 50, 100),
        "very-poor": Profile(1, 1, 50),
    }
)


def multiplier(scale):
    if type(scale) is not int or scale not in (20, 100):
        raise ValueError("A escala deve ser 20 ou 100")
    return 100 // scale


def validated(value, scale=20):
    """Resultado visível após validação do campo (RID 1117)."""
    multiplier(scale)
    if type(value) is not int:
        raise TypeError("Atributo deve ser inteiro")
    return min(scale, max(1, value))


def color(value, scale=20):
    """Faixas do RID 1119 para um valor já exibido."""
    multiplier(scale)
    for boundary, name in enumerate(("DarkGray", "Gray", "DarkBlue", "Blue"), 1):
        if value <= scale * boundary // 4:
            return name
    return "Black"


@dataclass(frozen=True, eq=False)
class PlayerAttributes(Mapping[str, int]):
    """Mapa dos 54 bytes nomeados. O intervalo 53–107 contém uma lacuna em 70."""

    block: bytes

    def __post_init__(self):
        if not isinstance(self.block, (bytes, bytearray)) or len(self.block) != 55:
            raise ValueError("Bloco de atributos deve conter 55 bytes")
        object.__setattr__(self, "block", bytes(self.block))

    def __len__(self):
        return len(INDEX)

    def __iter__(self):
        return iter(INDEX)

    def __getitem__(self, key):
        return self.block[INDEX[key]]

    def display(self, scale=20, group=None):
        factor = multiplier(scale)
        keys = INDEX if group is None else GROUPS[group]
        return MappingProxyType({key: self[key] // factor for key in keys})

    def with_values(self, values, scale=20):
        """Simula os campos editados. Preserva bytes vizinhos e a lacuna."""
        factor = multiplier(scale)
        data = bytearray(self.block)
        for key, value in values.items():
            data[INDEX[key]] = validated(value, scale) * factor
        return PlayerAttributes(data)

    def adjust(self, step, scale=20):
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("Passo deve ser +1 ou -1")
        return self.with_values(
            {k: v + step for k, v in self.display(scale).items()}, scale
        )

    def profile(self, name, scale=20):
        """Simula a ficha. CA e PA são alvos do perfil e ficam em PROFILES."""
        profile = PROFILES[name]
        level = profile.level * (5 // multiplier(scale))
        values = dict.fromkeys(INDEX, level)
        if profile.injury is not None:
            values["InjuryProne"] = profile.injury
        return self.with_values(values, scale)
