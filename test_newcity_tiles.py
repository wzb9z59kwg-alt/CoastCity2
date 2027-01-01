import json,math,http.client,threading,unittest,re
import server,wc_new_city_tiles as data
class NewCityTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.world=data.world();cls.http=server.LobbyServer(('127.0.0.1',0),server.Handler)
  cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):
  cls.http.shutdown();cls.http.server_close();cls.thread.join(timeout=3)
 def get(self,path):
  c=http.client.HTTPConnection('127.0.0.1',self.http.server_port,timeout=10)
  try:
   c.request('GET',path);r=c.getresponse();return r.status,r.read()
  finally:c.close()
 def test_tile_geometry(self):
  w=self.world
  self.assertAlmostEqual(sum(abs(data.area(p)) for p in w.triangles),abs(data.area(w.layout['land'])))
  tiles=[w.tile(14,x,z) for x in (-1,0) for z in (-1,0)]
  core=[p for t in tiles for r in w.land[14].get((t['tx'],t['ty']),[]) if len(p:=data.clip_poly(r,t['bounds']))>=3 and abs(data.area(p))>1e-5]
  self.assertAlmostEqual(sum(abs(data.area(p)) for p in core),abs(data.area(w.layout['land'])),places=1)
  self.assertEqual(sum(sum(h[7] for h in t['houses']) for t in tiles),len(w.layout['lots']))
  self.assertTrue(all(h[0] in w.details for t in tiles for h in t['houses']))
  owned={h[9]:h for t in tiles for h in t['houses'] if h[7]}
  self.assertEqual(len(owned),1260)
  for lot in w.layout['lots']:
   h=owned[lot['id']]
   self.assertEqual(h[9:],[lot['id'],lot['zone'],lot['asset_profile']])
   self.assertEqual(h[1:7],[lot['x'],lot['z'],lot['a'],lot['w'],lot['height'],lot['d']])
  self.assertTrue(any(t['accessPlazas'] for t in tiles));self.assertTrue(all(data.area(p)!=0 for t in tiles for p in t['renderLand']))
  self.assertTrue(all(t['bounds'][0]-.001<=a[0]<=t['bounds'][2]+.001 and t['bounds'][1]-.001<=a[1]<=t['bounds'][3]+.001 for t in tiles for r in t['roads'] for a in r[:2]))
  self.assertGreater(sum(math.dist(r[0][:2],r[1][:2])>=8 for r in w.segments),300)
 def test_http_and_isolation(self):
  code,doc=self.get('/?world=newcity');self.assertEqual(code,200)
  paths=re.findall(rb'<script defer src="(/engine/[^"]+)"',doc)
  self.assertTrue(paths)
  js=b''.join(self.get(x.decode())[1] for x in paths)
  self.assertIn(b"NEUE STADT \xc2\xb7 ORIGINALMODELLE",js);self.assertIn(b"wcLocalNewCityShell",js);self.assertIn(b"wcFacadeBegin(c);",js);self.assertIn(b'wcGeoRenderSize(cv.clientWidth,cv.clientHeight,devicePixelRatio||1,quality,scale)',js);self.assertIn(b'wcLocalTileDetailScore(a,c.e)-wcLocalTileDetailScore(b,c.e)',js);self.assertIn(b"const wcNewCity=",js);self.assertIn(b"onlineButton.disabled=wcLocalWorld",js)
  self.assertIn(b"wcLocalBase+'/tile/{z}/{x}/{y}'",js)
  self.assertEqual(self.get('/?world=wurst')[0],302)
  self.assertEqual(self.get('/?offline=1')[0],200)
  # Actual HTTP-served main boot, not raw index.html. All the controller and
  # geographic declarations precede the one deferred initial render.
  self.assertEqual(js.count(b'wcFinishBoot();'),1)
  self.assertLess(js.index(b'const wcPad='),js.index(b'wcFinishBoot();'))
  self.assertLess(js.index(b'function wcGeoRenderSize('),js.index(b'wcFinishBoot();'))
  self.assertLess(js.index(b'function wcFinishBoot(){'),js.index(b'wcFinishBoot();'))
  code,peace=self.get('/peaceful?world=newcity&offline=1');self.assertEqual(code,200)
  self.assertIn(b'wcGeoRenderSize(cv.clientWidth,cv.clientHeight,devicePixelRatio||1,quality,scale)',peace)
  self.assertLess(peace.index(b'const wcPad='),peace.index(b'wcFinishBoot();'))

  code,payload=self.get('/api/wc-new-city/meta');self.assertEqual(code,200)
  meta=json.loads(payload);self.assertEqual(meta['airport'][:2],[1173,2415]);self.assertEqual(meta['landmarks']['harbor']['sourceScale'],1);self.assertEqual(meta['range'],[-512,2560,-1024,4608]);self.assertTrue(meta['report']['prototype'])
  code,payload=self.get('/api/wc-new-city/tile/14/-1/0');self.assertEqual(code,200)
  tile=json.loads(payload);self.assertGreater(len(tile['houses']),50)
  self.assertTrue(all(len(h)==12 for h in tile['houses']))
  self.assertIn(b'function wcArchitecturalStyle(f)',js)
  self.assertIn(b'wcStyledFace=M<-99.5',js)
  self.assertIn(b'wcFacadeBegin(c);wcMidFacadeBegin();wcArchDecorBegin();',js)
  i=tile['houses'][0][0];code,blob=self.get('/api/wc-new-city/detail/'+str(i));self.assertEqual(code,200);self.assertGreater(len(blob),0);self.assertEqual(len(blob)%22,0)
  a=meta['airportTiles'][0];code,blob=self.get('/api/wc-new-city/airport/'+str(a[0])+'/'+str(a[1]));self.assertEqual(code,200);self.assertGreater(len(blob),0);self.assertEqual(len(blob)%21,0)
  h=meta['landmarks']['harbor']['tiles'][0];self.assertEqual(self.get('/api/wc-new-city/landmark/harbor/'+str(h[0])+'/'+str(h[1]))[0],200)
  self.assertEqual(self.get('/api/wc-new-city/airport/0/0')[0],404)
  self.assertEqual(self.get('/api/wc-new-city/tile/13/0/0')[0],404)
if __name__=='__main__':unittest.main()
