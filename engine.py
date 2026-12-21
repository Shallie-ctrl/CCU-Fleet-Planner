"""Amounts in net USD cents. Multi-label shortest paths with finite inventory."""
from decimal import Decimal
import time
from collections import defaultdict, Counter
from itertools import count
from heapq import heappush, heappop

def cents(p):
    return int(round(Decimal(str(p))*100))

def catalog(data,ships):
    prices={x['name']:cents(x['standardPriceUsd']) for x in ships if x.get('standardPriceUsd')}
    shop=[]
    for x in data['items']:
        if x['k'] not in ('ships','vehicles','ccus') or not x.get('hk') or not x.get('p'):continue
        n=x['hk']
        ccu=x['k']=='ccus'
        wb=x.get('wbu') or {}
        if ccu or x.get('std') or not x['wb']:
            prices[n]=cents(wb.get('std') or x['std'] or x['p'])
        if x['stock'] is not True or x.get('lim') or x.get('js') or x.get('ig'):continue
        def add(value,war):
            shop.append(dict(dst=n,ccu=ccu,cents=cents(value),wb=war,lti=not ccu and x['ins']=='LTI',url=x['u'],qty=x.get('mq') or 0))
        if not ccu:add(x['p'],bool(x['wb']))
        elif not x['wb'] or (wb.get('std') and len(x.get('toSkus') or [])>1):
            add(wb.get('std') or x['p'],False)
        if ccu and wb.get('p') and wb['p']<x['p']:add(wb['p'],True)
    return prices,shop

def edges(prices,shop,state):
    graph=defaultdict(list)
    limits=[]
    checks={(x['src'],x['dst'],x['wb'],x['cents']):x for x in state.get('checks',[]) if 0<=time.time()-x['at']<3600}
    def insert(edge,qty=0):
        if edge['kind'] in ('Basis','CCU geschätzt','Offenes Ziel','Früheres CCU','Theoretisch','Warten','Basis angenommen'):
            check=checks.get((edge['src'],edge['dst'],edge['wb'],edge['cents']))
            if check and not check['ok']:return
            if check and edge['kind'] in ('Basis','CCU geschätzt'):edge['reviewed']=check['qty']>=len(state['targets'])
        edge['slot']=len(limits) if qty else -1
        if qty:limits.append(qty)
        graph[edge['src']].append(edge)
    gap_names={g['dst'] for g in shop if g.get('reason')=='Offenes Ziel'}
    for x in state['items']:
        if x['kind']=='Buyback':continue
        if x['kind']=='Hangar' and x.get('policy') not in ('use','done','token','upgrade'):continue
        if x['src'] and x['src'] in prices and x['dst'] in prices and prices[x['src']]>=prices[x['dst']]:
            raise ValueError('Upgrade mit nicht steigendem Wert prüfen: '+x['src']+' → '+x['dst'])
        insert(dict(x,cents=0 if x['kind']=='Hangar' else x['cents'],paid=x['cents']),x['qty'])
    if state.get('strict'):
        for check in checks.values():
            if check['ok']:
                insert(dict(check,kind='Selbst geprüft',url='',reviewed=True),check['qty'])
    if state['feed']:
        # Regular hops telescope. Only targets, manual starts and the largest
        # standard bridge below each WB price can improve the cash objective.
        keep=set(state['targets'])|{i['src'] for i in state['items']}
        if (state['credit'] or state.get('collect')) and state['wb']:
            for wb in shop:
                if wb['ccu'] and wb['wb']:
                    eligible=[(x['cents'],x['dst']) for x in shop if x['ccu'] and not x['wb'] and not x.get('reason') and x['cents']<wb['cents']]
                    if eligible:keep.add(max(eligible)[1])
        for x in shop:
            if x['ccu']:
                if not x['wb'] and x['dst'] not in keep and not any(not c['ok'] for c in checks.values()):continue
                for name in x.get('origins',prices):
                    p=prices.get(name,0)
                    if 0<p<x['cents'] and name!=x['dst'] and name not in gap_names:
                        row=dict(x,src=name,cents=x['cents']-p,kind=x.get('reason','CCU geschätzt'))
                        row.pop('origins',None)
                        insert(row)
            elif x['lti'] or not state['lti'] or any(i['src'] and i['lti'] for i in state['items']):
                insert(dict(x,src='',kind=x.get('reason','Basis')),x['qty'] if x['qty']<len(state['targets']) else 0)
    graph[''].sort(key=lambda edge:edge.get('policy')!='done')
    return graph,limits

