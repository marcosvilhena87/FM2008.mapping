"""Evidência estática e diagnósticos não graváveis nas quatro fixtures."""
import json
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

import test_editing
from test_nation import CASES
from test_club import C
from src.fm2008.contracts import Contract
from src.fm2008.loader import LoadError, word
from src.fm2008.player import LAYOUTS, PlayerSnapshot
from tools.field_evidence import inspect
from tools.field_probe import probe


REPORT = Path(__file__).resolve().parents[1] / "docs/indices/campos-sem-endereco.json"


class FieldEvidenceTests(TestCase):
    def test_index(self):
        report = json.loads(REPORT.read_text(encoding="utf8"))
        self.assertEqual((report["method_bodies"], report["offset_symbols"]), (1375, 320))
        findings = report["without_read_or_other_use"]
        self.assertEqual(len(findings), 16)
        self.assertEqual(findings["Contracts.OffsetGoalBonus"],
                         [{"rid": 365, "il": 101, "op": "stsfld", "constant": 76}])
        self.assertEqual(findings["Players.OffsetPlayerNationPtr"], [])
        self.assertEqual(report["goal_bonus_field_references"],
                         [{"rid": 350, "il": 1, "op": "ldfld"},
                          {"rid": 351, "il": 2, "op": "stfld"}])
        calls = report["goal_bonus_accessor_calls"]
        self.assertEqual([(r["rid"], r["method"]) for r in calls],
                         [(279, "get_GoalBonus")]*3 + [(281, "set_GoalBonus")]*3)
        self.assertEqual(sum(bool(r) for r in findings.values()), 15)
        self.assertEqual(report["fifa_label_fields"], [])
        self.assertEqual(report["fifa_literal_references"], [])
        self.assertEqual({r["rid"] for r in report["medical_pointer_references"]
                          if r["op"] == "ldsfld"}, {747, 749})

    @skipUnless(os.environ.get("FMRTE_EXE"), "Referência original não fornecida")
    def test_reproduce_index(self):
        self.assertEqual(inspect(os.environ["FMRTE_EXE"]),
                         json.loads(REPORT.read_text(encoding="utf8")))

    def test_contract_optional_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            with self.subTest(build=case[1]):
                f.prepare(case)
                m = f.mem
                self.assertEqual(Contract.read(m, 0xB5000).goal_bonus, 202)
                for address in range(0xB5000+76, 0xB5000+80):
                    m.data.pop(address)
                result = Contract.read(m, 0xB5000)
                self.assertIsNone(result.goal_bonus)
                self.assertEqual(result.goal_bonus_evidence, "indisponivel")
                self.assertEqual((result.appearance_bonus, result.clean_sheet_bonus), (101, 303))
                self.assertIsNone(result.amounts("EUR")["goal_bonus"])
                self.assertIsNone(result.preview_original_save("EUR").goal_bonus)
                self.assertEqual(result.with_amounts(goal_bonus=10).goal_bonus, 10)
                before = m.data.copy()
                self.assertIsNone(probe(m, f.index, "player", 11)["goal_bonus_offset_76"])
                self.assertEqual(m.data, before)

    def test_probes_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            with self.subTest(build=case[1]):
                f.prepare(case)
                m, index = f.mem, f.index
                p, candidate = 0x42000, 0xFA000
                layout = LAYOUTS[index.snapshot.build.name]
                m.put(p-244, candidate)
                m.put(candidate+12, layout.injury_tag)
                m.put(candidate+24, layout.suspension_tag)
                m.write(candidate+20, "B", 7)
                m.write(candidate+32, "B", 8)
                m.write(C+152, "I", 12345)
                before = m.data.copy()
                with patch.object(m, "read", wraps=m.read) as reads:
                    result = probe(m, index, "player", 14)
                    self.assertNotIn(candidate+20, [args.args[0] for args in reads.call_args_list])
                    self.assertNotIn(candidate+32, [args.args[0] for args in reads.call_args_list])
                self.assertEqual(result["hybrid_medical"]["pointer_state"], "candidato_nao_comprovado")
                self.assertTrue(result["hybrid_medical"]["injury_marker"]["matches"])
                self.assertTrue(result["hybrid_medical"]["suspension_marker"]["matches"])
                shot = PlayerSnapshot.from_id(m, index, 14)
                self.assertIsNone(shot.status.block)
                self.assertEqual(result["skills_offset_70"], 70)
                self.assertEqual(result["relation_offset_5"], [0, 0])
                nation = probe(m, index, "nation", 11)
                self.assertEqual(nation["window_244_269"]["248"], 99)
                self.assertIsNone(nation["fifa_ranking"])
                self.assertIsNone(nation["fifa_points"])
                club = probe(m, index, "club", 77)
                self.assertEqual(club["window_152_155"], "39300000")
                self.assertIsNone(club["squad_total"])
                self.assertEqual(m.data, before)
                m.put(p-244, word(m, p+48))
                self.assertEqual(probe(m, index, "player", 14)["hybrid_medical"]["pointer_state"],
                                 "sobreposicao_conhecida")
                for panel, key, values in (("nacao", 11, {"ranking": 1}),
                                           ("clube", 77, {"squad_total": 1}),
                                           ("atributos", 11, {"-": 1})):
                    with self.assertRaises(ValueError):
                        f.session.prepare(panel, key, **values)
                self.assertFalse(f.calls)


    def test_hybrid_overlap_and_bounds_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            f.prepare(case)
            m, index = f.mem, f.index
            p = 0x42000
            snapshot = index.snapshot
            for candidate, expected in (
                (0, "nulo"), (0xffff, "invalido"), (2**32-32, "invalido"),
                (p-292, "sobreposicao_conhecida"),
                (word(m, p+160)-20, "sobreposicao_conhecida"),
                (word(m, p+208), "sobreposicao_conhecida"),
                (snapshot.persons_vector, "sobreposicao_conhecida"),
                (snapshot.headers[0][0], "sobreposicao_conhecida"),
            ):
                with self.subTest(build=case[1], candidate=candidate):
                    m.put(p-244, candidate)
                    before = m.data.copy()
                    result = probe(m, index, "player", 14)["hybrid_medical"]
                    self.assertEqual(result["pointer_state"], expected)
                    self.assertIsNone(result["injury_marker"])
                    self.assertIsNone(result["suspension_marker"])
                    self.assertEqual(m.data, before)
            m.put(p-244, 0xFA000)
            result = probe(m, index, "player", 14)["hybrid_medical"]
            self.assertEqual(result["pointer_state"], "candidato_nao_comprovado")
            self.assertEqual(result["injury_marker"], {"raw": None, "matches": None})
            self.assertEqual(result["suspension_marker"], {"raw": None, "matches": None})
            self.assertFalse(f.calls)

    def test_probe_rejects_changed_candidate_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            with self.subTest(build=case[1]):
                f.prepare(case)
                m, index = f.mem, f.index
                p, candidate = 0x42000, 0xFA000
                m.put(p-244, candidate)
                layout = LAYOUTS[index.snapshot.build.name]
                m.put(candidate+12, layout.injury_tag)
                m.put(candidate+24, layout.suspension_tag)
                original_read = m.read

                def read(addr, size):
                    data = original_read(addr, size)
                    if addr == candidate+12:
                        m.put(addr, 0)
                    return data

                with patch.object(m, "read", side_effect=read), self.assertRaises(LoadError):
                    probe(m, index, "player", 14)
                self.assertFalse(f.calls)

    def test_contract_required_read_still_fails_four_builds(self):
        f = test_editing.EditingTests()
        for case in CASES:
            with self.subTest(build=case[1]):
                f.prepare(case)
                m = f.mem
                original_read = m.read

                def read(addr, size):
                    if addr == 0xB5000+80:
                        return b""
                    return original_read(addr, size)

                with patch.object(m, "read", side_effect=read), self.assertRaises(LoadError):
                    Contract.read(m, 0xB5000)
                self.assertFalse(f.calls)
