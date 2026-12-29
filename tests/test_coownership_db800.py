import unittest
from datetime import date
from struct import pack
from tools.coownership_db800 import classify, locate


class DatabaseTest(unittest.TestCase):
    def test_source(self):
        for n in (1, 2):
            record = (bytes(23) + bytes([n-1, 0, 100]) +
                      pack("<iBiiHH", 77, 0, 806, 0, 0, 1900) +
                      bytes(11) + pack("<HH", 181, 2007) + bytes(7))
            p = bytes([n]) + record*n + bytes(44) + pack("<ii", 77, 829394)
            self.assertEqual(len(locate(p, 829394)[2]), n)
            self.assertFalse(locate(p, 999)[2])
            self.assertRaises(ValueError, locate, p+p, 829394)

    def test_evidence(self):
        r = date(2009, 6, 30)
        f = date(2010, 6, 29)
        for end, label in [(None, "sem_correspondencia"), ("1900-01-01", "padrao"),
                           ("2009-06-30", "ajuste_compativel"), ("2010-06-30", "divergente"),
                           ("2010-06-29", "preservacao_compativel")]:
            self.assertEqual(classify(end, r, f), label)

    def test_versions(self):
        from types import SimpleNamespace
        from tools.coownership_db800 import version_of, FILES, FILES802
        for version, files in [(0x475, FILES), (0x477, FILES802)]:
            sizes = {k+"_db.dat": v[0] for k,v in files.items()}
            z = SimpleNamespace(namelist=lambda:list(sizes),
                                getinfo=lambda name:SimpleNamespace(file_size=sizes[name]))
            self.assertEqual(version_of(z), version)
            sizes["people_db.dat"] = 0
            self.assertRaises(ValueError, version_of, z)
