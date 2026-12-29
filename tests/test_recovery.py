from datetime import date
from types import SimpleNamespace
from unittest import TestCase

from test_player import PlayerMatch, CASES
from src.fm2008 import RecoverySnapshot
from src.fm2008.loader import LoadError
from src.fm2008.recovery import MANAGER, CLOCK, BUILD


class RecoveryTests(TestCase):
    def setUp(self):
        self.m = m = PlayerMatch(CASES[2])
        self.index = SimpleNamespace(snapshot=SimpleNamespace(build=SimpleNamespace(name=BUILD)))
        m.write(0x191530c, "hh", 65, 2007)
        m.write(CLOCK, "IhH", 0x154e4c0, 64, 2007)
        m.put(MANAGER, 0x15329a0)
        m.put(MANAGER+28, 0x15328b8, 0, 0)
        m.put(MANAGER+44, 0x15328b8, 0x180000, 1)
        m.put(0x180000, 0x170000)
        m.write(0x170000, "IIIhHIhHib", 0x152e8ac, 0x152e8a0, 0x154e4c0, 60, 2007,
                0x154e4c0, 65, 2007, 12, 0)

    def test_dates(self):
        before = self.m.data.copy()
        result = RecoverySnapshot.read(self.m, self.index)
        entry, = result.entries
        self.assertEqual(entry.deadline, result.game_date)
        self.assertEqual(result.manager_date, date(2007, 3, 6))
        self.assertEqual((entry.person_slot, entry.injury_index), (12, 0))
        self.assertEqual(before, self.m.data)

    def test_duplicate(self):
        self.m.put(MANAGER+28, 0x15328b8, 0x180000, 1)
        self.assertRaises(LoadError, RecoverySnapshot.read, self.m, self.index)

    def test_bounds(self):
        self.m.put(MANAGER+52, 100001)
        self.assertRaises(LoadError, RecoverySnapshot.read, self.m, self.index)

    def test_build(self):
        for name in ("v8_0_0", "v8_0_1", "v8_0_2v2"):
            self.index.snapshot.build.name = name
            self.assertRaises(LoadError, RecoverySnapshot.read, None, self.index)

    def test_invalid_date(self):
        self.m.write(0x170014, "h", 365)
        self.assertRaises(LoadError, RecoverySnapshot.read, self.m, self.index)

    def test_queue_and_player(self):
        from dataclasses import replace
        from test_injury import InjuryTests, I
        from tools.recovery_probe import report
        case = InjuryTests()
        case.setUp()
        m = case.m
        person = 0x50000+236
        snap = case.idx.snapshot
        case.idx.snapshot = replace(snap, persons=(person,)+snap.persons[1:])
        m.put(snap.persons_vector, person)
        m.put(person+24, 0)
        m.write(I+20, "B", 0)
        m.write(0x191530c, "hh", 88, 2007)
        m.put(MANAGER, 0x15329a0)
        m.write(CLOCK, "IhH", 0x154e4c0, 88, 2007)
        m.put(MANAGER+28, 0x15328b8, 0, 0)
        m.put(MANAGER+44, 0x15328b8, 0x190000, 1)
        m.put(0x190000, 0x1a0000)
        m.write(0x1a0000, "IIIhHIhHib", 0x152e8ac, 0x152e8a0, 0x154e4c0, 68, 2007,
                0x154e4c0, 88, 2007, 0, 0)
        archive = dict(summary=dict(build=BUILD, errors=0, records=1, date="2007-03-30"),
                       errors=[], players=[dict(player_id=11, injuries=[dict(type_key=55,
                       start="2007-02-28", first_days=10, duration_days=30)])])
        summary = report(m, case.idx, archive)["summary"]
        self.assertEqual(summary["zero"], {"final": 1})
        self.assertEqual(summary["due"], {"final": 1})
