"""Reproducible offline audit of the bundled snapshot."""
from pathlib import Path
from collections import Counter
import json, math
from urllib.parse import urlsplit
import browse

def positive(x):
    return type(x) in (float,int) and math.isfinite(x) and x>0

def report():
    s=json.loads(Path('seed.json').read_text('utf8'))
    ships=s['ships']
    items=s['data']['items']
    series=s['data']['history']
    pics={x['hk']:x['img'] for x in items if x.get('hk') and x.get('img')}
    pics.update(json.loads(Path('pictures.json').read_text('utf8')))
    out=['# Katalogprüfung','', 'Diese Prüfung bewertet die mitgelieferten Daten. Sie bestätigt weder LIVE-Werte noch aktuelle Kaufbarkeit oder Erreichbarkeit von Bildern. Schlafplätze, Gesamtfracht und maximale Kistengröße sind unterschiedliche Angaben. Betten und maximale Kistengrößen bleiben bis zum Nachweis offen.', '',
        f'{len(ships)} Modelle, {len(items)} Shoppositionen und {len(series)} Preisreihen.','']
    for name,count in Counter(x['name'] for x in ships).items():
        if count>1:out.append(f'- Mehrfacher Modellname {name} ({count})')
    issues=[]
    for i,x in enumerate(items):
        link=urlsplit(x.get('u') or '')
        if link.scheme!='https' or link.hostname not in ('robertsspaceindustries.com','www.robertsspaceindustries.com') or not positive(x.get('p')) or not x.get('n'):
            issues.append(f"- Position {i+1} {x.get('n')} – Shopadresse, Name oder Preis prüfen")
    for name,rows in series.items():
        for j,r in enumerate(rows):
            if not (isinstance(r,list) and len(r)>=3 and positive(r[0]) and (r[1] is None or positive(r[1]) and r[1]>=r[0]) and positive(r[2])):
                issues.append(f'- {name} – Zeitraum oder Preis in Abschnitt {j+1} prüfen')
    products=browse.products(ships,s['names'],items,[],pics)
    flags=Counter(f for x in products for f in x['audit'])
    out+=[f'{len(issues)} Hinweise zu Shoppositionen und Zeitreihen.','',*issues,'',f'## {len(products)} Katalogeinträge einschließlich Varianten und Zubehör','']
    out.extend(f'- {f} ({n})' for f,n in sorted(flags.items()))
    out+=['','## Einzelprüfung','','Modell | Datenstand | Auffälligkeiten im automatischen Test','---|---|---']
    for x in sorted(products,key=lambda x:x['name'].casefold()):
        out.append(' | '.join([x['name'],x.get('wikiGameVersion') or '–',', '.join(x['audit']) or '–']))
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    Path('DATENPRUEFUNG.md').write_text(report(),encoding='utf8')
