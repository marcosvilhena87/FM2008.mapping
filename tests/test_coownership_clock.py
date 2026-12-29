from datetime import date
import unittest
from tools.coownership_clock import age88, bounds, model, unlinked


class ClockTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(age88(date(1988,2,29),date(2007,2,28)),19)
        self.assertEqual(age88(date(1989,3,2),date(2008,3,1)),18)
        self.assertEqual(age88(date(1989,3,1),date(2008,2,29)),19)
        self.assertEqual(age88(date(1989,3,22),date(2007,1,1)),17)
        self.assertEqual(age88(date(1999,3,22),date(2007,1,1)),14)
        self.assertIsNone(age88(None,date.today()))

    def test_ranges(self):
        self.assertEqual(bounds(lambda x:x//25,4),[100,124])
        self.assertIsNone(bounds(lambda x:2*x,3))
        self.assertIsNone(bounds(lambda x:max(x,200),100))
        self.assertEqual(bounds(lambda x:x,2**31-1),[2**31-1]*2)

    def test_carcuro(self):
        a=dict(roster_side=True,team_rep=7950,current_rep=1050,world_rep=50,
               days=1246,wage=55,role37=6)
        b=dict(a,roster_side=False,team_rep=4400)
        self.assertEqual(model(a,b,200000,17,10,10),0)
        self.assertEqual(model(b,a,0,17,10,10),143)
        self.assertEqual(bounds(lambda x:unlinked(b,x),134),[4020,4049])
