"""Modelo offline de DE9CC0 na 52395. None indica evidência insuficiente."""
from dataclasses import dataclass
from datetime import date
from typing import Optional
from .suspension import Suspension


@dataclass(frozen=True)
class FixtureFacts:
    day: date
    rule_exists: Optional[bool] = None
    local: Optional[int] = None
    same_context: Optional[bool] = None
    same_competition: Optional[bool] = None
    same_nation: Optional[bool] = None
    nation_1435: Optional[bool] = None
    v88: Optional[bool] = None
    v8c: Optional[bool] = None
    v90: Optional[bool] = None
    vcc: Optional[bool] = None
    d6d1a0: Optional[bool] = None
    rule_10: Optional[int] = None
    strict: Optional[bool] = None
    nation_absent: Optional[bool] = None
    same_continent: Optional[bool] = None
    context_45: Optional[int] = None
    team_present: Optional[bool] = None
    same_team_ref: Optional[bool] = None
    ban_ref_null: Optional[bool] = None
    team_64: Optional[int] = None


def _any(*values):
    return True if True in values else None if None in values else False


def _all(*values):
    return False if False in values else None if None in values else True


def _not(value):
    return None if value is None else not value


def applies(ban: Suspension, f: FixtureFacts) -> Optional[bool]:
    if ban.start and f.day < ban.start:
        return False
    if ban.days >= 0:
        if not ban.calculated_end:
            return None
        if f.day > ban.calculated_end:
            return False
    if f.rule_exists is not True:
        return f.rule_exists
    if ban.raw_33 != 255:
        if f.local is None:
            return None
        if ban.raw_33 != f.local:
            return False
        if f.same_context is not False:
            return f.same_context
    scope = ban.scope_code
    extra = _all(f.vcc, _not(f.strict), None if f.rule_10 is None else f.rule_10 == 0)
    if scope == 1:
        return f.same_competition
    if scope == 5:
        return _any(_all(f.same_nation, f.v8c, _not(f.v90), _not(f.d6d1a0)),
                    _all(f.nation_1435, f.v90))
    if scope == 6:
        return _any(_all(f.same_nation, _any(f.v88, f.v90)), extra)
    if scope == 10:
        return _any(_all(f.same_nation, _not(_all(f.nation_1435, f.v90))), extra)
    if scope == 15:
        return _all(f.nation_absent, f.same_continent,
                    None if f.context_45 is None else f.context_45 not in (0, 1, 9))
    if scope == 20:
        return _all(_any(_not(f.team_present), f.same_team_ref,
                         _all(f.ban_ref_null, _not(f.strict))),
                    None if f.context_45 is None else f.context_45 in (0, 1))
    if scope == 25:
        return True
    if scope == 26:
        return _any(_not(f.team_present), None if f.team_64 is None else f.team_64 != 1)
    return False


def service_gate(ban: Suspension, f: FixtureFacts, player_word_38=None):
    """DEBAF1..DEBB41, após os filtros anteriores do chamador."""
    from dataclasses import replace
    eligible = applies(ban, replace(f, strict=True))
    if f.day != ban.start:
        return eligible
    return _all(eligible, None if player_word_38 is None else player_word_38 != 0)
