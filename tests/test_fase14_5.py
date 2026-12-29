"""Exercícios sintéticos de coleta; não substituem partidas reais."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import test_editing
from test_nation import CASES
from test_club import C
from src.fm2008.loader import LoadError
from src.fm2008.player import LAYOUTS
from tools.field_capture import collect_fixture, collect_windows, compare, _save


class FieldCaptureTests(TestCase):
    def _collect(self, f, case, key, stage="before"):
        result = collect_fixture(
            f.mem, f.index, private=f.mem.private, case=case, key=key,
            experiment="controle_01", stage=stage, observed=f"observação sintética {stage}")
        # Datas determinísticas para comparação; nunca alegar partida real.
        timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
        result["captured_at"] = (timestamp + timedelta(seconds=stage == "after")).isoformat()
        return result

    def test_contract_pair_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            with self.subTest(build=case[1]):
                f.prepare(case)
                a = self._collect(f, "contract", 11)
                f.mem.write(0xB5000+76, "i", 3030)
                original = f.mem.data.copy()
                b = self._collect(f, "contract", 11, "after")
                report = compare(a, b)
                self.assertEqual(report["candidate"], {
                    "field": "goal_bonus_offset_76", "before": 202, "after": 3030})
                self.assertEqual(report["controls"]["before"], report["controls"]["after"])
                self.assertEqual(report["origin_reported"], "fixture")
                self.assertFalse(report["homologated"])
                self.assertEqual(f.mem.data, original)
                self.assertFalse(f.calls)

    def test_cases_and_controls_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            f.prepare(case)
            m = f.mem
            layout = LAYOUTS[f.index.snapshot.build.name]
            m.put(0x42000-244, 0xFA000)
            m.put(0xFA000+12, layout.injury_tag)
            m.put(0xFA000+24, layout.suspension_tag)
            m.write(C+152, "I", 12345)
            for label, key in (("hybrid-medical", 14), ("medical-control", 11),
                               ("skills", 11), ("relations", 11), ("nation", 11), ("club", 77)):
                with self.subTest(build=case[1], label=label):
                    a = self._collect(f, label, key)
                    b = self._collect(f, label, key, "after")
                    result = compare(a, b)
                    self.assertEqual(result["changes"], {})
                    self.assertFalse(result["homologated"])
                    self.assertEqual(a["source"], "fixture")
                    self.assertTrue(a["probe"]["controls"])
            self.assertFalse(f.calls)

    def test_incompatible_and_false_positive(self):
        f = test_editing.EditingTests()
        f.prepare()
        a = self._collect(f, "contract", 11)
        b = self._collect(f, "contract", 11, "after")
        for key, value in (("source", "windows_read_only"), ("experiment", "outra"),
                           ("private", 44497), ("stage", "before"), ("schema", 2),
                           ("observed", ""), ("captured_at", a["captured_at"])):
            bad = deepcopy(b)
            bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(a, bad)
        for key, value in (("id", 14), ("role", "jogador-tecnico"),
                           ("game_date", "1900-01-01"), ("controls", None)):
            bad = deepcopy(b)
            bad["probe"][key] = value
            with self.subTest(probe=key), self.assertRaises(ValueError):
                compare(a, bad)
        with self.assertRaises(ValueError):
            self._collect(f, "hybrid-medical", 11)
        with self.assertRaises(ValueError):
            self._collect(f, "medical-control", 14)
        # Mesmo origem declarada Windows em ambas não comprova autenticidade.
        a["source"] = b["source"] = "windows_read_only"
        self.assertFalse(compare(a, b)["homologated"])

    def test_no_windows_or_overwrite(self):
        with patch("tools.field_capture.os.name", "posix"), self.assertRaises(LoadError):
            collect_windows(private=52512)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "registro.json"
            _save({"example": 1}, path)
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                _save({"example": 2}, path)
            self.assertEqual(path.read_bytes(), before)
