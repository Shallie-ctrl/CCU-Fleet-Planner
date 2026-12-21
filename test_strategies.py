import json,time,unittest
from pathlib import Path
from strategies import compare,reference,archived
from engine import catalog,solve
d=json.loads(Path(__file__).with_name('seed.json').read_text('utf8'))
p,a=catalog(d['data'],d['ships'])
s=dict(targets=['Galaxy'],wb=True,lti=True,feed=True,credit=0,items=[])
def check(x):
    return {k:x[k] for k in ('src','dst','wb','lti','cents')}|dict(at=time.time(),qty=1,ok=True)
def runplan(state):
    return compare(state,p,a,d['data']['history'],[],d['data']['checkedAt'])
class StrategyTests(unittest.TestCase):
    def test_collection(self):
        r=runplan(s)
        self.assertEqual((r['collect']['cash'],r['collect']['wb']),(32000,9000))
        self.assertIsNone(r['checked'])
    def test_block(self):
        b=solve(p,a,s)
        z=check(b['path'][-1])
        new=solve(p,a,dict(s,checks=[dict(z,ok=False)]))
        self.assertFalse(any(x['src']==z['src'] and x['dst']==z['dst'] and x['wb'] for x in new['path']))
    def test_expiry(self):
        v=[check(x) for x in solve(p,a,s)['path']]
        self.assertEqual(runplan(dict(s,checks=v))['checked']['cash'],32000)
        v[0]['at']-=3601
        self.assertIsNone(runplan(dict(s,checks=v))['checked'])
    def test_qty(self):
        v=[check(x) for x in solve(p,a,s)['path']]
        self.assertIsNone(runplan(dict(s,targets=['Galaxy']*2,checks=v))['checked'])
    def test_asgard(self):
        r=runplan(dict(s,targets=['Asgard']))
        self.assertEqual(r['refs'][0]['low'],32500)
        self.assertEqual(r['collect']['path'][-1]['kind'],'Offenes Ziel')
        self.assertEqual(r['collect']['path'][-1]['wb'],False)
    def test_standalone(self):
        self.assertFalse(archived(p,a,[(200,[x for x in a if not x['ccu']])]))
    def test_archive(self):
        old=[dict(x,cents=35000) if x['dst']=='Galaxy' and x['wb'] else x for x in a]
        self.assertEqual(archived(p,a,[(200,old)])[0]['cents'],35000)
        self.assertFalse(archived(dict(p,Galaxy=42000),a,[(200,old)]))
    def test_strict_manual_excluded(self):
        item=dict(kind='Angebot',dst='Galaxy',src='',cents=300,wb=False,lti=True,qty=5)
        self.assertIsNone(runplan(dict(s,items=[item]))['checked'])
    def test_no_wb(self):
        r=runplan(dict(s,wb=False))
        self.assertIsNone(r['collect'])

class FourModes(unittest.TestCase):
    def test_ironclad_pair(self):
        for name in ['Ironclad','Ironclad Assault']:
            state=dict(s,targets=[name])
            self.assertIsNone(solve(p,a,state))
            r=runplan(state)
            self.assertIsNone(r['checked'])
            self.assertEqual(r['collect']['path'][-1]['kind'],'Offenes Ziel')
            self.assertEqual(r['theory']['cash'],p[name])
            self.assertEqual(r['theory']['path'][-1]['kind'],'Theoretisch')
            self.assertTrue(all(not row['url'] for row in r['theory']['path']))
            self.assertTrue(r['reasons'])
    def test_estimate_is_not_confirmed(self):
        state=dict(s,targets=['Liberator'])
        raw=solve(p,a,state)
        self.assertTrue(raw)
        self.assertIsNone(runplan(state)['checked'])
        self.assertEqual(runplan(dict(state,checks=list(map(check,raw['path']))))['checked']['cash'],raw['cash'])
    def test_two_terminals(self):
        names=['Galaxy','Liberator','Ironclad']
        result=runplan(dict(s,targets=names))
        for mode in ('theory','collect','past'):
            rows=result[mode]['path']
            self.assertEqual([x['dst'] for x in rows if not x['src']],['Skylark']*3)
            self.assertEqual([next(x['dst'] for x in reversed(rows) if x['index']==i) for i in range(3)],names)
    def test_offline(self):
        state=dict(s,targets=['Ironclad'],feed=False,wb=False)
        r=runplan(state)
        self.assertIsNone(r['collect'])
        self.assertIsNone(r['checked'])
        self.assertTrue(r['theory'])
        self.assertFalse(any(x['wb'] for x in r['theory']['path']))
    def test_missing_bridge_and_limited_stock(self):
        x=dict(src='B',dst='C',kind='Hangar',policy='use',qty=1,wb=False,lti=False,cents=900)
        start=dict(dst='A',ccu=False,cents=1000,wb=False,lti=True,url='',qty=0)
        state=dict(s,targets=['C','C'],items=[x],credit=500)
        r=compare(state,{'A':1000,'B':2000,'C':3000},[start],{'B':[],'C':[]},[],0)
        for key in ('theory','collect'):
            self.assertEqual(r[key]['cash'],4500)
            self.assertEqual(sum(row['kind']=='Hangar' for row in r[key]['path']),1)
        self.assertIn('Warten',[row['kind'] for row in r['collect']['path']])
    def test_protected(self):
        x=dict(src='',dst='Galaxy',kind='Hangar',policy='keep',qty=1,wb=False,lti=True,cents=0)
        r=runplan(dict(s,targets=['Ironclad'],items=[x]))
        for key in ('theory','collect'):
            self.assertFalse(any(row['kind']=='Hangar' for row in r[key]['path']))
    def test_invalid_goal(self):
        r=runplan(dict(s,targets=['Ironglad']))
        self.assertIsNone(r['theory'])
        self.assertIn('Schreibweise',r['reasons'][0]['notes'][0])
    def test_no_assumed_lti_without_evidence(self):
        r=compare(dict(s,targets=['B']),{'A':100,'B':200},[],{},[],0)
        self.assertIsNone(r['theory'])
        self.assertIn('LTI',r['errors'][0])
    def test_history_is_not_live(self):
        regular=dict(dst='Z',ccu=True,cents=6000,wb=False,lti=False,url='',qty=0)
        start=dict(regular,dst='A',ccu=False,lti=True,cents=1000)
        r=compare(dict(s,targets=['Z']),{'A':1000,'Z':6000},[start],{'Z':[]},
                  [(123,[regular,dict(regular,wb=True,cents=5000)])],0)
        self.assertEqual(r['collect']['cash'],6000)
        self.assertEqual(r['past']['cash'],5000)
        self.assertEqual(r['past']['path'][-1]['kind'],'Früheres CCU')
        self.assertIsNone(r['checked'])
    def test_blocked_reference_hop(self):
        r=runplan(dict(s,targets=['Ironclad']))
        block=dict(check(r['theory']['path'][-1]),ok=False)
        tested=runplan(dict(s,targets=['Ironclad'],checks=[block]))
        for row in (tested['theory'] or {}).get('path',[]):
            self.assertNotEqual((row['src'],row['dst']),(block['src'],block['dst']))
if __name__=='__main__':unittest.main()
