import unittest
from tools import coownership_wage_curve as w


class WageCurve(unittest.TestCase):
    def test_role(self):
        self.assertEqual(w.role(24,1,6001,6000,120),1)
        self.assertEqual(w.role(24,15,6001,6000,120),2)
        self.assertEqual(w.role(19,1,4500,6000,120),4)
        self.assertEqual(w.role(16,1,1000,6000,90),6)
        self.assertEqual(w.role(16,1,1000,6000,91),5)

    def test_modes(self):
        self.assertEqual(w.score(160,160,8000,8000,8000,25,0),8000)
        self.assertEqual(w.score(160,160,8000,8000,8000,25,1),7666)
        self.assertEqual(w.score(160,160,8000,8000,8000,25,2),8000)
        self.assertEqual(w.score(160,160,8000,8000,8000,37,0),6400)

    def test_key(self):
        self.assertEqual(w.shift(2,79,1),-312)
        self.assertEqual(w.shift(3,79,2),156)
        self.assertEqual(w.shift(3,80,1),0)

    def test_curve(self):
        self.assertEqual(w.curve(10000,4000),640)
        self.assertEqual(w.curve(10000,2000),240)
        self.assertEqual(w.curve(10000,3000,3),270)
        self.assertEqual(w.curve(10000,10000),10000)

    def test_intermediate(self):
        self.assertEqual(w.budget_weight(4500,7500,29),10)
        self.assertEqual(w.budget_weight(4500,7500,34),0)
        self.assertEqual(w.intermediate(2000,500,1000,5000,8000,25,3000,2,True)['result'],2500)
        self.assertEqual(w.intermediate(2000,500,1000,5000,8000,25,3000,2)['anchor'],1250)
        self.assertEqual([w.price_factor(i) for i in (500,2000,5000,10000,25000,50000,100000)],
                         [10,4,3,2.5,2,1.5,1.25])

    def test_caps(self):
        self.assertEqual(w.position_limit(105000,64),96500)
        self.assertEqual(w.finish(250000),250000)
        self.assertEqual(w.finish(250001),50000)
        self.assertEqual(w.finish(250001,270),270)
        self.assertEqual(w.finance(100,201,1,2,0),150)
        self.assertEqual(w.finance(100,200,1,0,0),125)
        self.assertEqual(w.finance(100,200,1,0,1),100)
        self.assertEqual(w.negotiation(100,0,5000,1,25,1,True),100)
        self.assertEqual(w.negotiation(100,10000,8000,1,25,3,True),7250)

    def test_positions(self):
        pos = dict(PosGK=1,PosSweeper=1,PosDefender=14,PosDefMid=15,
                   PosMidfielder=1,PosAtcMid=20,PosAtacker=1)
        self.assertEqual(w.position_mask(pos),56)
        self.assertEqual(w.initial(0,4,22,22,4000,1000,56,True,8,8,8,776),15000)
        self.assertEqual(w.initial(0,5,16,16,2000,100,4,True,8,8,8,776),1250)
        self.assertEqual(w.initial(1,1,22,22,8000,9000,64,True,8,16,8,776),87500)

    def test_limits(self):
        self.assertEqual(w.initial(0,4,22,22,4000,2000,1,True,8,8,8,776),20000)
        self.assertEqual(w.initial(0,4,22,22,4000,2000,1,True,8,8,8,777),12500)
        self.assertEqual(w.initial(0,4,22,22,4000,8000,4,True,8,8,8,776),40000)
