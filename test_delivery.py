import io,hashlib,zipfile,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
import delivery,market,updater,apply_release

class Delivery(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
    def test_channels(self):
        rows=[dict(tag_name=t) for t in ('v0.5.0-beta.2','v0.5.0-beta.10','v0.4.99','bad')]
        fetch=lambda _:rows
        self.assertIsNone(delivery.discover('a/b',fetch))
        self.assertEqual(delivery.discover('a/b',fetch,True)['tag'],'v0.5.0-beta.10')
        rows.append(dict(tag_name='v0.5.0'))
        self.assertEqual(delivery.discover('a/b',fetch,True)['tag'],'v0.5.0')
    def test_origin(self):
        item=dict(tag_name='v0.6.0',assets=[dict(name='CCU_Fleet_Planner_0.6.0_Win64.zip',size=80,state='uploaded',digest='sha256:'+'1'*64)])
        with patch.object(delivery,'TRUSTED_REPO','a/b'):
            self.assertNotIn('download',delivery.discover('other/project',lambda _:[item]))
            self.assertIn('download',delivery.discover('a/b',lambda _:[item]))
            item['assets'][0]['digest']=None
            self.assertNotIn('download',delivery.discover('a/b',lambda _:[item]))
    def test_truncation_or_corruption(self):
        payload=b'abc'
        for i,b in enumerate((b'ab',b'abcd',b'acc')):
            with self.assertRaises(ValueError):
                delivery.receive(io.BytesIO(b),self.root/str(i),dict(size=3,sha=hashlib.sha256(payload).hexdigest()),lambda v:None)
    def test_corrupt_zip(self):
        with self.assertRaises(zipfile.BadZipFile):delivery.unpack(io.BytesIO(b'bad'),self.root/'app','1.0.0')
    def test_paths(self):
        for n in ('../escape','C:/x','CON','file.','folder\\file','/root'):
            f=self.root/'test.zip'
            with zipfile.ZipFile(f,'w') as z:z.writestr(n,b'')
            with self.assertRaises(ValueError):delivery.unpack(f,self.root/'app','1.0.0')
    def test_missing_manifest(self):
        f=self.root/'missing.zip'
        with zipfile.ZipFile(f,'w') as z:z.writestr('valid.txt',b'')
        with self.assertRaisesRegex(ValueError,'Manifest fehlt'):delivery.unpack(f,self.root/'app','1.0.0')
    def test_backup_busy(self):
        db=self.root/'planner.sqlite'
        prev=self.root/'bak'
        db.write_bytes(b'current')
        prev.write_bytes(b'previous')
        busy=Path(str(db)+'-wal')
        busy.touch()
        with self.assertRaises(RuntimeError):apply_release.replace_db(db,prev)
        self.assertEqual(db.read_bytes(),b'current')
        busy.unlink()
        apply_release.replace_db(db,prev)
        self.assertEqual(db.read_bytes(),b'previous')
    def test_market_match(self):
        html='<a href="/de/star-citizen/asgard-standalone-ship">A</a><a href="https://invalid.example/de/star-citizen/galaxy-standalone-ship">x</a>'
        self.assertEqual(list(market.products(['Asgard','Asgard Special','Galaxy'],html)),['Asgard'])
    def test_quote(self):
        def html(name):
            return '<script type="application/ld+json">'+json.dumps({'@type':'Product','name':name,'offers':{'@type':'Offer','price':'17.20','priceCurrency':'EUR'}})+'</script>'
        self.assertEqual(market.quote('Sample','url',html('Sample - Standalone Ship'))['price'],17.2)
        with self.assertRaises(ValueError):market.quote('Sample','url',html('Sample Special - Standalone Ship'))
    def test_missing_package_files(self):
        with zipfile.ZipFile(self.root/'t.zip','w') as z:z.writestr('manifest.json',json.dumps(dict(files={},version=delivery.VERSION)))
        with self.assertRaises(ValueError):delivery.unpack(self.root/'t.zip',self.root/'app',delivery.VERSION)

    def simulate(self,success):
        import sqlite3,os
        from contextlib import closing
        from unittest.mock import Mock
        import chains
        home=self.root/'profile'
        home.mkdir()
        target=self.root/'old'
        target.mkdir()
        (target/'FleetPlanner.exe').touch()
        (target/'old.txt').touch()
        source=self.root/'source'
        source.mkdir()
        (source/'FleetPlanner.exe').touch()
        db=home/'planner.sqlite'
        with closing(sqlite3.connect(db)) as c,c:
            c.execute('create table hangar(name text)')
            c.execute("insert into hangar values ('Asgard')")
        def start(*args,**kwargs):
            if 'env' in kwargs:
                with closing(sqlite3.connect(db)) as c,c:c.execute("insert into hangar values ('migration')")
                if success:(home/kwargs['env']['CLIN_HEALTH']).write_text(delivery.VERSION)
            return Mock(poll=lambda:None if success else 1)
        with patch.object(updater,'ROOT',source),patch.object(updater,'verify',return_value=['FleetPlanner.exe']),patch.object(updater,'probe'),patch.object(apply_release,'wait_idle',return_value=(Mock(),1)),patch.object(apply_release.subprocess,'Popen',side_effect=start):
            if success:apply_release.apply(home,target)
            else:
                with self.assertRaises(RuntimeError):apply_release.apply(home,target)
        self.assertEqual((target/'old.txt').exists(),not success)
        with closing(sqlite3.connect(db)) as c:
            self.assertEqual(c.execute('select * from hangar').fetchall(),[('Asgard',)]+([('migration',)] if success else []))
        self.assertEqual(json.loads((home/'last-update.json').read_text('utf8'))['status'],'ready' if success else 'rollback')
        self.assertFalse((home/'update-journal.json').exists())
        self.assertEqual((home/('blocked-'+delivery.VERSION)).exists(),not success)
    def test_simulated_restart(self):self.simulate(True)
    def test_simulated_rollback(self):self.simulate(False)

