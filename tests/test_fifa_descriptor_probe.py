"""Descritor experimental: testes sintéticos, sem homologação de Windows."""
from struct import pack
from unittest import TestCase
from unittest.mock import patch

from test_fifa_probe import RankingMemory
from test_loader import CASES
from src.fm2008.loader import LoadError
from tools.fifa_descriptor_probe import MARKERS, probe


def fixture(*, shift=0, bad_rank=False, duplicate=False, bad_capacity=False):
    mem = RankingMemory(CASES[2])
    descriptor, vector, records = (x+shift for x in (0x80000, 0x90000, 0xa0000))
    marker = MARKERS["v8_0_2v1"]
    header = pack("<4I", marker, vector, 10, 9 if bad_capacity else 400)
    raw = b"".join(pack("<IHI", mem.index.at("nacao", i).ptr,
                        i+1 if not (bad_rank and i==4) else 1,
                        1500-i if i<9 else 0)+bytes(14) for i in range(10))
    ptrs = [records+i*24 for i in range(10)]
    if duplicate:
        ptrs[4] = ptrs[0]
    mem.put(descriptor, header)
    mem.put(vector, pack("<10I", *ptrs))
    mem.put(records, raw)
    mem.segments.extend(((descriptor, 7), (descriptor+7, 9),
                         (vector, 40), (records, len(raw))))
    return mem


class DescriptorProbeTests(TestCase):
    def test_relocated_descriptor_and_zero_points(self):
        for shift in (0, 0x100000):
            mem = fixture(shift=shift)
            result = probe(mem, mem.index)
            self.assertEqual(result["header_candidates"], 1)
            d, = result["descriptors"]
            self.assertEqual(d["descriptor_address"], hex(0x80004+shift))
            self.assertEqual(d["count"], 10)
            self.assertEqual(d["capacity_candidate"], 400)
            self.assertEqual(d["rows"][-1]["points_raw_u32"], 0)
            self.assertFalse(result["homologated"])
            self.assertIsNone(result["authoritative_table"])

    def test_wrong_rank_duplicate_and_capacity_rejected(self):
        for opts in ({"bad_rank": True}, {"duplicate": True}, {"bad_capacity": True}):
            mem = fixture(**opts)
            self.assertFalse(probe(mem, mem.index)["descriptors"])

    def test_unsupported_builds_are_not_guessed(self):
        for case in (CASES[0], CASES[1], CASES[3]):
            mem = RankingMemory(case)
            with self.assertRaisesRegex(LoadError, "não comprovado"):
                probe(mem, mem.index)

    def test_stale_nation_identity_rejected(self):
        mem = fixture()
        mem.put(mem.index.at("nacao", 3).ptr+20, pack("<I", 999))
        self.assertFalse(probe(mem, mem.index)["descriptors"])

    def test_mutation_after_validation_fails_closed(self):
        mem = fixture()
        original = mem.read
        reads = 0
        def read(addr, size):
            nonlocal reads
            data = original(addr, size)
            if addr == 0xa0000 and size == 10:
                reads += 1
                if reads >= 2:
                    return data[:-1]+b"\xff"
            return data
        with patch.object(mem, "read", side_effect=read):
            with self.assertRaises(LoadError):
                probe(mem, mem.index)

    def test_diagnostic_reports_order_without_promoting(self):
        mem = fixture(bad_rank=True)
        result = probe(mem, mem.index, diagnose=True)
        self.assertFalse(result["descriptors"])
        self.assertFalse(result["homologated"])
        diagnostic, = result["candidate_diagnostics"]
        self.assertTrue(diagnostic["stable_diagnostic"])
        self.assertEqual(diagnostic["issue_counts"], {"ordem_divergente": 1,
                                                       "posicao_anterior_repetida": 1})
        self.assertEqual(len(diagnostic["rows"]), 10)
        self.assertEqual(diagnostic["rows"][4]["expected_rank"], 5)
        self.assertEqual(diagnostic["rows"][4]["actual_rank"], 1)

    def test_diagnostic_reports_overlapping_point_words(self):
        mem = fixture()
        mem.put(0xa0000+8, pack("<H", 1))
        result = probe(mem, mem.index, diagnose=True)
        self.assertFalse(result["descriptors"])
        diagnostic, = result["candidate_diagnostics"]
        row = diagnostic["rows"][0]
        self.assertEqual(row["word_6_u16"], 1500)
        self.assertEqual(row["word_8_u16"], 1)
        self.assertEqual(row["points_raw_u32"], 67036)
        self.assertEqual(row["variation_i16"], 1)
        self.assertEqual(row["points_u16"], 1500)
        self.assertEqual(row["issues"], [])
        self.assertEqual(diagnostic["rows"][1]["issues"], ["posicao_anterior_repetida"])

    def test_diagnostic_detects_duplicate_records_and_ids(self):
        mem = fixture(duplicate=True)
        result = probe(mem, mem.index, diagnose=True)
        self.assertFalse(result["descriptors"])
        diagnostic, = result["candidate_diagnostics"]
        self.assertEqual(diagnostic["issue_counts"],
                         {"registro_desalinhado_ou_repetido": 1,
                          "id_repetido": 1, "ordem_divergente": 1,
                          "posicao_anterior_repetida": 1, "pontos_fora_de_ordem": 1})


    def test_signed_variation_and_points_separate(self):
        mem = fixture()
        # Troca de posições anteriores 1 e 2, com pontuação válida.
        mem.put(0xa0000+8, pack("<h", 1))
        mem.put(0xa0000+24+8, pack("<h", -1))
        result = probe(mem, mem.index)
        d, = result["descriptors"]
        a, b = d["rows"][:2]
        self.assertEqual((a["points_u16"], a["variation_i16"],
                          a["previous_rank_candidate"]), (1500, 1, 2))
        self.assertEqual((b["points_u16"], b["variation_i16"],
                          b["previous_rank_candidate"]), (1499, -1, 1))
        self.assertFalse(result["homologated"])

    def test_invalid_previous_rank_and_points_order_fail_closed(self):
        for offset, raw in ((8, pack("<h", -1)), (24+6, pack("<H", 1600))):
            mem = fixture()
            mem.put(0xa0000+offset, raw)
            self.assertFalse(probe(mem, mem.index)["descriptors"])


