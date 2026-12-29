"""Regressão WinError 299: sondagem de empréstimo não é ausência."""
from unittest import TestCase
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008.entities import build_index
from src.fm2008.loader import LoadError
from src.fm2008.player import PlayerSnapshot
from src.fm2008.contracts import LOAN_TAG
from tools.field_probe import probe


class LoanDiagnosticTests(TestCase):
    def test_marker_unreadable_all_builds(self):
        for case in CASES:
            with self.subTest(case=case):
                mem = PlayerMatch(case)
                index = build_index(mem, mem.snapshot())
                original = mem.read

                def read(addr, size):
                    if addr == 0xB6000:
                        raise OSError(299, "Leitura parcial simulada")
                    return original(addr, size)

                with patch.object(mem, "read", side_effect=read):
                    result = probe(mem, index, "player", 11)
                    self.assertEqual(result["loan_diagnostic"],
                                     {"state": "marcador_ilegivel", "marker": None})
                    self.assertEqual(result["goal_bonus_offset_76"], 202)
                    self.assertEqual(result["controls"]["contract_gbp"]["salary"], 777)
                    with self.assertRaises(OSError):
                        PlayerSnapshot.from_id(mem, index, 11)

    def test_states_all_builds(self):
        for case in CASES:
            with self.subTest(case=case):
                mem = PlayerMatch(case)
                index = build_index(mem, mem.snapshot())
                def report(key=11):
                    return probe(mem, index, "player", key)["loan_diagnostic"]
                self.assertEqual(report(), {"state": "presente", "marker": LOAN_TAG})
                self.assertEqual(report(14)["state"], "nao_aplicavel")
                mem.put(0xB6000, 123)
                self.assertEqual(report(), {"state": "marcador_divergente", "marker": 123})
                mem.put(0xB3004, 0x34)
                self.assertEqual(report()["state"], "ponteiro_invalido")
                mem.put(0xB3004, 0)
                self.assertEqual(report()["state"], "ponteiro_nulo")

    def test_required_data_stays_strict(self):
        for case in CASES:
            mem = PlayerMatch(case)
            index = build_index(mem, mem.snapshot())
            original = mem.read
            for failure in (0xB5004, 0xB6004, 0xB3004):
                def read(addr, size):
                    if addr == failure:
                        raise OSError(299, "Leitura parcial simulada")
                    return original(addr, size)
                with self.subTest(case=case, failure=failure), patch.object(mem, "read", side_effect=read):
                    with self.assertRaises(OSError):
                        probe(mem, index, "player", 11)

    def test_changed_marker_or_link_stays_strict(self):
        for failure in (0xB6000, 0xB3004):
            mem = PlayerMatch()
            index = build_index(mem, mem.snapshot())
            original = mem.read
            reads = 0

            def read(addr, size):
                nonlocal reads
                if addr == failure:
                    reads += 1
                    if reads > 1:
                        return bytes(size)
                return original(addr, size)

            with self.subTest(failure=failure), patch.object(mem, "read", side_effect=read):
                with self.assertRaises(LoadError):
                    probe(mem, index, "player", 11)
