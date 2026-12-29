"""Ramos do RID 747, exercitados desde a carga e a pesquisa."""

from dataclasses import FrozenInstanceError
from contextlib import nullcontext, redirect_stdout
from io import StringIO
import csv
from pathlib import Path
from struct import pack
from unittest import TestCase
from unittest.mock import patch

from test_search import Match, CASES
from src.fm2008 import Player
from src.fm2008.__main__ import main
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError, BUILDS
from src.fm2008.player import LAYOUTS, PERSONALITY, POSITIONS, ATTRIBUTES


class PlayerMatch(Match):
    def __init__(self, case=CASES[-1]):
        super().__init__(case)
        tags = {
            44497: (22427308, 22720400, 22720460),
            48774: (22585628, 22880960, 22881020),
            52395: (22721556, 22976600, 22976660),
            52512: (22721556, 22976600, 22976660),
        }
        normal, injury, ban = tags[self.private]
        self.data = {}
        self.put(0x50000, normal)
        self.put(0x51000, normal)
        self.put(0x50000 + 48, 0xA0000)
        self.put(0xA0000 + 12, injury)
        self.put(0xA0000 + 24, ban)
        self.write(0xA0000 + 20, "B", 2)
        self.write(0xA0000 + 32, "B", 0)
        surname = int.from_bytes(self.records[0x42000 + 48], "little")
        self.put(surname + 12, 0)
        self.put(surname + 24, 0)
        for hybrid in [False, True]:
            p = 0x42000 if hybrid else 0x50000
            first = p - 284 if hybrid else p + 8
            self.write(
                first, "8h", 9700, 8210, 17, 222, 333, 444, 161 if hybrid else 150, -9
            )
            self.write(p - 264 if hybrid else p + 28, "hh", 76, 181)
            self.write(p - 256 if hybrid else p + 36, "ii", 20000, 30000)
            self.write(p - 220 if hybrid else p + 72, "B", 89)
            self.write(p - 84 if hybrid else p + 208, "Q", 1 << 47)
            self.write(p + 72 if hybrid else p + 308, "hh", 120, 1985)
            self.write(p + 91 if hybrid else p + 327, "BBBB", 22, 10, 3, 1)
            pos = (
                (-92 if hybrid else 200)
                if self.private == 44497
                else (-88 if hybrid else 204)
            )
            self.put(p + pos, 0xB0000)
            self.put(p + 204 if hybrid else p + 440, 0xB1000)
            self.put(p + 208 if hybrid else p + 444, 0xB2000)
            self.put(p + 160 if hybrid else p + 396, 0xB3000)
        self.write(0x42000 - 44, "5h", 1111, 2222, 3333, 97, -7)
        self.put(0x42000 - 16, 0xC0000)
        self.write(0xC0000 + 28, "40B", *range(1, 41))
        self.write(0xB0000 + 28, "80B", *range(28, 108))
        self.write(0xB1000 + 28, "8B", *range(1, 9))
        self.put(0xB2000 + 4, 0xB4000, 2)
        self.write(0xB4000, "IBxBBIBxBB", 0x60000, 1, 3, 80, 0x61000, 2, 4, 90)
        if self.private == 52395:
            self.put(0x50000+392, 0x159cc44, 0xB3000, 2)
            self.put(0x51000+392, 0x159cc44, 0, 0)
        self.put(0xB3000, 0xB5000, 0xB6000)
        for p in [0xB5000, 0xB6000]:
            self.put(p + 4, 0x50000, 0x61000)
            self.write(p + 16, "i", 777)
            self.write(p + 24, "hh", 120, 2007)
            self.write(p + 32, "hh", 130, 2010)
        self.put(0xB6000, 22335388)
        self.write(0xB6000 + 56, "i", 50000)
        for n, value in [(37, 1), (39, 2), (48, 90), (49, 10)]:
            self.write(0xB5000 + n, "B", value)
        self.write(0xB5000 + 40, "Q", 1 << 63)
        self.write(0xB5000 + 72, "iii", 101, 202, 303)

    def write(self, address, fmt, *values):
        self.data.update(enumerate(pack("<" + fmt, *values), address))

    def read(self, addr, size):
        if addr in self.data:
            return bytes(self.data[i] for i in range(addr, addr + size))
        return super().read(addr, size)


