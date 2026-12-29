from contextlib import nullcontext, redirect_stdout
from io import StringIO
from unittest.mock import patch

from test_nation import NationFixture, BR, SENIOR, CASES
from src.fm2008 import NationFifaSnapshot
from src.fm2008.__main__ import main
from struct import pack
from types import SimpleNamespace as NS
from unittest import TestCase

from src.fm2008.loader import LoadError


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

    def test_full_ring_order(self):
        values = [1, 2, 3, 2] * 6
        for i, rank in enumerate(values):
            self.data[80000+2*i] = pack("<H", rank)
        for start in range(24):
            for count in range(25):
                self.data[self.p+376] = pack("<HHIIB3xB", 2, 0, 0x152488c, 80000, count, start)
                row = NationFifaSnapshot.from_id(self.mem, self.index, 42, full_history=True)
                self.assertEqual(row.history, tuple((values[start:] + values[:start])[:count]))

    def test_guards(self):
        for count, start, ptr in [(25, 0, 80000), (1, 24, 80000), (1, 0, 0)]:
            self.data[self.p+376] = pack("<HHIIB3xB", 2, 0, 0x152488c, ptr, count, start)
            self.assertRaises(LoadError, self.fetch)
        self.data[self.p+248] = bytes(1)
        self.assertIsNone(self.fetch())
        self.snap.build.name = "unknown"
        self.assertRaises(LoadError, self.fetch)



class FifaIntegrationTests(NationFixture, TestCase):
    def setUp(self):
        self.prepare(CASES[2])
        self.m.put(BR+200, 1)
        self.m.write(BR+376, "HHIIB3xB", 1, 0, 0x152488c, 0xf0000, 2, 23)
        self.m.write(0xf0000+46, "H", 1)
        self.m.write(0xf0000, "H", 2)

    def test_country_team_and_cli(self):
        row = NationFifaSnapshot.from_id(self.m, self.index, 11, full_history=True)
        self.assertEqual((row.history, row.previous_rank, row.variation), ((1, 2), 2, 1))
        self.assertEqual(row, NationFifaSnapshot.from_team_id(
            self.m, self.index, 503, full_history=True))
        for flag, key in (("--nacao", "11"), ("--selecao", "503")):
            out = StringIO()
            with patch("src.fm2008.__main__.game", return_value=nullcontext(
                    (self.m, self.m.version, self.m.private))), redirect_stdout(out):
                main([flag, key, "--historico-fifa"])
            self.assertIn("posição 1 | pontos 0 | variação +1", out.getvalue())
            self.assertIn("antigo para o recente) | 1, 2", out.getvalue())

    def test_build_gate(self):
        for case in CASES:
            if case[1] != 52395:
                self.prepare(case)
                self.assertRaises(LoadError, NationFifaSnapshot.from_id, self.m, self.index, 11)
                self.assertRaises(LoadError, NationFifaSnapshot.from_team_id, self.m, self.index, 503)

    def test_changed_owner_and_club(self):
        self.m.put(SENIOR+56, 0)
        for key in (503, 501):
            self.assertRaises(LoadError, NationFifaSnapshot.from_team_id, self.m, self.index, key)

    def test_history_changed_during_read(self):
        original = self.m.read
        def mutate(addr, size):
            data = original(addr, size)
            if addr == 0xf0000:
                self.m.write(addr, "H", 1)
            return data
        with patch.object(self.m, "read", mutate), self.assertRaises(LoadError):
            NationFifaSnapshot.from_id(self.m, self.index, 11, full_history=True)

    def test_invalid_old_entry_and_empty(self):
        self.m.write(0xf0000+46, "H", 0)
        self.assertRaises(LoadError, NationFifaSnapshot.from_id, self.m, self.index, 11, full_history=True)
        self.assertIsNone(NationFifaSnapshot.from_id(self.m, self.index, 11).history)
        self.m.write(BR+388, "B", 0)
        row = NationFifaSnapshot.from_id(self.m, self.index, 11, full_history=True)
        self.assertEqual(row.history, ())
        self.assertIsNone(row.variation)
