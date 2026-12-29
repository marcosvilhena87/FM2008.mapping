"""Regressões motivadas pelas entradas alternativas observadas em 52395."""
from unittest import TestCase
from unittest.mock import patch
from test_search import Match, CASES
from src.fm2008.entities import build_index
from tools.index_probe import report


class IndexProbeTests(TestCase):
    def test_unmapped_does_not_read_player_layout(self):
        for case in CASES:
            with self.subTest(build=case[1]):
                mem = Match(case)
                snapshot = mem.snapshot()
                # Marcador observado em 52395; nos outros perfis é apenas
                # um marcador sintético desconhecido, não uma equivalência.
                mem.put(0x50000, 0x015ea0d4)
                mem.put(0x50000+236+20, 0)
                mem.put(0x50000+236+44, 0x10)
                mem.put(0x50000+236+80, 0x310)
                with patch.object(mem, "read", wraps=mem.read) as reads:
                    idx = build_index(mem, snapshot)
                addresses = [call.args[0] for call in reads.call_args_list]
                self.assertNotIn(0x50000+236+44, addresses)
                self.assertNotIn(0x50000+236+80, addresses)
                self.assertIsNone(idx.at("jogador", 0))
                self.assertEqual(idx.at("jogador", 1).id, 12)
                self.assertEqual(len(idx.unmapped_players), 1)
                self.assertEqual(len(idx.issues), 1)
                data = report(idx)
                self.assertEqual(data["unmapped_players"], [{"slot": 0, "tag": "0x015ea0d4"}])
                self.assertEqual(data["invalid_nation_refs"], [])
                self.assertEqual(data["indexed_players"], 1)
                self.assertFalse(data["homologated"])

    def test_known_type_invalid_nation_remains_visible(self):
        mem = Match(CASES[2])
        snapshot = mem.snapshot()
        mem.put(0x50000+236+80, 0x310)
        idx = build_index(mem, snapshot)
        data = report(idx)
        self.assertEqual(data["unmapped_players"], [])
        self.assertEqual(data["invalid_nation_refs"],
                         [{"kind": "jogador", "id": 11, "slot": 0, "nation": "0x00000310"}])
        self.assertTrue(any(issue[0] == "nacao" for issue in idx.issues))
