"""Only packages from the project pinned at build time can enter staging."""
import hashlib, json, os, re, shutil, struct, tempfile, time, urllib.request, zipfile
from pathlib import Path
import updater

from version_info import VERSION, REPO as TRUSTED_REPO
LIMIT=128*1024*1024

def version(s):
    m=re.fullmatch(r'v?(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})(?:-beta\.(0|[1-9]\d{0,6})(?:\.([1-9]\d{0,6}))?)?',s)
    if not m:raise ValueError('Unbekanntes Versionsformat')
    return (*map(int,m.groups()[:3]),int(m[4] is None),int(m[4] or 0),int(m[5] or 0))

def discover(repo,fetch,beta=False):
    data=fetch('https://api.github.com/repos/'+repo+'/releases?per_page=50')
    if not isinstance(data,list):raise ValueError('GitHub-Antwort ungültig')
    choices=[]
    for r in data:
        tag=r.get('tag_name','')
        try:v=version(tag)
        except ValueError:continue
        if r.get('draft') or v<=version(VERSION) or (not beta and (r.get('prerelease') or not v[3])):continue
        choices.append((v,tag,r))
    if not choices:return None
    _,tag,r=max(choices,key=lambda a:a[0])
    info=dict(tag=tag,url='https://github.com/'+repo+'/releases/tag/'+tag,
              notes=' '.join((r.get('body') or '').split())[:3000])
    name='CCU_Fleet_Planner_'+tag.lstrip('v')+'_Win64.zip'
    for a in r.get('assets',[]):
        digest=a.get('digest') or ''
        if (repo and repo==TRUSTED_REPO and a.get('name')==name and a.get('state')=='uploaded'
            and re.fullmatch('sha256:[a-f0-9]{64}',digest) and 0<a.get('size',0)<=LIMIT):
            info.update(download='https://github.com/'+repo+'/releases/download/'+tag+'/'+name,
                        sha=digest[7:],size=a['size'])
    return info

def receive(stream,file,info,progress):
    h=hashlib.sha256()
    size=0
    with file.open('xb') as out:
        while chunk:=stream.read(262144):
            size+=len(chunk)
            if size>min(LIMIT,info['size']):raise ValueError('Download zu groß')
            h.update(chunk)
            out.write(chunk)
            progress(size*100//info['size'])
    if size!=info['size'] or h.hexdigest()!=info['sha']:
        raise ValueError('Download unvollständig oder SHA-256 falsch')

def unpack(file,root,expected):
    with zipfile.ZipFile(file) as z:
        files=z.infolist()
        if len(files)>2000 or sum(f.file_size for f in files)>LIMIT*4:raise ValueError('Paket zu groß')
        seen=set()
        for f in files:
            parts=f.orig_filename.split('/')
            if (any(not re.fullmatch(r'[\w .()+-]+',p) or p.endswith((' ','.')) or
                    re.fullmatch(r'(?i)(con|aux|nul|prn|com\d|lpt\d)(\..*)?',p) for p in parts)
                or f.filename.casefold() in seen or f.filename!=f.orig_filename):
                raise ValueError('Ungültiger Paketpfad')
            seen.add(f.filename.casefold())
        if 'manifest.json' not in z.namelist():raise ValueError('Manifest fehlt')
        spec=json.loads(z.read('manifest.json'))
        if set(z.namelist())!=set(spec['files'])|{'manifest.json'}:raise ValueError('Unerwartete Dateien')
        root.mkdir()
        z.extractall(root)
    updater.verify(root,expected)
    for name in ['FleetPlanner.exe','runtime/python.exe','runtime/pythonw.exe','runtime/python313.dll']:
        with (root/name).open('rb') as f:
            if f.read(2)!=b'MZ':raise ValueError('Ungültiges Windows-Programm')
            f.seek(60)
            f.seek(struct.unpack('<I',f.read(4))[0])
            if f.read(6)!=b'PE\0\0\x64\x86':raise ValueError('Windows x64 erforderlich')

def prepare(info,home,progress):
    if not TRUSTED_REPO or not info.get('download','').startswith('https://github.com/'+TRUSTED_REPO+'/releases/download/'):
        raise ValueError('Keine freigegebene Updatequelle')
    if version(info['tag'])<=version(VERSION):raise ValueError('Kein neueres Paket')
    tag=info['tag']
    name='CCU_Fleet_Planner_'+tag.lstrip('v')+'_Win64.zip'
    if info['download']!=f'https://github.com/{TRUSTED_REPO}/releases/download/{tag}/{name}':
        raise ValueError('Paketadresse passt nicht zur Version')
    db=home/'planner.sqlite'
    if shutil.disk_usage(home).free<6*LIMIT+db.stat().st_size*3:raise ValueError('Zu wenig Speicherplatz')
    tmp=Path(tempfile.mkdtemp(dir=home,prefix='update-'))
    try:
        file=tmp/'download.zip'
        with urllib.request.urlopen(info['download'],timeout=30) as stream:
            if not stream.url.startswith('https://'):raise ValueError('Unsichere Weiterleitung')
            receive(stream,file,info,progress)
        unpack(file,tmp/'App',info['tag'].lstrip('v'))
        file.unlink()
        return tmp/'App'
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise

