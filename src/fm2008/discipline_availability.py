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

    @property
    def status_mask(self):
        """Contribuição isolada em A72497, sem precedência entre registros."""
        if self.blocked is None:
            return None
        if not self.blocked:
            return 0
        return 0x4000 if self.ban.scope_code == 26 else 0x8000

    def cleanup_if_visited(self, slot, *, manager, competition_gate=None,
                           sequence=False, remove=False):
        """Somente sobre o original, supondo que o percurso alcance este item.

        competition_gate=None representa chamada sem competição. Para +F4
        o teste independe do gate. Não executa nem solicita a remoção.
        """
        if slot not in (0xEC, 0xF4):
            raise ValueError("Slot disciplinar inválido")
        if type(manager) is not bool or type(sequence) is not bool or type(remove) is not bool:
            raise TypeError("Indicadores booleanos obrigatórios")
        if competition_gate is not None and type(competition_gate) is not bool:
            raise TypeError("Gate inválido")
        if slot == 0xF4 and (sequence or remove):
            raise ValueError("Sequência e opção de remoção pertencem a +EC")
        if not manager or self.ban.days < 0:
            return False
        if slot == 0xEC:
            if sequence or not remove or competition_gate is False:
                return False
        elif self.ban.scope_code != 26:
            return False
        if self.state == "indeterminado":
            return None
        return self.state == "expirada"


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

    @property
    def expired_count(self):
        return sum(d.state == "expirada" for d in self.decisions)

    @classmethod
    def from_id(cls, source, index, player_id, **context):
        return cls.from_snapshot(PlayerSuspensionSnapshot.from_id(source, index, player_id),
                                 **context)

    @classmethod
    def from_snapshot(cls, snapshot, *, competition_id=None, gate=None, facts=None,
                      fixture_gate=None):
        """gate representa +68(1). fixture_gate representa +68(0) em DB4E90.

        Omitir fixture_gate consulta os métodos individuais, sem o filtro externo.
        facts recebe cada suspensão e retorna FixtureFacts para a mesma partida.
        """
        if fixture_gate is not None and type(fixture_gate) is not bool:
            raise TypeError("Filtro de partida inválido")
        if gate is not None and type(gate) is not bool:
            raise TypeError("Gate inválido")
        if competition_id is None and (gate is not None or facts is not None or fixture_gate is not None):
            raise ValueError("Informe a competição consultada")
        rows = []
        for b in snapshot.suspensions:
            state, active = status(b, snapshot.date)
            blocked = None
            eligible = gate
            if b.scope_code == 26:
                eligible = b.days >= 0 if competition_id is not None else None
            if active is False or eligible is False or fixture_gate is False:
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
