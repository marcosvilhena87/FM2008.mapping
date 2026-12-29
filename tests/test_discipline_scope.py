from dataclasses import replace
from datetime import date, timedelta
from unittest import TestCase
from src.fm2008.discipline_scope import FixtureFacts, applies, service_gate
from src.fm2008.suspension import Suspension


class ScopeTests(TestCase):
    day = date(2007, 3, 14)
    b = Suspension(2, "expulsao", 1, 6, "liga_nacional", 189, day, -1,
                   None, 1, 0, 1, "partidas", 13, 255, 3, 0)
    f = FixtureFacts(day, True, same_nation=True, v88=True, rule_10=1)

    def test_day(self):
        self.assertTrue(applies(self.b, self.f))
        self.assertIsNone(service_gate(self.b, self.f))
        self.assertFalse(service_gate(self.b, self.f, 0))
        self.assertTrue(service_gate(self.b, self.f, 1))
        self.assertTrue(service_gate(self.b, replace(self.f, day=self.day+timedelta(days=1)), 0))
        b = replace(self.b, days=0, calculated_end=self.day)
        for delta in (-1, 0, 1):
            self.assertEqual(applies(b, replace(self.f, day=self.day+timedelta(days=delta))), delta == 0)

    def test_local(self):
        b = replace(self.b, raw_33=2)
        self.assertFalse(applies(b, replace(self.f, local=0)))
        self.assertTrue(applies(b, replace(self.f, local=2, same_context=True, same_nation=False)))
        self.assertIsNone(applies(self.b, FixtureFacts(self.day, True, rule_10=1)))
        self.assertFalse(applies(self.b, replace(self.f, same_nation=False)))
        f = replace(self.f, same_nation=False, vcc=True, rule_10=0, strict=False)
        self.assertTrue(applies(self.b, f))
        self.assertFalse(service_gate(self.b, f, 1))

    def test_other(self):
        for code, facts in [(1, dict(same_competition=True)),
                            (5, dict(nation_1435=True, v90=True)),
                            (10, dict(nation_1435=False)),
                            (15, dict(nation_absent=True, same_continent=True, context_45=3)),
                            (20, dict(team_present=False, context_45=1)), (25, {}),
                            (26, dict(team_present=True, team_64=0))]:
            self.assertTrue(applies(replace(self.b, scope_code=code), replace(self.f, **facts)))
        self.assertFalse(applies(replace(self.b, scope_code=26),
                                 replace(self.f, team_present=True, team_64=1)))
