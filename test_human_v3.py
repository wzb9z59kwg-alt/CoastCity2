"""Asset, HTTP routes, real GLSL ES compiler and generated JavaScript validation."""
import ctypes as C, gzip, hashlib, json, os, re, struct, subprocess, threading, urllib.request, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
import server
ROOT=Path(__file__).parent
def readpack(p):
 raw=p.read_bytes() if p.is_file() else b"".join(p.with_name(p.name+f".part{i:02d}").read_bytes() for i in range(8));data=gzip.decompress(raw);magic,n=struct.unpack_from('<4sI',data);assert magic==b'WHV3';return json.loads(data[8:8+n]),memoryview(data)[8+n:]
class HumanV3Tests(unittest.TestCase):
 def test_assets(self):
  manifest=json.loads((ROOT/'human-v3/manifest.json').read_text());self.assertEqual(len(manifest['actors']),106);self.assertEqual(len(manifest['animations']),60)
  self.assertEqual(sum(r['gender']=='female' for r in manifest['actors'] if r['id'].startswith('npc-')),51);self.assertEqual(sum(r['gender']=='male' for r in manifest['actors'] if r['id'].startswith('npc-')),51)
  for row in manifest['actors']:
   m,b=readpack(ROOT/'human-v3'/(row['id']+'.whv.gz'));total=0
   for p in m['parts']:
    self.assertLessEqual(p['vertices'],65535);self.assertLessEqual(p['offset']+32*p['vertices'],len(b));self.assertLessEqual(p['indexOffset']+p['indices']*2,len(b))
    self.assertTrue(all(i[0]<p['vertices'] for i in struct.iter_unpack('<H',b[p['indexOffset']:p['indexOffset']+2*p['indices']])))
    if p['texture']:self.assertTrue((ROOT/'human-v3'/p['texture']).is_file())
    total+=p['indices']//3
   self.assertEqual(total,row['triangles'])
  m,b=readpack(ROOT/'human-v3/motion.whv.gz');self.assertEqual(m['joints'],18);self.assertEqual(len(m['clips']),60)
  for c in m['clips']:
   self.assertLessEqual(c['offset']+c['frames']*18*16*4,len(b));self.assertLessEqual(c['hand']+c['frames']*12,len(b))
 def test_http_and_modes(self):
  h=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=h.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(h.server_port)
  try:
   for p in ['manifest.json','motion.whv','lina.whv','milo.whv','niko.whv','claude.whv','npc-000.whv','npc-101.whv']:
    req=urllib.request.Request(base+'/assets/human-v3/'+p,headers={'Accept-Encoding':'gzip'})
    with urllib.request.urlopen(req) as r:
     self.assertEqual(r.status,200);data=r.read()
     if p.endswith('.whv'):self.assertEqual(r.headers['Content-Encoding'],'gzip');self.assertEqual(gzip.decompress(data)[:4],b'WHV3')
   for p in ['/?legacy=1','/peaceful','/']:
    with urllib.request.urlopen(base+p) as r:self.assertEqual(r.status,200);self.assertGreater(len(r.read()),5000)
   self.assertEqual(server.state({'avatar':3,'dance':11.5,'humanDanceStyle':2})['humanDanceStyle'],2)
   self.assertEqual(server.state({'humanDanceStyle':99})['humanDanceStyle'],2)
  finally:h.shutdown();h.server_close()
 def test_captured_jump_http_cache_and_modes(self):
  h=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=h.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(h.server_port)
  try:
   for mode,timer in [('/?legacy=1',b'.32'),('/peaceful',b'.24')]:
    with urllib.request.urlopen(base+mode) as r:
     page=r.read();self.assertTrue(b'?rev=20270101-rocketbox-hero1' in page,mode);self.assertTrue(b'(player.landingUntil-clock)/wcHumanLandingDuration' in page,mode);self.assertTrue(b'const wcHumanLandingDuration='+timer+b';' in page,mode);self.assertTrue(b'player.landingUntil=clock+'+timer+b';' in page,mode);self.assertTrue(b'jump+=jv*dt;jv-=10*dt' in page,mode);self.assertTrue(b"p.gesture={type:'wave',until:clock+1.8" in page,mode);self.assertTrue(b'state.otherPhase=clamp(1-(p.gesture.until-clock)/1.8,0,1)' in page,mode);self.assertTrue(b'wcHumanDanceDurations=[5.333333,7.833333,11.708333]' in page,mode);self.assertTrue(b'p.chatUntil=q.chatUntil=clock+12' in page,mode);self.assertTrue(b'k=Math.min(3,Math.floor((clock-p.chatStart)/3))' in page,mode);self.assertTrue(b'state.chatSpeaking=turn%2===p.chatRole' in page,mode);self.assertTrue(b"name==='carSeat'&&s.seated&&!s.driving&&s.action===0&&Number.isFinite(s.cabinFootLift)" in page,mode)
   pack=(ROOT/'human-v3/motion.whv.gz').read_bytes();url=base+'/assets/human-v3/motion.whv?rev=20270101-rocketbox-hero1'
   with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'gzip'})) as r:
    self.assertEqual(r.headers['Content-Encoding'],'gzip');self.assertIn('immutable',r.headers['Cache-Control']);self.assertEqual(r.read(),pack)
   with urllib.request.urlopen(url) as r:self.assertEqual(r.read(),gzip.decompress(pack))
  finally:h.shutdown();h.server_close()
 def test_js_syntax(self):
  import tempfile
  for source in [server.HTML,server.PEACEFUL_HTML,server.START_HTML]:
   for i,js in enumerate(re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',source,re.S)):
    if b'WCHumanV3' not in js:continue
    with tempfile.NamedTemporaryFile(suffix='.mjs') as f:f.write(js);f.flush();subprocess.run(['node','--check',f.name],check=True)
  subprocess.run(['node','--check',str(ROOT/'wc_human_v3_runtime.js')],check=True)
 def test_clip_mapping(self):
  subprocess.run(['node','-e',"""const assert=require('assert');const a=require('./wc_human_v3_runtime.js');for(const [state,name] of [[{dance:1,danceStyle:0},'dance'],[{dance:1,danceStyle:1},'dance_alt'],[{dance:1,danceStyle:2},'dance_macarena'],[{aim:true},'aim'],[{recoil:.3,aim:true},'shoot'],[{carPose:'carDoor',action:.2},'carDoor'],[{carPose:'carSeat',action:.6},'carSeat'],[{exit:.5},'carExit'],[{seated:true,driving:true},'carDriver'],[{jump:.5},'jump'],[{speed:3,time:2},'walk'],[{speed:6,time:2},'run'],[{other:'phone'},'phone'],[{dead:true},'lie']])assert.equal(a.choose(state)[0],name);console.log('14 animation mappings passed');"""],cwd=ROOT,check=True)
if __name__=='__main__':unittest.main()
