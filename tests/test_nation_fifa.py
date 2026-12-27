from struct import pack
from types import SimpleNamespace as NS
from unittest import TestCase

from src.fm2008.nation import NationFifaSnapshot, LoadError


class NationFifaTests(TestCase):
    def setUp(self):
        p = self.p = 65536
        self.snap = NS(nations=[p, 0, 0], nations_vector=70000,
                       build=NS(name="v8_0_2v1"), validate=lambda m: None)
        self.index = NS(snapshot=self.snap, search=lambda i, k: [NS(ptr=p, slot=0)])
        self.data = {70000: pack("<I", p), p+20: pack("<I", 42),
                     p+200: pack("<I", 1), p+248: b"\x01"}
        self.mem = NS(read=lambda a, s: self.data[a])

    def fetch(self):
        return NationFifaSnapshot.from_id(self.mem, self.index, 42)

    def test_ring(self):
        for count in range(25):
            for start in range(24):
                self.data[self.p+376] = pack("<HHIIB3xB", 2, 0, 0x152488c, 80000, count, start)
                self.data[80000+2*((start+count-1) % 24)] = pack("<H", 1)
                row = self.fetch()
                self.assertEqual(row.variation, -1 if count else None)
                self.assertEqual(row.points, 0)
                if count:
                    del self.data[80000+2*((start+count-1) % 24)]

    def test_guards(self):
        for count, start, ptr in [(25, 0, 80000), (1, 24, 80000), (1, 0, 0)]:
            self.data[self.p+376] = pack("<HHIIB3xB", 2, 0, 0x152488c, ptr, count, start)
            self.assertRaises(LoadError, self.fetch)
        self.data[self.p+248] = bytes(1)
        self.assertIsNone(self.fetch())
        self.snap.build.name = "unknown"
        self.assertRaises(LoadError, self.fetch)
