import connector
import shutil
from version_info import install_path
import browse, desktop, market, coupons
defaults={'Galaxy':browse.MMO,'Asgard':'https://www.mmopixel.com/de/star-citizen/asgard-standalone-ship'}
import chains, notifications, releases
import os,sys,time,json,threading,sqlite3,webbrowser,secrets,urllib.request,re,traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from inventory import normalize,merge,buyback
from engine import catalog,solve
from strategies import compare
ROOT=Path(__file__).resolve().parent
HOME=Path(os.getenv('CCU_HOME') or Path.home()/'.ccu-fleet')
HOME.mkdir(exist_ok=True)
DB=HOME/'planner.sqlite'
URL='https://app.openhangar.space/'
DEFAULT=dict(targets=[],items=[],wb=True,lti=True,feed=True,credit=0,tax=19,budget=0)
lock=threading.RLock()
syncing=threading.Lock()
market_lock=threading.Lock()
status='Offline-Daten'
revision=0
tray='--tray' in sys.argv and os.name=='nt'
def db():
    return sqlite3.connect(DB,timeout=10)
def put(c,key,v):
    c.execute('replace into kv values(?,?)',(key,json.dumps(v)))
def get(key,default=None):
    with db() as c:
        row=c.execute('select v from kv where k=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default
def index_offers(c,t,offers):
    std={x['dst']:x['cents'] for x in offers if x['ccu'] and not x['wb']}
    rows=[(t,x['dst'],std[x['dst']],x['cents']) for x in offers if x['ccu'] and x['wb'] and x['dst'] in std]
    c.executemany('insert or replace into wb values(?,?,?,?)',rows)
def init():
    if DB.exists():
        chains.snapshot(DB)
    with db() as c:
        c.executescript('create table if not exists kv(k text primary key,v text);create table if not exists log(t integer primary key, offers text);')
        if not c.execute("select 1 from kv where k='data'").fetchone():
            for k,v in json.loads((ROOT/'seed.json').read_text('utf8')).items():put(c,k,v)
            d=json.loads((ROOT/'seed.json').read_text('utf8'))
            c.execute('insert or ignore into log values(?,?)',(d['data']['checkedAt'],json.dumps(catalog(d['data'],d['ships'])[1])))
            old=Path.home()/'.ccu-fleet.sqlite3'
            if old.exists() and not os.getenv('CCU_HOME'):
                try:
                    with sqlite3.connect(old.as_uri()+'?mode=ro',uri=True) as src:
                        put(c,'old',[r[0] for r in src.execute('select distinct name from ships')])
                except sqlite3.Error:pass
        if not c.execute("select 1 from sqlite_master where type='table' and name='wb'").fetchone():
            c.execute('create table wb(t integer,n text,standard integer,p integer,primary key(t,n))')
            for t,raw in c.execute('select * from log'):index_offers(c,t,json.loads(raw))
def fetch(url,raw=False):
    req=urllib.request.Request(url,headers={'User-Agent':'CCU-Fleet-Planner/'+delivery.VERSION,'Accept':'*/*' if raw else 'application/json'})
    with urllib.request.urlopen(req,timeout=20) as res:
        b=res.read(16000000)
        return b.decode() if raw else json.loads(b)
def wiki():
    rows=[]
    for i in range(1,51):
        d=fetch(f'https://api.star-citizen.wiki/api/vehicles?page%5Bnumber%5D={i}&page%5Bsize%5D=20')
        rows.extend(d['data'])
        if not d['links'].get('next'):
            if d.get('meta',{}).get('total',len(rows))!=len(rows):break
            specs=browse.wiki_specs(rows)
            names=sorted({x['name'] for x in rows if x.get('name')})
            if not specs or not names:break
            with db() as c:put(c,'wiki41',dict(at=int(time.time()*1000),values=specs))
            return names
    raise ValueError('Wiki unvollständig')
session_id=secrets.token_hex(12)
def pause_state():
    d,until,session=get('pause4',[-2 if get('paused',False) else 0,0,''])
    if (d==-1 and session!=session_id) or (d>0 and time.time()*1000>=until):return False,0,0
    return d!=0,d,until

def rates():
    return market.euro_rate(fetch)

def merchant(name):
    url=get('marketLinks',{}).get(name) or defaults.get(name)
    if not url:
        matches=[x['name'] for x in get('ships') if market.slug(x['name'])==market.slug(name)]
        if matches!=[name]:raise ValueError('Keine eindeutige Produktseite')
        url=market.product_url(name)
    with market_lock:
        history=get('quotes',{})
        logs=history.get(name,[])
        key='mm41:'+name
        now=int(time.time()*1000)
        cache=get(key,{})
        if cache.get('url')==url and 0<=now-cache['checked']<(120000 if cache['offline'] else 900000):
            return cache
        try:
            html=market.read(url)
            rows=market.quotes(name,url,html)
        except (ValueError,OSError) as exc:
            rows=cache.get('rows',[]) if cache.get('url')==url else []
            result=dict(checked=now,url=url,offline=True,rows=rows)
        else:
            result=dict(checked=now,url=url,offline=False,rows=rows,coupons=coupons.discover(html,url))
            history[name]=(logs+rows)[-180:]
        with db() as c:
            put(c,key,result)
            if not result['offline']:put(c,'quotes',history)
        return result

def refresh(daily=False):
    global status,revision
    if not syncing.acquire(False):return
    try:
        try:
            d=fetch(URL+'api/store/catalog')
            if d.get('pics'):
                with db() as c:put(c,'pics',d['pics'])
            d={k:d[k] for k in ('items','history','checkedAt','readEvery')}
            extra=[x for x in d['items'] if browse.classify(x)]
            d['items']=[x for x in d['items'] if x['k'] in ('ships','vehicles','ccus')]
            _,offers=catalog(d,get('ships'))
            if not offers or d['checkedAt']<get('data')['checkedAt']:raise ValueError('Leerer oder älterer Stand')
            with lock:
                state=get('state',DEFAULT)
                before=plan(state).get('best') if state['targets'] else None
                with db() as c:
                    put(c,'data',d)
                    if extra:put(c,'accessories',dict(rows=extra,stamp=d['checkedAt']))
                    c.execute('insert or ignore into log values(?,?)',(d['checkedAt'],json.dumps(offers)))
                    index_offers(c,d['checkedAt'],offers)
                    c.execute('delete from wb where t<?',(d['checkedAt']-86400000*180,))
                    c.execute('delete from log where t<?',(d['checkedAt']-86400000*180,))
                status='Shop abgerufen · Open Hangar'
                revision+=1
                after=plan(state).get('best') if state['targets'] else None
                if after and 0<=time.time()-d['checkedAt']/1000<3600 and len({x['index'] for x in after['path']})==len(state['targets']) and (not before or after['cash']<before['cash']):
                    event=notifications.improvement(before,after)
                    events=get('events',[])
                    if not events or events[0]['key']!=event['key']:
                        with db() as c:put(c,'events',[event]+events[:99])
                        if tray and not pause_state()[0]:
                            notifications.show(ROOT,HOME,model(),address,event)
        except Exception as e:
            status='Shop offline · '+str(e)[:100]
            revision+=1
        try:
            old=get('couponScan',{})
            if time.time()*1000-old.get('checked',0)>=900000:
                rows=coupons.discover(market.read(market.BASE),market.BASE)
                with db() as c:put(c,'couponScan',dict(rows=rows,checked=int(time.time()*1000),offline=False))
        except Exception:
            with db() as c:put(c,'couponScan',dict(old,checked=int(time.time()*1000),offline=True))
        if daily:
            for k,fn in [('rate',rates),('ships',lambda:fetch(URL+'ships.json')['ships']),('names',wiki)]:
                try:
                    v=fn()
                    if not v:raise ValueError('Keine Daten')
                    if k=='ships':
                        if not isinstance(v,list) or len({x['name'] for x in v})!=len(v) or len(v)<len(get('ships'))*.8:raise ValueError('Unvollständige Schiffsliste')
                        browse.assess([dict(x,offers=[]) for x in v])
                        catalog(get('data'),v)
                    if k=='rate' and not 0<v[0]<100:raise ValueError('Kurs ungültig')
                    with db() as c:put(c,k,v)
                except Exception as e:status+=' · '+k+' offline'
                revision+=1
            try:
                links=market.products([x['name'] for x in get('ships')],market.read(market.BASE))
                if not links:raise ValueError('Keine eindeutigen Produkte')
                with db() as c:
                    put(c,'marketLinks',links)
                    put(c,'marketTime',int(time.time()*1000))
                revision+=1
            except Exception:status+=' · MMOPIXEL ungeprüft'
    finally:syncing.release()
import delivery,subprocess
update_lock=threading.Lock()
pending=None
progress=None
failure=''
def options():
    return dict(dict(autoCheck=True,autoDownload=True,autoInstall=True,beta='-beta.' in delivery.VERSION,gaming=False),**get('updates3',{}))
def installed():
    return tray and not os.getenv('CCU_HOME') and ROOT==install_path(HOME) and (ROOT/'manifest.json').is_file()
def status_update():
    try:last=json.loads((HOME/'last-update.json').read_text('utf8'))
    except (ValueError,OSError):last=None
    return dict(lastUpdate=last,prefs=options(),checked=get('checked3',0),info=get('info3'),progress=progress,
                trusted=bool(delivery.TRUSTED_REPO),installed=installed(),failure=failure,
                available=bool((options()['beta'] or not pending or '-beta.' not in pending['tag']) and pending and pending.get('download') and installed()))
def stage_update(info):
    global progress
    def report(v):
        global progress
        progress=v
    if not info.get('stage'):
        progress=0
        try:info['stage']=delivery.prepare(info,HOME,report)
        finally:progress=None
def handoff(info):
    if (HOME/'shop.active').exists() or not installed() or options()['gaming'] or (HOME/'update-journal.json').exists() or not syncing.acquire(False):
        raise ValueError('Installation zurückgestellt. Shop, Gaming, Synchronisierung oder Wiederherstellung aktiv.')
    try:
        stage=info['stage']
        import updater
        if shutil.disk_usage(ROOT.parent).free<128*1024**2:raise ValueError('Speicherplatz am Installationsort prüfen')
        updater.verify(stage,info['tag'].lstrip('v'))
        with lock:
            chains.snapshot(DB,True)
            subprocess.Popen([str(stage/'runtime/pythonw.exe'),'apply_release.py'],cwd=stage,
                             env=dict(os.environ,CLIN_PREVIOUS_PID=str(os.getpid())))
            threading.Thread(target=server.shutdown,daemon=True).start()
    except Exception:
        syncing.release()
        raise
def postpone_update():
    with db() as c:put(c,'later3',time.time()+86400)

def check_release(repo,manual=False):
    global pending,failure
    with update_lock:
        failure=''
        prior=pending
        pending=None
        with db() as c:
            put(c,'info3',None)
            put(c,'checked3',int(time.time()*1000) if repo else 0)
        if not repo:return None
        try:info=delivery.discover(repo,releases.fetch,options()['beta'])
        except Exception as exc:
            failure=str(exc)
            raise
        if not info:return None
        if prior and 'stage' in prior and prior['sha']==info.get('sha'):
            info['stage']=prior['stage']
        pending=info
        public={k:info[k] for k in ('url','notes','tag')}
        with db() as c:put(c,'info3',public)
        if tray and get('seenRelease')!=info['url']:
            event=dict(releases.message(public),key=info['url'],time=int(time.time()*1000))
            with lock,db() as c:
                put(c,'events',[event]+get('events',[])[:99])
                put(c,'seenRelease',info['url'])
            if not pause_state()[0]:notifications.show(ROOT,HOME,{'pics':{}},address,event,postpone=postpone_update)
        blocked=(HOME/('blocked-'+info['tag'].lstrip('v'))).exists()
        if blocked:
            failure='Automatische Wiederholung gestoppt. Ursache prüfen und manuell erneut installieren.'
        if not blocked and installed() and info.get('download') and options()['autoDownload']:
            stage_update(info)
            if not manual and not (HOME/('blocked-'+info['tag'].lstrip('v'))).exists() and options()['autoInstall'] and get('later3',0)<=time.time():
                threading.Thread(target=deferred,args=(info,),daemon=True).start()
        return public
def deferred(info):
    global failure
    time.sleep(120)
    with update_lock:
        if pending is not info or (not options()['beta'] and '-beta.' in info['tag']) or not options()['autoInstall'] or not options()['autoCheck']:return
        if get('later3',0)>time.time() or not options()['autoDownload']:return
        try:handoff(info)
        except Exception as e:failure=str(e)
def updates():
    global failure
    while True:
        try:
            repo=delivery.TRUSTED_REPO
            if repo and options()['autoCheck']:check_release(repo)
        except Exception as exc:
            failure=str(exc)
            with (HOME/'updates.log').open('a',encoding='utf8') as log:
                traceback.print_exc(file=log)
        time.sleep(3600)


def loop():
    last=0
    while True:
        daily=time.time()-last>=86400
        if daily:last=time.time()
        refresh(daily)
        time.sleep(max(5,min(120,int(get('data')['readEvery'])))*60)
def validate(s):
    def name(n):return isinstance(n,str) and n.strip() and len(n)<=150
    def number(n):return type(n)==int and 0<=n<=100000000
    if not isinstance(s['targets'],list) or len(s['targets'])>20 or not all(map(name,s['targets'])):raise ValueError('Maximal 20 Ziele pro Plan')
    if not all(type(s[k])==bool for k in ('lti','wb','feed')) or not number(s['budget']) or not number(s['credit']) or not 0<=s['tax']<=100:raise ValueError('Einstellungen prüfen')
    if not isinstance(s['items'],list) or len(s['items'])>500:raise ValueError('Maximal 500 Positionen')
    if not isinstance(s.get('ignored',[]),list) or len(s.get('ignored',[]))>2500:raise ValueError('Importliste prüfen')
    for x in s['items']:
        if not(name(x['dst']) and (x['src']=='' or name(x['src'])) and x['src']!=x['dst'] and x['kind'] in ('Hangar','Angebot','Buyback') and number(x['cents']) and number(x['qty']) and x['qty'] and type(x['wb'])==type(x['lti'])==bool):raise ValueError('Ungültiger Eintrag')
        normalize(x)
        x['url']=''
    if len(s.get('checks',[]))>200:raise ValueError('Zu viele Prüfungen')
    for x in s.get('checks',[]):
        if not (name(x['dst']) and (name(x['src']) or x['src']=='') and x['src']!=x['dst'] and type(x['wb'])==type(x['ok'])==type(x['lti'])==bool and number(x['cents']) and x['cents'] and number(x['qty']) and x['qty']>0 and type(x['at']) in (float,int)):raise ValueError('Prüfdaten ungültig')
        x['url']=''
    return s
def records():
    with db() as c:
        for t,n,standard,price in c.execute('select max(t),n,standard,p from wb group by n,standard,p order by max(t) desc'):
            yield t,[dict(dst=n,ccu=True,cents=x,wb=w,lti=False,url='',qty=0) for x,w in [(standard,False),(price,True)]]
def verified_inventory(s,ships,prices):
    # Unknown imported rows remain editable and stored, never used as resources.
    names={x['name'] for x in ships}|set(prices)|set(get('names',[]))
    return dict(s,items=[x for x in s['items'] if not x.get('syncId') or
        (x['dst'] in names and (not x['src'] or x['src'] in names))])

def strategies(s):
    d=get('data')
    ships=get('ships')
    p,a=catalog(d,ships)
    models={x['name'] for x in ships}|{x['dst'] for x in a if x['ccu']}
    lti_starts={x['name'] for x in ships if x.get('ltiLastSeen') or x.get('ltiAvailableNow')}
    try:return compare(verified_inventory(s,ships,p),p,a,d['history'],records(),d['checkedAt'],models,lti_starts)
    except ValueError as e:return dict(error=str(e))
def plan(s):
    ships=get('ships')
    p,a=catalog(get('data'),ships)
    s=verified_inventory(s,ships,p)
    try:
        best=solve(p,a,s)
        alt=solve(p,a,dict(s,wb=False)) if s['wb'] and best and best['wb'] else None
        missing=[]
        if not best:
            for n in set(s['targets']):
                if not solve(p,a,dict(s,targets=[n])):missing.append(n)
        if missing:
            rest=[n for n in s['targets'] if n not in missing]
            if rest:
                best=solve(p,a,dict(s,targets=rest))
                if best and best['wb']:alt=solve(p,a,dict(s,targets=rest,wb=False))
        optional=buyback(s)
        quote=solve(p,a,optional) if optional else None
        fresh=None
        if best and any(x['kind']=='Hangar' for x in best['path']) and not missing:
            fresh=solve(p,a,dict(s,items=[x for x in s['items'] if x['kind']!='Hangar']))
        return dict(best=best,alt=alt,missing=missing,quote=quote,fresh=fresh)
    except ValueError as e:return dict(error=str(e))
def model():
    data=get('data')
    ships=get('ships')
    prices,offers=catalog(data,ships)
    names=set(get('old',[])+get('names')+list(prices)+[x['name'] for x in ships])
    pics={x['hk']:x['img'] for x in data['items'] if x.get('hk') and re.fullmatch(r'https://media.openhangar.space/[a-zA-Z0-9._/-]+',x.get('img') or '')}
    pics.update({k:v for k,v in get('pics',json.loads((ROOT/'pictures.json').read_text('utf8'))).items() if isinstance(v,str) and re.fullmatch(r'https://media.openhangar.space/[a-zA-Z0-9._/-]+',v)})
    return dict(pics=pics,names=sorted(names,key=str.casefold),prices=prices,shop=offers,history=data['history'],state=get('state',DEFAULT),rate=get('rate',[1.0704,'18.12.2026 · offline']),stamp=data['checkedAt'],status=status,rev=revision)
def history(name):
    result=[]
    with db() as c:
        for t,raw in c.execute('select * from log order by t'):
            values=[(x['ccu'],x['wb'],x['cents']) for x in json.loads(raw) if x['dst']==name]
            if not result or values!=result[-1][1]:result.append([t,values])
    return result
def autostart(enabled=None):
    if os.name!='nt' or os.getenv('CCU_HOME'):return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as k:
        key='CCU Fleet Planner'
        if enabled:winreg.SetValueEx(k,key,0,winreg.REG_SZ,'"'+str(ROOT/'FleetPlanner.exe')+'"')
        if enabled is False:
            try:winreg.DeleteValue(k,key)
            except FileNotFoundError:pass
        try:return winreg.QueryValueEx(k,key)[0]=='"'+str(ROOT/'FleetPlanner.exe')+'"'
        except FileNotFoundError:return False

token=secrets.token_urlsafe(24)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,value,html=False):
        data=value if html else json.dumps(value).encode()
        self.send_response(200)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; img-src data: https://media.openhangar.space; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path!='/'+token+'/' or self.headers.get('Host')!=host:return self.send_error(404)
        self.send((ROOT/'ui.html').read_bytes(),True)
    def do_POST(self):
        global revision
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or not self.path.startswith('/'+token+'/'):return self.send_error(403)
        try:
            length=int(self.headers['Content-Length'])
            if not 0<length<1500000:raise ValueError('Dateigröße')
            s=json.loads(self.rfile.read(length))
            action=self.path.split('/')[-1]
            if action=='get':result=dict(model(),version=delivery.VERSION,auto=autostart(),prefs=get('ui3',{}),repo=delivery.TRUSTED_REPO,
                marketTime=get('marketTime'),marketCount=len(get('marketLinks',{})),unread=sum(e['time']>get('ui3',{}).get('read',0) for e in get('events',[])))
            elif action=='coupons':
                result=get('couponScan',dict(rows=[],offline=True))
            elif action=='pref':
                key,value=s['key'],s['value']
                if not ((key=='fold' and type(value)==bool) or
                        (key=='tour' and type(value)==int and -1<=value<=9) or
                        (key=='read' and type(value) in (float,int) and value>=0)):
                    raise ValueError('Ungültige Einstellung')
                with lock,db() as c:
                    result=get('ui3',{})
                    result[key]=value
                    put(c,'ui3',result)
            elif action=='browse':
                a=get('accessories',{})
                with lock:
                    marks=get('marks',[])
                    if isinstance(s.get('toggle'),str) and 0<len(s['toggle'])<=220:
                        n=s['toggle']
                        if n in marks:marks.remove(n)
                        else:marks.append(n)
                        with db() as c:put(c,'marks',marks)
                    if 'toggle' in s:result=marks
                    else:result=dict(marks=marks,extra=a.get('stamp'),rows=browse.products(get('ships'),get('names'),get('data')['items'],a.get('rows',[]),model()['pics']))
                    if 'rows' in result:
                        links={**defaults,**get('marketLinks',{})}
                        comparison=get('wiki41',{})
                        for row in result['rows']:
                            data=comparison.get('values',{}).get(row['name'])
                            if data and row['group'] in ('Bodenfahrzeuge','Raumschiffe','Weitere Varianten'):
                                row.update(wikiStats=data,wikiAt=comparison['at'])
                            if row['name'] in links:row['market']=links[row['name']]
                            elif row.get('slug') and row['group'] in ('Raumschiffe','Bodenfahrzeuge'):
                                row['lookup']=True
            elif action=='visible':
                with lock:
                    current=get('state',dict(DEFAULT,items=[]))
                    result=merge(current,s)
                    validate(current)
                    with db() as c:put(c,'state',current)
                    revision+=1
            elif action=='alternative':
                rows=chains.route(s)
                state=get('state',DEFAULT)
                result=plan(dict(state,targets=[rows[-1][0]],lti=state['lti'] or any(x[2] for x in rows)))
            elif action=='routes':
                with lock,db() as c:result=chains.action(c,s,model)
            elif action=='snapshot':
                with lock:result=chains.snapshot(DB,True)
            elif action=='release':
                result=check_release(delivery.TRUSTED_REPO,True)
            elif action=='updateLog':
                path=HOME/'updates.log'
                if path.exists():os.startfile(str(path))
                result=path.exists()
            elif action=='updateStatus':
                result=status_update()
            elif action=='updateSetting':
                if s['key'] not in options() or type(s['value'])!=bool:raise ValueError('Einstellung prüfen')
                with lock,db() as c:
                    put(c,'updates3',dict(options(),**{s['key']:s['value']}))
                result=True
            elif action=='later':
                with db() as c:put(c,'later3',time.time()+86400)
                result=True
            elif action=='install':
                with update_lock:
                    if not installed() or not pending or 'download' not in pending or (not options()['beta'] and '-beta.' in pending['tag']):raise ValueError('Kein geprüftes Paket')
                    stage_update(pending)
                    handoff(pending)
                    result=True
            elif action=='ready':
                marker=os.getenv('CLIN_HEALTH','')
                if tray and re.fullmatch('ready-[0-9a-f]{32}',marker) and get('ships') and get('data'):
                    with db() as c:
                        if c.execute('pragma quick_check').fetchall()!=[('ok',)]:raise ValueError('Datenbankfehler')
                    tmp=HOME/(marker+'.tmp')
                    tmp.write_text(delivery.VERSION,encoding='ascii')
                    tmp.replace(HOME/marker)
                    os.environ.pop('CLIN_HEALTH',None)
                result=True
            elif action=='market':result=merchant(s)
            elif action=='fx':
                result=rates()
                if not 0<result[0]<100:raise ValueError('Kurs ungültig')
                with db() as c:put(c,'rate',result)
            elif action=='alerts':
                if s.get('demo'):
                    if not tray:raise ValueError('Die Vorschau benötigt den Windows-Tray-Start.')
                    notifications.show(ROOT,HOME,model(),address,notifications.demo(),True)
                with lock,db() as c:
                    events=get('events',[])
                    prefs=get('ui3',{})
                    duration=s.get('duration')
                    if type(s.get('pause'))==bool:duration=-2 if s['pause'] else 0
                    if duration is not None:
                        if type(duration)!=int or duration not in (-2,-1,0,1800,3600,14400):raise ValueError('Dauer prüfen')
                        put(c,'pause4',[duration,int((time.time()+duration)*1000) if duration>0 else 0,session_id])
                    if s.get('clear') is True or 'remove' in s:
                        events=[] if s.get('clear') is True else [e for e in events if e['time']!=s['remove']]
                        put(c,'events',events)
                    if s.get('readAll') is True:
                        prefs['read']=int(time.time()*1000)
                        put(c,'ui3',prefs)
                paused,duration,until=pause_state()
                result=dict(repo=delivery.TRUSTED_REPO,paused=paused,duration=duration,until=until,events=events,read=prefs.get('read',0))
            elif action=='connector':
                op=s['op']
                if op=='folder':
                    os.startfile(str(ROOT/'HangarImport'))
                    result={}
                elif op in ('hangar','buyback'):
                    webbrowser.open('https://robertsspaceindustries.com/en/account/'+('pledges' if op=='hangar' else 'buy-back-pledges'))
                    result={}
                else:
                    if op=='connect' and os.name=='nt' and '--test' not in sys.argv:
                        connector.register()
                    with lock,db() as c:
                        result=connector.action(c,s,DEFAULT,validate)
                        if op in ('connect','accept'): revision+=1
            elif action=='check':result=[revision,syncing.locked()]
            elif action=='refresh':
                threading.Thread(target=refresh,args=(True,),daemon=True).start()
                result=True
            elif action=='probe' and '--probe' in sys.argv:result=plan(validate(s))
            elif action=='strategies':result=strategies(validate(s))
            elif action=='history':result=history(s)
            elif action=='auto':result=autostart(bool(s))
            elif action=='quit':
                self.send(True)
                self.wfile.flush()
                threading.Thread(target=server.shutdown,daemon=True).start()
                return
            elif action in ('plan','import'):
                with lock:
                    current=get('state',DEFAULT)
                    if action=='plan' and current.get('syncVersion',0)!=s.get('syncVersion',0):
                        return self.send(dict(stale=True,state=current))
                    if action=='import':s['syncVersion']=current.get('syncVersion',0)+1
                    validate(s)
                    result=plan(s)
                    result['syncVersion']=s.get('syncVersion',0)
                    if action=='plan' or 'error' not in result:
                        with db() as c:
                            put(c,'state',s)
                            if action=='import':connector.save(c,{})
            else:return self.send_error(404)
        except Exception as e:result={'error':str(e)}
        self.send(result)
