import unittest
from struct import pack
from types import SimpleNamespace
from src.fm2008.injury_catalog import read_catalog, InjuryType
from src.fm2008.injury import BUILD, TYPE_TABLES
from src.fm2008.injury_history import history_link
from src.fm2008.loader import LoadError
from tools.injury_owners import annotate


class Memory(dict):
    def read(self, address, size):
        return self[address][:size]

    def put(self, address, value):
        self[address] = pack("<I", value)


class CatalogTest(unittest.TestCase):
    def test_split(self):
        m = Memory()
        for a, v in [(0x1b1ecf0, 0x20000), (0x20004, 0x30000), (0x30008, 2),
                     (0x20018, 1), (0x20014, 0x40000), (0x30004, 0x50000),
                     (0x40000, 0x60000), (0x50004, 0x70000)]:
            m.put(a, v)
        for i in range(2):
            m[0x60000+i*65536] = pack("<7I", *TYPE_TABLES, 40+i, i) + bytes(64)
        self.assertEqual(read_catalog(m, BUILD)[1].type_key, 41)
        m[0x70000] = bytes(92)
        with self.assertRaises(LoadError):
            read_catalog(m, BUILD)
        with self.assertRaises(LoadError):
            read_catalog({}, "outra")

    def test_link(self):
        m = Memory()
        e = SimpleNamespace(kind="jogador", ptr=0x20000, slot=0, id=25)
        s = SimpleNamespace(build=SimpleNamespace(name=BUILD), players_vector=0x10000)
        index = SimpleNamespace(snapshot=s, at=lambda *args: e)
        for a, v in [(0x10000, e.ptr), (e.ptr, 0x15ab414), (e.ptr+236, 0x15ab12c),
                     (e.ptr+256, 25), (e.ptr+48, 0x30000), (0x3000c, 0x15e9848),
                     (0x30018, 0x15e9884), (0x30000, 0x40000), (0x40018, 0), (0x40020, 42)]:
            m.put(a, v)
        self.assertEqual(history_link(m, index, e), (0, 42, "com_chave"))
        m.put(0x30000, 0)
        self.assertEqual(history_link(m, index, e)[2], "sem_auxiliar")
        m.put(e.ptr+256, 26)
        with self.assertRaises(LoadError):
            history_link(m, index, e)

    def test_repeat(self):
        entries = [dict(catalog_index=k, start=f"2007-01-0{i}", projected_end=f"2007-01-0{i+1}")
                   for i, k in [(1, 2), (3, 4), (6, 2)]]
        out = annotate([dict(key=1, player_id=25, entries=entries)], {2: InjuryType(2, 3, ("A",))})
        self.assertEqual(out["missing_labels"], [4])
        self.assertEqual(out["repeated_types"][0]["gap"], 4)
        self.assertEqual(out["repeated_types"][0]["intervening"], 1)
