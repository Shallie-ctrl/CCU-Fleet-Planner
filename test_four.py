import os,sys,unittest,json,tempfile,sqlite3,subprocess
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from xml.etree import ElementTree
import updater,engine,browse
from version_info import install_path

class BetaFour(unittest.TestCase):
    def test_setup_layout(self):
        for file in ('setup.ps1','desktop.ps1'):
            data=Path(file).read_text('utf8').split("@'")[1].split("'@")[0].strip()
            ElementTree.fromstring(data)
    def test_custom_path(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,LOCALAPPDATA=t):
            root=Path(t)
            self.assertEqual(install_path(root),(root/'CLIN'/'CCU Fleet Planner').resolve())
            dest=root/'Umlaut ä'/'Planer'
            (root/'installation.json').write_text(json.dumps(dict(path=str(dest))))
            self.assertEqual(install_path(root),dest.resolve())
    def test_installer_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile=Path(tmp)/'Profil ü'
            for i in range(3):updater.probe(updater.ROOT,profile,sys.executable)
    def test_product_checks(self):
        x=dict(name='X',crewMin=4,crewMax=1,beds=-1,offers=[])
        browse.assess([x])
        self.assertIsNone(x['beds'])
        self.assertIsNone(x['crewMin'])
    def test_fleet(self):
        def row(src,dst,qty):
            return dict(src=src,dst=dst,qty=qty,cents=100,kind='Angebot',wb=False,lti=not src)
        state=dict(targets=['Galaxy','Liberator'],items=[row('','Galaxy',2),row('Galaxy','Liberator',1)],lti=True,wb=True,feed=False,credit=50)
        result=engine.solve({},[],state)
        self.assertEqual(result['cash'],250)
        state['items'][0]['qty']=1
        self.assertIsNone(engine.solve({},[],state))
        with self.assertRaises(ValueError):engine.verify_plan(result,state,[1,1])
    def test_pause(self):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([sys.executable,'-c',"""import planner as p,time
p.init()
with p.db() as c:p.put(c,'pause4',[1800,1,''])
assert not p.pause_state()[0]
with p.db() as c:p.put(c,'pause4',[-1,0,p.session_id])
assert p.pause_state()[0]
p.session_id='another'
assert not p.pause_state()[0]"""],env=dict(os.environ,CCU_HOME=t),check=True)
