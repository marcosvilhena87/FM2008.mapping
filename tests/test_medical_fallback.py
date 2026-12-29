import unittest
from types import SimpleNamespace
from struct import pack_into
from tools.medical_fallback import BUILD, SLOT, DEFAULT, LoadError, global_staff, pointer


class GlobalTests(unittest.TestCase):
    def setUp(self):
        self.buf = bytearray(512)
        self.index = SimpleNamespace(snapshot=SimpleNamespace(build=SimpleNamespace(name=BUILD)),
                                     resolve=lambda *_: [])
        pack_into("<II", self.buf, 0, 0x15B09CC, 0x15B0ADC)
        pack_into("<hh", self.buf, 14, 80, 200)
        pack_into("<I", self.buf, 44, 0x10140)
        pack_into("<I", self.buf, 52, 0x15B06E4)
        pack_into("<I", self.buf, 320, 0x1510144)
        self.buf[348:388] = bytes([50])*40

    def read(self, addr, size):
        if addr == SLOT:
            return (65536).to_bytes(4, "little")
        return self.buf[addr-65536:addr-65536+size]

    def test_unindexed(self):
        g = global_staff(self, self.index)
        self.assertEqual((DEFAULT, g["factor"], g["skill"], g["staff_id"]), (80, 80, 10, None))
        self.buf[380] = 90
        self.assertEqual(global_staff(self, self.index)["factor"], 64)

    def test_bad_tags(self):
        for pos in (0, 4, 52, 320, 380):
            old = self.buf[pos]
            self.buf[pos] = 255
            with self.assertRaises(LoadError):
                global_staff(self, self.index)
            self.buf[pos] = old

    def test_bounds(self):
        for p in (0, 65537, 0xfffffffc):
            with self.assertRaises(LoadError):
                pointer(p, 68)

    def test_build(self):
        self.index.snapshot.build.name = "outra"
        with self.assertRaises(LoadError):
            global_staff(self, self.index)

    def test_secondary(self):
        from tools.medical_fallback import secondary, STYLE
        self.assertEqual(len(set(STYLE)), 13)
        self.assertNotIn(32, STYLE)
        for rep, ca, world in [(-1, 20, 20), (1049, 20, 20), (1050, 21, 20),
                               (4150, 83, 41), (9500, 180, 95), (32767, 180, 180)]:
            model = secondary(rep)
            self.assertEqual(model["reputations"], [ca, ca, world])
            self.assertEqual(model["pa"], ca)
        self.assertEqual(secondary(1000)["factor"], 95)

    def test_conflicts(self):
        from tools.medical_fallback import conflicts
        rows = [dict(best=None, club=1, factors=f) for f in ([1, 2], [2, 3], [3])]
        self.assertEqual(conflicts(rows[:2], "club"), [])
        self.assertEqual(conflicts(rows, "club"), [1])

    def test_context(self):
        from tools.medical_context import style, matches
        self.assertEqual(style(bytes([0, 255, 101, 7]+[50]*9)), (1, 1, 100, 7)+(50,)*9)
        g = dict(ca=20, pa=20, raw=50, reputations=[20]*3)
        self.assertTrue(matches(g, 1049))
        self.assertFalse(matches(g, 1050))
