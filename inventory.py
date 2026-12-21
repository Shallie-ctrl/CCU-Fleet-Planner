"""Local inventory policy and idempotent imports from visible RSI pages."""
import re,time
MODES={'keep','upgrade','token','done','melt','use','quote'}
def normalize(x):
    kind=x['kind']
    policy=x.setdefault('policy','use' if kind=='Angebot' else 'keep')
    x.setdefault('known',x['cents']>0)
    x.setdefault('melt',None)
    x.setdefault('insurance','LTI' if x['lti'] else 'Unbekannt')
    x.setdefault('notes','')
    if policy not in MODES or type(x['known'])!=bool:raise ValueError('Freigabe prüfen')
    if x.get('eur') is not None and (kind!='Hangar' or type(x['eur'])!=int or not 0<x['eur']<=100000000 or x['cents']):raise ValueError('Kaufpreis prüfen')
    if x['melt'] is not None and (type(x['melt'])!=int or not 0<=x['melt']<=100000000):raise ValueError('Einschmelzwert prüfen')
    if not isinstance(x['notes'],str) or len(x['notes'])>500 or not isinstance(x['insurance'],str) or len(x['insurance'])>70:raise ValueError('Versicherung oder Notiz prüfen')
    if x.get('syncId') and not re.fullmatch('[a-f0-9]{64}',x['syncId']):raise ValueError('Ungültiger Import')
    if kind=='Hangar':
        valid={'keep','use'} if x['src'] else {'keep','upgrade','token','done','melt'}
        if policy not in valid or (policy=='token' and not x['lti']):raise ValueError('LTI-Token benötigt bestätigte LTI')
    elif kind=='Buyback':
        if policy not in ('keep','quote'):raise ValueError('Buyback-Freigabe prüfen')
        if policy=='quote' and not x['cents']:raise ValueError('Rückkaufpreis fehlt')
    elif not x['cents']:raise ValueError('Angebot benötigt einen positiven Preis')
    return x

def merge(state,rows):
    if not isinstance(rows,list) or len(rows)>200:raise ValueError('Maximal 200 Einträge je Seite')
    known={x['syncId']:x for x in state['items'] if x.get('syncId')}
    stamp=int(time.time()*1000)
    added=changed=0
    for row in rows:
        key=row['syncId']
        if not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Ungültige Kennung')
        if key in state.get('ignored',[]):continue
        row={k:row[k] for k in ('syncId','src','dst','wb','kind','cents','insurance','lti','melt','notes')}
        if row['kind'] not in ('Hangar','Buyback'):raise ValueError('Unbekannter Bestand')
        old=known.get(key)
        if old:
            old['seen']=stamp
            if old.get('observed')!=row:
                old.update(observed=row,policy='keep',conflict=True)
                changed+=1
            continue
        x=normalize(dict(row,qty=1,policy='keep',seen=stamp,observed=row))
        state['items'].append(x)
        known[key]=x
        added+=1
    state['lastSync']=stamp
    state['syncVersion']=state.get('syncVersion',0)+1
    return dict(added=added,changed=changed,count=len(rows))

def buyback(s):
    rows=[dict(x,kind='Angebot',policy='use',fromBuyback=True) if x['kind']=='Buyback' and x.get('policy')=='quote' and x['cents']>0 else x for x in s['items']]
    return dict(s,items=rows) if any(x.get('fromBuyback') for x in rows) else None
