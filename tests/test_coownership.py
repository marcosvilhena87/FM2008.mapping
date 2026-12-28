import unittest
from test_player import PlayerMatch
from test_search import CASES
from src.fm2008 import PlayerCoOwnershipSnapshot
from src.fm2008.coownership import MANAGER, VECTOR, _records, LoadError
from src.fm2008.entities import build_index


class CoOwnershipTests(unittest.TestCase):
    def setUp(self):
        m = self.m = PlayerMatch(CASES[2])
        m.put(MANAGER, 0x154EF14)
        m.write(VECTOR, "4I", 0x154ED48, 0xd1000, 1, 50)
        m.write(0xd1000, "I", 0xd2000)
        m.write(0xd2000, "ib3xIhhiB3xII", 0, 2, 0x154E4C0, 180, 2009, -1, 0, 0, 0)

    def test_bounds(self):
        for case in CASES:
            if case[1] != 52395:
                with self.assertRaises(LoadError):
                    _records(None, PlayerMatch(case).snapshot().build.name)
        self.m.write(VECTOR+8, "I", 51)
        self.assertRaises(LoadError, _records, self.m, "v8_0_2v1")

    def test_empty_and_duplicate(self):
        self.m.write(VECTOR+8, "I", 0)
        self.assertEqual(_records(self.m, "v8_0_2v1"), (50, ()))
        self.m.write(VECTOR+8, "I", 2)
        self.m.write(0xd1004, "I", 0xd2000)
        self.assertRaises(LoadError, _records, self.m, "v8_0_2v1")

    def test_pair(self):
        m = self.m
        for p in (0xb5000, 0xb6000):
            m.put(p, 0x12A7F74, 0x50000+236)
            m.write(p+60, "B", 1)
            m.write(p+68, "4B", 0, 0, 100, 0)
        for n in (37, 39, 48, 49):
            m.write(0xb6000+n, "B", 1)
        m.write(0xb6000+40, "Q", 0)
        m.write(0xb6000+72, "iii", 0, 0, 0)
        m.put(0x50000+236, 123)
        m.put(0x33000, 0x50000+236)
        m.put(0x50000+260, 0)
        m.put(0x50000+348, 0x53000)
        m.write(0x53000+64, "B", 0)
        m.put(0x53000+180, 0xd3000)
        m.put(0xd3000, 0x50000)
        m.write(0x53000+184, "B", 1)
        m.write(0xd2000+24, "I", 0x53000)
        idx = build_index(m, m.snapshot())
        shot = PlayerCoOwnershipSnapshot.from_id(m, idx, 11)
        self.assertEqual(str(shot.info.reference_date), "2009-06-30")
        self.assertEqual(len(shot.contracts), 2)
        self.assertEqual(shot.info.team24, 501)
        self.assertEqual(shot.team_id, 501)
        self.assertIsNone(shot.roster_contract_index)  # mesmo clube em ambos
        self.assertIsNone(shot.contracts[0].percentage)
        m.write(0xd2000, "i", -1)
        self.assertIsNone(PlayerCoOwnershipSnapshot.from_id(m, idx, 11).info)

    def test_date_tag_destroyed(self):
        self.m.write(0xd2008, "I", 0x121A4E8)
        self.assertRaises(LoadError, _records, self.m, "v8_0_2v1")

    def test_52_weeks(self):
        from datetime import date
        from unittest.mock import patch
        from types import SimpleNamespace
        from tools.coownership_probe import probe
        from src.fm2008.coownership import ContractSide
        row, = _records(self.m, "v8_0_2v1")[1]
        sides = tuple(ContractSide(i, "", None, date(2010, 6, 29), 1, ())
                      for i in (1132, 1099))
        shot = PlayerCoOwnershipSnapshot(830300, "", None, 0, 0, row, sides, None, None)
        idx = SimpleNamespace(snapshot=self.m.snapshot(), issues=[])
        with patch("tools.coownership_probe.capture", return_value=(50, (row,), (shot,))):
            result = probe(self.m, idx, [830300])
        self.assertEqual(result["second_plus_52_weeks"], 1)
        self.assertEqual(result["same_pairs"], 1)
