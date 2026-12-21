import unittest,json
from pathlib import Path
from browse import products,classify
class CatalogTest(unittest.TestCase):
    def setUp(self):
        seed=json.loads(Path(__file__).with_name('seed.json').read_text('utf8'))
        self.rows={r['name']:r for r in products(seed['ships'],seed['names'],seed['data']['items'],[],{})}
    def test_specs(self):
        g=self.rows['Galaxy']
        self.assertEqual((110,64,6),(g['lengthM'],g['cargoScu'],g['crewMax']))
        self.assertEqual([360,400],sorted(x['p'] for x in g['offers']))
    def test_ground(self):
        for name in ['Ursa Medivac','G12','Ranger RC','ROC','Cyclone MT','Pulse']:
            self.assertEqual('Bodenfahrzeuge',self.rows[name]['group'])
    def test_bundle(self):
        module=self.rows['Galaxy - Refinery Module']
        self.assertFalse(module['offers'])
        self.assertEqual(435,self.rows[module['bundle']]['offers'][0]['p'])
    def test_supplement(self):
        self.assertEqual('Paints',classify({'k':'misc','n':'Galaxy - Luster Paint'}))
        self.assertEqual('Module',classify({'k':'misc','n':'Galaxy - Medical Module'}))
        self.assertEqual('Pakete',classify({'k':'packages'}))
    def test_links(self):
        rows=products([],[],[],[dict(k='paints',n='Galaxy - Fake Paint',u='https://robertsspaceindustries.com.example.org/pledge/Fake',img='javascript:alert(1)')],{})
        self.assertFalse(rows[-1]['offers'])
        self.assertFalse(rows[-1]['img'])
