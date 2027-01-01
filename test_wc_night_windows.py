"""Regression for actual delivered window materials in both game modes."""
import http.client,json,re,threading,unittest
import server
class NightWindows(unittest.TestCase):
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
   c.request('GET',path);r=c.getresponse();return r.status,r.read()
  finally:c.close()
 def check_shader(self,doc):
  candidates=re.findall(rb'(?:let|const) fs=`(.*?)`;',doc,re.S)
  self.assertTrue(candidates,'actual game fragment shader not served')
  shader=max(candidates,key=len)
  for token in [b'wcArchitecturalGlow(float seed)',b'wcArchitecturalSeed(vec3 keys)',b'mod(k.x*7.+k.y*11.+k.z*13.,64.)',
                b'wcWindowMask=1.;wcWindowRadiance=wcArchitecturalAuthoredGlow(C,wcSeed)',
                b'wcWindowMask=pane*(1.-step(.5,interiorLight))',
                b'wcWindowMask=(1.-max(wcBars,wcReveal))',
                b'vec3 wcKey=floor(clamp(C,0.,1.)*16.+.5)',
                b'wcFacGlass=M>4.1&&M<4.4&&wcVehicleTint<.5&&interiorLight<.5',
                b'if(M>4.005&&M<4.045)',b'float wcAllWindowsNight=wcStreetNight',
                b'col=mix(col,mix(wcWindowDay,wcWindowRadiance,wcAllWindowsNight),clamp(wcWindowMask,0.,1.))']:
   self.assertIn(token,shader)
  for cutoff in [b'float wcLit=step(.49',b'float occupied=step(.36',b'step(.28,wcSeed)']:
   self.assertNotIn(cutoff,shader)
  # Resolve luminous panes after lighting/material effects and before fog/tone mapping.
  self.assertLess(shader.index(b'float vis=(urbanRoad'),shader.index(b'float wcAllWindowsNight='))
  self.assertLess(shader.index(b'float wcAllWindowsNight='),shader.index(b'vec3 outc=mix(col,haze'))
 def test_real_http_entry_main_and_peaceful(self):
  for path in ('/?world=newcity&offline=1','/peaceful?world=newcity&offline=1'):
   with self.subTest(path=path):
    status,html=self.get(path);self.assertEqual(status,200)
    refs=re.findall(rb'<script[^>]+src="(/[^"]+)"',html)
    chunks=[]
    for ref in refs:
     status,js=self.get(ref.decode());self.assertEqual(status,200);chunks.append(js)
    self.check_shader(html+b'\n'+b'\n'.join(chunks))
 def test_source_geometry_masks_and_decorative_lights(self):
  from pathlib import Path
  s=Path(__file__).with_name('wc_source_facade_photo.glsl').read_text()
  self.assertIn('pane=1.-smoothstep(.055,.185,nr.b)',s)
  self.assertIn('stableSeed=floor(clamp(C.b,0.,1.)*128.+.5)',s)
  self.assertIn('wcBakedFallbackMask(bi,C.xy)',s)
  self.assertIn('col=opaque;',s)
  self.assertNotIn('occupied=',s)
  local=Path(__file__).with_name('wc_local_world.js').read_text()
  self.assertIn('const window=(x,y,z,w,h,d,c=C.warm)=>box(x,y,z,w,h,d,c,4.35);',local)
  self.assertIn('pos+j*.115,.045,.112,.112,C.warm,4.405)',local)
  self.assertIn('i%6===0?C.blue:C.warm,4.405)',local)
if __name__=='__main__':unittest.main()
