import http.client, threading, unittest
import server
class ClassicRedirect(unittest.TestCase):
 def test_archived_world_redirect_keeps_offline(self):
  srv=server.LobbyServer(('127.0.0.1',0),server.Handler)
  thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
  try:
   c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
   c.request('GET','/?world=wurst&offline=1');r=c.getresponse()
   self.assertEqual(r.status,302);self.assertEqual(r.getheader('Location'),'/?offline=1');r.read();c.close()
   self.assertNotIn(b'WURST CITY - GESAMTKARTE (50 x 40 km)',server.HTML)
   self.assertIn(b'step=i===10?65:i===11?180:i===12?125:100;',server.HTML)
  finally:srv.shutdown();srv.server_close();thread.join(timeout=3)
