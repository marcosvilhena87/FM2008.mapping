import unittest
from test_search import Match, CASES
from tools.player_vector import capture, delta
from src.fm2008.loader import LoadError, load, player_capacity


def sample(case):
    m = Match(case)
    m.put(m.player_addr+4, 2)
    m.put(m.player_addr-4, 0x154e4f8)
    m.put(m.player_addr+8, 50)
    m.put(m.player_addr-0x7c, 0x15982ec)
    m.put(0x33000, 0x50000+236, 0x40000, 0x51000+236)
    m.put(0x50000+236, 1)
    m.put(0x51000+236, 1)
    m.put(0x50000+260, 0)
    m.put(0x51000+260, 2)
    for p in (0x53000,0x55000,0x56000):
        m.put(p+184, 0)
    m.put(0x53000+180, 0x58000, 1)
    m.put(0x53000+60, 0)
    m.put(0x58000, 0x51000)
    raw = m.read
    m.read = lambda addr, size: raw(addr, size)[:size]
    return m


class Tests(unittest.TestCase):
    def test_capture(self):
        for case in CASES:
            m = sample(case)
            r = capture(m, *case[:2], 12)
            self.assertEqual(r["capacity"], 50 if case[1]==52395 else None)
            self.assertEqual(r["player"]["teams"][0]["id"], 501)
            self.assertEqual(r["player"]["person_slot"], 2)

    def test_bad(self):
        m = sample(CASES[2])
        s = load(m, m.version, m.private)
        for off, val in ((8,1),(8,0xffffffff),(-4,1),(-0x7c,0)):
            m = sample(CASES[2])
            m.put(m.player_addr+off,val)
            self.assertRaises(LoadError, player_capacity,m,s)

    def test_delta(self):
        a = dict(ids=[1,2,3], count=3, build="a", capacity=50)
        b = dict(a, ids=[3,2,4])
        self.assertEqual(delta(a,b), dict(entered=[4], left=[1], moved=1, previous_capacity=50))
        self.assertRaises(LoadError, delta,a,dict(b,ids=[1,1,3]))
