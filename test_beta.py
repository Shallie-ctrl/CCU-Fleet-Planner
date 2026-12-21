import os,tempfile,unittest,sqlite3,sys,json,shutil
from pathlib import Path
import chains,updater,notifications
from contextlib import closing
from xml.etree import ElementTree

class Beta(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.rows=[['Skylark',True,True],['Hyūn',True,False],['Galaxy',False,False]]

    def test_roundtrip(self):
        self.assertEqual(chains.decode('ccufleet://import/'+chains.encode(self.rows)),self.rows)
        self.assertEqual(chains.decode(json.dumps(self.rows)),self.rows)

    def test_invalid(self):
        for v in ['file:///bad','CCU1.A','[]','x'*100001,json.dumps(self.rows*2),'[["a",0,true]]','[["x",false,true,"secret"]]']:
            with self.assertRaises(ValueError):chains.decode(v)

    def test_reopen_backup(self):
        p=self.home/'planner.sqlite'
        with closing(sqlite3.connect(p)) as c,c:
            chains.action(c,dict(op='save',name='Privat',rows=self.rows),None)
        backup=chains.snapshot(p)
        with closing(sqlite3.connect(backup)) as c:
            r=chains.action(c,dict(op='list'),None)[0]
            self.assertEqual(r['rows'],self.rows)
            chains.action(c,dict(op='archive',id=r['id']),None)
            self.assertTrue(chains.action(c,dict(op='list'),None)[0]['hidden'])

    def test_rollback(self):
        stage=self.home/'stage';target=self.home/'app'
        stage.mkdir();target.mkdir()
        (target/'old').touch()
        with self.assertRaises(RuntimeError):updater.switch(stage,target,lambda _:self.fail_probe())
        self.assertTrue((target/'old').exists())
        self.assertTrue(stage.exists())

    def fail_probe(self):raise RuntimeError()

    def test_backend(self):
        updater.probe(updater.ROOT,self.home,sys.executable)

    def test_popup(self):
        ElementTree.fromstring(Path('popup.ps1').read_text('utf8').split("@'")[1].split("'@")[0].strip())
        step=dict(src='A',dst='B',wb=True,kind='CCU geschätzt',cents=500)
        e=notifications.improvement(dict(path=[],cash=4000),dict(path=[step],cash=500))
        self.assertIn('35,00',e['saving'])

    def test_bad_release(self):
        (self.home/'manifest.json').write_text(json.dumps(dict(version='0.5.0-beta.3',files={x:'bad' for x in updater.REQUIRED})))
        with self.assertRaises(ValueError):updater.verify(self.home)

    def test_release(self):
        import releases
        for bad in ['https://x','a/b?key','../x','x/..']:
            with self.assertRaises(ValueError):releases.repository(bad)
        self.assertIsNone(releases.latest('a/b',lambda url:dict(tag_name='v0.4.99')))
        self.assertIsNone(releases.latest('a/b',lambda url:dict(tag_name='v1.0.0',draft=True)))
        self.assertEqual(releases.latest('a/b',lambda url:dict(tag_name='v0.5.0'))['url'],'https://github.com/a/b/releases/tag/v0.5.0')

    def test_restore(self):
        import restore
        db=self.home/'planner.sqlite'
        with closing(sqlite3.connect(db)) as c,c:
            chains.action(c,dict(op='save',name='Original',rows=self.rows),None)
        b=Path(chains.snapshot(db))
        with closing(sqlite3.connect(db)) as c,c:c.execute('delete from routes')
        with self.assertRaises(RuntimeError):restore.restore(db,b,lambda tmp:self.fail_probe())
        def probe(tmp):
            (tmp/'planner.sqlite').write_bytes(b'test')
        restore.restore(db,b,probe)
        self.assertEqual(db.read_bytes(),b.read_bytes())
        self.assertEqual(len(list(b.parent.glob('manuell*'))),1)
