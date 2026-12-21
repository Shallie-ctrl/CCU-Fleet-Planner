"""Run from the separately verified new distribution, outside the installed app."""
from pathlib import Path
import os, shutil, subprocess, sys, time, uuid, traceback, json
import chains, updater, delivery

def wait_idle():
    import ctypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateEventW.restype=ctypes.c_void_p
    for _ in range(120):
        ctypes.set_last_error(0)
        handle=k.CreateEventW(None,False,False,'Local\\CCU02Open')
        if not handle:raise OSError('Programmsperre nicht verfügbar')
        existing=ctypes.get_last_error()==183
        if not existing:return k,ctypes.c_void_p(handle)
        k.CloseHandle(ctypes.c_void_p(handle))
        time.sleep(.25)
    raise RuntimeError('Planer noch aktiv')

def replace_db(db,backup):
    if any(Path(str(db)+suffix).exists() for suffix in ('-wal','-shm','-journal')):
        raise RuntimeError('Datenbank noch aktiv')
    tmp=db.with_suffix('.restore-'+uuid.uuid4().hex)
    shutil.copyfile(backup,tmp)
    tmp.replace(db)

def apply(home,target):
    root=updater.ROOT
    db=home/'planner.sqlite'
    journal=home/'update-journal.json'
    marker=home/('ready-'+uuid.uuid4().hex)
    previous=target.with_name('CCU-previous-'+uuid.uuid4().hex)
    stage=target.with_name('CCU-stage-'+uuid.uuid4().hex)
    def record(state):
        tmp=journal.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(state=state,previous=str(previous),stage=str(stage),
                            backup=str(backup),version=delivery.VERSION)),encoding='utf8')
        tmp.replace(journal)
    k,guard=wait_idle()
    swapped=False
    launched=False
    try:
        if journal.exists():raise RuntimeError('Offene Wiederherstellung prüfen')
        if not (target/'FleetPlanner.exe').is_file():raise RuntimeError('Installationsordner fehlt')
        backup=chains.snapshot(db,True)
        record('preparing')
        for name in updater.verify(root):
            dest=stage/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/name,dest)
        updater.verify(stage)
        test=root.parent/'Probe'
        test.mkdir()
        shutil.copyfile(backup,test/'planner.sqlite')
        updater.probe(stage,test)
        record('switching')
        target.rename(previous)
        swapped=True
        stage.rename(target)
        updater.verify(target)
        updater.probe(target,test)
        record('starting')
        k.CloseHandle(guard)
        guard=None
        proc=subprocess.Popen([str(target/'FleetPlanner.exe')],cwd=target,
                              env=dict(os.environ,CLIN_HEALTH=marker.name))
        launched=True
        for _ in range(180):
            if proc.poll() is not None:break
            if marker.exists() and marker.read_text()==delivery.VERSION:
                marker.unlink()
                (home/('blocked-'+delivery.VERSION)).unlink(missing_ok=True)
                record('ready')
                journal.unlink()
                return
            time.sleep(.5)
        if proc.poll() is None:
            k.OpenEventW.restype=__import__('ctypes').c_void_p
            h=k.OpenEventW(2,False,'Local\\CCU02Exit')
            if h:
                h=__import__('ctypes').c_void_p(h)
                k.SetEvent(h)
                k.CloseHandle(h)
            proc.wait(timeout=20)
        raise RuntimeError('Bereitschaftsprüfung fehlgeschlagen')
    except BaseException:
        if swapped:
            try:(home/('blocked-'+delivery.VERSION)).touch()
            except OSError:pass
            if not guard:k,guard=wait_idle()
            if target.exists():target.rename(target.with_name('CCU-failed-'+uuid.uuid4().hex))
            previous.rename(target)
            if launched:replace_db(db,backup)
        if 'backup' in locals() and journal.exists():journal.unlink()
        if guard:k.CloseHandle(guard)
        if (target/'FleetPlanner.exe').exists():
            subprocess.Popen([str(target/'FleetPlanner.exe')],cwd=target)
        raise

if __name__=='__main__':
    home=Path.home()/'.ccu-fleet'
    from version_info import install_path
    target=install_path(home)
    with (home/'updates.log').open('a',encoding='utf8') as log:
        try:
            apply(home,target)
            print('Update erfolgreich',delivery.VERSION,file=log)
        except Exception:
            traceback.print_exc(file=log)
            sys.exit(1)

