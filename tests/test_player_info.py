"""Validação de PlayerInfo independente da ordem dos campos do leitor."""

import csv
from contextlib import nullcontext, redirect_stdout
from dataclasses import asdict, replace
from datetime import date
from io import StringIO
from pathlib import Path
from struct import pack_into
from unittest import TestCase
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import Player, PlayerInfo
from src.fm2008.player import PlayerInfo as LegacyInfo
from src.fm2008.entities import build_index
from src.fm2008.loader import BUILDS, LoadError
from src.fm2008.player_info import convert, decode_date, encode_date, Prices
from src.fm2008.__main__ import main


class Buffer:
    def __init__(self):
        self.raw = bytearray(1024)

    def read(self, address, size):
        offset = address - 0x10000
        return self.raw[offset : offset + size]


class InfoTests(TestCase):
    def setUp(self):
        self.info = PlayerInfo.read(PlayerMatch(), 0x50000, False)

    def test_all_fields_against_reference(self):
        self.assertIs(PlayerInfo, LegacyInfo)
        path = Path(__file__).resolve().parents[1] / "docs/indices/player.csv"
        with path.open(encoding="utf8", newline="") as file:
            rows = {row["campo"]: row for row in csv.DictReader(file)}
        # Python, Players, Persons, formato little-endian
        spec = """fitness Fitness Fitness h
match_experience MatchExer MatchExer h
jadedness Jadeness Jadeness h
home_rep HomeRep CoachHomeRep h
current_rep CurRep CoachCurRep h
world_rep WorldRep CoachWorldRep h
ca Ca CoachCA h
pa Pa CoachPA h
weight Peso Peso h
height Altura Altura h
value Value Value i
asking_price AskValue AskValue i
morale Morale Morale B
preferred_moves PrefMoves PrefMoves Q
birth_day DiaMesNasc DiaMesNasc h
birth_year AnoNasc AnoNasc h
caps IntCaps IntCaps B
youth_caps SubCaps SubCaps B
goals IntGoals IntGoals B
youth_goals SubGoals SubGoals B"""
        for build in BUILDS.values():
            for hybrid in (False, True):
                with self.subTest(build=build.name, hybrid=hybrid):
                    mem = Buffer()
                    expected = {}
                    for i, line in enumerate(spec.splitlines()):
                        key, normal, dual, fmt = line.split()
                        field = (
                            "Persons.OffsetPlayer" + dual
                            if hybrid
                            else "Players.Offset" + normal
                        )
                        pos = int(rows[field][build.name])
                        value = {"B": 180, "h": -500, "i": -500000, "Q": 2**63}[fmt] + i
                        pack_into("<" + fmt, mem.raw, 512 + pos, value)
                        expected[key] = value
                    self.assertEqual(
                        asdict(PlayerInfo.read(mem, 0x10200, hybrid)), expected
                    )

    def test_calendar(self):
        for d in [
            date(1900, 3, 1),
            date(2000, 2, 29),
            date(2008, 12, 31),
            date(2009, 1, 1),
        ]:
            self.assertEqual(decode_date(*encode_date(d)), d)
        self.assertEqual(encode_date(date(2008, 2, 29)), (2008, 59))
        for pair in [(0, 0), (2007, 365), (2008, 366), (2008, -1), (10000, 0)]:
            self.assertIsNone(decode_date(*pair))

    def test_age(self):
        info = replace(self.info, birth_year=2000, birth_day=0)
        self.assertEqual(info.age_on(date(2000, 12, 31)), 1)
        self.assertEqual(info.age_on(date(2000, 12, 31), civil=True), 0)
        self.assertEqual(info.age_on(date(2001, 1, 1), civil=True), 1)
        self.assertIsNone(info.age_on(date(1999, 12, 31)))
        self.assertIsNone(info.age_on(None))
        leap = replace(info, birth_day=59)
        self.assertEqual(leap.age_on(date(2001, 2, 28), civil=True), 0)
        self.assertEqual(leap.age_on(date(2001, 3, 1), civil=True), 1)

    def test_clock(self):
        for case, address in zip(
            CASES, (0x023D6564, 0x018FD16C, 0x0191530C, 0x0191530C)
        ):
            mem = PlayerMatch(case)
            idx = build_index(mem, mem.snapshot())
            mem.write(address, "hh", 59, 2008)
            for player_id in (11, 14):
                p = Player.from_id(mem, idx, player_id, detailed=False)
                self.assertEqual(p.game_date, date(2008, 2, 29))
                self.assertEqual(p.age, 22)
            mem.write(address, "hh", 365, 2007)
            self.assertIsNone(Player.from_id(mem, idx, 11).age)

    def test_clock_change(self):
        mem = PlayerMatch()
        idx = build_index(mem, mem.snapshot())
        with patch(
            "src.fm2008.player.read_game_date",
            side_effect=[date(2008, 1, 1), date(2008, 1, 2)],
        ):
            with self.assertRaisesRegex(LoadError, "data da partida"):
                Player.from_id(mem, idx, 11)

    def test_rates(self):
        self.assertEqual(self.info.prices("EUR"), Prices("EUR", 29000, 43500))
        self.assertEqual(self.info.prices("USD"), Prices("USD", 38600, 57900))
        for c in ("EUR", "USD", "GBP"):
            for x in (-150, -10, 0, 10, 30, 50, 150, 100000):
                self.assertEqual(convert(convert(x, c), c, to_pounds=True), x)
        self.assertEqual(convert(10, "EUR"), 14)
        self.assertEqual(convert(30, "EUR"), 44)
        self.assertEqual(convert(50, "USD"), 96)
        self.assertEqual(convert(-50, "USD"), -96)
        with self.assertRaises(ValueError):
            convert(1, "BRL")
        with self.assertRaises(OverflowError):
            convert(2**31 - 1, "USD")

    def test_raw_values(self):
        self.assertEqual(self.info.outside_ui_ranges, ("pa", "morale"))
        self.assertEqual(self.info.pa, -9)
        info = replace(
            self.info,
            morale=0,
            pa=200,
            fitness=10000,
            jadedness=-1000,
            preferred_moves=(1 << 63) | (1 << 47) | 1,
        )
        self.assertEqual(info.outside_ui_ranges, ("morale",))
        self.assertEqual(info.move_keys, ("4000", "4047"))
        self.assertTrue(info.preferred_moves >> 63)

    def test_cli(self):
        mem = PlayerMatch()
        mem.write(0x0191530C, "hh", 59, 2008)
        out = StringIO()
        with patch(
            "src.fm2008.__main__.game",
            return_value=nullcontext((mem, mem.version, mem.private)),
        ), redirect_stdout(out):
            main(["--player", "14", "--moeda", "eur", "--resumido"])
        self.assertIn("Idade FMRTE 22", out.getvalue())
        self.assertIn("Preço pedido EUR 43500", out.getvalue())
