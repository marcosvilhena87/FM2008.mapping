"""Posições do FMRTE 2008. Todas as simulações retornam cópias locais."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .player_attributes import color as scale_color

POSITIONS = tuple(
    """PosGK PosSweeper PosDefender PosDefMid PosMidfielder PosAtcMid PosAtacker
PosWingBack PosFreeRole PosRightSide PosLeftSide PosCenterSide NewPosLeftDefender
NewPosCenterDefender NewPosRightDefender NewPosDefCM NewPosMidLeft NewPosMidCenter
NewPosMidRight NewPosAtcMidLeft NewPosAtcMidCenter NewPosAtcMidRight NewPosAtcCenter
NewPosWingBL NewPosWingBR""".split()
)
INDEX = MappingProxyType({name: i for i, name in enumerate(POSITIONS)})
GROUPS = MappingProxyType(
    {
        "gerais": POSITIONS[:8],
        "funcao": POSITIONS[8:9],
        "lados": POSITIONS[9:12],
        "especificas": POSITIONS[12:],
    }
)

# RIDs 379–393. As laterais DE/DD não alteram PosDefender.
SHORTCUTS = MappingProxyType(
    {
        "AC": ("NewPosAtcCenter", "PosAtacker"),
        "MAE": ("PosAtcMid", "NewPosAtcMidLeft"),
        "MAC": ("PosAtcMid", "NewPosAtcMidCenter"),
        "MAD": ("PosAtcMid", "NewPosAtcMidRight"),
        "ME": ("PosMidfielder", "NewPosMidLeft"),
        "MC": ("PosMidfielder", "NewPosMidCenter"),
        "MD": ("PosMidfielder", "NewPosMidRight"),
        "AlaE": ("PosWingBack", "NewPosWingBL"),
        "AlaD": ("PosWingBack", "NewPosWingBR"),
        "MDC": ("PosDefMid", "NewPosDefCM"),
        "DE": ("PosLeftSide", "NewPosLeftDefender"),
        "DD": ("PosRightSide", "NewPosRightDefender"),
        "DC": ("PosDefender", "NewPosCenterDefender"),
        "Sw": ("PosSweeper",),
        "GK": ("PosGK",),
    }
)
ALIASES = {key.upper(): key for key in SHORTCUTS}
ALIASES.update(
    dict(
        FC="AC",
        AML="MAE",
        AMC="MAC",
        AMR="MAD",
        ML="ME",
        MR="MD",
        WBL="AlaE",
        WBR="AlaD",
        DMC="MDC",
        DL="DE",
        DR="DD",
        LIBERO="Sw",
        LÍBERO="Sw",
        GR="GK",
        GREDES="GK",
        GOALKEEPER="GK",
    )
)


def shortcut_code(text):
    key = "".join(text.upper().split()).replace(".", "")
    if key not in ALIASES:
        raise ValueError(f"Atalho desconhecido: {text}")
    return ALIASES[key]


def validated(value):
    """Limites do controle de texto (376), sem tocar nos bytes lidos."""
    if isinstance(value, str):
        text = value.strip()
        if not text.removeprefix("+").isascii() or not text.removeprefix("+").isdigit():
            return 1
        try:
            value = int(text)
        except ValueError:
            return 1
        if value > 2147483647:
            return 1
    if type(value) is not int:
        raise TypeError("Posição deve ser inteiro ou texto")
    return max(1, min(20, value))


@dataclass(frozen=True, eq=False)
class Positions(Mapping[str, int]):
    block: bytes

    def __post_init__(self):
        if not isinstance(self.block, (bytes, bytearray)) or len(self.block) != 25:
            raise ValueError("São necessários 25 bytes de posições")
        object.__setattr__(self, "block", bytes(self.block))

    def __getitem__(self, key):
        return self.block[INDEX[key]]

    def __len__(self):
        return len(POSITIONS)

    def __iter__(self):
        return iter(POSITIONS)

    @property
    def free_role(self):
        return self["PosFreeRole"]

    def group(self, name):
        return MappingProxyType({key: self[key] for key in GROUPS[name]})

    def color(self, key):
        """O RID 377 usa os mesmos cortes da escala de 20."""
        return scale_color(self[key], 20)

    def with_values(self, values):
        data = bytearray(self.block)
        for key, value in values.items():
            data[INDEX[key]] = validated(value)
        return Positions(data)

    def shortcut(self, code):
        return self.with_values(dict.fromkeys(SHORTCUTS[shortcut_code(code)], 20))

    def preview_original_save(self):
        """Efeito de savePositions (845) seguido de loadPositions (844)."""
        data = bytearray(self.block)
        center = INDEX["NewPosAtcMidCenter"]
        right = INDEX["NewPosAtcMidRight"]
        data[center], data[right] = data[right], data[center]
        return Positions(data)
