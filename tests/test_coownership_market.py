import unittest
from tools.coownership_market import domestic, market, reconcile, limit_index, audit


class MarketTests(unittest.TestCase):
    def test_italy(self):
        for x,y in [(7500000,7500000),(7500004,7500005),(17500000,20000000),(17500001,20000001)]:
            self.assertEqual(domestic(776,x),y)
            self.assertEqual(market(x,776,20,10000,10000),x)
        self.assertEqual(market(10000000,776,0,0,0),2925000)
        self.assertEqual(market(10000000,776,20,10000,10000,.5),5312500)

    def test_limits(self):
        self.assertEqual(limit_index(776,20,0,0),10)
        self.assertEqual(limit_index(776,20,7250,0),18)
        self.assertEqual(limit_index(776,10,9000,7999),13)
        self.assertEqual(limit_index(776,10,9000,8500),14)
        self.assertEqual(market(25.99,None,None,None,None),25)
        self.assertEqual(market(0,776,20,9000,9000),0)
        with self.assertRaises(ValueError):
            market(float('nan'),776,20,0,0)

    def test_branch(self):
        self.assertEqual(market(10000,125,10,2000,4000),17500)
        self.assertEqual(domestic(0x303,500000),0)
        self.assertEqual(domestic(0x2f5,100000,v8=5000),66250)
        self.assertEqual(domestic(0x319,100000,club244=9000,age=24,special=True),43250)
        self.assertEqual(domestic(0x319,100000,club244=9000,age=24,special=False),36250)
        self.assertEqual(domestic(0x23f,100000,age=28,v8=1000),80000)
        self.assertEqual(domestic(1651,10000000),6250000)

    def test_correction(self):
        self.assertEqual(reconcile(1000,600,1300,3750,776,15,11),800)
        self.assertEqual(reconcile(1000,600,1100,3750,776,15,11),600)
        self.assertEqual(reconcile(1000,600,1300,3750,776,15,10),600)
        self.assertEqual(reconcile(1000,600,1300,3750,110,0,None),800)

    def test_pairs(self):
        with self.assertRaises(ValueError):
            audit([],{'players':[{'id':1}]})

    def test_floor(self):
        p=dict(id=1,ages={'0x1b1ee10':22},gk=1,v224=10,v228=10,value36=10000)
        a=dict(player_id=1,index=0,club_id=2,raw64=367,team_rep=4800,current_rep=3550,
               world_rep=100,wage=1134,days=1082,role37=1,roster_side=True)
        b=dict(a,index=1,club_id=3,raw64=0,roster_side=False)
        pricing=dict(rows=[dict(player=1,index=i,club=i+2,raw64=r['raw64']) for i,r in enumerate([a,b])],
                     clubs={'2':dict(nation=776,nation247=18)})
        r=audit([a,b],{'players':[p]},pricing)['rows'][0]
        self.assertEqual(r['floors'][8],368)
        self.assertEqual(r['max_wage_at_min_floor'],1133)
        self.assertEqual(r['market36'],10000)
