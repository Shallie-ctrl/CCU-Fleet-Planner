"""Browse independently of planner values and stock."""
import re
GALAXY='https://robertsspaceindustries.com/en/pledge/ships/galaxy/Galaxy'
MMO='https://www.mmopixel.com/de/star-citizen/galaxy-standalone-ship'
def classify(row):
    title=str(row.get('n') or '')
    path=str(row.get('u') or '').lower()
    group=str(row.get('k') or '').lower()
    if group in ('ships','vehicles','ccus'):return
    if 'paint' in group or 'paint' in path or re.search(r'\bPaints?\b',title,re.I):return 'Paints'
    if 'module' in group or re.search(r'\bModule[s]?\b',title,re.I):return 'Module'
    if 'pack' in group or 'package' in path or row.get('packShips'):return 'Pakete'

def products(ships,names,items,extras,pictures):
    entries={}
    for x in ships:
        name=x['name']
        ground=x.get('type') in ('Ground Vehicle','Power Suit','Grav-Lev Bike') or name.startswith(('G12','Ranger '))
        entries[name]=dict(x,group='Bodenfahrzeuge' if ground else 'Raumschiffe',img=pictures.get(name),offers=[])
    for name in names:
        if name in entries or name.removeprefix('MISC ') in entries:continue
        parent=max((n for n in entries if name.startswith(n+' ')),key=len,default='')
        entries[name]=dict(name=name,group=entries.get(parent,{}).get('group','Weitere Varianten'),img=pictures.get(name),offers=[])
    for name in ('Auxilia','MFC'):
        if not any(n.split()[-1]==name for n in entries if n):
            entries[name]=dict(name=name,group='Bodenfahrzeuge',offers=[],note='Vormerkung · technische Daten ausstehend')
    entries.setdefault('Galaxy',dict(name='Galaxy',group='Raumschiffe',offers=[])).update(
        explore=GALAXY,market=MMO,art='galaxy',note='Modulares Mehrzweckschiff · Fracht, Medizin oder Raffinerie. Bewaffnung laut RSI-Screenshot: 3 ferngesteuerte Türme mit je 2 × CF-557 Galdereen (S5), 4 × MSD-582 (S5).')
    for title,desc,art in [('Cargo Module','Frachtmodul',''),('Medical Module','Medizinmodul',''),('Refinery Module','Raffineriemodul',''),('Luster Paint','Weiße Lackierung','luster'),('Bravura Paint','Graue Lackierung mit orangefarbenen Akzenten','bravura'),('Candor Paint','Blaue und türkisfarbene Lackierung','candor')]:
        name='Galaxy - '+title
        entries[name]=dict(name=name,group='Module' if 'Module' in title else 'Paints',parent='Galaxy',art=art,note=desc,explore=GALAXY,offers=[])
    bases=sorted((n for n,v in entries.items() if v['group'] in ('Raumschiffe','Bodenfahrzeuge')),key=len,reverse=True)
    aliases={'Mole':'MOLE','C8R Pisces':'C8R Pisces Rescue','Hyūn':'Hyun','Ursa Rover':'Ursa','PTV Buggy':'PTV'}
    for x in items+extras:
        n=x.get('n')
        if not n or x.get('k')=='ccus':continue
        if aliases.get(n) in entries:n=aliases[n]
        group=classify(x)
        parent=next((v for v in bases if n.casefold().startswith(v.casefold()+' - ') or n==v),None)
        if not group and n not in entries and not parent:
            group='Pakete' if n.startswith('Galaxy ') or x.get('packShips') else 'Shopvarianten'
            parent=next((v for v in bases if n.startswith(v+' ')),None)
        if group and n not in entries:
            entries[n]=dict(name=n,group=group,parent=parent,offers=[])
        obj=entries.get(n) or entries.get(parent)
        if not obj:continue
        if not obj.get('img'):obj['img']=x.get('img')
        if re.fullmatch(r'https://robertsspaceindustries\.com/(?:en/)?pledge/[a-zA-Z0-9_./%?&=+-]+',x.get('u') or ''):
            obj['offers'].append({k:x.get(k) for k in ('n','u','p','wb','ins','stock','lim','ig','js','hk','k')})
    for x in entries.values():
        if not re.fullmatch(r'https://media.openhangar.space/[a-zA-Z0-9._/-]+',x.get('img') or ''):x['img']=''
    for module,edition in [('Cargo','Freighter'),('Medical','Hospital'),('Refinery','Refinery')]:
        package=entries.get('Galaxy '+edition+' - 2 Year')
        if package:
            module_row=entries['Galaxy - '+module+' Module']
            module_row['bundle']=package['name']
            if not module_row['img']:
                module_row['img']=package.get('img','')
                module_row['note']+=' · Abbildung des Schiffspakets'
    return assess(list(entries.values()))

def assess(rows):
    import unicodedata,math
    def key(n):return unicodedata.normalize('NFKD',n.casefold()).encode('ascii','ignore').decode()
    images={}
    for x in rows:
        if x.get('img'):images.setdefault(key(x['name']),set()).add(x['img'])
    for x in rows:
        flags=x['audit']=[]
        opts=images.get(key(x['name']),set())
        if not x.get('img') and len(opts)==1:x['img']=next(iter(opts))
        if not x.get('img'):flags.append('Kein eindeutiges Bild')
        for k in ('lengthM','beamM','heightM','massKg','scmSpeedMs','navSpeedMs','shieldHp','hullHp','armorHp','crewMin','crewMax','beds','largestBoxScu','cargoScu','standardPriceUsd','storePriceUsd','crewStations','quantumSpeedMs','zeroToScmS'):
            v=x.get(k)
            if v is not None and (type(v) not in (float,int) or not math.isfinite(v) or v<0):
                flags.append('Ungültiger Wert für '+k)
                x[k]=None
        if (x.get('crewMin') or 0)>(x.get('crewMax') or 0) and x.get('crewMax') is not None:
            flags.append('Besatzung widersprüchlich')
            x['crewMin']=x['crewMax']=None
        grids=x.get('cargoGrids')
        if grids and x.get('cargoScu') is not None:
            try:
                if sum(g['scu']*g['count'] for g in grids)!=x['cargoScu']:flags.append('Frachtgitter und Kapazität weichen ab')
            except (TypeError,KeyError):flags.append('Frachtgitter unklar')
        if not x.get('wikiGameVersion'):flags.append('Kein Patchnachweis')
        for o in x['offers']:
            if type(o.get('p')) not in (int,float) or not 0<o['p']<1000000:
                o['p']=None
                flags.append('Angebot ohne gesicherten Preis')
    return rows

def wiki_specs(rows):
    import math
    fields={'cargoScu':'cargo_capacity','lengthM':'sizes.length','beamM':'sizes.beam',
            'heightM':'sizes.height','crewMin':'crew.min','crewMax':'crew.max',
            'crewStations':'seating.crew_stations','beds':'seating.beds',
            'medicalBeds':'seating.medical_beds','shieldHp':'shield_hp','scmSpeedMs':'speed.scm'}
    result={}
    for row in rows:
        name=row.get('name')
        if not isinstance(name,str) or not name.strip():continue
        if name in result:
            result[name]=None
            continue
        values={}
        for key,path in fields.items():
            val=row
            for part in path.split('.'):
                val=val.get(part) if isinstance(val,dict) else None
            if type(val) in (int,float) and 0<=val<10**12 and math.isfinite(val):
                if key in ('crewStations','crewMin','crewMax','beds','medicalBeds') and val!=int(val):continue
                values[key]=val
        result[name]=values
    return {k:v for k,v in result.items() if v}
