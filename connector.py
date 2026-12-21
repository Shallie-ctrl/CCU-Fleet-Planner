"""One local Native Messaging request per process. No network or browser session."""
import hashlib, json, os, re, secrets, sqlite3, struct, sys, time
from pathlib import Path
from inventory import merge, normalize
from version_info import install_path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()/'.ccu-fleet'
HOST = 'com.clin.fleet'
ORIGIN = 'chrome-extension://ebjmjojlbddhmjfidgbkepdkfdkjglka/'
GECKO = 'fleet@clin.local'
BROWSERS = {'Chrome':r'Google\Chrome', 'Edge':r'Microsoft\Edge', 'Firefox':'Mozilla'}

def register(remove=False):
    import winreg
    if ROOT != install_path(HOME):
        raise ValueError('Nur aus der Installation starten')
    for name, vendor in BROWSERS.items():
        path = HOME/('native-'+name+'.json')
        key = 'Software\\'+vendor+'\\NativeMessagingHosts\\'+HOST
        if remove:
            try:
                if winreg.QueryValue(winreg.HKEY_CURRENT_USER,key)==str(path):
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key)
            except FileNotFoundError:
                pass
            path.unlink(missing_ok=True)
            continue
        spec = dict(name=HOST, description='CLIN Fleet Connector', type='stdio',
                    path=str(ROOT/'FleetPlanner.exe'))
        if name=='Firefox':
            spec['allowed_extensions']=[GECKO]
        else:
            spec['allowed_origins']=[ORIGIN]
        path.write_text(json.dumps(spec),encoding='utf8')
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key) as k:
            winreg.SetValueEx(k,'',0,winreg.REG_SZ,str(path))
    if remove and (HOME/'planner.sqlite').exists():
        with sqlite3.connect(HOME/'planner.sqlite') as c:
            c.execute("delete from kv where k='connector43'")

def check(ok, message='Ungültige Übertragung'):
    if not ok:
        raise ValueError(message)

def clean(rows, account):
    check(type(rows)==list and 0<len(rows)<=100)
    out, seen = [], set()
    for r in rows:
        check(type(r)==dict and set(r)=={'id','src','dst','kind','insurance','wb','melt','cents'})
        check(r['kind'] in ('Hangar','Buyback') and type(r['wb'])==bool)
        check(isinstance(r['id'],str) and re.fullmatch('[A-Za-z0-9_-]{1,64}',r['id']))
        for field in ('src','dst'):
            s=r[field]
            check(type(s)==str and len(s)<=120 and s==s.strip() and (not s or s.isprintable())
                  and not any(ch in s for ch in '<>@:/\\'))
        check(r['dst'] and r['dst'].casefold()!=r['src'].casefold())
        check(type(r['cents'])==int and 0<=r['cents']<=100000000 and (r['kind']=='Buyback' or not r['cents']))
        check(isinstance(r['insurance'],str) and re.fullmatch(r'Unbekannt|LTI|[1-9][0-9]{0,2} Monate',r['insurance']))
        key=hashlib.sha256(json.dumps([account,r['kind'],r['id']]).encode()).hexdigest()
        check(key not in seen,'Doppelte Kennung auf dieser Seite')
        seen.add(key)
        row=dict(r,syncId=key,lti=r['insurance']=='LTI',notes='',qty=1,policy='keep')
        del row['id']
        out.append(normalize(row))
    return out

def read(c):
    row=c.execute("select v from kv where k='connector43'").fetchone()
    return json.loads(row[0]) if row else {}

def save(c, cfg):
    c.execute("replace into kv values('connector43',?)",(json.dumps(cfg),))

def native(c, msg):
    check(type(msg)==dict and msg.get('v')==1,'Bitte Erweiterung und Planer aktualisieren')
    c.execute('begin immediate')
    cfg=read(c)
    check(cfg.get('session'),'In Mein Hangar zuerst den Connector aktivieren')
    cfg['contact']=int(time.time()*1000)
    if msg.get('op')=='send':
        check(msg.get('session')==cfg['session'],'Profil geändert. Erweiterung neu öffnen')
        check(not cfg.get('pending'),'Bitte zuerst die Vorschau im Planer abschließen')
        cfg['pending']=clean(msg['rows'],cfg['account'])
        cfg['ticket']=secrets.token_hex(16)
    else:
        check(msg.get('op')=='hello')
    save(c,cfg)
    return dict(ok=True,account=cfg['account'],session=cfg['session'],pending=bool(cfg.get('pending')))

