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


class AlternativeTests(TestCase):
    def test_order(self):
        from tools.coownership_judgment import select
        a=dict(job=16,rep=100)
        b=dict(job=21,rep=1)
        c=dict(job=128,rep=0)
        self.assertEqual(select([[a],[b]]),('lista_20',b))
        self.assertEqual(select([[a,c],[b]]),('lista_128',c))
        self.assertEqual(select([[],[]]),(None,None))
        self.assertEqual(select([[a],[dict(job=16,rep=120)]]),('reputacao_atual',a))
        self.assertIs(select([[a,dict(a)]])[1],a)

    def test_comparison(self):
        from tools.coownership_judgment import compare
        row=dict(player_id=1,club_id=2,index=0,raw64=1,birth='1988-01-01',
                 pa=150,limit=184,adjusted=130,source='alternativa_indeterminada')
        new=dict(rows=[dict(row,source='club_256',estimate=135)])
        self.assertEqual(compare(new,dict(rows=[row]))['new_estimates'],{'club_256':1})
        with self.assertRaises(ValueError):
            compare(new,dict(rows=[dict(row,pa=125)]))

    def test_global(self):
        from tools.coownership_judgment import global_view,LoadError
        from struct import pack_into
        from unittest.mock import Mock
        mem,index=Mock(),Mock()
        p,q=65536,67000
        buf=bytearray(68000)
        for addr,value in [(p,0x15b09cc),(p+4,0x15b0adc),(p+52,0x15b06e4),
                           (p+44,q),(q,0x1510144),(p+72,0xffffffff)]:
            pack_into('<I',buf,addr,value)
        buf[q+56:q+58]=bytes([50,78])
        mem.read.side_effect=lambda a,n:bytes(buf[a:a+n])
        index.resolve.return_value=()
        staff=global_view(mem,index,p)
        self.assertEqual((staff['id'],staff['judging_pa']),(-1,16))
        buf[q]=0
        with self.assertRaises(LoadError):
            global_view(mem,index,p)
