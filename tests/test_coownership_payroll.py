import unittest
from tools.coownership_payroll import half, audit


class PayrollTests(unittest.TestCase):
    def test_national(self):
        for n in (765,796,776,769,771,788):
            self.assertFalse(half(n,None))
        self.assertTrue(half(1651,None))
        self.assertIsNone(half(776,0x123456))

    def test_league(self):
        self.assertTrue(half(776,0x433b70))
        self.assertFalse(half(776,0xd6d1b0,True,0))
        self.assertTrue(half(776,0xd6d1b0,False,0))
        self.assertTrue(half(776,0xd6d1b0,True,1))
        self.assertIsNone(half(776,0xd6d1b0))

    def test_origin(self):
        r=dict(player_id=1,club_id=2,index=0,raw64=520,roster_side=True,team_rep=3650,
               current_rep=3500,world_rep=750,role37=1,wage=1988,days=1082)
        clock=dict(players=[dict(id=1,ages={'0x1b1ee10':24},gk=1,v224=10,v228=10,value36=0)])
        floors=dict(zip('1248',[4583,2291,1145,572]))
        x=dict(player=1,index=0,club=2,raw64=520,control36=0,market36=0,floors=floors,control64=floors)
        rows=[r,dict(r,index=1,club_id=3,roster_side=False,raw64=0)]
        report=audit(rows,clock,dict(rows=[x]),{(1,2):0})
        self.assertEqual(report['rows'][0]['db_floors'][2],0)
        self.assertIsNone(report['rows'][1]['db_wage'])
        self.assertEqual(report['rows'][0]['absent2'],[31200,31259])
        with self.assertRaises(ValueError):
            audit(rows,clock,dict(rows=[x,x]),{})

    def test_import_without_database(self):
        import runpy
        import sys
        from unittest.mock import patch
        blocked = {'tools.coownership_' + key: None for key in
                   ('classification', 'generation', 'db800', 'source', 'dates')}
        with patch.dict(sys.modules, blocked):
            module = runpy.run_path('tools/coownership_payroll.py')
            self.assertTrue(callable(module['collect']))
