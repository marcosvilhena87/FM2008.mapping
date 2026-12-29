import unittest
from tools.coownership_pricing import (position, age_pct, financial, compress,
                                        national_factor, late_stage, reputation)


class PricingTests(unittest.TestCase):
    def test_positions(self):
        self.assertEqual(position([14]*7,1),(12000000,27))
        self.assertEqual(position([20,0,0,0,0,0,0],2),(10000000,33))
        self.assertEqual(position([0,0,0,0,0,20,20],0),(14500000,26.5))

    def test_interpolation(self):
        self.assertEqual([age_pct(x,0) for x in (12,0,-10,0.5)],[5,100,65,90])

    def test_finance(self):
        self.assertEqual(financial(1000,-2,5249),650)
        self.assertEqual(financial(1000,-1,5250),900)

    def test_thresholds(self):
        self.assertEqual(compress(100),0)
        self.assertEqual(compress(101),101)
        self.assertAlmostEqual(compress(48000000),34200000)
        self.assertEqual(reputation(5000,0),3000)
        self.assertEqual(reputation(9000,8000),10500)

    def test_country(self):
        self.assertAlmostEqual(national_factor(16,7000,18,True),0.7)
        self.assertEqual(late_stage(0,1,3000,776,1,16,18,True),500)
        self.assertEqual(late_stage(1000000,1,3000,776,0,16,18,True),390000)
