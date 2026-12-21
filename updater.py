"""Offline installer for a separately extracted, trusted release."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,uuid,urllib.request,threading,queue,re
import chains
from version_info import VERSION,install_path
ROOT=Path(__file__).resolve().parent
REQUIRED={'uninstall.ps1','setup.ps1','VERSION','version_info.py','FleetPlanner.exe','runtime/python.exe','runtime/pythonw.exe','runtime/python313.dll',
          'runtime/python313.zip','runtime/python313._pth','ui.html','planner.py','seed.json',
          'pictures.json','engine.py','chains.py','inventory.py','strategies.py','notifications.py',
          'desktop.ps1','desktop.py','browse.py','popup.ps1','delivery.py','apply_release.py','market.py','HangarImport/manifest.json','HangarImport/scan.js','releases.py','CCU_Fleet_Planer.ico','updater.py'}

def verify(folder,expected=VERSION):
    spec=json.loads((folder/'manifest.json').read_text('utf8'))
    files=spec['files']
    if spec['version']!=expected or not REQUIRED<=files.keys():
        raise ValueError('Unvollständiges Manifest oder falsche Version')
    if (folder/'VERSION').read_text('ascii').strip()!=expected:
        raise ValueError('Paketversion stimmt nicht')
    for name,digest in files.items():
        path=folder/name
        if not path.resolve().is_relative_to(folder.resolve()) or '\\' in name or ':' in name or '..' in Path(name).parts or Path(name).is_absolute():
            raise ValueError('Unsicherer Pfad')
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Datei fehlt oder wurde verändert: '+name)
    return list(files)+['manifest.json']

def probe(folder,home,python=None):
    """Start the actual backend, with no background sync or writes to the user DB."""
    exe=python or folder/'runtime/python.exe'
    with subprocess.Popen([str(exe),'planner.py','--test','--probe'],cwd=folder,stdin=subprocess.PIPE,
            env=dict(os.environ,CCU_HOME=str(home)),stdout=subprocess.PIPE,text=True) as proc:
        try:
            q=queue.Queue()
            threading.Thread(target=lambda:q.put(proc.stdout.readline().strip()),daemon=True).start()
            url=q.get(timeout=20)
            if not re.fullmatch(r'http://127\.0\.0\.1:\d+/[\w-]+/',url):
                raise RuntimeError('Kein Bereitschaftssignal')
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def post(action,data):
                req=urllib.request.Request(url+action,json.dumps(data).encode(),{'Origin':url.rsplit('/',2)[0]})
                with opener.open(req,timeout=15) as f:
                    return json.load(f)
            with opener.open(url,timeout=5) as f:
                if b'Meine Ketten' not in f.read():raise RuntimeError('Oberfläche fehlt')
            m=post('get',{})
            if not m['names'] or not isinstance(post('routes',{'op':'list'}),list):
                raise RuntimeError('Katalog oder Datenbank nicht bereit')
            result=post('probe',dict(m['state'],targets=[],items=[]))
            if post('get',{})['state']!=m['state']:raise RuntimeError('Test hat Bestand verändert')
            if 'best' not in result:raise RuntimeError('Planung fehlgeschlagen')
            proc.stdin.write('stop\n')
            proc.stdin.flush()
            if proc.wait(timeout=10):raise RuntimeError('Diagnose fehlgeschlagen')
        finally:
            if proc.poll() is None:proc.kill()

def move_folder(source,destination,notify=None,seconds=30):
    """Retry only transient Windows sharing violations. Never replace a destination."""
    import time
    deadline=time.monotonic()+seconds
    warned=False
    while True:
        if destination.exists():raise FileExistsError(str(destination))
        try:
            source.rename(destination)
            return
        except OSError as exc:
            remaining=deadline-time.monotonic()
            if getattr(exc,'winerror',None) not in (5,32,33) or remaining<=0:raise
            if not warned and notify:
                notify('Ordnerzugriff blockiert. Warte bis zu 30 Sekunden auf Freigabe.')
            warned=True
            time.sleep(min(.5,remaining))

def switch(stage,target,check):
    previous=target.with_name('CCU-previous-'+uuid.uuid4().hex)
    exists=target.exists()
    if exists:move_folder(target,previous)
    try:
        move_folder(stage,target)
        check(target)
    except BaseException:
        if target.exists() and not stage.exists():move_folder(target,stage)
        if exists:move_folder(previous,target)
        raise
    if exists:print('Vorversion bleibt erhalten:',previous)

def install():
    profile=Path(os.getenv('CCU_HOME') or Path.home()/'.ccu-fleet').resolve()
    target=Path(sys.argv[1]) if len(sys.argv)>1 else install_path(profile)
    if not target.is_absolute() or target.is_symlink() or getattr(target,'is_junction',lambda:False)():
        raise ValueError('Bitte einen lokalen absoluten Programmordner auswählen')
    target=target.resolve()
    if profile.is_relative_to(target) or target.is_relative_to(profile) or target==Path(target.anchor):
        raise ValueError('Programm und Profil müssen getrennt bleiben')
    if target.exists() and any(target.iterdir()):
        if not (target/'manifest.json').is_file() or not (target/'planner.py').is_file() or (target/'.git').exists():
            raise ValueError('Bitte einen leeren Programmordner wählen')
    if (profile/'update-journal.json').exists():raise RuntimeError('Offenes Update zuerst prüfen')
    if ROOT.is_relative_to(target.resolve()) or target.resolve().is_relative_to(ROOT):
        raise ValueError('ZIP separat außerhalb des Installationsordners entpacken')
    if target.exists() and any(target.iterdir()) and not (target/'FleetPlanner.exe').is_file():
        raise ValueError('Unbekannter Zielordner')
    import ctypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateEventW.restype=ctypes.c_void_p
    guard=kernel.CreateEventW(None,False,False,'Local\\CCU02Open')
    if not guard or ctypes.get_last_error()==183:
        raise RuntimeError('Planer zuerst im Tray beenden')
    files=verify(ROOT)
    data=Path(os.getenv('CCU_HOME') or Path.home()/'.ccu-fleet')/'planner.sqlite'
    target.parent.mkdir(parents=True,exist_ok=True)
    profile.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(target.parent).free<sum((ROOT/n).stat().st_size for n in files)*2+64*1024**2:
        raise ValueError('Zu wenig Speicherplatz am Ziel')
    def finish(app):
        probe(app,home)
        tmpfile=profile/'installation.tmp'
        tmpfile.write_text(json.dumps({'path':str(app)}),encoding='utf8')
        tmpfile.replace(profile/'installation.json')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)/'App'
        home=Path(tmp)/'Test'
        home.mkdir()
        if data.exists():
            shutil.copyfile(chains.snapshot(data,True),home/'planner.sqlite')
        for name in files:
            dest=stage/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dest)
        verify(stage)
        probe(stage,home)
        switch(stage,target,finish)
    print('Installation geprüft.')
if __name__=='__main__':install()
