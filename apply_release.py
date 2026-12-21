"""Run from the separately verified new distribution, outside the installed app."""
from pathlib import Path
import os, shutil, subprocess, sys, time, uuid, traceback, json
import chains, updater, delivery

def wait_backend():
    # Upgrades from 4.2 have no PID. The shared application event still applies.
    pid=os.environ.pop('CLIN_PREVIOUS_PID','')
    if not pid.isdecimal() or os.name!='nt':return
    import ctypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.restype=ctypes.c_void_p
    h=k.OpenProcess(0x100000,False,int(pid))
    if not h:return
    handle=ctypes.c_void_p(h)
    try:
        if k.WaitForSingleObject(handle,30000)!=0:
            raise RuntimeError('Der bisherige Hintergrundserver ist noch aktiv.')
    finally:k.CloseHandle(handle)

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

def profile_state(db):
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        if c.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:
            raise RuntimeError('Datenbankprüfung fehlgeschlagen')
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        settings={}
        if 'kv' in tables:
            settings={k:json.loads(v) for k,v in c.execute("SELECT k,v FROM kv WHERE k IN ('state','marks','ui3','updates3','connector43')")}
        routes=c.execute('SELECT id,name,body,hidden FROM routes ORDER BY id').fetchall() if 'routes' in tables else []
        return settings,routes

def explanation(exc):
    if getattr(exc,'winerror',None)==5:return 'Ordnerzugriff verweigert (WinError 5). Berechtigungen und offene Programme prüfen.'
    if getattr(exc,'winerror',None) in (32,33):
        return ('Windows hält den Programmordner gesperrt (WinError '+str(exc.winerror)+'). '
                'Diagnosefenster und Konsolen im Programmordner schließen. '
                'Danach in den Einstellungen manuell erneut installieren.')
    return type(exc).__name__+' · '+str(exc)[:320]

def note(home,text):
    try:
        with (home/'updates.log').open('a',encoding='utf8') as f:
            print(time.strftime('%Y-%m-%d %H:%M:%S'), delivery.VERSION, text, file=f)
    except OSError:pass

def receipt(home,status,old,target,reason=''):
    try:
        tmp=home/'last-update.tmp'
        tmp.write_text(json.dumps(dict(status=status,reason=reason,previous=old,version=delivery.VERSION,
                            path=str(target),time=int(time.time()*1000))),encoding='utf8')
        tmp.replace(home/'last-update.json')
    except OSError:pass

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
    def report(text):
        note(home,text)
    def move(a,b):
        updater.move_folder(a,b,report)
    old='?'
    guard=None
    own_journal=False
    own_stage=False
    activated=False
    swapped=False
    launched=False
    try:
        report('Warte auf das Ende des Planers')
        wait_backend()
        k,guard=wait_idle()
        if journal.exists():raise RuntimeError('Offene Wiederherstellung prüfen')
        if not (target/'FleetPlanner.exe').is_file():raise RuntimeError('Installationsordner fehlt')
        old=(target/'VERSION').read_text('ascii').strip() if (target/'VERSION').exists() else '?'
        backup=chains.snapshot(db,True)
        before=profile_state(backup)
        record('preparing')
        own_journal=True
        stage.mkdir()
        own_stage=True
        report('Paket und Profilkopie prüfen')
        for name in updater.verify(root):
            dest=stage/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/name,dest)
        updater.verify(stage)
        test=root.parent/'Probe'
        test.mkdir()
        shutil.copyfile(backup,test/'planner.sqlite')
        updater.probe(stage,test)
        if profile_state(test/'planner.sqlite')!=before:
            raise RuntimeError('Daten der Testmigration weichen ab')
        record('switching')
        report('Programmordner wechseln')
        move(target,previous)
        swapped=True
        move(stage,target)
        activated=True
        updater.verify(target)
        updater.probe(target,test)
        if profile_state(test/'planner.sqlite')!=before or profile_state(db)!=before:
            raise RuntimeError('Profildaten vor Neustart geändert')
        record('starting')
        report('Warte auf Bestätigung des Neustarts')
        k.CloseHandle(guard)
        guard=None
        proc=subprocess.Popen([str(target/'FleetPlanner.exe')],cwd=target,
                              env=dict(os.environ,CLIN_HEALTH=marker.name))
        launched=True
        for _ in range(180):
            if proc.poll() is not None:break
            if marker.exists() and marker.read_text()==delivery.VERSION:
                # A healthy launch must not roll back because a log file is busy.
                receipt(home,'ready',old,target)
                try:
                    record('ready')
                    journal.unlink()
                    marker.unlink(missing_ok=True)
                    (home/('blocked-'+delivery.VERSION)).unlink(missing_ok=True)
                except OSError as exc:report('Abschluss prüfen · '+str(exc))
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
    except BaseException as exc:
        reason=explanation(exc)
        report(reason)
        try:(home/('blocked-'+delivery.VERSION)).touch()
        except OSError as err:report('Sperrvermerk fehlgeschlagen · '+str(err))
        try:
            if swapped:
                if not guard:k,guard=wait_idle()
                if activated:
                    move(target,target.with_name('CCU-failed-'+uuid.uuid4().hex))
                move(previous,target)
                if launched:replace_db(db,backup)
            if own_stage and not activated and stage.is_dir():
                # Only this invocation's private staging directory. Never glob backups.
                try:shutil.rmtree(stage)
                except OSError as err:report('Restordner · '+str(err))
            if own_journal:journal.unlink(missing_ok=True)
            receipt(home,'rollback' if swapped else 'failed',old,target,reason)
        except BaseException as restore_error:
            receipt(home,'recovery',old,target,explanation(restore_error))
            report('Wiederherstellung offen. Sicherung und Journal bleiben erhalten.')
            raise
        finally:
            if guard:k.CloseHandle(guard)
        if guard and not journal.exists() and (target/'FleetPlanner.exe').is_file():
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
        except Exception as exc:
            traceback.print_exc(file=log)
            log.flush()
            if os.name=='nt':
                import ctypes
                msg='Update '+delivery.VERSION+' fehlgeschlagen.\n'+explanation(exc)
                if (home/'update-journal.json').exists():msg+='\nWiederherstellung prüfen. Sicherungen behalten.'
                msg+='\nProtokoll: '+str(home/'updates.log')
                ctypes.windll.user32.MessageBoxW(None,msg,'CCU Fleet Planner',0x10)
            sys.exit(1)

