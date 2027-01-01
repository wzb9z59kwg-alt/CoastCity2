"""Checks menu routes, persisted main-menu selection and the actual female mesh."""
import gzip,json,re,struct,subprocess,threading,unittest,urllib.request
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
   for path,anchor in [('/ccsv/','wcMainCharacters'),('/ccsv/?legacy=1','wcMainCharacters'),('/ccsv/peaceful','wcMainCharacters')]:
    with urllib.request.urlopen(base+path) as r:
     b=r.read().decode();self.assertEqual(r.status,200);self.assertIn(anchor,b);self.assertNotIn('id="wcQuickMainCharacters"',b);self.assertIn('data-wc-main="0"',b);self.assertIn('data-wc-main="3"',b);self.assertIn('data-wc-main="1"',b);self.assertNotIn('>LINA</button>',b);self.assertIn('width:min(360px,85vw);margin:5px auto;display:grid',b)
     for name,filename in [('MICHAEL','80644ac68e8ea2a9.jpg'),('NIKO','15625c77a07c9040.jpg'),('CLAUDE','cfb4cc2e1d8c2f41.jpg')]:self.assertRegex(b,r'<button[^>]+data-wc-main=[^>]+><img src="/ccsv/assets/human-v3/'+filename+r'"[^>]+><span data-wc-label="">'+name+r'</span>')
   for filename in ('80644ac68e8ea2a9.jpg','15625c77a07c9040.jpg','cfb4cc2e1d8c2f41.jpg'):
    with urllib.request.urlopen(base+'/ccsv/assets/human-v3/'+filename) as r:
     self.assertEqual(r.headers['Content-Type'],'image/jpeg');self.assertEqual(r.read()[:2],b'\xff\xd8')
   req=urllib.request.Request(base+'/ccsv/assets/human-v3/lina.whv',headers={'Accept-Encoding':'gzip'})
   with urllib.request.urlopen(req) as r:
    self.assertEqual(r.headers['Content-Encoding'],'gzip');self.assertEqual(gzip.decompress(r.read())[:4],b'WHV3')
  finally:http.shutdown();http.server_close()
 def test_failed_core(self):
  for html in (server.HTML,server.PEACEFUL_HTML):
   scripts=re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S)
   main=next(i for i,s in enumerate(scripts) if b'function makeRegion(' in s)
   guarded=scripts[main+1:]
   self.assertTrue(guarded)
   # The two current late title/HUD modules self-guard before touching DOM or\n   # native lexical state. Exercise every script in the false-core VM below.\n   self.assertTrue(all(s.startswith(b'if(window.ccReady===true){') or (s.startswith((b'/* Crown City:',b'/* Crown HUD:')) and b'if(window.ccReady!==true||' in s[:350]) for s in guarded))
   for script in guarded:subprocess.run(['node','--check','-'],input=script,check=True)
   harness="const vm=require('vm'),assert=require('assert');const world={window:{ccReady:false,ccFastOnline:{finished:false,cancel(){this.finished=true;this.n=(this.n||0)+1}}},console};vm.createContext(world);const scripts="+json.dumps([s.decode() for s in guarded])+";for(const script of scripts)vm.runInContext(script,world);assert.equal(world.window.ccFastOnline.n,1);console.log('Failed boot skips every post-core adapter and cancels pending join once');"
   subprocess.run(['node','-'],input=harness.encode(),check=True)
 def test_menu_js(self):
  for html in [server.HTML,server.PEACEFUL_HTML,server.START_HTML]:
   scripts=re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S)
   for script in scripts:
    if b'wcSelectMainCharacter' not in script:continue
    subprocess.run(['node','--check','-'],input=script,check=True)
  for html in (server.HTML,server.PEACEFUL_HTML):
   script=next(x.decode() for x in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S) if b'window.wcSelectMainCharacter=function(value,persist=true)' in x)
   start=script.index('window.wcSelectMainCharacter=function(value,persist=true)')
   end=script.index('const oldRefresh=refresh;',start)
   code=script[start:end]
   harness="""const assert=require('assert'),stored={};let selection=3,cc49DanceStart=0,switched=null,model=null,expansion={};global.window={};function wcLeadSwitch(n){switched=n}function updateChoice(){stored['ccchar-choice']=String(selection)}function modelAt(n){model=n}function refresh(){refreshMain()}function button(n){const label={textContent:''};return {dataset:{wcMain:String(n)},style:{},label,querySelector(){return label},setAttribute(k,v){this[k]=v}}}const buttons=[button(3),button(0),button(1)];global.document={querySelectorAll:()=>buttons};"""
   harness+=code+"""refreshMain();assert.equal(buttons[0]['aria-pressed'],'true');assert.equal(buttons[0].label.textContent,'✓ MICHAEL');buttons[1].onclick();assert.equal(window.wcPendingMainCharacter,0);assert.equal(switched,0);assert.equal(model,0);assert.equal(stored['ccchar-choice'],'0');assert.equal(buttons[1]['aria-pressed'],'true');assert.equal(buttons[1].label.textContent,'✓ NIKO');assert.equal(buttons[0].label.textContent,'MICHAEL');buttons[2].onclick();assert.equal(stored['ccchar-choice'],'1');assert.equal(buttons[2]['aria-pressed'],'true');assert.equal(buttons[2].label.textContent,'✓ CLAUDE');buttons[0].onclick();assert.equal(stored['ccchar-choice'],'3');assert.equal(buttons[0]['aria-pressed'],'true');assert.equal(window.wcSelectMainCharacter(99),false);assert.equal(window.wcSelectMainCharacter(0,false),true);assert.equal(expansion.avatar,3);assert.equal(stored['ccchar-choice'],'3');console.log('All three main-menu choices persist and synchronise with engine');"""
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
  self.assertIn(b"window.wcSelectMainCharacter=function(value,persist=true)",server.HTML)
if __name__=='__main__':unittest.main()
