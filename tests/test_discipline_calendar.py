from datetime import date
from struct import pack, pack_into
from unittest import TestCase
from tools.discipline_calendar import (FIXTURE, calendar_blocks, competition_slot,
                                        fixture, hierarchy, scan)
from src.fm2008.loader import LoadError


class Mem(dict):
    def read(self, addr, size):
        return self[addr][:size]


class CalendarTests(TestCase):
    def test_tree(self):
        m = Mem()
        m[0x10240] = pack("<IIb", 0x15F4B44, 0x30000, 1)
        m[0x20240] = pack("<I", 0x10000)
        m[0x30000] = pack("<I", 0x20000)
        c = {0x10000: dict(id=1, tag="0x166839c"),
             0x20000: dict(id=2, tag="0x161117c", state="actual_brazil")}
        self.assertTrue(hierarchy(m, c)[0]["reciprocal"])
        m[0x30000] = pack("<I", 0x40000)
        self.assertFalse(hierarchy(m, c)[0]["reciprocal"])

    def test_blocks(self):
        m = Mem()
        m[0x100fc] = pack("<IIh", 0x15A9D28, 0x20000, 1)
        m[0x20000] = pack("<I", 0x30000)
        m[0x30000] = pack("<IhH", 0x154E4C0, 0, 2007)*2 + pack("<hBB", 4, 1, 0)
        self.assertEqual(calendar_blocks(m, 0x10000)[0]["start"], date(2007, 1, 1))
        m[0x100fc] = pack("<IIh", 0x15A9D28, 0x20000, -1)
        self.assertRaises(LoadError, calendar_blocks, m, 0x10000)

    def test_slots(self):
        m = Mem()
        for addr, value in [(0x1B1ECD0+20, 65536), (65540, 70000), (65560, 1),
                            (70008, 2), (65556, 80000), (70004, 90000),
                            (80000, 100000), (90004, 110000), (100024, 0), (110024, 1)]:
            m[addr] = pack("<I", value)
        c = {100000: "A", 110000: "B"}
        self.assertEqual([competition_slot(m, c, i) for i in (-1, 0, 1, 2)], [None, "A", "B", None])
        m[110024] = pack("<I", 0)
        self.assertIsNone(competition_slot(m, c, 1))

    def test_match(self):
        buf = bytearray(64)
        buf[:8] = FIXTURE
        pack_into("<II", buf, 24, 0x150B260, 70000)
        pack_into("<II", buf, 36, 0x150B260, 80000)
        pack_into("<IhH", buf, 56, 0x121A5BC, 0, 2007)
        m = Mem({65536: buf, 70020: pack("<I", 1), 80020: pack("<I", 2)})
        m.blocks = lambda: [(65536, buf[:32])]
        d = date(2007, 1, 1)
        self.assertEqual(scan(m, m, {70000}, {70000: 1, 80000: 2}, {}, d, d)
                         ["candidates"][0]["teams"], [1, 2])
        pack_into("<I", buf, 40, 70000)
        self.assertIsNone(fixture(buf))
