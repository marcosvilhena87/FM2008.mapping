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
