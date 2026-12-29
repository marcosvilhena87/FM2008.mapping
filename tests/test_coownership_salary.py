import unittest
from tools.coownership_salary import adjusted, division, early, inverse_later, keep, later, youth


class SalaryTests(unittest.TestCase):
    def test_reset(self):
        self.assertEqual(early(109,5,1,17,80,False),0)
        self.assertEqual(early(109,5,1,17,80,True),50)
        self.assertEqual(early(110,1,1,17,80,True),110)
        self.assertEqual(early(109,5,2,17,80,True),109)

    def test_italy(self):
        self.assertEqual([youth(a,1) for a in (14,15,18,19)],[90,55,55,90])
        self.assertEqual(youth(18,1,99),49)
        self.assertEqual(youth(18,3),0)

    def test_adjustments(self):
        self.assertEqual(adjusted(1000,27,6000,4251,6400,100),1150)
        self.assertEqual(adjusted(1000,35,5000,100,7000,100),750)
        self.assertEqual(adjusted(1000,20,4000,1000,4000,100),680)
        self.assertEqual(division(1000,366,9,12,5000),800)
        self.assertEqual(division(1000,365,9,12,5000,400),400)

    def test_blend(self):
        self.assertEqual(later(101,105),102)
        self.assertEqual(later(101,500,105),102)
        self.assertEqual(inverse_later(101,102),[104,105])
        self.assertIsNone(inverse_later(101,90))
        self.assertFalse(keep(900,1000,1))
        self.assertTrue(keep(901,1000,1))
