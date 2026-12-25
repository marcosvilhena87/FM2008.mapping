"""Pré-visualizações imutáveis. Nenhum acesso ao processo ou conversão monetária."""

from dataclasses import dataclass, replace
from typing import Iterable, Optional

from .player import Player


@dataclass(frozen=True)
class ClubValues:
    """Valores brutos de duas estruturas distintas, associados pelo clube."""

    morale: int
    wage_used: int

    def __post_init__(self):
        for value, bits in ((self.morale, 16), (self.wage_used, 32)):
            limit = 1 << (bits - 1)
            if type(value) is not int or not -limit <= value < limit:
                raise ValueError(f"Valor inválido para inteiro de {bits} bits")

    def with_changes(self, *, morale=None, wage_used=None):
        return replace(
            self,
            morale=self.morale if morale is None else morale,
            wage_used=self.wage_used if wage_used is None else wage_used,
        )


@dataclass(frozen=True)
class SquadResult:
    slot: int
    player: Optional[Player]
    warning: Optional[str] = None


def preview_squad(
    players: Iterable[Optional[Player]], action: str
) -> tuple[SquadResult, ...]:
    """Aplica os RIDs 1144–1146 em cópias e mantém a correspondência de slots."""
    flags = {"heal": "injury", "unban": "suspension"}
    if action not in flags and action not in ("inspire", "recover"):
        raise ValueError("Ação desconhecida")
    results = []
    for slot, player in enumerate(players):
        warning = None
        if player is None:
            warning = "Slot vazio"
        elif action in flags:
            field = flags[action]
            if getattr(player, field) is None:
                warning = "Estado indeterminado"
            else:
                player = player.preview_status(**{"injured" if action == "heal" else "banned": False})
        elif action == "recover":
            info = replace(player.info, fitness=10000, match_experience=10000)
            player = replace(player, info=info)
        else:
            contract = player.contract
            if contract is None:
                warning = "Contrato indisponível, somente dados esportivos alterados"
            else:
                contract = replace(contract, happiness=100, unhappy=0)
            info = replace(
                player.info, fitness=10000, match_experience=10000, morale=100
            )
            player = replace(player, info=info, contract=contract)
        results.append(SquadResult(slot, player, warning))
    return tuple(results)


def preview_profile(
    player: Player, name: str, scale=20, *, include_ability=False
) -> Player:
    """Inclui os alvos de capacidade somente por escolha explícita."""
    from .player_attributes import PROFILES

    if player.attributes is None:
        raise ValueError("Atributos indisponíveis")
    attrs = player.attributes.profile(name, scale)
    info = player.info
    if include_ability:
        target = PROFILES[name]
        info = replace(info, ca=target.ca, pa=target.pa)
    return replace(player, info=info, attributes=attrs)
