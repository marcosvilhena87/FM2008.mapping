import unittest
from tools.coownership_context_value import audit, cache_argument, contextual_argument


class ValueTests(unittest.TestCase):
    def test_adjusted(self):
        self.assertEqual(cache_argument(125, 149, 74),45)
        self.assertEqual(cache_argument(-5, 0, 0),0)

    def test_weights(self):
        self.assertEqual(contextual_argument(180,100,12,149,100),180)
        self.assertEqual(contextual_argument(180,100,12,100,150),104)
        self.assertEqual(contextual_argument(180,100,12,103,100),128)
        self.assertEqual(contextual_argument(0,0,1,1,1),1)

    def test_pair(self):
        p=dict(id=1,birth='1989-03-22',gk=1,v224=10,v228=10,value36=200000)
        clock=dict(players=[p],clocks={'0x1b1ee10':dict(date='2006-01-01')})
        a=dict(player_id=1,index=0,raw64=0,roster_side=True,team_rep=7950,
               current_rep=1050,world_rep=50,days=1246,wage=55,role37=6)
        b=dict(a,index=1,raw64=134,roster_side=False,team_rep=4400)
        report=audit(dict(rows=[a,b]),clock)
        self.assertEqual(report['current']['zeros'],1)
        self.assertEqual(report['rows'][1]['minimum'],143)
        with self.assertRaises(ValueError):
            audit(dict(rows=[a,a]),clock)

    def test_age(self):
        from tools.coownership_context_value import youth_component
        self.assertEqual(youth_component(180,22),10000)
        self.assertEqual(youth_component(180,26.5),9100)
        self.assertEqual(youth_component(180,27),9000)
        self.assertEqual(youth_component(160,20),8000)
