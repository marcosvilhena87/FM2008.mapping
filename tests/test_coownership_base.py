import unittest
from tools.coownership_base import (fallback_apply, reputation, role_scale, player_path,
    contract_steps, special_reference, gate, final_reference, nonplayer_reference)


class BaseFinance(unittest.TestCase):
    def test_reject_extra_records_before_indexing(self):
        from tools.coownership_base import audit
        report = {"live": {"clubs": {}}, "rows": []}
        for left, right in ((255, 254), (254, 255)):
            with self.assertRaisesRegex(ValueError, "exatamente 254"):
                audit(report, {"rows": [{}] * left}, {"rows": [{}] * right})

    def test_order(self):
        self.assertEqual([fallback_apply(x,17,2,2500) for x in (29,30,76)],[30,75,76])
        self.assertEqual(fallback_apply(15,18,2,2250),50)
        self.assertEqual(fallback_apply(15,19,1,4500),75)
        self.assertEqual(fallback_apply(15,20,1,4500),100)

    def test_curve(self):
        self.assertEqual([reputation(r,18) for r in (1500,3250,5250,6750,8250)],
                         [625,2675,10175,20675,35675])
        self.assertEqual(player_path(4000,18,19,2000,100,6),481)
        self.assertEqual(role_scale(100000,4,3000,300,50),33750)
        self.assertEqual(special_reference(40,1),60000)
        self.assertEqual(special_reference(33,1),-1)

    def test_contract(self):
        self.assertEqual(contract_steps(4000,26,1,4800,0,same_club=True,
                          contract_wage=8000,contract_type=1,days=800),5800)
        self.assertEqual(final_reference(10,499),499)
        self.assertEqual(final_reference(10,500),10)
        self.assertEqual(nonplayer_reference(1000,-2),800)

    def test_gate(self):
        self.assertFalse(gate(0xa1c3c0,0x433b70))
        self.assertFalse(gate(0xd6d380,0xd6d3a0,-3))
        self.assertFalse(gate(0xd6d380,0xd6d3a0,-1,2))
        self.assertTrue(gate(0xd6d380,0xd6d3a0,-1,1))
        self.assertIsNone(gate(1,2))
