from types import SimpleNamespace
import unittest
from struct import pack_into

from src.fm2008.discipline import (level, penalty, reset_counts, read_bookings, read_rules)
from src.fm2008.loader import LoadError
from src.fm2008.injury import BUILD
from tools.discipline_probe import audit, signature


class Memory:
    def __init__(self):
        self.buf = bytearray(4096)

    def put(self, addr, fmt, *args):
        pack_into("<"+fmt, self.buf, addr-65536, *args)

    def read(self, addr, size):
        if addr == 0x1B1FAB8:
            return (65536).to_bytes(4, "little")
        return self.buf[addr-65536:addr-65536+size]


class DisciplineTests(unittest.TestCase):
    def test_levels(self):
        for s, expected in [(0, [3, 5, 6, 7, 8, 9]), (1, list(range(2, 10))),
                            (2, [3, 6, 9]), (13, list(range(4, 10))), (15, [5, 7, 9])]:
            self.assertEqual([i for i in range(1, 10) if level(s, i) > level(s, i-1)], expected)
        self.assertEqual(penalty(2, 2, 9, [1, 2]), 5)
        self.assertIsNone(penalty(31, 2, 3, [1]))
        self.assertIsNone(penalty(2, 2, 3, []))
        self.assertRaises(ValueError, penalty, 1, 5, 0, [1])

    def test_reset(self):
        self.assertEqual(reset_counts(3, 1, 3), (3, 1))
        self.assertEqual(reset_counts(2, 1, 3), (0, 0))
        self.assertEqual(reset_counts(3, 1, -1), (0, 0))

    def test_counter(self):
        m = Memory()
        m.put(0x100D8, "IIb", 0x15AAFDC, 0x10200, 1)
        m.put(0x10200, "I", 0x10300)
        m.put(0x10300, "IBBB", 0x15EC824, 15, 3, 1)
        self.assertEqual(read_bookings(m, BUILD, 65536)[0]["yellow"], 3)
        self.assertRaises(LoadError, read_bookings, m, "other", 65536)
        m.put(0x10300, "I", 0)
        self.assertRaises(LoadError, read_bookings, m, BUILD, 65536)

    def test_distinct_indices(self):
        m = Memory()
        idx = SimpleNamespace(snapshot=SimpleNamespace(build=SimpleNamespace(name=BUILD)))
        m.put(0x10604, "I", 0x10100)
        m.put(0x10100, "IIb", 0x15FCF70, 0x10200, 16)
        m.put(0x10200, "16I", *[0x10700+i*64 for i in range(16)])
        m.put(0x10AC0, "B3xI5xB", 15, 0x10300, 2)
        m.put(0x10328, "I", 0x10400)
        m.put(0x10444, "IIb", 0x15F523C, 0x10500, 1)
        m.put(0x10500, "I", 0x10AC0)
        m.put(0x10AD4, "Ib", 0x10580, 1)
        m.put(0x10580, "B", 1)
        item = read_rules(m, idx, [15])[15]
        self.assertEqual((item["local"], item["selector"], item["conventional_steps"][2]), (0, 2, 1))
        m.put(0x10500, "I", 0x10700)
        self.assertRaises(LoadError, read_rules, m, idx, [15])

    def test_partial_archive(self):
        s = dict(build=BUILD, errors=0, team_errors=0, index_issues=0, unmapped=0,
                 records=1, fixtures=0, date="2007-03-08")
        ctx = dict(errors=[], cases=[], checked=0)
        self.assertRaises(LoadError, audit, dict(summary=s, players=[]), ctx)
        s["records"] = 0
        self.assertFalse(signature(audit(dict(summary=s, players=[]), ctx)))

    def test_events(self):
        from src.fm2008.discipline import event_paths, local_filter
        self.assertEqual(event_paths(0, 2, 1), (2, False))
        self.assertEqual(event_paths(1, 2, 1), (0, True))
        self.assertEqual(event_paths(0, 0, 1), (0, True))
        self.assertEqual(event_paths(1, 1, 0), (1, False))
        self.assertTrue(local_filter(255, None))
        self.assertIsNone(local_filter(0, None))
        self.assertFalse(local_filter(1, 0))