class RankingSnapshotTests(TestCase):
    def test_immutable_read_only_rows(self):
        from datetime import date
        from dataclasses import FrozenInstanceError
        from src.fm2008.fifa import FifaRankingSnapshot
        mem = fixture()
        day = date(2007, 2, 5)
        with patch("src.fm2008.fifa.read_game_date", return_value=day):
            shot = FifaRankingSnapshot.read(mem, mem.index)
        self.assertEqual(shot.game_date, day)
        self.assertEqual(len(shot.rows), 10)
        self.assertEqual((shot.rows[0].rank, shot.rows[0].points, shot.rows[0].variation),
                         (1, 1500, 0))
        with self.assertRaises(FrozenInstanceError):
            shot.rows[0].points = 0

    def test_missing_descriptor_and_changed_date(self):
        from datetime import date
        from src.fm2008.fifa import FifaRankingSnapshot
        day = date(2007, 2, 5)
        mem = RankingMemory(CASES[2])
        with patch("src.fm2008.fifa.read_game_date", return_value=day):
            with self.assertRaisesRegex(LoadError, "indisponível"):
                FifaRankingSnapshot.read(mem, mem.index)
        mem = fixture()
        with patch("src.fm2008.fifa.read_game_date",
                   side_effect=[day, date(2007, 2, 6)]):
            with self.assertRaisesRegex(LoadError, "Data"):
                FifaRankingSnapshot.read(mem, mem.index)

    def test_ambiguous_descriptor_rejected(self):
        from datetime import date
        from src.fm2008.fifa import FifaRankingSnapshot
        mem = fixture()
        mem.put(0xb0000, mem.read(0x80000, 16))
        mem.segments.append((0xb0000, 16))
        with patch("src.fm2008.fifa.read_game_date", return_value=date(2007, 2, 5)):
            with self.assertRaisesRegex(LoadError, "ambíguos"):
                FifaRankingSnapshot.read(mem, mem.index)

    def test_cli_explicit_query(self):
        from contextlib import nullcontext, redirect_stdout
        from datetime import date
        from io import StringIO
        from src.fm2008.__main__ import main
        mem = fixture()
        out = StringIO()
        with patch("src.fm2008.__main__.game", return_value=nullcontext((mem, 802, 52395))), \
             patch("src.fm2008.__main__.load", return_value=mem.index.snapshot) as load, \
             patch("src.fm2008.__main__.build_index", return_value=mem.index), \
             patch("src.fm2008.fifa.read_game_date", return_value=date(2007, 2, 5)), \
             redirect_stdout(out):
            main(["--ranking-fifa"])
        self.assertTrue(load.call_args.kwargs["include_nations"])
        self.assertIn("10 países", out.getvalue())
        self.assertIn("Pais 0 | 1500 | +0", out.getvalue())
        self.assertIn("sem edição", out.getvalue())