class PlayerTests(TestCase):
    def setUp(self):
        self.mem = PlayerMatch()
        self.idx = build_index(self.mem, self.mem.snapshot())

    def test_profiles(self):
        with (Path(__file__).resolve().parents[1] / "docs/indices/player.csv").open(
            encoding="utf8", newline=""
        ) as f:
            rows = {r["campo"]: r for r in csv.DictReader(f)}
        self.assertEqual(len(rows), 154)
        for build in BUILDS.values():

            def value(key):
                return int(rows[key][build.name])

            l = LAYOUTS[build.name]
            for key, n in [
                ("Player", l.player_tag),
                ("PlayerInjury", l.injury_tag),
                ("PlayerBan", l.suspension_tag),
                ("AttributesAndPositions", l.skills),
                ("StaffPlayerAttributesAndPositions", l.hybrid_skills),
            ]:
                self.assertEqual(value("Players.Offset" + key), n)
            self.assertEqual(value("Persons.OffsetPlayerStaff"), build.staff_types[1])
            for prefix, fields, start in [
                ("Offset", PERSONALITY, 28),
                ("Offsets", POSITIONS, 28),
                ("Offset", ATTRIBUTES, 53),
            ]:
                for n, key in enumerate(fields, start):
                    if key != "-":
                        self.assertEqual(value("Players." + prefix + key), n)

    def test_all_builds_and_roles(self):
        for case in CASES:
            m = PlayerMatch(case)
            idx = build_index(m, m.snapshot())
            for id_ in (11, 14):
                with self.subTest(build=m.private, id=id_):
                    p = Player.from_id(m, idx, id_)
                    self.assertEqual(p.identity.id, id_)
                    self.assertEqual(p.nation.name, "Brasil")
                    self.assertEqual(
                        (p.info.ca, p.info.pa), (150 if id_ == 11 else 161, -9)
                    )
                    self.assertEqual(p.info.preferred_moves, 1 << 47)
                    self.assertEqual(
                        (p.info.weight, p.info.height, p.info.birth_year),
                        (76, 181, 1985),
                    )
                    self.assertEqual(
                        (
                            p.info.caps,
                            p.info.youth_caps,
                            p.info.goals,
                            p.info.youth_goals,
                        ),
                        (22, 10, 3, 1),
                    )
                    self.assertEqual(
                        (len(p.positions), len(p.attributes), len(p.personality)),
                        (25, 54, 8),
                    )
                    self.assertEqual(
                        (
                            p.positions["PosGK"],
                            p.attributes["Anticipation"],
                            p.personality["Controversy"],
                        ),
                        (28, 71, 8),
                    )
                    self.assertEqual(p.contract.salary, 777)
                    self.assertEqual(p.contract.unhappy, 1 << 63)
                    self.assertEqual(p.contract.clean_sheet_bonus, 303)
                    self.assertEqual(len(p.relations), 2)
                    self.assertEqual(
                        idx.resolve(p.relations[1].reference)[0].kind, "clube"
                    )
                    if id_ == 11:
                        self.assertEqual(p.loan.agreed_price, 50000)
                        self.assertTrue(p.is_injured)
                        self.assertFalse(p.is_banned)
                    else:
                        self.assertIsNone(p.loan)
                        self.assertIsNone(p.is_injured)

    def test_summary(self):
        self.mem.put(0x50000 + 204, 1)
        p = Player.from_id(self.mem, self.idx, 11, detailed=False)
        self.assertIsNone(p.relations)
        self.assertIsNone(p.attributes)
        self.assertTrue(p.is_injured)
        with self.assertRaises(LoadError):
            Player.from_id(self.mem, self.idx, 11)

    def test_optional_and_unknown(self):
        for n in (48, 204, 396, 440, 444):
            self.mem.put(0x50000 + n, 0)
        p = Player.from_id(self.mem, self.idx, 11)
        self.assertEqual(p.relations, ())
        self.assertIsNone(p.loan)
        self.assertIsNone(p.contract)
        self.assertIsNone(p.personality)
        self.assertIsNone(p.is_injured)

    def test_invalid_tags(self):
        self.mem.put(0xB6000, 123)
        self.mem.put(0xA0000 + 12, 123)
        p = Player.from_id(self.mem, self.idx, 11)
        self.assertIsNone(p.loan)
        self.assertIsNone(p.is_injured)
        self.mem.put(0x50000, 123)
        with self.assertRaises(LoadError):
            Player.from_id(self.mem, self.idx, 11)

    def test_relation_limit(self):
        self.mem.put(0xB2000 + 8, 200)
        with self.assertRaisesRegex(LoadError, "relações"):
            Player.from_id(self.mem, self.idx, 11)

    def test_detached(self):
        p = Player.from_id(self.mem, self.idx, 11)
        with self.assertRaises(FrozenInstanceError):
            p.info.ca = 1
        with self.assertRaises(TypeError):
            p.positions["PosGK"] = 1
        self.mem.put(0x50000 + 256, 99)
        with self.assertRaises(LoadError):
            Player.read(self.mem, self.idx, p.identity)
        self.assertEqual(p.identity.id, 11)

    def test_replaced_slot(self):
        self.mem.put(0x30000, 0x51000)
        with self.assertRaisesRegex(LoadError, "posição"):
            Player.from_id(self.mem, self.idx, 11)

    def test_id_only(self):
        with self.assertRaises(LoadError):
            Player.from_id(self.mem, self.idx, "Jota")

    def test_status_and_info(self):
        self.mem.write(0xA0000 + 32, "B", 3)
        p = Player.from_id(self.mem, self.idx, 11)
        self.assertTrue(p.is_banned)
        self.assertEqual(
            (p.info.fitness, p.info.match_experience, p.info.jadedness, p.info.morale),
            (9700, 8210, 17, 89),
        )
        self.assertEqual(
            (p.info.home_rep, p.info.current_rep, p.info.world_rep), (222, 333, 444)
        )
        self.assertEqual((p.info.value, p.info.asking_price), (20000, 30000))

    def test_incompatible_entity(self):
        other = build_index(self.mem, self.mem.snapshot())
        for e in (
            other.at("jogador", 0),
            self.idx.at("comissao", 1),
            self.idx.at("clube", 0),
        ):
            with self.assertRaises(LoadError):
                Player.read(self.mem, self.idx, e)
        with self.assertRaises(LoadError):
            Player.from_id(self.mem, self.idx, 999)

    def test_ambiguous(self):
        self.mem.put(0x42000 + 20, 11)
        idx = build_index(self.mem, self.mem.snapshot())
        with self.assertRaisesRegex(LoadError, "ambíguo"):
            Player.from_id(self.mem, idx, 11)

    def test_cli(self):
        for mode in ([], ["--resumido"]):
            out = StringIO()
            with patch(
                "src.fm2008.__main__.game",
                return_value=nullcontext(
                    (self.mem, self.mem.version, self.mem.private)
                ),
            ), redirect_stdout(out):
                main(["--player", "11"] + mode)
            self.assertIn("CA 150", out.getvalue())
            self.assertEqual("Posições" in out.getvalue(), not mode)
