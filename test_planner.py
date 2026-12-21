import unittest,json
from pathlib import Path
from engine import solve,catalog
def item(dst,price=0,src='',wb=False,lti=False,kind='Angebot',qty=1):
    return dict(policy="use" if src else "upgrade",dst=dst,src=src,cents=price,kind=kind,lti=lti,wb=wb,qty=qty)
class Tests(unittest.TestCase):
    def plan(self,items,targets=['B'],**settings):
        return solve({},[],dict(dict(items=items,targets=targets,credit=0,lti=True,wb=True,feed=False),**settings))
    def test_wb_not_lti(self):self.assertIsNone(self.plan([item('B',100,wb=True)]))
    def test_wb_cash(self):
        r=self.plan([item('A',3000,lti=True),item('B',500,'A',True)],credit=9000)
        self.assertEqual((r['used'],r['cash']),(3000,500))
    def test_credit_beats_wb(self):
        r=self.plan([item('B',500,wb=True,lti=True),item('B',700,lti=True)],credit=300)
        self.assertEqual(r['cash'],400)
    def test_global(self):
        r=self.plan([item('A',kind='Hangar',lti=True),item('B',100,'A'),item('C',200,'A'),item('B',200,lti=True),item('C',1000,lti=True)],['B','C'])
        self.assertEqual(r['total'],400)
    def test_once(self):
        self.assertIsNone(self.plan([item('A',lti=True,qty=2),item('B',src='A',kind='Hangar')],['B','B']))
    def test_credit_once(self):
        self.assertEqual(self.plan([item('B',500,lti=True,qty=2)],['B','B'],credit=300)['cash'],700)
    def test_buyback(self):self.assertIsNone(self.plan([item('B',lti=True,kind='Buyback')]))
    def test_off(self):self.assertIsNone(self.plan([item('B',100,lti=True,wb=True)],wb=False))
    def test_owned_wb(self):
        self.assertEqual(self.plan([item('B',100,lti=True,wb=True,kind='Hangar')],wb=False)['cash'],0)
    def test_lti_upgrade(self):
        self.assertEqual(self.plan([item('A',100),item('B',200,'A',lti=True)])['cash'],300)
    def test_snapshot(self):
        d=json.loads(Path(__file__).with_name('seed.json').read_text('utf8'))
        p,a=catalog(d['data'],d['ships'])
        s=dict(wb=True,credit=0,items=[],targets=['Galaxy'],feed=True,lti=True)
        self.assertEqual(solve(p,a,s)['cash'],32000)
        self.assertIsNone(solve(p,a,dict(s,targets=['Asgard'])))
        self.assertEqual(solve(p,a,dict(s,credit=10000))['cash'],22000)
if __name__=='__main__':unittest.main()
