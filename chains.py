"""Public route format. No inventory identifiers, balances, labels or prices."""
import base64, json, re, sqlite3, time, uuid
from contextlib import closing
from pathlib import Path
from engine import edges

def label(value):
    if not isinstance(value,str) or not value.strip() or len(value)>150 or not value.isprintable():
        raise ValueError('Ungültiger Name')
    return value.strip()

def route(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=100:
        raise ValueError('1 bis 100 Schritte erforderlich')
    result=[]
    seen=set()
    for row in rows:
        if not isinstance(row,list) or len(row)!=3 or any(type(v)!=bool for v in row[1:]):
            raise ValueError('Ungültiger Schritt')
        ship=label(row[0])
        if ship.casefold() in seen:
            raise ValueError('Kreis in der Kette')
        seen.add(ship.casefold())
        result.append([ship,*row[1:]])
    return result

def encode(rows):
    raw=json.dumps(route(rows),separators=(',',':'),ensure_ascii=False).encode()
    return 'CCU1.'+base64.urlsafe_b64encode(raw).decode().rstrip('=')

def decode(value):
    if not isinstance(value,str) or len(value)>100000:
        raise ValueError('Maximal 100 KB')
    value=value.strip().removeprefix('ccufleet://import/')
    try:
        if value.startswith('['):
            return route(json.loads(value))
        if re.fullmatch(r'CCU1\.[a-zA-Z0-9_-]+',value):
            return route(json.loads(base64.urlsafe_b64decode(value[5:]+'===').decode()))
    except (ValueError,RecursionError):
        pass
    raise ValueError('Ungültiger CCU-Code oder Dateiformat')

def inspect(rows,state,prices,shop,names):
    graph,_=edges(prices,shop,dict(state,targets=[r[0] for r in rows]))
    src=''
    result=[]
    insured=False
    for dst,wb,lti in rows:
        pool=[e for e in graph[src] if e['dst']==dst and e['wb']==wb and (not lti or e['lti'])]
        e=min(pool,key=lambda x:x['cents'],default=None)
        if dst not in names:
            status='Unbekannt'
        elif src and prices.get(src,0)>=prices.get(dst,float('inf')):
            status='Wertfolge prüfen'
        elif not e:
            status='Kein passender Eintrag'
        else:
            status=e['kind']
            insured |= e['lti']
        result.append(dict(status=status,cents=e['cents'] if e and status==e['kind'] else None))
        src=dst
    return dict(steps=result,lti=insured and all(x['cents'] is not None for x in result))

def action(c,p,model):
    c.execute('CREATE TABLE IF NOT EXISTS routes(id TEXT PRIMARY KEY,name TEXT,body TEXT,hidden INTEGER)')
    op=p['op']
    if op=='list':
        return [dict(id=i,name=n,rows=json.loads(b),hidden=h) for i,n,b,h in c.execute('SELECT * FROM routes ORDER BY rowid DESC')]
    if op=='archive':
        c.execute('UPDATE routes SET hidden=1-hidden WHERE id=?',(p['id'],))
        return True
    if op=='rename':
        c.execute('UPDATE routes SET name=? WHERE id=?',(label(p['name']),p['id']))
        return True
    rows=decode(p['code']) if 'code' in p else route(p['rows'])
    if op=='save':
        c.execute('INSERT INTO routes VALUES(?,?,?,0)',(uuid.uuid4().hex,label(p['name']),json.dumps(rows)))
        return True
    if op!='review':
        raise ValueError('Unbekannte Aktion')
    m=model()
    return dict(rows=rows,code=encode(rows),**inspect(rows,m['state'],m['prices'],m['shop'],set(m['names'])))

def snapshot(path,manual=False):
    path=Path(path)
    folder=path.parent/'Backups'
    folder.mkdir(exist_ok=True)
    prefix='manuell' if manual else 'auto'
    dest=folder/(prefix+'-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]+'.sqlite')
    tmp=dest.with_suffix('.tmp')
    try:
        with closing(sqlite3.connect(path)) as src,closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:
                raise ValueError('SQLite-Prüfung fehlgeschlagen')
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)
    if not manual:
        for old in sorted(folder.glob('auto-*.sqlite'),key=lambda f:f.stat().st_mtime_ns,reverse=True)[10:]:
            old.unlink(missing_ok=True)
    return str(dest)
