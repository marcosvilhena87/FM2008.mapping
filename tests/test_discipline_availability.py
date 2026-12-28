import unittest
from dataclasses import replace
from datetime import date
from src.fm2008 import PlayerDisciplineAvailability as API
from src.fm2008.discipline_availability import project_merge, status
from src.fm2008.discipline_scope import FixtureFacts
from src.fm2008.suspension import Suspension, PlayerSuspensionSnapshot

END = date(2007, 4, 10)
R = Suspension(-1, "", 0, 25, "", -1, date(2006, 8, 1), 252, END, -1, 0,
               None, "dias", 0, 255, 255, 0)
B = replace(R, start=None, days=-1, calculated_end=None, matches=1, mode="partidas",
            scope_code=6, raw_8=13)


def check(*rows, day=END, **kw):
    return API.from_snapshot(PlayerSuspensionSnapshot(1, "", "", day, 0, rows), **kw)


class Availability(unittest.TestCase):
    def test_expiration(self):
        self.assertTrue(check(R).active)
        r = check(R, day=date(2007, 4, 11))
        self.assertEqual((r.present, r.active, r.blocked), (True, False, False))
        self.assertFalse(check().present)
        self.assertFalse(check().blocked)
        self.assertFalse(status(R, date(2006, 7, 31))[1])
        self.assertIsNone(check(replace(R, start=None)).active)

    def test_balance(self):
        self.assertTrue(check(B).active)
        self.assertIsNone(check(B).blocked)
        self.assertFalse(check(replace(B, served=1)).active)
        self.assertIsNone(check(replace(B, served=2)).active)

    def test_scope(self):
        def test(gate, nation):
            return check(B, competition_id=1, gate=gate, facts=lambda b:
                         FixtureFacts(END, True, same_nation=nation, v88=True, vcc=False)).blocked
        self.assertTrue(test(True, True))
        self.assertFalse(test(True, False))
        self.assertFalse(test(False, True))
        self.assertIsNone(test(None, True))
        self.assertIsNone(test(True, None))
        with self.assertRaises(ValueError):
            check(B, competition_id=1, gate=True, facts=lambda b: FixtureFacts(date.min))

    def test_club(self):
        for kind in (0, 1):
            r = check(replace(R, scope_code=26), competition_id=2, gate=False,
                      facts=lambda b: FixtureFacts(END, True, team_present=True, team_64=kind))
            self.assertEqual(r.blocked, kind == 0)

    def test_merge(self):
        with self.assertRaises(ValueError):
            project_merge([B], B)
        self.assertEqual(project_merge([B, B], replace(B, raw_8=15), lambda *_: True),
                         (((2, -1), (2, -1)), (0, 1), False))
        self.assertEqual(project_merge([R], replace(B, scope_code=25))[0], ((-1, 251),))
        self.assertEqual(project_merge([replace(B, matches=127)], B, lambda *_: True)[0],
                         ((-128, -1),))
        self.assertEqual(project_merge([B], replace(B, matches=0), lambda *_: True),
                         (((1, -1), (0, -1)), (), False))