def solve(prices,shop,state):
    targets=state['targets']
    graph,limits=edges(prices,shop,state)
    credit=state['credit']
    # At equal position and stock, smaller total and smaller cash-only portion
    # can never worsen any continuation, including after applying shared credit.
    collect=state.get('collect',False)
    serial=count()
    frontier=defaultdict(list)
    queue=[]
    def push(i,node,lti,used,total,wb,path):
        key=i,node,lti,used
        score=total,wb,len(path)
        labels=frontier[key]
        if any(a<=total and (b<=wb or (not credit and not collect)) and (a<total or c<=len(path)) for a,b,c in labels):return
        labels[:]=[(a,b,c) for a,b,c in labels if not(total<=a and (wb<=b or (not credit and not collect)) and (total<a or len(path)<=c))]
        labels.append(score)
        heappush(queue,(max(wb,total-credit),total,wb if collect else 0,len(path),next(serial),key,wb,path))
    push(0,'',False,(0,)*len(limits),0,0,[])
    while queue:
        cash,total,_,steps,_,key,wb,path=heappop(queue)
        if (total,wb,steps) not in frontier[key]:continue
        i,node,lti,used=key
        if i==len(targets):
            return verify_plan(dict(cash=cash,total=total,used=total-cash,wb=wb,path=path),state,limits)
        if node==targets[i] and (lti or not state['lti']):
            push(i+1,'',False,used,total,wb,path)
            continue
        if len(frontier)>45000 or len(queue)>120000:raise ValueError('Zu viele Kombinationen. Bitte Flotte verkleinern.')
        for e in graph.get(node,()):
            if e['kind']=='Offenes Ziel' and e['dst']!=targets[i]:continue
            if e.get('policy')=='done' and (e['dst']!=targets[i] or (state['lti'] and not e['lti'])):continue
            if e['wb'] and not state['wb'] and e['kind']!='Hangar':continue
            if not node and state['lti'] and not e['lti'] and not any(x['src'] and x['lti'] for x in state['items']):continue
            k=e['slot']
            stock=used
            if k>=0:
                if used[k]>=limits[k]:continue
                stock=used[:k]+(used[k]+1,)+used[k+1:]
            push(i,e['dst'],lti or e['lti'],stock,total+e['cents'],wb+(e['cents'] if e['wb'] or e.get('fromBuyback') else 0),path+[dict(e,index=i,insured=lti or e['lti'])])
    return None

def verify_plan(result,state,limits):
    """Reconstruct each terminal ship and reconcile stock and money independently."""
    ends=['']*len(state['targets'])
    insured=[False]*len(ends)
    stock=Counter()
    total=cash_only=0
    for step in result['path']:
        i=step['index']
        if not 0<=i<len(ends) or ends[i]!=step['src'] or not step['dst']:
            raise ValueError('Unterbrochene Upgrade-Kette')
        if step['kind']=='Hangar' and step.get('policy') not in ('use','done','upgrade','token'):
            raise ValueError('Geschützter Bestand')
        slot=step['slot']
        if slot>=0:
            stock[slot]+=1
            if slot>=len(limits) or stock[slot]>limits[slot]:raise ValueError('Bestand mehrfach verwendet')
        ends[i]=step['dst']
        insured[i]|=bool(step['lti'])
        if insured[i]!=step['insured']:raise ValueError('Versicherung inkonsistent')
        total+=step['cents']
        if step['wb'] or step.get('fromBuyback'):cash_only+=step['cents']
    if ends!=state['targets'] or (state['lti'] and not all(insured)):
        raise ValueError('Zielflotte unvollständig')
    if (total,cash_only,max(total-state['credit'],cash_only),total-result['cash'])!=(result['total'],result['wb'],result['cash'],result['used']):
        raise ValueError('Guthaben oder Kaufpreis inkonsistent')
    return result
