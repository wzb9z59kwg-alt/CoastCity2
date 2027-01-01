import http.client, threading, unittest
from pathlib import Path
import server
class PhotoMaterials(unittest.TestCase):
 def test_both_modes(self):
  for page in [server.HTML,server.PEACEFUL_HTML]:
   self.assertEqual(page.count(b'function wcPhotoStart(s)'),1)
   self.assertIn(b'wcPhotoPerturb(n,nr.rg',page)
   self.assertIn(b'roughness=mix(roughness,nr.b',page)
   self.assertIn(b'state.photoState==="photo"?(state.photoLevel||2):1',page)
   self.assertIn(b'wcDayGlass=vec3(.011,.016,.022)',page)
   self.assertIn(b'bool wcSourceFace=(wcBaseMaterial<-40.5&&wcBaseMaterial>-47.5)||wcBakedFacade;',page)
   self.assertIn(b'wcPhotoColor(C.xy,tile)',page)
   self.assertIn(b'wcFacConcrete',page)
   self.assertIn(b'if(ivMaterialsOn>5.5)',page)
   self.assertIn(b'wcHumanSkin>1.5',page)
   self.assertIn(b'wcNightColor=room<.20?',page)
   self.assertIn(b'col=mix(vec3(.012,.017,.022)+col*.075',page)
 def test_local_texture_route(self):
  srv=server.LobbyServer(('127.0.0.1',0),server.Handler)
  thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
  try:
   for version,n,f in [('v1','albedo','wc_photo_albedo_v1.jpg'),('v1','normal-rough','wc_photo_normal_rough_v1.jpg'),('v2','albedo','wc_photo_albedo_v2.jpg'),('v2','normal-rough','wc_photo_normal_rough_v2.jpg'),('v3','albedo','wc_photo_albedo_v3.jpg'),('v3','normal-rough','wc_photo_normal_rough_v3.jpg'),('v4','albedo','wc_photo_albedo_v4.jpg'),('v4','normal-rough','wc_photo_normal_rough_v4.jpg'),('v4m','albedo','wc_photo_albedo_v4m.jpg'),('v4m','normal-rough','wc_photo_normal_rough_v4m.jpg'),('v5','albedo','wc_photo_albedo_v5.jpg'),('v5','normal-rough','wc_photo_normal_rough_v4.jpg'),('v5m','albedo','wc_photo_albedo_v5m.jpg'),('v5m','normal-rough','wc_photo_normal_rough_v4m.jpg')]:
    c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
    c.request('GET','/assets/wc-photo-'+version+'/'+n+'.jpg');r=c.getresponse()
    self.assertEqual(r.status,200);self.assertEqual(r.getheader('Content-Type'),'image/jpeg')
    self.assertEqual(r.read(),Path(f).read_bytes());c.close()
  finally:srv.shutdown();srv.server_close();thread.join(timeout=3)
