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
if __name__=='__main__':unittest.main()