def listen():
    while True:
        if kernel.WaitForSingleObject(handles[1],400)==0:server.shutdown();return
        if kernel.WaitForSingleObject(handles[0],0)==0:desktop.show(ROOT,HOME,address)
if __name__=='__main__':
    try:
        if tray:os.chdir(HOME)
        init()
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        if tray and ROOT==install_path(HOME):
            try:connector.register()
            except OSError:pass
        host='127.0.0.1:'+str(server.server_port)
        address='http://'+host+'/'+token+'/'
        if tray:
            (HOME/'shop.active').unlink(missing_ok=True)
            import ctypes
            kernel=ctypes.WinDLL('kernel32')
            kernel.OpenEventW.restype=ctypes.c_void_p
            handles=[ctypes.c_void_p(kernel.OpenEventW(0x100002,0,'Local\\CCU02'+n)) for n in ('Open','Exit','Alert')]
            threading.Thread(target=notifications.brand_tray,args=(ROOT,),daemon=True).start()
            threading.Thread(target=updates,daemon=True).start()
            threading.Thread(target=listen,daemon=True).start()
        if '--test' in sys.argv:
            if '--probe' in sys.argv:
                def finish_probe():
                    if sys.stdin.readline().strip()=='stop':server.shutdown()
                threading.Thread(target=finish_probe,daemon=True).start()
            print(address,flush=True)
        else:
            desktop.show(ROOT,HOME,address)
            threading.Thread(target=loop,daemon=True).start()
        try:server.serve_forever()
        finally:
            server.server_close()
            desktop.stop()
    except Exception:
        (HOME/'error.log').write_text(traceback.format_exc(),encoding='utf8')
        raise
