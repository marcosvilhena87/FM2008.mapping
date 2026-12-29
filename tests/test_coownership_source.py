import unittest
from struct import pack
from tools.coownership_source import decode_pair


def sample(v, order="<"):
    extra = bytes(4 if v < 0x46a else 0)
    header = bytes(12) + extra + bytes(10) + bytes([1, 1]) + bytes(5)
    header += bytes(2 if v < 0x469 else 0) + bytes([100])
    base = pack(order+"iBiiHH", 42, 0, 12, 0, 179, 2010)
    base += bytes(10 + (v >= 0x410)) + pack(order+"HH", 181, 2007) + bytes(7)
    return b"\x02" + b"".join(bytes([tag])+header+base for tag in (0, 5))


class SourceTest(unittest.TestCase):
    def test_versions(self):
        for v in (0x10e, 0x410, 0x468, 0x469, 0x46a):
            for order in ("<", ">"):
                pair = decode_pair(sample(v, order), v, order=order)
                self.assertEqual([c["kind"] for c in pair], [0, 5])
                for c in pair:
                    self.assertEqual(c["end"], "2010-06-29")
                    self.assertEqual(c["start"], "2007-07-01")
                    self.assertEqual(c["flag60"], 1)

    def test_invalid(self):
        b = sample(0x46a)
        for bad in (b[:-1], b+b"x", b[:1]+b"\x01"+b[2:], b[:25]+b"\xff"+b[26:],
                    b[:45]+b"\xff\xff"+b[47:]):
            self.assertRaises(ValueError, decode_pair, bad, 0x46a, order="<")
