"""Posições comparadas aos controles, atalhos e destinos do original."""

import csv
from contextlib import nullcontext, redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import Player, Positions
from src.fm2008.entities import build_index
from src.fm2008.positions import SHORTCUTS, GROUPS, validated
from src.fm2008.__main__ import main


def rows(table):
    path = Path(__file__).resolve().parents[1] / "docs/indices" / (table + ".csv")
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


class PositionsTests(TestCase):
    def setUp(self):
        self.base = Positions(bytes(range(1, 26)))

    def test_four_builds(self):
        fields = rows("posicoes")
        self.assertEqual(len(fields), 25)
        for case, save_key in zip(
            CASES, ("grava_800", "grava_801", "grava_802v1", "grava_802v2")
        ):
            mem = PlayerMatch(case)
            idx = build_index(mem, mem.snapshot())
            for id_ in (11, 14):
                with self.subTest(build=case[1], id=id_):
                    player = Player.from_id(mem, idx, id_)
                    pos = player.positions
                    self.assertIsInstance(pos, Positions)
                    self.assertEqual(
                        dict(pos), {r["posicao"]: int(r[player.build]) for r in fields}
                    )
                    after = pos.preview_original_save()
                    for row in fields:
                        self.assertEqual(
                            after.block[int(row[save_key]) - 28], pos[row["posicao"]]
                        )
                    self.assertEqual(after.preview_original_save(), pos)
                    self.assertEqual(len(player.attributes), 54)
                    self.assertEqual(player.attributes["Crossing"], 53)
                    self.assertIsNone(
                        Player.from_id(mem, idx, id_, detailed=False).positions
                    )

    def test_shortcuts(self):
        buttons = [r for r in rows("atalhos") if r["metodo"].startswith("btnPosition")]
        self.assertEqual(len(buttons), len(SHORTCUTS))
        fields = rows("posicoes")
        for button in buttons:
            code = button["metodo"][11:-6]
            with self.subTest(code=code):
                names = tuple(
                    v.removeprefix("txtPlayer") for v in button["alvos"].split()
                )
                self.assertEqual(SHORTCUTS[code], names)
                self.assertEqual(
                    set(names),
                    {
                        r["posicao"]
                        for r in fields
                        if button["rid"] in r["atalhos"].split()
                    },
                )
                pos = self.base.shortcut(code)
                for key in self.base:
                    self.assertEqual(pos[key], 20 if key in names else self.base[key])
                self.assertEqual(pos.shortcut(code), pos)
                self.assertEqual(pos.free_role, self.base.free_role)
                self.assertEqual(pos["PosCenterSide"], self.base["PosCenterSide"])
        self.assertEqual(self.base.block, bytes(range(1, 26)))

    def test_sides(self):
        pos = self.base.shortcut("DL").shortcut("DD")
        self.assertEqual(pos["PosLeftSide"], 20)
        self.assertEqual(pos["PosRightSide"], 20)
        self.assertEqual(pos["PosDefender"], 3)
        self.assertEqual(pos.shortcut("DC")["PosDefender"], 20)
        self.assertEqual(pos.shortcut("Ala E"), pos.shortcut("WBL"))
        self.assertEqual(pos.shortcut("G. Redes"), pos.shortcut("Goal Keeper"))
        self.assertEqual(pos.shortcut("líbero"), pos.shortcut("SW"))
        with self.assertRaises(ValueError):
            pos.shortcut("XYZ")

    def test_original_save_discrepancy(self):
        pos = Positions(bytes([1] * 25)).shortcut("MAC")
        after = pos.preview_original_save()
        self.assertEqual(pos["NewPosAtcMidCenter"], 20)
        self.assertEqual(pos["NewPosAtcMidRight"], 1)
        self.assertEqual(after, Positions(bytes([1] * 25)).shortcut("MAD"))
        self.assertEqual(
            [k for k in pos if pos[k] != after[k]],
            ["NewPosAtcMidCenter", "NewPosAtcMidRight"],
        )

    def test_validation(self):
        for n in range(256):
            pos = Positions(bytes([n] * 25))
            self.assertEqual(pos.free_role, n)
            self.assertEqual(
                pos.with_values({"PosFreeRole": n}).free_role, min(20, max(1, n))
            )
        for txt in ("", "abc", "-2", "0", "2147483648"):
            self.assertEqual(validated(txt), 1)
        self.assertEqual(validated(" 15 "), 15)
        for n, c in enumerate(("DarkGray", "Gray", "DarkBlue", "Blue"), 1):
            self.assertEqual(self.base.with_values({"PosGK": n * 5}).color("PosGK"), c)
        self.assertEqual(self.base.color("NewPosWingBR"), "Black")

    def test_groups_and_isolation(self):
        self.assertEqual([len(self.base.group(g)) for g in GROUPS], [8, 1, 3, 13])
        for key in self.base:
            changed = self.base.with_values({key: 2 if self.base[key] == 1 else 1})
            self.assertEqual(
                [k for k in self.base if self.base[k] != changed[k]], [key]
            )
        with self.assertRaises(TypeError):
            self.base.group("gerais")["PosGK"] = 1
        with self.assertRaises(ValueError):
            Positions(bytes(24))
        with self.assertRaises(KeyError):
            self.base.with_values({"Crossing": 9})

    def test_cli(self):
        mem = PlayerMatch()
        for flag, expected in [
            ([], "NewPosAtcMidCenter=20"),
            (["--simular-gravacao-original"], "NewPosAtcMidRight=20"),
        ]:
            out = StringIO()
            with patch(
                "src.fm2008.__main__.game",
                return_value=nullcontext((mem, mem.version, mem.private)),
            ), redirect_stdout(out):
                main(
                    [
                        "--player",
                        "11",
                        "--posicao",
                        "MAC",
                        "--posicao",
                        "GK",
                        "--funcao-livre",
                        "17",
                        "--escala",
                        "100",
                    ]
                    + flag
                )
            for text in (expected, "PosFreeRole=17", "PosGK=20", "Crossing=53"):
                self.assertIn(text, out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["--player", "11", "--posicao", "GK", "--resumido"])
