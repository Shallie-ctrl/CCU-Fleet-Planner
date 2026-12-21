"""Offline cross-version integration test. Only use trusted local project builds."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,os,json,shutil
import updater,delivery,apply_release,chains

def run(previous,new,old_version="0.5.0-beta.4"):
    with TemporaryDirectory() as t:
        root=Path(t).resolve()
        target=root/'Flotte ä'
        home=root/'Profil'
        home.mkdir()
        stage=root/'stage'
        delivery.unpack(previous,target,old_version)
        delivery.unpack(new,stage,delivery.VERSION)
        assert delivery.version((target/'VERSION').read_text('ascii').strip())<delivery.version(delivery.VERSION)
        exe=None if os.name=='nt' else sys.executable
        subprocess.run([exe or str(target/'runtime/python.exe'),'-X','utf8','-c',"""
import planner as p
p.init()
s=dict(p.DEFAULT,targets=['Liberator'],items=[dict(kind='Hangar',src='',dst='Galaxy',qty=1,policy='keep',cents=0,eur=28800,wb=False,lti=True,insurance='LTI',melt=None,notes='Test')])
p.validate(s)
with p.db() as c:
    p.put(c,'state',s)
    p.put(c,'marks',['Galaxy'])
    p.put(c,'ui3',dict(tour=-1))
    p.put(c,'updates3',dict(beta=True,autoInstall=True))
    c.execute('CREATE TABLE routes(id TEXT PRIMARY KEY,name TEXT,body TEXT,hidden INTEGER)')
    c.execute('INSERT INTO routes VALUES(?,?,?,0)',('1','Test','[["Galaxy",false,true]]'))
"""],cwd=target,env=dict(os.environ,CCU_HOME=str(home)),check=True,timeout=40)
        db=home/'planner.sqlite'
        state=apply_release.profile_state(chains.snapshot(db,True))
        assert state[0]['state']['items'][0]['eur']==28800 and len(state[1])==1
        def verify(path):
            updater.verify(path)
            updater.probe(path,home,exe)
            assert apply_release.profile_state(db)==state
        verify(stage)
        def fail(path):
            verify(path)
            raise RuntimeError('Testabbruch')
        try:updater.switch(stage,target,fail)
        except RuntimeError as err:assert str(err)=='Testabbruch'
        else:raise AssertionError('Rollback fehlt')
        updater.verify(target,old_version)
        updater.switch(stage,target,verify)
        verify(target)
        print('Profil, Rollback und Versionswechsel OK',delivery.VERSION)

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
