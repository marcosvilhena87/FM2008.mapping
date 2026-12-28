import unittest
from datetime import date
from src.fm2008.injury_history import INDEX, NODE, PlayerInjuryHistorySnapshot as H
from src.fm2008.loader import LoadError


class HistoryTests(unittest.TestCase):
    def test_reused_slot(self):
        data = NODE.pack(41, 2, 37, 2007, 28, -1) + NODE.pack(4, 1, 59, 2004, 3, 0)
        shot = H.from_streams(120517, 1, INDEX.pack(-1, -1) + INDEX.pack(15, 0), data)
        self.assertEqual(shot.entries[0].start, date(2004, 2, 29))
        self.assertEqual(shot.entries[1].projected_end, date(2007, 3, 7))

    def test_empty(self):
        self.assertEqual(H.from_streams(1, 0, INDEX.pack(-1, -1), b"").entries, ())

    def test_invalid(self):
        node = NODE.pack(3, 1, 1, 2007, 5, -1)
        for first, last, data in [(0, 0, node[:-1]), (0, 15, node), (1, 1, node),
                                  (-1, 0, node), (15, 15, node),
                                  (0, 15, NODE.pack(3, 2, 1, 2007, 5, 0) + node),
                                  (0, 0, NODE.pack(1, 1, 365, 2007, 1, -1))]:
            with self.assertRaises(LoadError):
                H.from_streams(1, 0, INDEX.pack(first, last), data)


class CmtTests(unittest.TestCase):
    def test_cmt(self):
        from src.fm2008.injury_history import CMT_HEADER as prefix
        from tools.injury_cmt import audit
        idx = prefix + INDEX.pack(0, 0)
        dt = prefix + NODE.pack(41, 2, 37, 2007, 28, -1)
        self.assertEqual(H.from_cmt(120517, 0, idx, dt).entries[0].duration_days, 28)
        capture = dict(build="v8_0_2v1", game_date="2007-03-08", rows=[
            dict(key=0, player_id=120517, last=41, projected_end="2007-03-07",
                 expected=dict(catalog_index=41, origin_code=2, start="2007-02-07", duration_days=28))])
        self.assertEqual(audit(idx, dt, capture)["summary"]["matched_last"], 1)
        with self.assertRaises(ValueError):
            audit(idx + INDEX.pack(0, 0), dt, capture)
        for bad in (dt[1:], dt[:-1]):
            with self.assertRaises(LoadError):
                H.from_cmt(120517, 0, idx, bad)


class MarkerTests(unittest.TestCase):
    def test_active(self):
        from types import SimpleNamespace
        from src.fm2008.injury_history import active_matches
        end, today = date(2007, 2, 4), date(2007, 3, 8)
        row = SimpleNamespace(catalog_index=29, start=date(2007, 3, 1), projected_end=today)
        self.assertTrue(active_matches(29, end, today, [row]))
        self.assertFalse(active_matches(29, end, today, []))
        self.assertFalse(active_matches(29, end, today, [row, row]))
        self.assertFalse(active_matches(3, end, today, [row]))
        self.assertFalse(active_matches(29, today, today, [row]))
        self.assertFalse(active_matches(29, end, date(2007, 3, 9), [row]))
