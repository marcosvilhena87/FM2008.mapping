import unittest
from test_player import PlayerMatch
from tools.player_contract_probe import probe, build_index, PlayerSnapshot, LoadError


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.m = PlayerMatch()
        self.i = build_index(self.m, self.m.snapshot())

    def test_low_second(self):
        self.m.put(0xb3004, 7)
        result = probe(self.m, self.i, 11, True)
        self.assertTrue(result["main_read"])
        self.assertEqual(result["fields"]["raw_second"], 7)
        self.assertEqual(result["loan_diagnostic"], "ponteiro_invalido")
        self.assertRaises(LoadError, PlayerSnapshot.from_id, self.m, self.i, 11)

    def test_low_main(self):
        self.m.put(0xb3000, 1)
        result = probe(self.m, self.i, 11)
        self.assertEqual(result["fields"]["raw_main"], 1)
        self.assertNotIn("main_read", result)

    def test_valid(self):
        self.assertEqual(probe(self.m, self.i, 11)["loan_diagnostic"], "presente")

    def test_cli_keeps_main(self):
        from contextlib import nullcontext, redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from src.fm2008.__main__ import main
        self.m.put(0xb3004, 2005)
        out = StringIO()
        with patch("src.fm2008.__main__.game", return_value=nullcontext(
                (self.m, self.m.version, self.m.private))), redirect_stdout(out):
            main(["--player", "11"])
        self.assertIn("Contrato sim | Empréstimo indeterminado", out.getvalue())
        self.assertIn("ponteiro_invalido", out.getvalue())

    def test_adjacent_byte_52395(self):
        from test_search import CASES
        m = PlayerMatch(CASES[2])
        m.put(0x50000+400, 0x04030201)
        m.put(0xb3004, 2005)
        def forbidden(addr, n):
            if addr <= 0xb3004 < addr+n:
                raise AssertionError("Leitura além do vetor")
            return raw(addr, n)
        raw = m.read
        m.read = forbidden
        result = probe(m, build_index(m, m.snapshot()), 11, True)
        self.assertEqual(result["loan_diagnostic"], "sem_segundo_slot")
        self.assertGreaterEqual(result["byte_164_by_second"]["1/fora_da_lista"], 1)

    def test_descriptor_limits(self):
        from test_search import CASES
        for count, tag in ((0, 0x159cc44), (3, 0x159cc44), (1, 123)):
            m = PlayerMatch(CASES[2])
            m.put(0x50000+392, tag, 0xb3000, count)
            idx = build_index(m, m.snapshot())
            self.assertRaises(LoadError, PlayerSnapshot.from_id, m, idx, 11)

    def test_second_full(self):
        from test_search import CASES
        from tools.player_contract_probe import FULL
        m = PlayerMatch(CASES[2])
        m.put(0xb5000, FULL)
        m.put(0xb6000, FULL)
        for p in (0xb5000, 0xb6000):
            m.put(p+4, 0x50000+236)
            m.write(p+70, "B", 50)
        for n in (37,39,48,49):
            m.write(0xb6000+n, "B", 1)
        m.write(0xb6000+40, "Q", 0)
        m.write(0xb6000+72, "iii", 0,0,0)
        idx = build_index(m, m.snapshot())
        r = probe(m, idx, 11, True)
        self.assertEqual(r["pairs"]["FULL_CONTRACT/FULL_CONTRACT"], 1)
        case, = r["full_cases"]
        self.assertFalse(case["same_pointer"])
        self.assertEqual(case["second"]["owner"], "Person")
        shot = PlayerSnapshot.diagnostic_from_id(m, idx, 11)
        self.assertEqual(shot.secondary_contract.pointer, 0xb6000)
        self.assertIsNone(shot.player.loan)
        m.put(0xb6004, 0x51000+236)
        self.assertRaises(LoadError, PlayerSnapshot.from_id, m, idx, 11)
        self.assertEqual(case["second"]["club"], 77)
