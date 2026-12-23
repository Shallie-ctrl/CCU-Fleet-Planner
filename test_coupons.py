import unittest
import coupons
class CouponTests(unittest.TestCase):
 def test_discovery(self):
  rows=coupons.discover('<p>Christmas 10% Coupon code: XMAS10</p>','https://www.mmopixel.com/')
  self.assertEqual(rows[0]['percent'],10);self.assertEqual(rows[0]['status'],'ungeprüft')
 def test_ambiguous(self):
  self.assertIsNone(coupons.discover('10% or 20% Coupon: XMAS','url')[0]['percent'])
 def test_script(self):
  self.assertEqual(coupons.discover('<script>Coupon: FAKE</script>','url'),[])
 def test_estimate(self):
  self.assertEqual(coupons.estimate(288,10),259.2)
