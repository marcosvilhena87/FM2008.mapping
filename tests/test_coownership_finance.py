import unittest
from tools.coownership_finance import (reference_role, margin, ceiling, context,
                                        inverse, personality_gate, band, audit)


class Finance(unittest.TestCase):
    def test_roles(self):
        self.assertEqual([reference_role(i) for i in range(7)],[0,2,3,4,4,6,6])
        self.assertEqual(band(10000,2,1),9500)
        self.assertEqual(band(100,6,2),100)
        self.assertEqual(band(1000,4,2),400)
        with self.assertRaises(ValueError):
            band(-1,1,1)

    def test_budget(self):
        self.assertEqual(margin(100,1,10000,20000),100)
        self.assertEqual(margin(100,2,10000,0),125)
        self.assertEqual(ceiling(5000,1,5000,2),5000)
        self.assertEqual(ceiling(5000,2,10000,2),937)
        self.assertEqual(context(1000,0,10,None,10000001),11.5)
        self.assertEqual(context(10000,1,10,5,0),15.25)

    def test_thresholds(self):
        self.assertEqual(personality_gate(2999,10,11,11),0)
        self.assertEqual(personality_gate(3000,10,11,11),1)
        self.assertEqual(personality_gate(5500,15,11,5),2)

    def test_inverse(self):
        self.assertEqual(inverse(lambda x:max(100,x),100),[0,100])
        self.assertEqual(inverse(lambda x:x,250000),[250000,250000])
        self.assertIsNone(inverse(lambda x:x*2,7))
        with self.assertRaises(ValueError):
            audit(dict(rows=[],summary=dict(live=True)),dict(rows=[]))
