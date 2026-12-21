"""Public MMOPIXEL pages. Match exact standalone products and keep quotes separate."""
from html.parser import HTMLParser
import re, json, time, urllib.request, unicodedata
from urllib.parse import urljoin

BASE='https://www.mmopixel.com/de/star-citizen-ships-packages'
PATTERN=r'https://www\.mmopixel\.com/(?:de/)?star-citizen/([a-z0-9-]+)-standalone-ship/?'
def slug(n):
    return re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',n.casefold()).encode('ascii','ignore').decode()).strip('-')
def read(url):
    if url!=BASE and not re.fullmatch(PATTERN,url):raise ValueError('Kein Produktlink')
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CLIN-Fleet-Planner/0.5'}),timeout=10) as r:
        if r.url.rstrip('/')!=url.rstrip('/'):raise ValueError('Weiterleitung zum Shop prüfen')
        return r.read(4000000).decode('utf8','replace')
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links={}
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        url=urljoin(BASE,dict(attrs).get('href') or '').split('?')[0].split('#')[0]
        m=re.fullmatch(PATTERN,url)
        if m:self.links[m[1]]=url
def products(names,html):
    parser=Links()
    parser.feed(html)
    keys={}
    for n in names:keys.setdefault(slug(n),set()).add(n)
    return {next(iter(keys[k])):url for k,url in parser.links.items() if len(keys.get(k,[]))==1}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text=[]
        self.scripts=[]
        self.ignore=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','template','noscript'):
            ld=tag=='script' and str(dict(attrs).get('type')).lower()=='application/ld+json'
            self.ignore.append((tag,ld))
    def handle_endtag(self,tag):
        if self.ignore and self.ignore[-1][0]==tag:self.ignore.pop()
    def handle_data(self,data):
        if not self.ignore:self.text.append(data)
        elif self.ignore[-1][1]:
            try:self.scripts.append(json.loads(data))
            except ValueError:pass

def insurance(text):
    if re.search(r'\b(?:LTI|Lifetime Insurance)\b',text,re.I):return 'LTI'
    m=re.search(r'\b(\d{1,3})[ -]*(months?|monate?|years?|jahre?)\b',text,re.I)
    if m:return str(int(m[1])*(1 if m[2].lower().startswith('m') else 12))+' Monate'
    return 'offen'

def products_ld(v):
    if isinstance(v,list):
        for x in v:yield from products_ld(x)
    elif isinstance(v,dict):
        if v.get('@type')=='Product':yield v
        for key in ('@graph','itemListElement','item','mainEntity','hasVariant'):
            yield from products_ld(v.get(key))

def quotes(name,url,html):
    page=Page()
    page.feed(html)
    page.close()
    key=slug(name)+'-standalone-ship'
    rows=[]
    def add(amount,currency,title,stock,origin):
        if currency not in ('EUR','USD') or not re.fullmatch(r'\d{1,6}(?:[.,]\d{1,2})?',str(amount)):return
        price=float(str(amount).replace(',','.'))
        if price<=0:return
        rows.append(dict(price=price,currency=currency,url=url,state=stock,time=int(time.time()*1000),
                         variant=title[:140],insurance=insurance(title),source=origin))
    for p in products_ld(page.scripts):
        title=str(p.get('name',''))
        if slug(title.split('/')[0])!=key:continue
        offers=p.get('offers')
        for o in offers if isinstance(offers,list) else [offers]:
            if not isinstance(o,dict) or o.get('@type')!='Offer':continue
            if o.get('url') and urljoin(url,str(o['url'])).split('?')[0].rstrip('/')!=url.rstrip('/'):continue
            state={'InStock':'gelistet','OutOfStock':'ausverkauft','SoldOut':'ausverkauft'}.get(str(o.get('availability')).split('/')[-1],'unbekannt')
            add(o.get('price'),o.get('priceCurrency'),title+' '+str(o.get('name') or ''),state,'Produktdaten')
    # Only use the product header up to the server selector, never recommendations.
    text='\n'.join(' '.join(v.split()) for v in page.text if v.strip())
    header=re.split(r'\b(?:Beschreibung|Description)\b',text,1,flags=re.I)[0]
    m=re.search(r'(?:^|\n)'+re.escape(name)+r'\s*[-–]\s*Standalone Ship\b(.{0,180}?)\s*Server\s*:',header,re.I|re.S)
    if m and len(re.findall(r'Standalone Ship\s*/',header,re.I))<=1:
        part=m[1]
        money=re.findall(r'([€$])\s*(\d{1,6}(?:[.,]\d{2})?)(?![\d.,])',part)
        if len(money)==1 and re.match(r'^\s*(?:/|Gegenstand|Item|[€$])',part,re.I):
            symbol,amount=money[0]
            title=name+' · Standalone Ship '+re.split(r'Gegenstand|\bItem\b|[€$]',part,1,flags=re.I)[0].strip()
            tail=header[m.end():m.end()+300]
            state='ausverkauft' if re.search('ausverkauft|out of stock|sold out',tail,re.I) else ('Bestellbutton vorhanden' if re.search('Jetzt bestellen|Order Now',tail,re.I) else 'unbekannt')
            currency='EUR' if symbol=='€' else 'USD'
            if any(r['currency']==currency for r in rows) and not any(r['currency']==currency and r['price']==float(amount.replace(',','.')) for r in rows):
                raise ValueError('Produktseite und strukturierter Preis widersprechen sich')
            if not any(r['currency']==currency for r in rows):
                add(amount,currency,title,state,'Produktseite')
            else:
                for r in rows:
                    if r['currency']==currency and r['price']==float(amount.replace(',','.')) and r['insurance']=='offen':
                        r.update(insurance=insurance(title),variant=title)
    if not rows:raise ValueError('Kein eindeutiger Preis für dieses Modell.')
    return rows

def quote(name,url,html):
    rows=quotes(name,url,html)
    if len(rows)!=1:raise ValueError('Mehrere Angebote')
    return rows[0]

def euro_rate(fetch):
    from datetime import date
    from xml.etree import ElementTree as ET
    for filename in ('eurofxref-daily.xml','eurofxref-hist-90d.xml'):
        try:
            root=ET.fromstring(fetch('https://www.ecb.europa.eu/stats/eurofxref/'+filename,True))
            rates=[]
            for day in root.iter():
                if 'time' not in day.attrib:continue
                stamp=date.fromisoformat(day.attrib['time'])
                if not 0<=(date.today()-stamp).days<=7:continue
                for item in day:
                    if item.get('currency')=='USD':
                        value=float(item.get('rate','0'))
                        if 0<value<100:rates.append((stamp,value))
            if rates:
                stamp,value=max(rates)
                return [value,stamp.isoformat()]
        except (ET.ParseError,ValueError,OSError):continue
    # Independent ECB Data Portal endpoint if the XML feeds fail.
    import csv,io
    try:
        data=fetch('https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?lastNObservations=1&format=csvdata',True)
        for row in csv.DictReader(io.StringIO(data.lstrip('\ufeff'))):
            if row.get('CURRENCY')!='USD' or row.get('CURRENCY_DENOM')!='EUR':continue
            stamp=date.fromisoformat(row['TIME_PERIOD'])
            value=float(row['OBS_VALUE'])
            if 0<=(date.today()-stamp).days<=7 and 0<value<100:return [value,stamp.isoformat()]
    except (csv.Error,KeyError,ValueError,OSError,TypeError):pass
    raise ValueError('Kein aktueller EZB-Kurs verfügbar')

def product_url(name):
    return 'https://www.mmopixel.com/de/star-citizen/'+slug(name)+'-standalone-ship'
