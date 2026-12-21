"""Windows CI only. No shell shortcut or real profile changes."""
import os, subprocess, tempfile, sqlite3
from pathlib import Path
from contextlib import closing
import updater,delivery

def check():
    if os.name!='nt':
        raise RuntimeError('Windows erforderlich')
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        local=base/'Lokale Anwendungen'
        local.mkdir()
        profile=base/'Testprofil'
        profile.mkdir()
        archive=updater.ROOT.parent/f'CCU_Fleet_Planner_{delivery.VERSION}_Win64.zip'
        source=base/'Paket'
        delivery.unpack(archive,source,delivery.VERSION)
        target=local/'Mein Ordner ä'/'Flottenplaner'
        env=dict(os.environ,LOCALAPPDATA=str(local),CCU_HOME=str(profile))
        db=profile/'planner.sqlite'
        for i in range(2):
            subprocess.run([str(source/'runtime/python.exe'),'updater.py']+([str(target)] if not i else []),cwd=source,env=env,check=True,timeout=120)
            updater.verify(target)
            updater.probe(target,profile)
            with closing(sqlite3.connect(db)) as c,c:
                if not i:
                    c.execute("create table sentinel (label text)")
                    c.execute("insert into sentinel values ('Galaxy')")
                elif c.execute("select label from sentinel").fetchall()!=[('Galaxy',)]:
                    raise RuntimeError('Testdaten fehlen')
        if not list((profile/'Backups').glob('*.sqlite')) or not list(target.parent.glob('CCU-previous-*')):
            raise RuntimeError('Rückfallkopie fehlt')
if __name__=='__main__':check()
