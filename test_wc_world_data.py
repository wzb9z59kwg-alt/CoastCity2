import unittest, math, collections, json, tempfile
import wc_world_data as w
class WorldTests(unittest.TestCase):
 def test_original_registry(self):
  q=w.world();homes=[h for group in q.houses.values() for h in group if h[7]]
  self.assertEqual(sum(not h[8] for h in homes),123454)
  self.assertEqual(sum(h[8] for h in homes),q.frontage_report['added_buildings'])
  self.assertEqual(len(homes),q.frontage_report['total_buildings'])
  self.assertEqual(len({h[0] for h in homes}),389)
  self.assertEqual(len({round(h[3]/(math.pi/4))%8 for h in homes}),8)
  for i in {h[0] for h in homes}:self.assertTrue(w.asset_blob('model',str(i)))
 def test_airport(self):
  triangles=0;keys=set()
  for p in sorted(w.HERE.glob('wc_airport_v4_*.pack')):
   _,index=w.pack_index(p)
   for k,(_,_,N) in index.items():
    self.assertNotIn(k,keys);keys.add(k)
    self.assertEqual(len(w.asset_blob('airport',k)),21*N);triangles+=N
  self.assertEqual(len(keys),32)
  self.assertGreater(triangles,2500000)
 def test_tiles(self):
  q=w.world();t=q.tile(14,-4,-16)
  self.assertEqual(sum(h[7] and not h[8] for h in t['houses']),58)
  self.assertGreater(sum(h[7] for h in t['houses']),58)
  self.assertTrue(t['roads'])
  self.assertTrue(t['land'])
  for z,x,y in [(14,-4,-16),(11,-1,-2),(14,26,19)]:
   t=q.tile(z,x,y);a,b,c,d=t['bounds']
   self.assertTrue(all(a-.001<=x<=c+.001 and b-.001<=z<=d+.001 for poly in t['land'] for x,z in poly))
 def test_http_routes(self):
  self.assertEqual(w.route('/api/wc-world/meta')[0],200)
  self.assertEqual(w.route('/api/wc-world/tile/14/-4/-16')[0],200)
  self.assertEqual(w.route('/api/wc-world/tile/14/999/999')[0],503)
  self.assertEqual(w.route('/api/wc-world/model/../../server.py')[0],404)
if __name__=='__main__':unittest.main()

