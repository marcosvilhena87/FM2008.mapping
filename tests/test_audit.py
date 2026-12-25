import csv
from dataclasses import replace
from pathlib import Path
from unittest import TestCase
from test_player import CASES, PlayerMatch
from src.fm2008 import Player
from src.fm2008.entities import build_index
from src.fm2008.edits import ClubValues, preview_squad, preview_profile
from src.fm2008.player import LAYOUTS


class Audit(TestCase):
    def test_catalog(self):
        with (Path(__file__).resolve().parents[1] / "docs/indices/auditoria.csv").open(
            encoding="utf8"
        ) as f:
            rows = list(csv.DictReader(f))
        writes = [r for r in rows if r["gravado"] != "-"]
        self.assertEqual(len(writes), 262)
        self.assertEqual(len({r["salva"] for r in writes}), 16)
        self.assertTrue(
            all(
                r["retorno"] == "pop" and r["tipo_lido"] == r["tipo_gravado"]
                for r in writes
            )
        )
        self.assertEqual(
            {r["offset"] for r in writes if r["resultado"] != "simetrico"},
            {
                "Players.OffsetsNewPosAtcMidCenter",
                "Players.OffsetsNewPosAtcMidRight",
                "Clubs.OffsetMorale",
            },
        )
        self.assertIn(
            "Clubs.OffsetWageUsed", {r["offset"] for r in rows if r["gravado"] == "-"}
        )

    def test_club(self):
        old = ClubValues(8, 456)
        self.assertEqual(
            old.with_changes(morale=14).with_changes(wage_used=0), ClubValues(14, 0)
        )
        self.assertEqual(old, ClubValues(8, 456))
        for changes in [
            dict(morale=32768),
            dict(wage_used=2**31),
            dict(wage_used=True),
        ]:
            with self.assertRaises(ValueError):
                old.with_changes(**changes)

    def test_squad(self):
        for case in CASES:
            mem = PlayerMatch(case)
            idx = build_index(mem, mem.snapshot())
            p = Player.from_id(mem, idx, 11)
            self.assertIs(preview_profile(p, "legend").info, p.info)
            prof = preview_profile(p, "legend", include_ability=True)
            self.assertEqual((prof.info.ca, prof.info.pa), (200, 200))
            self.assertIs(prof.positions, p.positions)
            layout = LAYOUTS[p.build]
            surname = int.from_bytes(mem.records[0x42000 + 48], "little")
            mem.put(surname + 12, layout.injury_tag)
            mem.put(surname + 24, layout.suspension_tag)
            for offset in (20, 32):
                mem.write(surname + offset, "B", 1)
            h = Player.from_id(mem, idx, 14)
            self.assertEqual((h.injury, h.suspension), (None, None))
            for action, field in [("heal", "injury"), ("unban", "suspension")]:
                first, second, last = preview_squad(
                    [None, h, replace(p, suspension=2)], action
                )
                self.assertTrue(first.warning and second.warning)
                self.assertIs(second.player, h)
                self.assertEqual(last.slot, 2)
                self.assertEqual(getattr(last.player, field), 0)
                self.assertIs(last.player.positions, p.positions)
            a, b = preview_squad([replace(p, contract=None), p], "inspire")
            self.assertTrue(a.warning)
            self.assertIsNone(b.warning)
            self.assertEqual(
                (b.player.contract.happiness, b.player.contract.unhappy), (100, 0)
            )
            for item in (a, b):
                self.assertEqual(
                    item.player.info,
                    replace(p.info, fitness=10000, match_experience=10000, morale=100),
                )
                self.assertIs(item.player.attributes, p.attributes)
            self.assertEqual(p.injury, 2)
            self.assertEqual(Player.from_id(mem, idx, 11), p)
        with self.assertRaises(ValueError):
            preview_squad([], "invalid")
