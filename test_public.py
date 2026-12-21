import unittest,delivery
from unittest.mock import patch
from version_info import REPO

class Public(unittest.TestCase):
    def test_order(self):
        versions=['0.5.0-beta.'+v for v in ['3','3.1','3.2','3.10','4']]+['0.5.0']
        self.assertEqual(sorted(reversed(versions),key=delivery.version),versions)
    def test_upgrade(self):
        tag='v0.5.0-beta.3.2'
        asset=dict(name='CCU_Fleet_Planner_0.5.0-beta.3.2_Win64.zip',state='uploaded',size=42,digest='sha256:'+'1'*64)
        rows=[dict(tag_name=tag,prerelease=True,assets=[asset])]
        with patch.object(delivery,'VERSION','0.5.0-beta.3.1'):
            self.assertIsNone(delivery.discover(REPO,lambda _:rows))
            item=delivery.discover(REPO,lambda _:rows,True)
            self.assertEqual(item['download'],f'https://github.com/{REPO}/releases/download/{tag}/'+asset['name'])
            item['download']+='x'
            with self.assertRaises(ValueError):delivery.prepare(item,None,None)
    def test_invalid(self):
        for v in ('v0.5.0-beta.3.0','0.5.0-beta.3.01','0.5.0-beta.3.2.1'):
            with self.assertRaises(ValueError):delivery.version(v)
