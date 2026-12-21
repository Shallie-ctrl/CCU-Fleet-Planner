import unittest
from inventory import normalize,merge,buyback
from engine import solve

def row(**overrides):
    return dict(dict(kind='Hangar',src='',dst='Galaxy',qty=1,lti=True,cents=0,wb=False,insurance='LTI',melt=None,notes='',syncId='a'*64),**overrides)
def setup(*items):
    return dict(items=[normalize(x) for x in items],targets=['Galaxy'],lti=True,wb=True,feed=False,credit=0)
def run(s):return solve({},[],s)
class Inventory(unittest.TestCase):
    def test_old_locked(self):
        self.assertIsNone(run(setup(row())))
    def test_token(self):
        with self.assertRaises(ValueError):setup(row(policy='token',lti=False))
    def test_done(self):
        s=setup(row(policy='done'),row(kind='Angebot',src='Galaxy',dst='Liberator',cents=100))
        self.assertEqual(run(s)['cash'],0)
        self.assertIsNone(run(dict(s,targets=['Liberator'])))
    def test_melt_not_credit(self):
        self.assertIsNone(run(setup(row(policy='melt',melt=10000))))
    def test_ccu(self):
        a=row(dst='A',policy='token')
        b=row(src='A',lti=False)
        self.assertIsNone(run(setup(a,b)))
        self.assertEqual(run(setup(a,dict(b,policy='use')))['cash'],0)
    def test_quote(self):
        s=setup(row(kind='Buyback',policy='quote',cents=1000))
        s['credit']=5000
        self.assertIsNone(run(s))
        self.assertEqual(run(buyback(s))['cash'],1000)
    def test_free_buyback(self):
        with self.assertRaises(ValueError):setup(row(kind='Buyback',policy='quote'))
    def test_dedup(self):
        s=setup()
        merge(s,[row()]);merge(s,[row()])
        self.assertEqual(len(s['items']),1)
        self.assertIsNone(run(s))
    def test_changed(self):
        s=setup()
        merge(s,[row()])
        s['items'][0]['policy']='upgrade'
        merge(s,[row(lti=False)])
        self.assertTrue(s['items'][0]['conflict'])
        self.assertIsNone(run(s))
    def test_manual(self):
        s=setup(row(syncId=None,eur=28879,melt=15000))
        merge(s,[row(dst='Asgard')])
        self.assertEqual(s['items'][0]['eur'],28879)
        self.assertEqual(s['items'][0]['melt'],15000)
    def test_ignored(self):
        s=setup();s['ignored']=['a'*64];merge(s,[row()])
        self.assertEqual(s['items'],[])
