import unittest

from src.fm2008.injury_modifiers import native_factor, native_skill, initial_days
from tools.injury_modifiers import live
from tools.injury_selection import duration


class ModifierTests(unittest.TestCase):
    def test_factor_domain(self):
        for ca in range(201):
            for physio in range(1, 21):
                expected = 100 - max(1, min(99, (ca // 2 * physio) // 20))
                self.assertEqual(native_factor(ca, physio), expected)
        self.assertEqual(native_factor(0xffff, 20), 99)
        self.assertEqual(native_factor(200, 0xff), 99)
        self.assertEqual(native_factor(256, 20), 99)

    def test_rounding(self):
        self.assertEqual([native_skill(x) for x in (0, 7, 8, 72, 73, 100)],
                         [1, 1, 2, 14, 15, 20])

    def test_physical(self):
        def draw(n):
            return n - 1
        self.assertEqual(initial_days(10, 25, 27, 5, 16, draw), 10)
        self.assertEqual(initial_days(10, 25, 28, 5, 16, draw), 15)
        self.assertEqual(initial_days(11, 25, 31, 16, 9, draw), 23)
        self.assertEqual(initial_days(11, 25, 30, 16, 10, draw), 17)

    def test_hybrid(self):
        import test_hybrid_link as fixture
        f = fixture.HybridTests()
        f.setUp()
        m = f.m
        m.write(0x191530c, "hh", 63, 2007)
        m.write(fixture.BASE+240, "5h", 6000, 5100, 3000, 101, 140)
        m.write(0xc0000+60, "B", 58)
        m.put(fixture.BASE+48, 0x160000)
        m.put(0x16000c, 0x015e9848, 0, 0, 0x015e9884, 0, 0)
        m.write(0x160014, "B", 0)
        m.write(0x160020, "B", 0)
        m.put(fixture.BASE+204, 0x170000)
        m.write(0x170000+28, "80x")
        m.write(0x170000+41, "B", 17)
        before = m.data.copy()
        result = live(m, f.capture(), [14], [14])
        self.assertEqual(result["players"][14]["central"], 17)
        c = result["staff"][14]
        self.assertEqual((c["ca"], c["physio_native"], c["physio_editor"]), (101, 12, 11))
        self.assertEqual(duration(21, 10, c["factor"], 1), (23, 28))
        self.assertEqual(m.data, before)

    def test_staff_maximum(self):
        from src.fm2008.injury_modifiers import initial_extra
        self.assertEqual(initial_extra(40, [], None), 40)
        self.assertEqual(initial_extra(40, [12, 2], lambda n: 0), 22)
        self.assertEqual(initial_extra(40, [2, 12], lambda n: n-1), 14)
