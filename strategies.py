"""Separate current estimates, optional future gaps and recorded CCU offers."""
import time
from collections import Counter
from engine import solve,cents

def reference(history,names):
    rows=[]
    for name in dict.fromkeys(names):
        events=[x for x in history.get(name,[]) if len(x)>=4 and x[3]=='W' and x[2] and x[1]]
        cheapest=min(events,key=lambda x:x[2],default=None)
        rows.append(dict(name=name,count=len(events),low=cents(cheapest[2]) if cheapest else None,
                         at=cheapest[0] if cheapest else None,last=max((x[1] for x in events),default=None)))
    return rows

def archived(prices,now,records):
    """Reuse only observed WB target prices with unchanged standard value."""
    lows={}
    for stamp,group in records:
        standard={x['dst']:x['cents'] for x in group if x['ccu'] and not x['wb']}
        for x in group:
            n=x['dst']
            if not (x['ccu'] and x['wb'] and n in prices and standard.get(n)==prices[n]):continue
            if n not in lows or x['cents']<lows[n]['cents']:
                lows[n]=dict(x,period=stamp,url='',reason='Früheres CCU')
    return [v for n,v in lows.items() if not any(x['dst']==n and x['ccu'] and x['wb'] and x['cents']<=v['cents'] for x in now)]

def compare(state,p,a,history,records,stamp):
    targets=state['targets']
    report=dict(refs=reference(history,targets),fresh=0<=time.time()*1000-stamp<3600000)
    if not targets:return report
    strict=dict(state,strict=True,feed=False,items=[x for x in state['items'] if x['kind']=='Hangar'])
    report['checked']=solve(p,[],strict)
    if not state['feed']:return report
    # Conditional last leg only. No CCU is inferred from a standalone discount.
    gaps=[]
    for n in set(targets):
        if not p.get(n) or p[n]>=100000 or n not in history:continue
        if any(x['dst']==n and (x['ccu'] or x['lti']) for x in a):continue
        if any(x['dst']==n and x['kind']!='Buyback' for x in state['items']):continue
        gaps.append(dict(dst=n,ccu=True,cents=p[n],wb=False,lti=False,url='',qty=0,reason='Offenes Ziel'))
    scenario=dict(state,collect=True)
    future=solve(p,a+gaps,scenario)
    report['collect']=future
    if state['wb']:
        past=archived(p,a,records)
        report['past']=solve(p,a+gaps+past,scenario) if past else future
    return report
