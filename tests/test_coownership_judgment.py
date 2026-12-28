from unittest import TestCase
from tools.coownership_judgment import adjusted,native,analyze,contextual_argument


class JudgmentTests(TestCase):
    def test_age(self):
        self.assertEqual(adjusted(53,1050,7950,18,40),65)
        self.assertEqual(adjusted(53,1050,7950,18,200),102)
        self.assertEqual(adjusted(53,1050,7950,25,40),65)
        self.assertEqual(adjusted(115,100,500,25,40),115)

    def test_scale(self):
        self.assertEqual([native(i) for i in (0,77,78,100)],[1,15,16,20])
        with self.assertRaises(ValueError):
            native(101)

    def test_special(self):
        self.assertEqual(contextual_argument(120,80,20,100,149),120)
        self.assertEqual(contextual_argument(120,80,20,100,150),82)

    def test_pair(self):
        r=dict(player_id=10,club_id=1,index=0,roster_side=True,ca=53,current_rep=1050,
               team_rep=7950,world_rep=50,raw64=0)
        clock=dict(players=[dict(id=10,birth='1989-03-22')],
                   clocks={'0x1b1ee10':dict(date='2007-07-13')})
        data={10:dict(birth='1989-03-22',limit=200,pa=142)}
        clubs={1:('direto',dict(id=59,judging_pa=10)),2:('direto',dict(id=60,judging_pa=10))}
        pair=[r,dict(r,index=1,club_id=2,team_rep=4400,roster_side=False)]
        self.assertEqual([v['estimate'] for v in analyze(pair,clock,(data,clubs))['rows']],[142,104])
        with self.assertRaises(ValueError):
            analyze([r,r],clock)
