"""Public MMOPIXEL pages. Match exact standalone products and keep quotes separate."""
from html.parser import HTMLParser
import re, json, time, urllib.request, unicodedata, math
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
def quote(name,url,html):
    def walk(v):
        if type(v)==dict:
            if v.get('@type')=='Product':yield v
            yield from walk(v.get('@graph'))
            yield from walk(v.get('itemListElement'))
            yield from walk(v.get('item'))
        elif type(v)==list:
            for x in v:yield from walk(x)
    for raw in re.findall(r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>(.*?)</script>""",html,re.S|re.I):
        try:data=json.loads(raw)
        except ValueError:continue
        for p in walk(data):
            if slug(str(p.get('name')))!=slug(name)+'-standalone-ship':continue
            o=p.get('offers')
            if isinstance(o,list) and len(o)==1:o=o[0]
            if not isinstance(o,dict) or o.get('@type')!='Offer' or o.get('priceCurrency') not in ('EUR','USD'):continue
            try:price=float(o['price'])
            except (TypeError,KeyError,ValueError):continue
            if not math.isfinite(price) or not 0<price<1000000:continue
            state={'InStock':'gelistet','OutOfStock':'ausverkauft'}.get(str(o.get('availability')).split('/')[-1],'unbekannt')
            return dict(price=price,currency=o['priceCurrency'],url=url,state=state,time=int(time.time()*1000))
    raise ValueError('Kein eindeutiger strukturierter Preis. Bitte den Produktlink prüfen.')

