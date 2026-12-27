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
