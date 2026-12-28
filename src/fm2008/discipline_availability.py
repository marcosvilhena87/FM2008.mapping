"""Consulta disciplinar da 52395, sem consumir partidas."""
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Optional

from .discipline_scope import FixtureFacts, applies
from .suspension import PlayerSuspensionSnapshot, Suspension, SCOPES


def status(b, day):
    if b.start is None and b.days >= 0:
        return "indeterminado", None
    if b.start and day < b.start:
        return "futura", False
    if b.days >= 0:
        if (b.days > (date.max-b.start).days or
                b.calculated_end != b.start + timedelta(days=b.days)):
            return "indeterminado", None
        return ("expirada", False) if day > b.calculated_end else ("prazo", True)
    if b.days == -1 and 0 <= b.served <= b.matches:
        return ("cumprida", False) if b.served == b.matches else ("saldo", True)
    return "indeterminado", None


@dataclass(frozen=True)
class BanDecision:
    ban: Suspension
    state: str
    active: Optional[bool]
    blocked: Optional[bool]


def _any(values):
    values = tuple(values)
    return True if True in values else None if None in values else False


@dataclass(frozen=True)
class PlayerDisciplineAvailability:
    player_id: int
    day: date
    competition_id: Optional[int]
    present: bool
    active: Optional[bool]
    blocked: Optional[bool]
    decisions: tuple[BanDecision, ...]

    @classmethod
    def from_id(cls, source, index, player_id, **context):
        return cls.from_snapshot(PlayerSuspensionSnapshot.from_id(source, index, player_id),
                                 **context)

    @classmethod
    def from_snapshot(cls, snapshot, *, competition_id=None, gate=None, facts=None):
        """gate é COMP.virtual+68(1). facts recebe cada suspensão e retorna FixtureFacts."""
        if competition_id is None and (gate is not None or facts is not None):
            raise ValueError("Informe a competição consultada")
        rows = []
        for b in snapshot.suspensions:
            state, active = status(b, snapshot.date)
            blocked = None
            eligible = (b.days >= 0 if competition_id is not None else None) if b.scope_code == 26 else gate
            if active is False or eligible is False:
                blocked = False
            elif active and eligible is True and facts and b.scope_code in SCOPES:
                f = facts(b)
                if f.day != snapshot.date:
                    raise ValueError("Data da competição incompatível")
                blocked = applies(b, replace(f, strict=False))
            rows.append(BanDecision(b, state, active, blocked))
        return cls(snapshot.player_id, snapshot.date, competition_id, bool(rows),
                   _any(r.active for r in rows), _any(r.blocked for r in rows), tuple(rows))


def _signed(value, bits):
    half = 1 << (bits-1)
    return (value + half) % (2*half) - half


def project_merge(existing, incoming, same_reference=None):
    """D201F0. Retorna pares brutos (+9,+12), índices somados e AL. Sem gravação."""
    rows, sums, matched = [], [], False
    for i, b in enumerate(existing):
        total, days = b.matches, b.days
        equal = b.scope_code == incoming.scope_code
        if equal and b.scope_code in (1, 5, 6, 10, 15):
            equal = same_reference(b, incoming) if same_reference else None
            if type(equal) is not bool:
                raise ValueError("Referências nativas não resolvidas")
        if equal:
            matched = True
            if total > 0 and incoming.matches > 0:
                total = _signed(total + incoming.matches, 8)
                sums.append(i)
            elif days > 0 and incoming.days != 0:
                days = _signed(days + incoming.days, 16)
                sums.append(i)
        rows.append((total, days))
    if not sums:
        rows.append((incoming.matches, incoming.days))
    return tuple(rows), tuple(sums), not matched
