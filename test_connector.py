import base64,hashlib,io,json,sqlite3,struct,unittest
from pathlib import Path
import connector as fc
from inventory import normalize

ROW=dict(id='742',dst='Galaxy',src='',kind='Hangar',insurance='LTI',melt=10000,cents=0,wb=False)

class Connector(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.c.execute('create table kv(k text primary key,v text)')
        self.action('connect',account='test')
        self.hello()
    def action(self,op,**kw):
        with self.c:
            return fc.action(self.c,dict(op=op,**kw),{},lambda s:[normalize(x) for x in s['items']])
    def hello(self):
        with self.c:
            self.session=fc.native(self.c,dict(op='hello',v=1))['session']
    def send(self,*rows):
        with self.c:
            fc.native(self.c,dict(op='send',v=1,session=self.session,rows=list(rows)))
        return self.action('status')['ticket']
    def accept(self,*rows):
        return self.action('accept',ticket=self.send(*rows))
    def state(self):
        return json.loads(self.c.execute("select v from kv where k='state'").fetchone()[0])
    def test_merge(self):
        self.accept(ROW)
        s=self.state()
        s['items'][0].update(eur=28800,notes='Privat',policy='upgrade')
        with self.c:self.c.execute("update kv set v=? where k='state'",(json.dumps(s),))
        self.assertEqual(self.accept(ROW)['report']['added'],0)
        self.accept(dict(ROW,insurance='Unbekannt'))
        x,=self.state()['items']
        self.assertEqual((x['eur'],x['notes'],x['policy'],x['conflict']),(28800,'Privat','keep',True))
    def test_partial(self):
        self.accept(ROW,dict(ROW,id='743'),dict(ROW,kind='Buyback',cents=2000))
        self.accept(ROW)
        self.assertEqual(len(self.state()['items']),3)
    def test_accounts(self):
        self.accept(ROW)
        self.action('connect',account='second')
        self.assertFalse(self.state()['items'])
        with self.assertRaises(ValueError):self.send(ROW)
        self.hello()
        self.accept(dict(ROW,dst='Ironclad'))
        self.action('connect',account='test')
        self.assertEqual([x['dst'] for x in self.state()['items']],['Galaxy'])
    def test_revoke(self):
        ticket=self.send(ROW)
        self.action('disconnect')
        with self.assertRaises(ValueError):self.action('accept',ticket=ticket)
        with self.assertRaises(ValueError):self.hello()
        self.assertFalse(self.state()['items'])
    def test_preview(self):
        ticket=self.send(ROW)
        with self.assertRaises(ValueError):self.send(ROW)
        with self.assertRaises(ValueError):self.action('accept',ticket='stale')
        self.action('discard',ticket=ticket)
        self.assertFalse(self.state()['items'])
    def test_invalid(self):
        for row in [ROW,dict(ROW,id=''),dict(ROW,id='17',cookie='x'),dict(ROW,id='18',cents=1),dict(ROW,id='19',melt=-1)]:
            with self.assertRaises(ValueError):self.send(ROW,row)
        self.assertNotIn('pending',self.action('status'))
        with self.assertRaises(ValueError):fc.receive(io.BytesIO(struct.pack('<I',200001)))
        with self.assertRaises(ValueError):fc.receive(io.BytesIO(struct.pack('<I',4)+b'{}'))
    def test_protocol(self):
        with self.assertRaises(ValueError):fc.native(self.c,dict(v=2,op='hello'))
        self.assertEqual(fc.receive(io.BytesIO(struct.pack('<I',2)+b'{}')),{})
    def test_identity(self):
        m=json.loads(Path('HangarImport/manifest.json').read_text('utf8'))
        digest=hashlib.sha256(base64.b64decode(m['key'])).hexdigest()
        self.assertIn(''.join(chr(97+int(ch,16)) for ch in digest[:32]),fc.ORIGIN)
        self.assertNotIn('background',m)
        self.assertNotIn('host_permissions',m)
        for id in (fc.ORIGIN,fc.GECKO):self.assertIn(id,Path('launcher.c').read_text('utf8'))
