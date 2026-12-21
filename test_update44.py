"""Exercise the actual handoff helper with real folders and an isolated SQLite profile."""
import ctypes, json, os, sqlite3, tempfile, unittest
from contextlib import closing
from datetime import date
from pathlib import Path
from unittest.mock import patch, Mock
import apply_release as app, updater, market

def sharing():
    e=PermissionError('Ordner wird noch verwendet')
    e.winerror=32
    return e

class Update44(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)
        self.home=base/'Profil'
        self.home.mkdir()
        self.db=self.home/'planner.sqlite'
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('CREATE TABLE kv(k TEXT PRIMARY KEY,v TEXT)')
            c.execute('INSERT INTO kv VALUES(?,?)',('state',json.dumps({'Galaxy':28800})))
        self.before=app.profile_state(self.db)
        self.target=base/'CCU Fleet Planner'
        self.target.mkdir()
        self.root=base/'update'/'App'
        self.root.mkdir(parents=True)
        for folder,v in [(self.root,updater.VERSION),(self.target,'0.5.0-beta.4.2')]:
            (folder/'VERSION').write_text(v)
            (folder/'FleetPlanner.exe').write_text('Test')
        self.original=base/'CCU-stage-old'
        self.original.mkdir()
        self.run_app=Mock()
        def launch(args,cwd,env=None):
            if env:(self.home/env['CLIN_HEALTH']).write_text(updater.VERSION)
            return Mock(poll=lambda:None)
        self.run_app.side_effect=launch

    def apply(self):
        with patch.object(app,'wait_idle',return_value=(Mock(),1)), patch.object(updater,'ROOT',self.root), \
             patch.object(updater,'verify',return_value=['VERSION','FleetPlanner.exe']), \
             patch.object(updater,'probe'),patch.object(app.subprocess,'Popen',self.run_app):
            app.apply(self.home,self.target)

    def verify(self,status):
        receipt=json.loads((self.home/'last-update.json').read_text('utf8'))
        self.assertEqual(receipt['status'],status)
        self.assertEqual(app.profile_state(self.db),self.before)
        self.assertEqual(list(self.home.parent.glob('CCU-stage-*')),[self.original])
        self.assertFalse((self.home/'update-journal.json').exists())
        self.assertEqual((self.home/('blocked-'+updater.VERSION)).exists(),status!='ready')
        self.assertEqual((self.target/'VERSION').read_text(),updater.VERSION if status=='ready' else '0.5.0-beta.4.2')
        self.assertEqual(self.run_app.call_count,1)

    def test_temporary(self):
        rename=Path.rename
        attempts=[]
        def locked(src,dst):
            if src==self.target:
                attempts.append(src)
                if len(attempts)<3:raise sharing()
            return rename(src,dst)
        with patch.object(Path,'rename',locked),patch('time.sleep'):
            self.apply()
        self.assertEqual(len(attempts),3)
        self.verify('ready')

    def test_permanent(self):
        with patch.object(Path,'rename',side_effect=sharing()),patch('time.monotonic',side_effect=[0,31]):
            with self.assertRaises(PermissionError):self.apply()
        self.verify('failed')
        self.assertIn('WinError 32',(self.home/'updates.log').read_text('utf8'))

    def test_second_move_fails(self):
        rename=Path.rename
        def fail(src,dst):
            if src.name.startswith('CCU-stage-'):raise ValueError('Abbruch')
            return rename(src,dst)
        with patch.object(Path,'rename',fail),self.assertRaises(ValueError):self.apply()
        self.verify('rollback')

    def test_unrelated_error(self):
        with patch.object(Path,'rename',side_effect=PermissionError('no access')) as rename,self.assertRaises(PermissionError):
            self.apply()
        self.assertEqual(rename.call_count,1)
        self.verify('failed')

    @unittest.skipUnless(os.name=='nt','Windows-Verzeichnissperre')
    def test_real_windows_handle(self):
        from ctypes import wintypes as w
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        fn=k.CreateFileW
        fn.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
        fn.restype=w.HANDLE
        handle=fn(str(self.target),0x81,3,None,3,0x02000000,None)
        self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
        notices=[]
        def release(text):
            notices.append(text)
            k.CloseHandle(w.HANDLE(handle))
        try:updater.move_folder(self.target,self.target.with_name('Moved'),release,seconds=4)
        finally:
            if not notices:k.CloseHandle(w.HANDLE(handle))
        self.assertTrue(notices)

    def test_fx_csv(self):
        stamp=date.today().isoformat()
        csv='CURRENCY,CURRENCY_DENOM,TIME_PERIOD,OBS_VALUE\nUSD,EUR,'+stamp+',1.19'
        self.assertEqual(market.euro_rate(Mock(side_effect=[OSError(),OSError(),csv])),[1.19,stamp])
        with self.assertRaises(ValueError):market.euro_rate(lambda *_:csv.replace('USD','JPY'))
