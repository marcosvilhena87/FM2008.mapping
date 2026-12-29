"""Do carregamento à consulta em quatro partidas artificiais."""

import io
from contextlib import redirect_stdout, nullcontext
from struct import pack
import unittest
from unittest.mock import patch

from test_loader import Fixture, CASES
from src.fm2008.loader import load, LoadError
from src.fm2008.entities import build_index, current_entity, read_text
from src.fm2008.search import Selection
from src.fm2008.__main__ import main

TYPES = {
    44497: (22478172, 22606716, 0x023DD7CC),
    48774: (22638220, 22767268, 0x019043DC),
    52395: (22715916, 22848852, 0x0191C57C),
    52512: (22715916, 22848868, 0x0191C57C),
}


class Match(Fixture):
    def __init__(self, case=CASES[-1]):
        super().__init__(case)
        self.next_name = 0x80000
        club, nation, self.screen = TYPES[self.private]
        self.put(self.screen, 0x50000 + 236)
        self.put(self.player_addr + 4, 3)
        self.put(0x30000, 0x50000, 0x51000, 0)
        # Tags de jogador observados nos inicializadores 754–756.
        player_tag = {44497: 22427308, 48774: 22585628,
                      52395: 22721556, 52512: 22721556}[self.private]
        self.put(0x50000, player_tag)
        self.put(0x51000, player_tag)
        for i, p in enumerate(
            [0x50000 + 236, 0x51000 + 236, 0x40000, 0x42000, 0x43000]
        ):
            self.put(p + 20, 11 + i)
            self.put(
                p + 44,
                self.name("João" if i < 2 else "Ana"),
                self.name("da Silva"),
                self.name("Jota") if i == 0 else 0,
            )
            self.put(p + 80, 0x60000)
        self.put(0x20008, 4)
        self.put(0x31000, 0x53000, 0x55000, 0x56000, 0)
        for i, p in enumerate([0x53000, 0x55000, 0x56000]):
            self.put(p, club if i < 2 else nation)
            self.put(p + 20, 501 + i)
            self.put(p + 56, 0x61000 if i < 2 else 0x60000)
            self.put(p + 84, 0x54000 if i < 2 else 0)
        self.put(0x61000 + 20, 77)
        self.put(0x61000 + 40, self.name("Clube de Futebol do Norte", False))
        self.put(0x61000 + 56, self.name("CFN", False))
        self.put(0x61000 + 220, 0x60000)
        self.put(0x21008, 2)
        self.put(0x32000, 0x54000, 0)
        self.put(0x54000 + 20, 11)
        self.put(0x54000 + 60, self.name("Liga A", False))
        self.put(0x60000 + 20, 11)
        self.put(0x60000 + 40, self.name("Brasil", False))
        self.put(0x62000 + 20, 17)
        self.put(0x62000 + 40, self.name("Chile", False))
        marker = case[3] + 4780
        self.zone += pack("<II", marker, 0x24000)
        self.put(0x24000, marker + 864, 0x34000, 3)
        self.put(0x34000, 0x60000, 0x62000, 0)

    def name(self, text, person=True):
        addr = self.next_name
        self.next_name += 0x100
        self.put(addr + 36, addr + 64)
        self.put(addr + 72, addr + 128)
        data = text.encode("utf-16-le").ljust(96, b"\0")
        for i in range(0, 96, 4):
            self.records[addr + 128 + i] = data[i : i + 4]
        return addr if person else addr + 64

    def snapshot(self):
        return load(self, self.version, self.private, include_nations=True)


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.mem = Match()
        self.snapshot = self.mem.snapshot()
        self.index = build_index(self.mem, self.snapshot)

    def test_builds_and_current(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = Match(case)
                snapshot = mem.snapshot()
                idx = build_index(mem, snapshot)
                self.assertFalse(idx.issues)
                self.assertEqual(len(idx.entities), 12)
                self.assertEqual(
                    [idx.at("comissao", i).role for i in (1, 3, 4)],
                    ["tecnico", "jogador-tecnico", "treinador-humano"],
                )
                for p, kind, id_ in [
                    (0x50000 + 236, "jogador", 11),
                    (0x53000, "clube", 77),
                    (0x56000, "nacao", 11),
                    (0x62000, "nacao", 17),
                    (0x54000, "liga", 11),
                    (0x42000, "comissao", 14),
                ]:
                    mem.put(mem.screen, p)
                    e = current_entity(mem, snapshot, idx)
                    self.assertEqual((e.kind, e.id), (kind, id_))
                mem.put(mem.screen, 0)
                self.assertIsNone(current_entity(mem, snapshot, idx))

    def test_prefix_and_homonyms(self):
        for q in ["JOÃ", "Joa\u0303o", "jo DA si", " João   da Silva "]:
            self.assertEqual([e.id for e in self.index.search(q)], [11, 12])
        self.assertEqual(len(self.index.search("da s", field="last")), 5)
        self.assertEqual(self.index.search("jot", field="common")[0].id, 11)
        for q in ["", "  ", "Joao", "Jo.*", "inexistente", "[", "999"]:
            self.assertEqual(self.index.search(q), ())

    def test_context_and_identity(self):
        idx = self.index
        self.assertEqual([e.kind for e in idx.search(11)], ["jogador"])
        self.assertEqual(idx.search("11", "nacao")[0].name, "Brasil")
        self.assertEqual(idx.search(11, "liga")[0].name, "Liga A")
        self.assertEqual(idx.search("Brasil"), ())
        self.assertEqual(idx.search(77), ())
        self.assertEqual(idx.search(77, "clube"), idx.search(502))
        self.assertEqual(len(idx.search("cfn")), 1)
        self.assertEqual(len(idx.search("cfn", "equipe")), 2)
        club = idx.search(501)[0]
        self.assertEqual(club.name, "Clube de Futebol do Norte")
        self.assertEqual(idx.resolve(club.nation)[0].name, "Brasil")
        self.assertEqual(idx.resolve(idx.teams(club.ptr)[1].league)[0].name, "Liga A")
        self.assertIsNone(idx.at("jogador", 2))

    def test_selection(self):
        s = Selection(self.index)
        s.search("jo")
        s.choose(1)
        self.assertEqual(s.confirm().id, 12)
        self.assertFalse(s.results)
        s.search("chi", "nacao")
        s.choose(0)
        s.cancel()
        with self.assertRaises(ValueError):
            s.confirm()
        with self.assertRaises(IndexError):
            s.choose(-1)

    def test_optional_nations(self):
        self.mem.zone = self.mem.zone[:-8]
        idx = build_index(self.mem, self.mem.snapshot())
        self.assertEqual(idx.search("bra", "nacao")[0].id, 11)
        self.assertFalse(idx.search("chi", "nacao"))

    def test_partial_data(self):
        self.mem.put(0x50000 + 280, 0xDEAD0000)
        idx = build_index(self.mem, self.snapshot)
        self.assertEqual(len(idx.issues), 1)
        self.assertEqual([e.id for e in idx.search("Jo")], [12])
        self.assertEqual(len(self.index.search("jo")), 2)

    def test_wrong_index(self):
        with self.assertRaisesRegex(LoadError, "outra captura"):
            current_entity(self.mem, self.mem.snapshot(), self.index)

    def test_stale(self):
        self.mem.put(0x21008, 7)
        with self.assertRaises(LoadError):
            current_entity(self.mem, self.snapshot, self.index)
        with self.assertRaises(LoadError):
            build_index(self.mem, self.snapshot)

    def test_unterminated(self):
        for i in range(0, 1024, 4):
            self.mem.records[0x90000 + i] = b"abcd"
        with self.assertRaises(LoadError):
            read_text(self.mem, 0x90000)

    def test_cli(self):
        out = io.StringIO()
        with patch(
            "src.fm2008.__main__.game",
            return_value=nullcontext((self.mem, self.mem.version, self.mem.private)),
        ), redirect_stdout(out):
            main(["--buscar", "Jota", "--buscar", "502", "--atual"])
        self.assertIn("João da Silva", out.getvalue())
        self.assertIn("Clube de Futebol do Norte", out.getvalue())
