from struct import pack
import unittest
from test_search import CASES, Match
from tools.vector_audit import audit
from src.fm2008.loader import load, LoadError


def sample(case):
    m = Match(case)
    for p in (0x61000, 0x54000, 0x62000):
        m.put(p, 123)
    m.put(0x43004, 1, 2, 3, 4)
    marker = case[3]
    m.zone += pack("<II", marker-16, 0x25000)
    m.put(0x25000, marker+3860, 0x35000, 1, 50)
    m.put(0x35000, 0x61000)
    for addr in (0x20000, 0x21000, 0x22000, 0x24000):
        m.put(addr+12, 50)
    return m


class VectorTests(unittest.TestCase):
    def test_full(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                m = sample(case)
                for addr, n in ((m.player_addr+4, 2), (0x20008, 3), (0x21008, 1),
                                (0x22008, 5), (0x24008, 2)):
                    m.put(addr, n)
                v = audit(m, *case[:2])["vectors"]
                self.assertEqual(v["clubs"]["tail"]["teams"], 2)
                for name, key in zip(("players","teams","leagues","persons","nations"),
                                     (12,503,11,15,17)):
                    self.assertEqual(v[name]["tail"]["id"], key)
                self.assertNotIn("capacity", v["players"])

    def test_repeat_null_and_capacity(self):
        m = sample(CASES[2])
        m.put(0x2000c, 2)
        v = audit(m, m.version, m.private)["vectors"]
        self.assertEqual(v["persons"]["tail"]["first"], 1)
        self.assertEqual(v["players"]["tail"]["state"], "nulo")
        self.assertFalse(v["teams"]["capacity_ok"])
        self.assertEqual(load(m, m.version, m.private).staff_indices, (1,3,4))

    def test_slot_change_without_resize(self):
        m = sample(CASES[2])
        read = m.read
        def changed(addr, size):
            raw = read(addr, size)
            if addr == 0x30000:
                m.put(0x30008, 0x51000)
            return raw
        m.read = changed
        with self.assertRaises(LoadError):
            audit(m, m.version, m.private)
