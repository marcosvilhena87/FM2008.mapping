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

    def test_italian_rule(self):
        from src.fm2008.coownership import italian_youth_wage as wage, contract_label
        self.assertEqual([wage(a, 1) for a in (14, 15, 18, 19)], [90, 55, 55, 90])
        self.assertEqual(wage(None, None), 55)
        self.assertEqual(wage(17, 2), 27)
        self.assertEqual(wage(17, 3), 0)
        self.assertEqual(wage(17, 2, 99), 24)
        self.assertEqual(contract_label(255), "outro")
        self.assertRaises(ValueError, wage, -1, 1)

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
        m.write(0xb5000+58, "B", 1)
        m.write(0xb6000+58, "B", 3)
        m.write(0xb5000+16, "i", 188)
        m.write(0xb6000+16, "i", 55)
        idx = build_index(m, m.snapshot())
        shot = PlayerCoOwnershipSnapshot.from_id(m, idx, 11)
        self.assertEqual(str(shot.info.reference_date), "2009-06-30")
        self.assertEqual([(c.type58, c.classification, c.wage) for c in shot.contracts],
                         [(1, "integral", 188), (3, "juvenil", 55)])
        self.assertEqual(shot.info.team24, 501)
        from tools.coownership_probe import inventory
        m.put(0x51000+260, 1)
        self.assertEqual(inventory(m, idx, False)["matched"], 1)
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

    def test_auction(self):
        from src.fm2008.coownership import capped_half, select_bid
        self.assertEqual(capped_half(11, 10), 5)
        self.assertEqual(capped_half(-11, 10), -5)
        self.assertEqual(capped_half(11, 3), 3)
        self.assertEqual(select_bid([(1, 7), (2, 7)], 2), 1)
        self.assertEqual(select_bid([(1, 7), (2, 7)], None), 0)
        self.assertEqual(select_bid([(1, 7), (2, 6)], 2), 0)
        self.assertIsNone(select_bid([], None))

    def test_offers(self):
        from src.fm2008.coownership import _offers
        m, person = self.m, 0x50000+236
        m.put(person-4, 0, 0x15ab12c)
        m.write(MANAGER+8, "4I", 0x154ebe0, 0xd5000, 1, 1)
        m.put(person+216, 0xd6000)
        m.write(0xd6000, "II", 0xd7000, 0)
        m.put(0xd7000, 0)
        m.put(0xd5000, 0xd8000)
        m.put(0xd8000, 0x12a924c, person, 0, 0, 0, 450)
        m.write(0xd8000+36, "B", 23)
        m.write(0xd8000+100, "ib", -1, 2)
        idx = build_index(m, m.snapshot())
        row, = _offers(m, idx, person)
        self.assertEqual((row.amount_raw, row.option_raw, row.periods), (450, -1, 2))
        m.write(0xd6004, "I", 0xd6000)
        self.assertRaises(LoadError, _offers, m, idx, person)
        m.write(0xd6004, "I", 0)
        m.put(0xd8004, person+4)
        self.assertRaises(LoadError, _offers, m, idx, person)

    def test_calendar_and_exit(self):
        from tools.coownership_probe import schedule, compare
        case = dict(player_id=1, game_date="2007-06-01", contracts=[],
                    info=dict(slot=1, reference_date="2009-06-30"))
        a = dict(build="v8_0_2v1", cases=[case])
        self.assertEqual(schedule(a), {"2008-07-01": [1], "2009-06-30": [1]})
        b = dict(a, cases=[dict(case, info=dict(case["info"], slot=0))])
        self.assertEqual(compare(a, b)["changed"], 0)
        b["cases"][0]["info"] = None
        self.assertEqual(compare(a, b)["changed"], 1)
        self.assertRaises(ValueError, compare, a, dict(a, cases=[]))

    def test_offer_comparison(self):
        from tools.coownership_probe import compare
        case = dict(player_id=42, game_date="2008-07-01", info=None, contracts=[])
        a = dict(build="v8_0_2v1", cases=[case])
        b = dict(a, cases=[dict(case, offers=[dict(slot=1, amount_raw=120)])])
        self.assertEqual(compare(a, b)["offer_checks"], 0)
        case["offers"] = []
        self.assertEqual(compare(a, b)["changed"], 1)

    def test_callback_and_status(self):
        from src.fm2008.coownership import ContractSide
        self.m.write(0xd2000+24, "I", 0x50000)
        row, = _records(self.m, "v8_0_2v1")[1]
        sides = tuple(ContractSide(i, "", None, None, 1, ()) for i in (1, 2))
        shot = PlayerCoOwnershipSnapshot(11, "", None, 0, 0, row, sides, 42, 1, (), 2)
        self.assertEqual(shot.callback_slots, ((24, None),))
        self.assertEqual(shot.status, "registro_e_par_confirmados")

    def test_census_anchor(self):
        from tools.player_contract_probe import anchor
        idx = build_index(self.m, self.m.snapshot())
        self.assertEqual(anchor(idx, None), 11)
        self.assertEqual(anchor(idx, 99), 99)

    def test_inventory_missing_key(self):
        from tools.coownership_probe import inventory
        m = self.m
        m.put(0x50000+260, 10)
        m.put(0x51000+260, 11)
        result = inventory(m, build_index(m, m.snapshot()), False)
        self.assertEqual(result["other_keys"], [0])
        self.assertEqual(result["errors"][0]["key"], 0)
