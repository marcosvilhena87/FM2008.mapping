import unittest
from tools.coownership_amount import components, join, reset_candidate


class AmountTests(unittest.TestCase):
    def test_reset(self):
        for code, status, expected in [(1,2,True),(5,1,True),(5,2,False),(3,1,False)]:
            self.assertEqual(reset_candidate(103,code,18,status),expected)
        self.assertFalse(reset_candidate(110,1,17,1))
        self.assertFalse(reset_candidate(109,1,16,1))
        self.assertTrue(reset_candidate(109,1,17,1))

    def test_components(self):
        def calc(r):
            return components(r, 730, 100, 0, 2)
        self.assertEqual([calc(r)["divisor"] for r in (1499,1500,3000,4750)], [25,20,15,10])
        self.assertEqual(calc(7249)["weeks"],52)
        self.assertEqual(calc(7250)["weeks"],104)
        self.assertEqual(calc(7250)["same_club_role_percent"],85)
        self.assertIsNone(components(7500,None,0,0,5)["weeks"])

    def test_join(self):
        row = dict(player_id=1,club_id=2,index=0,end=None,wage=100,type58=1,raw59_60=[0,1])
        join([row],[row])
        for other in ([row,row],[dict(row,wage=99)],[dict(row,index=1)]):
            self.assertRaises(ValueError,join,[row],other)
