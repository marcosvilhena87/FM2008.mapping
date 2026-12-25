"""Comparações com os controles e layouts da referência."""

import csv
from contextlib import nullcontext, redirect_stdout, redirect_stderr
from pathlib import Path
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import Player, PlayerAttributes
from src.fm2008.entities import build_index
from src.fm2008.player_attributes import GROUPS, PROFILES, color
from src.fm2008.__main__ import main


class AttributesTests(TestCase):
    def setUp(self):
        self.a = PlayerAttributes(bytes(range(53, 108)))

    def test_reference(self):
        path = Path(__file__).resolve().parents[1] / "docs/indices/atributos.csv"
        with path.open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        groups = {
            "grpBoxPlayerTecAtt": "tecnicos",
            "grpBoxPlayerMentalAtt": "mentais",
            "grpBoxPlayerFisAtt": "fisicos",
            "grpBoxGKAtt": "goleiro",
        }
        self.assertEqual(len(rows), 54)
        self.assertEqual(set(self.a), {r["atributo"] for r in rows})
        self.assertEqual(sum(map(len, GROUPS.values())), 54)
        for row in rows:
            key = row["atributo"]
            self.assertIn(key, GROUPS[groups[row["grupo"]]])
            self.assertEqual(row["controle"], "txtPlayer" + key)
            self.assertEqual(int(row["leitura"]) + 1, int(row["escrita"]))
        for case in CASES:
            mem = PlayerMatch(case)
            index = build_index(mem, mem.snapshot())
            for id_ in (11, 14):
                with self.subTest(build=case[1], id=id_):
                    player = Player.from_id(mem, index, id_)
                    attrs = player.attributes
                    self.assertIsInstance(attrs, PlayerAttributes)
                    self.assertEqual(
                        dict(attrs), {r["atributo"]: int(r[player.build]) for r in rows}
                    )
                    self.assertEqual(attrs.display(100), attrs)
                    self.assertEqual(
                        attrs.display(20), {k: v // 5 for k, v in attrs.items()}
                    )
                    self.assertEqual(len(player.positions), 25)
                    self.assertIsNone(
                        Player.from_id(mem, index, id_, detailed=False).attributes
                    )

    def test_all_byte_values(self):
        for n in range(256):
            a = PlayerAttributes(bytes([n]) * 55)
            self.assertEqual(a.display(20)["Pace"], n // 5)
            self.assertEqual(a.display(100)["Pace"], n)
            self.assertEqual(a["Pace"], n)

    def test_profiles(self):
        expected = {
            "legend": (20, 200, 200, 1),
            "world-class": (16, 160, 190, 2),
            "international": (14, 140, 170, 3),
            "pro": (12, 120, 150, 4),
            "average": (10, 100, 130, 4),
            "poor": (5, 50, 100, None),
            "very-poor": (1, 1, 50, None),
        }
        self.assertEqual(set(PROFILES), set(expected))
        for name, (level, ca, pa, injury) in expected.items():
            for scale in (20, 100):
                with self.subTest(name=name, scale=scale):
                    preview = self.a.profile(name, scale)
                    self.assertEqual((PROFILES[name].ca, PROFILES[name].pa), (ca, pa))
                    for k, v in preview.items():
                        target = (
                            injury * (100 // scale)
                            if k == "InjuryProne" and injury
                            else level * 5
                        )
                        self.assertEqual(v, target)
                    self.assertEqual(preview.block[17], 70)
        self.assertEqual(self.a.block, bytes(range(53, 108)))

    def test_steps(self):
        for scale in (20, 100):
            for step in (-1, 1):
                for n in (0, 1, 4, 5, 49, 50, 99, 100, 255):
                    a = PlayerAttributes(bytes([n]) * 55)
                    b = a.adjust(step, scale)
                    v = max(1, min(scale, n // (100 // scale) + step))
                    self.assertEqual(set(b.display(scale).values()), {v})
                    self.assertEqual(b.block[17], n)

    def test_isolation(self):
        for k in self.a:
            b = self.a.with_values({k: 1})
            self.assertEqual([x for x in self.a if b[x] != self.a[x]], [k])
            self.assertEqual(b[k], 5)
            self.assertEqual(b.block[17], 70)
        with self.assertRaises(TypeError):
            self.a.display()["Pace"] = 10
        with self.assertRaises(KeyError):
            self.a.with_values({"PID": 1})
        with self.assertRaises(ValueError):
            self.a.adjust(2)
        with self.assertRaises(ValueError):
            self.a.display(50)
        with self.assertRaises(ValueError):
            PlayerAttributes(bytes(54))

    def test_colors(self):
        for scale in (20, 100):
            for n, c in enumerate(("DarkGray", "Gray", "DarkBlue", "Blue"), 1):
                self.assertEqual(color(n * scale // 4, scale), c)
                self.assertEqual(color((n - 1) * scale // 4 + 1, scale), c)

    def test_cli(self):
        mem = PlayerMatch()
        for opts, expected in [
            ([], "Crossing=10"),
            (["--escala", "100"], "Crossing=53"),
            (["--ajuste", "+1"], "Crossing=11"),
            (["--perfil", "legend"], "CA alvo 200"),
        ]:
            out = StringIO()
            with patch(
                "src.fm2008.__main__.game",
                return_value=nullcontext((mem, mem.version, mem.private)),
            ), redirect_stdout(out):
                main(["--player", "11"] + opts)
            self.assertIn(expected, out.getvalue())
            self.assertIn("CA 150", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["--player", "11", "--resumido", "--perfil", "legend"])
