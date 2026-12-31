import http.client, threading, unittest
from pathlib import Path
import server
class PhotoMaterials(unittest.TestCase):
 def test_both_modes(self):
  for page in [server.HTML,server.PEACEFUL_HTML]:
   self.assertEqual(page.count(b'function wcPhotoStart(s)'),1)
   self.assertIn(b'wcPhotoPerturb(n,nr.rg',page)
   self.assertIn(b'roughness=mix(roughness,nr.b',page)
   self.assertIn(b'state.photoState==="photo"?2:1',page)
   self.assertIn(b'wcDayGlass=vec3(.011,.016,.022)',page)
   self.assertIn(b'wcNightColor=room<.20?',page)
   self.assertIn(b'col=mix(vec3(.012,.017,.022)+col*.075',page)
 def test_local_texture_route(self):
  srv=server.LobbyServer(('127.0.0.1',0),server.Handler)
  thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
  try:
   for n,f in [('albedo','wc_photo_albedo_v1.jpg'),('normal-rough','wc_photo_normal_rough_v1.jpg')]:
    c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
    c.request('GET','/assets/wc-photo-v1/'+n+'.jpg');r=c.getresponse()
    self.assertEqual(r.status,200);self.assertEqual(r.getheader('Content-Type'),'image/jpeg')
    self.assertEqual(r.read(),Path(f).read_bytes());c.close()
  finally:srv.shutdown();srv.server_close();thread.join(timeout=3)
