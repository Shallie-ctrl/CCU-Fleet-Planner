from datetime import date
import unittest,json
from unittest.mock import Mock
import market,browse

class PriceTests(unittest.TestCase):
    def test_header(self):
        for ship in ('Galaxy','Asgard','Ursa Medivac'):
            doc=f"<h2>{ship} - Standalone Ship / LTI / CCU'ed</h2><i>Gegenstand</i>(5)<b>€ 199,50</b>Server: LIVE Jetzt bestellen Beschreibung €1.20"
            q=market.quote(ship,market.product_url(ship),doc)
            self.assertEqual((q['price'],q['insurance'],q['state']),(199.5,'LTI','Bestellbutton vorhanden'))
    def test_no_match(self):
        for doc in ['Super Galaxy - Standalone Ship / LTI €92 Server:','Galaxy XL - Standalone Ship / LTI €92 Server:', 'Galaxy - Standalone Ship / LTI €92 €80 Server:', 'Galaxy - Standalone Ship / LTI Server: Beschreibung €99', 'Galaxy - Standalone Ship / LTI €1,234.50 Server:']:
            with self.assertRaises(ValueError):market.quotes('Galaxy','url',doc)
    def test_variants(self):
        obj={'@type':'Product','name':'Asgard - Standalone Ship','offers':[
            dict(price=12,priceCurrency='USD',availability='https://schema.org/InStock',name='LTI',**{'@type':'Offer'}),
            dict(price=8,priceCurrency='EUR',availability='OutOfStock',name='2 Years',**{'@type':'Offer'})]}
        doc='<script type="application/ld+json">'+json.dumps(obj)+'</script>'
        rows=market.quotes('Asgard','url',doc)
        self.assertEqual([x['insurance'] for x in rows],['LTI','24 Monate'])
        self.assertEqual([x['state'] for x in rows],['gelistet','ausverkauft'])
        with self.assertRaises(ValueError):market.quote('Asgard','url',doc)
    def test_fx(self):
        stamp=date.today().isoformat()
        xml=f'<root xmlns="urn:ecb"><Cube time="{stamp}"><Cube rate="1.25" currency="USD"/></Cube></root>'
        api=Mock(side_effect=[OSError(),xml])
        self.assertEqual(market.euro_rate(api),[1.25,stamp])
        self.assertEqual(api.call_count,2)
        for bad in (xml.replace(stamp,'2020-01-01'),xml.replace('1.25','NaN'),'<error/>'):
            with self.assertRaises(ValueError):market.euro_rate(lambda *_:bad)
    def test_wiki(self):
        row=dict(name='Example',cargo_capacity=0,seating=dict(beds=2,medical_beds=1),sizes=dict(length=-1))
        self.assertEqual(browse.wiki_specs([row]),{'Example':dict(beds=2,medicalBeds=1,cargoScu=0)})
        self.assertEqual(browse.wiki_specs([row,row]),{})
    def test_api_cache(self):
        import subprocess,sys,os,tempfile
        with tempfile.TemporaryDirectory() as h:
            subprocess.run([sys.executable,'-c',"""import planner as p
from unittest.mock import patch
p.init()
with patch.object(p.market,'read',return_value='Galaxy - Standalone Ship / LTI €280 Server: LIVE Jetzt bestellen') as read:
    result=p.merchant('Galaxy')
    assert result['rows'][0]['price']==280
    assert p.merchant('Galaxy')==result and read.call_count==1
    result['checked']=0
    with p.db() as c:p.put(c,'mm41:Galaxy',result)
    read.side_effect=OSError()
    after=p.merchant('Galaxy')
    assert after['offline'] and after['rows']==result['rows']
"""],env=dict(os.environ,CCU_HOME=h),check=True,timeout=30)
    def test_conflict(self):
        doc="""<script type="application/ld+json">{"@type":"Product","name":"F7C-M - Standalone Ship","offers":{"@type":"Offer","price":"50","priceCurrency":"EUR"}}</script><h1>F7C-M - Standalone Ship / LTI</h1> €45 Server: LIVE"""
        with self.assertRaises(ValueError):market.quotes('F7C-M','url',doc)
