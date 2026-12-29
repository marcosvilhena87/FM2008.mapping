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

class FinanceLink(unittest.TestCase):
    def test_links(self):
        from unittest.mock import Mock,patch
        from src.fm2008.loader import LoadError
        from tools.coownership_finance import finance_link
        c,f,n=100000,200000,300000
        index=Mock()
        index.resolve.return_value=(n,)
        words={c+284:f,c+220:n,f:0x15994b4,f+8:c}
        with patch('src.fm2008.loader.word',side_effect=lambda mem,p:words[p]):
            for tag,name in [(0x15996c4,'CLUB'),(0x15eb544,'LEAGUE_BODY_CLUB')]:
                words[c]=tag
                self.assertEqual(finance_link(None,index,c),(f,n,name,'CLUB_FINANCE'))
            with patch.dict(words,{f:0x0159865C}):
                self.assertEqual(finance_link(None,index,c)[3],'CLUB_FINANCE_BASE')
                with patch.dict(words,{f+8:0}), self.assertRaisesRegex(LoadError,'Proprietário'):
                    finance_link(None,index,c)
            for addr,msg in [(c,'Classe Club'),(c+284,'Ponteiro'),(f,'Classe financeira'),
                             (f+8,'Proprietário'),(c+220,'Nação')]:
                with patch.dict(words,{addr:0}), self.assertRaisesRegex(LoadError,msg):
                    finance_link(None,index,c)

    def test_base_no_extended_reads(self):
        from tools.coownership_finance import finance_fields
        def fail(*args):
            self.fail('Leitura do layout estendido')
        self.assertEqual(finance_fields(fail,100000,'CLUB_FINANCE_BASE'),
                         dict(method28='0x00CD2B10',constant50=1000,constant54=1000))
        with self.assertRaises(ValueError):
            finance_fields(fail,100000,'outro')
        full=finance_fields(lambda p,i:{184:2000,192:1500,252:400}[i],100000,'CLUB_FINANCE')
        self.assertEqual(full['room'],900)