def action(c, req, default, validate):
    c.execute('begin immediate')
    cfg=read(c)
    row=c.execute("select v from kv where k='state'").fetchone()
    state=json.loads(row[0]) if row else dict(default,items=[])
    op=req['op']
    result={}
    if op=='connect':
        account=req['account'].strip().casefold()
        check(re.fullmatch('[a-z0-9_-]{1,32}',account),'Lokalen Profilnamen prüfen')
        check(not cfg.get('pending'),'Erst die Vorschau abschließen')
        old=state.get('fleetAccount')
        if old!=account:
            archive=state.setdefault('fleetArchive',{})
            if old:
                archive[old]=[x for x in state['items'] if x.get('fleetOwner')==old]
            state['items']=[x for x in state['items'] if not x.get('fleetOwner')]+archive.pop(account,[])
            state['fleetAccount']=account
            state['syncVersion']=state.get('syncVersion',0)+1
        cfg=dict(account=account,session=secrets.token_hex(16))
        c.execute("delete from kv where k='pair'")
    elif op=='disconnect':
        cfg={}
    elif op in ('accept','discard'):
        check(cfg.get('pending') and cfg['ticket']==req.get('ticket'),'Vorschau nicht mehr aktuell')
        check(state.get('fleetAccount')==cfg['account'],'Profil geändert. Bitte trennen und neu verbinden')
        if op=='accept':
            keys={x['syncId'] for x in cfg['pending']}
            result=merge(state,cfg['pending'])
            for item in state['items']:
                if item.get('syncId') in keys:
                    item['fleetOwner']=cfg['account']
            state.setdefault('fleetHistory',{})[cfg['account']]=dict(last=state['lastSync'],report=result)
        del cfg['pending'],cfg['ticket']
    else:
        check(op=='status')
    if op in ('accept','connect'):
        validate(state)
        check(len(json.dumps(state,ensure_ascii=False).encode())<1400000,'Profil zu groß. Keine Übernahme.')
        c.execute("replace into kv values('state',?)",(json.dumps(state),))
    if op!='status':
        save(c,cfg)
    view={k:v for k,v in cfg.items() if k!='session'}
    view.update(state.get('fleetHistory',{}).get(state.get('fleetAccount'),{}))
    view.update(active=state.get('fleetAccount',''),profiles=list(state.get('fleetArchive',{})))
    for x in view.get('pending',[]):
        old=next((i for i in state['items'] if i.get('syncId')==x['syncId']),None)
        x['hint']=('Ignoriert' if x['syncId'] in state.get('ignored',[]) else
                   'Bekannte ID · Änderungen bleiben zur Prüfung' if old else
                   'Ähnlicher Bestand · mögliche Dublette' if any(all(i[k]==x[k] for k in ('src','dst','kind')) for i in state['items']) else 'Neu')
    return view

def receive(stream):
    size,=struct.unpack('<I',stream.read(4))
    check(0<size<=200000)
    data=stream.read(size)
    check(len(data)==size)
    return json.loads(data.decode('utf8'))

if __name__=='__main__':
    if sys.argv[1:] in (['register'],['remove']):
        register(sys.argv[1]=='remove')
    else:
        try:
            check(sys.argv[1:]==['native'] and ROOT==install_path(HOME))
            msg=receive(sys.stdin.buffer)
            with sqlite3.connect((HOME/'planner.sqlite').as_uri()+'?mode=rw',uri=True) as db:
                reply=native(db,msg)
        except Exception as e:
            reply=dict(error=str(e) if type(e)==ValueError else 'Planer starten und Connector prüfen')
        data=json.dumps(reply).encode()
        sys.stdout.buffer.write(struct.pack('<I',len(data))+data)
