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
