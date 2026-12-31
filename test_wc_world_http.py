import http.client, json, threading, unittest, re
import server
class WorldHTTP(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.http=server.LobbyServer(('127.0.0.1',0),server.Handler)
  cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):
  cls.http.shutdown();cls.http.server_close();cls.thread.join(timeout=3)
 def get(self,path):
  c=http.client.HTTPConnection('127.0.0.1',self.http.server_port,timeout=10)
  try:
   c.request('GET',path);r=c.getresponse();return r.status,r.read(),r.getheader('Content-Type')
  finally:c.close()
 def test_archived_world_redirect_keeps_offline_and_other_parameters(self):
  c=http.client.HTTPConnection('127.0.0.1',self.http.server_port,timeout=10)
  try:
   c.request('GET','/?world=wurst&offline=1&v=14.0');r=c.getresponse()
   self.assertEqual(r.status,302);self.assertEqual(r.getheader('Location'),'/?offline=1&v=14.0');r.read()
  finally:c.close()
 def test_local_world_page_and_meta(self):
  code,doc,typ=self.get('/?world=wurst');self.assertEqual(code,302);code,doc,typ=self.get('/?offline=1');self.assertEqual(code,200);scripts=re.findall(rb'<script defer src="(/engine/[^"]+)"',doc);self.assertTrue(scripts);
  payloads=[self.get(p.decode()) for p in scripts];self.assertTrue(all(c==200 for c,_,_ in payloads));self.assertFalse(any(b'WURST CITY - GESAMTKARTE (50 x 40 km)' in d for _,d,_ in payloads));self.assertTrue(any(b'step=i===10?75:i===11?180:i===12?125:i<6?100:115;' in d for _,d,_ in payloads));
  code,doc,typ=self.get('/api/wc-world/meta');self.assertEqual(code,200);meta=json.loads(doc);self.assertEqual(meta['report']['original_buildings'],123454);self.assertEqual(meta['report']['buildings'],293201);self.assertEqual(meta['report']['road_segments'],84226)
 def test_spawn_tile_and_models(self):
  code,doc,typ=self.get('/api/wc-world/tile/14/-4/-16');self.assertEqual(code,200);tile=json.loads(doc);self.assertEqual(sum(b[7] and not b[8] for b in tile['houses']),58);self.assertGreater(sum(b[7] for b in tile['houses']),58)
  i=tile['houses'][0][0];code,doc,typ=self.get('/api/wc-world/model/'+str(i));self.assertEqual(code,200);self.assertEqual(len(doc)%21,0);self.assertGreater(len(doc),0)
 def test_airport_and_path_validation(self):
  import wc_world_data as w
  _,idx=w.pack_index(sorted(w.HERE.glob('wc_airport_v4_*.pack'))[0]);key=next(iter(idx));code,doc,typ=self.get('/api/wc-world/airport/'+key);self.assertEqual(code,200);self.assertEqual(len(doc),21*idx[key][2]);self.assertEqual(self.get('/api/wc-world/model/../../server.py')[0],404)
if __name__=='__main__':unittest.main()
