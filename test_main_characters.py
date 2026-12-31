"""Checks menu routes, persisted early selection and the actual female mesh."""
import gzip,json,re,struct,subprocess,tempfile,threading,unittest,urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import server
ROOT=Path(__file__).parent
def pack(name):
 raw=gzip.decompress((ROOT/'human-v3'/(name+'.whv.gz')).read_bytes());magic,n=struct.unpack_from('<4sI',raw);assert magic==b'WHV3';return json.loads(raw[8:8+n]),raw[8+n:]
class MainCharacters(unittest.TestCase):
 def test_assets(self):
  manifest=json.loads((ROOT/'human-v3/manifest.json').read_text())
  self.assertEqual([(r['id'],r['name']) for r in manifest['mainCharacters']],[('michael','Michael'),('niko','Niko'),('claude','Claude')])
  self.assertEqual(len(manifest['actors']),106)
  self.assertEqual(manifest['actors'][0]['gender'],'male')
  for gender in ['female','male']:self.assertEqual(sum(r['gender']==gender for r in manifest['actors'] if r['id'].startswith('npc-')),51)
  l,lb=pack('lina');n,nb=pack('npc-000');self.assertEqual(l['id'],'lina');self.assertNotEqual(l['parts'][1]['texture'],n['parts'][1]['texture'])
  self.assertNotEqual(l['parts'][3]['texture'],n['parts'][3]['texture'])
  for i in [0,1,2,4,5,6]:
   a,b=l['parts'][i],n['parts'][i]
   self.assertEqual(lb[a['offset']:a['offset']+a['vertices']*32],nb[b['offset']:b['offset']+b['vertices']*32])
  self.assertTrue((ROOT/'human-v3'/l['parts'][1]['texture']).is_file())
 def test_routes(self):
  http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
  try:
   for path,anchor in [('/','wcQuickMainCharacters'),('/?legacy=1','wcMainCharacters'),('/peaceful','wcMainCharacters')]:
    with urllib.request.urlopen(base+path) as r:
     b=r.read().decode();self.assertEqual(r.status,200);self.assertIn(anchor,b);self.assertIn('data-wc-main="0"',b);self.assertIn('data-wc-main="3"',b);self.assertIn('data-wc-main="1"',b);self.assertNotIn('>LINA</button>',b)
   req=urllib.request.Request(base+'/assets/human-v3/lina.whv',headers={'Accept-Encoding':'gzip'})
   with urllib.request.urlopen(req) as r:
    self.assertEqual(r.headers['Content-Encoding'],'gzip');self.assertEqual(gzip.decompress(r.read())[:4],b'WHV3')
  finally:http.shutdown();http.server_close()
 def test_menu_js(self):
  for html in [server.HTML,server.PEACEFUL_HTML,server.START_HTML]:
   scripts=re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S)
   for script in scripts:
    if b'wcSelectMainCharacter' not in script:continue
    with tempfile.TemporaryDirectory() as d:
     f=Path(d)/'script.js';f.write_bytes(script);subprocess.run(['node','--check',str(f)],check=True)
  code=next(x.decode() for x in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',server.START_HTML,re.S) if b"row=document.getElementById('wcQuickMainCharacters')" in x)
  harness="""const assert=require('assert');const stored={};let committed=null;global.window={wcSelectMainCharacter:n=>committed=n};global.localStorage={getItem:k=>stored[k],setItem:(k,v)=>stored[k]=v};function button(n){return {dataset:{wcMain:String(n)},style:{},setAttribute(k,v){this[k]=v},addEventListener(k,f){this.click=f}}}const buttons=[button(3),button(0),button(1)];global.document={getElementById:()=>({querySelectorAll:()=>buttons})};"""
  harness+=code+"""assert.equal(buttons[0]['aria-pressed'],'true');buttons[1].click();assert.equal(window.wcPendingMainCharacter,0);assert.equal(committed,0);assert.equal(stored['ccchar-choice'],'0');assert.equal(buttons[1]['aria-pressed'],'true');buttons[2].click();assert.equal(committed,1);assert.equal(stored['ccchar-choice'],'1');assert.equal(buttons[2]['aria-pressed'],'true');buttons[0].click();assert.equal(committed,3);assert.equal(stored['ccchar-choice'],'3');console.log('All three startup choices persist and synchronise with engine');"""
  subprocess.run(['node','-e',harness],check=True)
  self.assertIn(b"WCHumanV3.model('niko'",server.HTML);self.assertIn(b"WCHumanV3.model('claude'",server.HTML)
  for html in (server.HTML,server.PEACEFUL_HTML):
   self.assertIn(b"if(i===3)return WCHumanV3.model('milo'",html)
   self.assertIn(b"if(i===0)return WCHumanV3.model('niko'",html)
   self.assertIn(b"if(i===1)return WCHumanV3.model('claude'",html)
   self.assertIn(b'peer&&p.avatar===4?1',html)
   self.assertIn(b'[3,4,6].includes(d.avatar)',html)
   model=html.split(b'function modelAt(i){',1)[1].split(b'\n',1)[0]
   self.assertNotIn(b'makeJannick()',model)
   self.assertIn(b'[0,1,3].includes(selection)&&!failed',html)
   self.assertIn(b'[0,1,3].includes(id)?wcHumanDanceDurations',html)
  self.assertEqual(json.loads((ROOT/'human-v3/manifest.json').read_text())['mainCharacters'][0]['asset'],'milo')
  for n in ('niko','claude'):
   h,b=pack(n);self.assertEqual(h['id'],n)
  self.assertEqual(len({json.loads((ROOT/'human-v3/manifest.json').read_text())['mainCharacters'][i]['avatar'] for i in range(3)}),3)
  self.assertIn(b"window.wcSelectMainCharacter=function(value)",server.HTML)
if __name__=='__main__':unittest.main()
