from contextlib import nullcontext, redirect_stdout
from io import StringIO
from pathlib import Path
import csv
from unittest import TestCase
from unittest.mock import patch
from test_player import CASES, PlayerMatch
from src.fm2008 import Personality, Player
from src.fm2008.personality import PERSONALITY, validated
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.__main__ import main


class Traits(TestCase):
    def test_layout(self):
        with (
            Path(__file__).resolve().parents[1] / "docs/indices/personalidade.csv"
        ).open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(tuple(r["campo"] for r in rows), PERSONALITY)
        for i, r in enumerate(rows):
            self.assertEqual(
                [int(r[k]) for k in ("getter", "setter")], [656 + 2 * i, 657 + 2 * i]
            )
            self.assertEqual(
                [int(v) for k, v in r.items() if k.startswith("v8")], [28 + i] * 4
            )
            for k in ("jogador", "treinador"):
                self.assertTrue(r[k].endswith(".txtPer" + r["campo"]))

    def test_roles(self):
        for case in CASES:
            m = PlayerMatch(case)
            idx = build_index(m, m.snapshot())
            p = Player.from_id(m, idx, 11).personality
            self.assertEqual(dict(p), dict(zip(PERSONALITY, range(1, 9))))
            for slot in (1, 3, 4):
                e = idx.at("comissao", slot)
                ptr = 0xC0000 + slot * 256
                m.put(e.ptr + 204, ptr)
                m.write(ptr + 28, "8B", *range(slot, slot + 8))
                traits = Personality.from_staff(m, idx, e)
                self.assertEqual(traits.pointer, ptr)
                self.assertEqual(traits.raw, bytes(range(slot, slot + 8)))
                if slot == 3:
                    self.assertEqual(
                        Player.from_id(m, idx, 14).personality.pointer, ptr
                    )
            m.put(e.ptr + 20, 999)
            with self.assertRaises(LoadError):
                Personality.from_staff(m, idx, e)

    def test_edits(self):
        a = Personality(bytes([0, 255, 1, 20, 3, 4, 5, 6]), 0x20000)
        for i, name in enumerate(a):
            b = a.with_values({name: 17})
            self.assertEqual(b.raw, a.raw[:i] + bytes([17]) + a.raw[i + 1 :])
        dest = Personality(bytes(8), 0x30000)
        copy = dest.clone_from(a)
        self.assertEqual((copy.pointer, copy.raw), (dest.pointer, a.raw))
        self.assertEqual((a.pointer, dest.raw), (0x20000, bytes(8)))
        with self.assertRaises(KeyError):
            a.with_values({"Sportsmanship": 1})
        with self.assertRaises(ValueError):
            Personality(bytes(7), 0x10000)
        for v, n in [
            ("  +19 ", 19),
            ("1_2", 1),
            (-1, 1),
            (0, 1),
            (21, 20),
            (255, 20),
            (2147483648, 1),
            ("", 1),
        ]:
            self.assertEqual(validated(v), n)

    def test_link(self):
        m = PlayerMatch()
        with patch("src.fm2008.personality.word", side_effect=[0xB1000, 0]):
            with self.assertRaises(LoadError):
                Personality.read(m, 0x42000)
        for ptr in (1, 0xFFFFFFFF):
            m.put(0x42000 + 204, ptr)
            with self.assertRaises(LoadError):
                Personality.read(m, 0x42000)
        m.put(0x42000 + 204, 0)
        self.assertIsNone(Personality.read(m, 0x42000))
        with patch.object(
            m, "read", side_effect=[(0xB1000).to_bytes(4, "little"), bytes(7)]
        ):
            with self.assertRaises(LoadError):
                Personality.read(m, 0x42000)

    def test_cli(self):
        m = PlayerMatch()
        out = StringIO()
        with patch(
            "src.fm2008.__main__.game",
            return_value=nullcontext((m, m.version, m.private)),
        ), redirect_stdout(out):
            main(
                [
                    "--player",
                    "11",
                    "--personalidade",
                    "Ambition",
                    "25",
                    "--personalidade",
                    "Pressure",
                    "16",
                ]
            )
        self.assertIn("Ambition=20", out.getvalue())
        self.assertIn("Pressure=16", out.getvalue())
        self.assertEqual(m.read(0xB1000 + 28, 8), bytes(range(1, 9)))
