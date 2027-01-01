"""Asset and generated-runtime verification for the Wurst City police roster."""
from pathlib import Path
import gzip, hashlib, json, os, re, struct, subprocess, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
import server
ROOT=Path(__file__).parent
ASSET=ROOT/'human-v3'
def pack(path):
    raw=gzip.decompress(path.read_bytes());magic,n=struct.unpack_from('<4sI',raw)
    assert magic==b'WHV3' and n%4==0
    return json.loads(raw[8:8+n]),memoryview(raw)[8+n:]
class PoliceV3(unittest.TestCase):
    def test_assets_and_shared_rig(self):
        manifest=json.loads((ASSET/'police-manifest.json').read_text())
        self.assertEqual(manifest['count'],50)
        self.assertEqual(manifest['genderCounts'],{'female':25,'male':25})
        self.assertEqual(len({x['sourceActor'] for x in manifest['actors']}),50)
        for i,row in enumerate(manifest['actors']):
            self.assertEqual(row['id'],f'police-{i:03d}')
            self.assertEqual(row['gender'],'female' if i<25 else 'male')
            m,b=pack(ASSET/(row['id']+'.whv.gz'))
            self.assertEqual(m['role'],'police')
            self.assertEqual(m['sourceActor'],row['sourceActor'])
            src=ASSET/(row['sourceActor']+'.whv.gz')
            if not src.is_file():src=ROOT/'samples'/(row['sourceActor']+'.whv.gz')
            original,raw=pack(src)
            self.assertEqual(hashlib.sha256(b).digest(),hashlib.sha256(raw).digest())
            self.assertEqual(m['scale'],original['scale'])
            self.assertEqual(sum(p['indices']//3 for p in m['parts']),row['triangles'])
            for p in m['parts']:
                self.assertLessEqual(p['offset']+32*p['vertices'],len(b))
                self.assertLessEqual(p['indexOffset']+p['indices']*2,len(b))
                self.assertTrue(all(k[0]<p['vertices'] for k in struct.iter_unpack('<H',b[p['indexOffset']:p['indexOffset']+p['indices']*2])))
            for key,idx in [('uniformTexture',1),('shoeTexture',2)]:
                self.assertEqual(row[key],m['parts'][idx]['texture'])
                self.assertNotEqual(row[key],original['parts'][idx]['texture'])
                data=(ASSET/row[key]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest()[:16],row[key][:16])
        motion,_=pack(ASSET/'motion.whv.gz')
        self.assertEqual(motion['joints'],18);self.assertEqual(len(motion['clips']),43)

    def test_routes(self):
        httpd=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        t=threading.Thread(target=httpd.serve_forever,daemon=True);t.start()
        base=f'http://127.0.0.1:{httpd.server_port}/assets/human-v3/'
        try:
            for i in range(50):
                name=f'police-{i:03d}.whv'
                req=urllib.request.Request(base+name,headers={'Accept-Encoding':'gzip'})
                with urllib.request.urlopen(req,timeout=10) as r:
                    self.assertEqual(r.headers.get('Content-Encoding'),'gzip')
                    self.assertEqual(hashlib.sha256(r.read()).digest(),hashlib.sha256((ASSET/(name+'.gz')).read_bytes()).digest())
            with urllib.request.urlopen(base+'police-manifest.json',timeout=10) as r:self.assertEqual(json.load(r)['count'],50)
            for name in ['police-050.whv','police-999.whv']:
                with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(base+name,timeout=10)
                self.assertEqual(e.exception.code,404)
        finally:httpd.shutdown();httpd.server_close();t.join()

    def test_actual_generated_dispatch(self):
        main=server.HTML.decode()
        peace=server.PEACEFUL_HTML.decode()
        self.assertNotIn('ivPoliceSpawn(p,true)',main)
        self.assertNotIn('ivPatrol',main)
        self.assertIn('Math.min(6,wanted)&&clock>=ivPoliceNext',main)
        self.assertIn('function pursuit(dt){wanted=0;guards=[];policeHeli=null;return;',peace)
        helper=main[main.index('let ivPoliceNext=0,ivPoliceSerial=0;'):main.index('function pursuit(){const f=ivLiveFns?.pursuit;')]
        a=main.index('function ivBase_pursuit(dt){');b=main.index('\nfunction ',a+10)
        pursuit=main[a:b]
        # Verify the exact generated code, not a separately rewritten simulation.
        code="""const assert=require('assert');let wanted=0,guards=[{hp:100},{hp:0,dead:true}],nodes=[],yaw=0,roomAt=true,race=true,clock=0,policeHeli={};
const D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),angle=()=>0,GUARD_HP=100,clearWalk=()=>true;
"""+helper+pursuit+"""
assert.strictEqual(ivPoliceSpawn({x:0,z:0}),false);
ivBase_pursuit(.016);assert.equal(guards.length,1);assert.equal(guards[0].dead,true);assert.equal(policeHeli,null);
wanted=1;guards=[];nodes=[{x:10,z:0},{x:33,z:0},{x:38,z:0},{x:90,z:0}];
assert(ivPoliceSpawn({x:0,z:0}));assert.equal(guards[0].x,38);
let roster=new Set([guards[0].wcPoliceIndex]);
for(let i=1;i<50;i++){guards=[];assert(ivPoliceSpawn({x:0,z:0}));roster.add(guards[0].wcPoliceIndex);}
assert.equal(roster.size,50);
guards=[];nodes=[{x:10,z:0}];assert(ivPoliceSpawn({x:0,z:0}));assert(D(guards[0],{x:0,z:0})>=34);assert(D(guards[0],{x:0,z:0})<=74);
const W=require('./wc_human_v3_runtime.js');
for(let i=0;i<50;i++)assert.equal(W.npcId({wcPoliceIndex:i}),'police-'+String(i).padStart(3,'0'));
assert(/^npc-/.test(W.npcId({id:42})));
console.log('Dispatch: wanted-only, zero-wanted dead preservation, range, roster and model mapping passed.');
"""
        subprocess.run(['node','-e',code],check=True,cwd=ROOT)
    def test_syntax(self):
        for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML),('fast',server.START_HTML)]:
            # Generated HTML can include ordinary inline script plus modules; run node syntax
            # over each executable script, without invoking browser-specific APIs.
            scripts=re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',data.decode(),re.S|re.I)
            for i,src in enumerate(scripts):
                if not src.strip():continue
                q=ROOT/f'.police-check-{name}-{i}.js';q.write_text(src)
                try:subprocess.run(['node','--check',str(q)],check=True,capture_output=True)
                finally:q.unlink(missing_ok=True)
if __name__=='__main__':unittest.main()
