"""Separate current estimates, optional future gaps and recorded CCU offers."""
import time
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

def hypothetical(name,value,reason,ccu=True):
    return dict(dst=name,ccu=ccu,cents=value,wb=False,lti=False,url='',qty=0,reason=reason)

def usable(item):
    return item['kind']=='Angebot' or (item['kind']=='Hangar' and item.get('policy') in ('upgrade','use','token','done'))

def theory(state,prices,shop,models,lti_starts):
    """Reference bridges into owned CCUs and final ships. Never send these rows to checkout."""
    owned=[x for x in state['items'] if usable(x)]
    targets=set(state['targets'])
    destinations=targets|{x['src'] for x in owned if x['src']}
    # No rebates from sales or inferred insurance. LTI is a condition on an
    # observed model, never a claim about a new standard pledge.
    observed=set(lti_starts)|{x['dst'] for x in shop if x['lti'] and not x['ccu']}
    candidates=[(v,n) for n,v in prices.items() if n in models and v>0
                and (not state['lti'] or n in observed)]
    starts=[]
    # Standard hops telescope, so extra starts are only useful when blocked.
    blocked={x['src'] for x in state.get('checks',[]) if not x['ok'] and 0<=time.time()-x['at']<3600}
    for price,name in sorted(candidates):
        starts.append(dict(hypothetical(name,price,'Basis angenommen',False),lti=state['lti']))
        if name not in blocked and '' not in blocked:break
    origins=sorted({x['dst'] for x in starts+owned})
    bridges=[dict(hypothetical(n,prices[n],'Theoretisch'),origins=origins)
             for n in sorted(destinations) if n in models and prices.get(n,0)>0]
    return solve(prices,starts+bridges,dict(state,feed=True,collect=False,strict=False,items=owned))

def compare(state,p,a,history,records,stamp,models=None,lti_starts=()):
    targets=state['targets']
    report=dict(refs=reference(history,targets),fresh=0<=time.time()*1000-stamp<3600000,
                checked=None,collect=None,past=None,theory=None,reasons=[],errors=[])
    if not targets:return report
    models=set(models if models is not None else p)
    def attempt(label,fn):
        try:return fn()
        except ValueError as exc:
            report['errors'].append(label+' · '+str(exc))
    strict=dict(state,strict=True,feed=False,items=[x for x in state['items'] if x['kind']=='Hangar'])
    report['checked']=attempt('Sofortkauf',lambda:solve(p,[],strict))
    report['theory']=attempt('Theorie',lambda:theory(state,p,a,models,lti_starts))
    for name in dict.fromkeys(targets):
        reasons=[]
        if name not in models:reasons.append('Kein eindeutiges Modell. Schreibweise und Variante prüfen.')
        elif not p.get(name):reasons.append('Referenzwert fehlt. Kein Upgrade-Preis ableitbar.')
        if p.get(name,0)>=100000 and not any(x['dst']==name and x['ccu'] for x in a):
            reasons.append('Nur Wertvergleich. Ohne CCU-Nachweis plant der Sammelmodus ab 1.000 USD keinen offenen Schlusskauf.')
        if not state['feed']:reasons.append('Shop-Schätzungen sind deaktiviert.')
        elif not any(x['dst']==name and x['ccu'] and (not x['wb'] or state['wb']) for x in a):
            reasons.append('Kein passendes Ziel-CCU im Shopstand. Auf ein Angebot warten oder eigenen Bestand prüfen.')
        if any(x['dst']==name and x.get('policy')=='keep' for x in state['items']):
            reasons.append('Bestand mit „Behalten“ bleibt geschützt.')
        if any(x.get('dst')==name and not x['ok'] and 0<=time.time()-x['at']<3600 for x in state.get('checks',[])):
            reasons.append('Mindestens ein Schritt ist von dir gesperrt.')
        if reasons:report['reasons'].append(dict(name=name,notes=reasons))
    if not report['theory']:
        report['errors'].append('Keine gemeinsame Referenzkette. '+('LTI-Start oder bestätigtes LTI-Upgrade erforderlich. ' if state['lti'] else '')+'Modellwerte, freigegebene Stückzahlen und Sperren prüfen.')
    if not state['feed']:return report
    # Conditional last legs and missing entries into existing upgrade tokens.
    destinations=set(targets)|{x['src'] for x in state['items'] if usable(x) and x['src']}
    gaps=[]
    for n in sorted(destinations):
        if n not in models or not p.get(n) or p[n]>=100000 or n not in history:continue
        if any(x['dst']==n and x['ccu'] and not x['wb'] for x in a):continue
        gaps.append(hypothetical(n,p[n],'Offenes Ziel' if n in targets and not any(
            x.get('src')==n and usable(x) for x in state['items']) else 'Warten'))
    scenario=dict(state,collect=True,strict=False)
    report['collect']=attempt('Sammeln',lambda:solve(p,a+gaps,scenario))
    if state['wb']:
        past=archived(p,a,records)
        report['past']=attempt('Archiv',lambda:solve(p,a+gaps+past,scenario)) if past else report['collect']
    return report
