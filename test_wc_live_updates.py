"""Actual assembled update state-machine, hash verification and live-module tests."""
import base64,hashlib,json,re,subprocess,unittest
import server
_NODE=r'''const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const source=fs.readFileSync(0,'utf8'),ast=acorn.parse(source,{ecmaVersion:'latest'});
const factory=ast.body.find(n=>n.type==='FunctionDeclaration'&&n.id?.name==='wcCreateLiveUpdater');assert(factory,'actual assembled updater missing');
const c=vm.createContext({URL,AbortController,JSON,Number,Set,console});vm.runInContext(source.slice(factory.start,factory.end)+';this.make=wcCreateLiveUpdater;',c);
assert(source.includes('function ivRefresh(){return ivUpdater.check()}')&&!source.includes('setInterval(()=>{ivRefresh()},5000)'));
const sha=x=>crypto.createHash('sha256').update(Buffer.from(x)).digest('hex');
const A='a'.repeat(20),B='b'.repeat(20),S='1'.repeat(24),T='2'.repeat(24);
function fixture(mode='main'){
 let now=0,current=A,visible=true,online=true,safe=false,seq=0,files=new Map(),timers=new Map(),calls=[],puts=[],loaded=0,applied=0,info,module,failed=false,hold=null;
 const publicHeader={'X-Caventra-Cache':'public'};
 const mk=(body,type,etag)=>new Response(body,{status:200,headers:{'Content-Type':type,...publicHeader,...(etag?{'ETag':etag}:{})}});
 const bytes=Buffer.from('trusted module bytes');
 let modulePath='/ccsv/iv-live/'+mode+'-'+B+'.mjs',shellPath=mode==='main'?'/ccsv/?app=1':'/ccsv/peaceful';
 const engine=Buffer.from('trusted engine'),enginePath='/ccsv/engine/'+sha(engine)+'.js';
 const shell=Buffer.from('<html>trusted shell</html>');
 const etag='"'+sha(shell)+'"';
 info={rev:B,cacheAllowed:true,modes:{[mode]:{path:modulePath,shell:S,sha256:sha(bytes),bytes:bytes.length}},shells:{[mode]:{path:shellPath,sha256:sha(shell),etags:[etag]}},enginePaths:[enginePath]};
 module={api:2,rev:B,mode,shell:S};
 const cache={match:async p=>files.get(p)?.clone(),put:async(p,r)=>{puts.push(p);files.set(p,r.clone())}};
 const io={now:()=>now,origin:'https://example.test',mode,shell:S,current:()=>current,rejected:()=>'',visible:()=>visible,online:()=>online,safe:()=>safe,
 fetch:async(path,opts)=>{calls.push(path);assert(path.startsWith('/')&&!path.startsWith('//'));assert.equal(opts.credentials,'same-origin');assert.equal(opts.redirect,'error');if(failed)throw Error('network');
  if(hold&&path==='/ccsv/api/iv/live'){await new Promise((ok,no)=>{hold.resolve=ok;opts.signal.addEventListener('abort',()=>no(Error('aborted')),{once:true})})}
  if(path==='/ccsv/api/iv/live')return mk(JSON.stringify(info),'application/json');
  if(path===modulePath)return mk(io.moduleBytes||bytes,'text/javascript');
  if(path===enginePath)return mk(io.engineBytes||engine,'text/javascript');
  if(path===shellPath)return mk(io.shellBytes||shell,'text/html',etag);
  throw Error('unexpected path '+path);
 },hash:async b=>sha(b),cacheOpen:async()=>cache,controller:()=>new AbortController(),
 setInterval:(fn,delay)=>{timers.set(++seq,{fn,delay,type:'interval'});return seq},clearInterval:id=>timers.delete(id),
 setTimeout:(fn,delay)=>{timers.set(++seq,{fn,delay,type:'timeout'});return seq},clearTimeout:id=>timers.delete(id),
 load:async b=>{loaded++;assert.equal(sha(b),info.modes[mode].sha256);return module},
 apply:(m,rev)=>{applied++;assert(safe);assert.equal(m.rev,rev);current=rev;return true}};
 const u=c.make(io);
 return {u,io,info,module,mode,enginePath,shellPath,modulePath,calls,puts,timers,files,
  now(v){now=v},visible(v){visible=v},online(v){online=v},safe(v){safe=v},fail(v){failed=v},hold(v){hold=v},
  state:()=>({current,loaded,applied})};
}
async function run(mode){
 // No early, hidden, offline or concurrent check; native hints share due gate.
 let f=fixture(mode);assert([...f.timers.values()].some(t=>t.delay===120000&&t.type==='timeout'));
 assert.equal(await f.u.check(),false);f.now(119999);assert.equal(await f.u.check(),false);assert.equal(f.calls.length,0);
 f.now(120000);f.visible(false);assert.equal(await f.u.check(),false);f.visible(true);f.online(false);assert.equal(await f.u.check(),false);f.online(true);
 const hold={};f.hold(hold);const first=f.u.check();await Promise.resolve();assert.equal(await f.u.check(),false);hold.resolve();assert.equal(await first,true);assert.equal(f.calls.length,2);
 assert.deepEqual(f.state(),{current:A,loaded:0,applied:0});assert.equal(await f.u.applyPending(),false);
 f.safe(true);assert.equal(await f.u.applyPending(),true);assert.deepEqual(f.state(),{current:B,loaded:1,applied:1});
 f.safe(false);f.now(239999);assert.equal(await f.u.check(),false);f.now(240000);f.hold(null);assert.equal(await f.u.check(),false);assert.equal(f.calls.length,3);f.u.close();assert.equal(f.timers.size,0);

 // Incompatible revision downloads but never executes; only verified shell
 // is written after all content-addressed engine files are stored.
 f=fixture(mode);f.info.modes[mode].shell=T;f.now(120000);f.safe(true);assert.equal(await f.u.check(),true);
 assert.equal(f.state().loaded,0);assert.equal(f.state().applied,0);
 assert.equal(f.puts.at(-1),f.shellPath);
 if(mode==='main')assert.deepEqual(f.puts,[f.modulePath,f.enginePath,f.shellPath]);else assert.deepEqual(f.puts,[f.modulePath,f.shellPath]);
 f.now(240000);assert.equal(await f.u.check(),false);assert.equal(f.calls.filter(x=>x===f.modulePath).length,1);f.u.close();

 // Manifest path forgery, corrupted module, corrupted shell and engine, private
 // cache prohibition, and failed module identity are all fail closed.
 f=fixture(mode);f.info.modes[mode].path='https://evil.invalid/x.mjs';f.now(120000);assert.equal(await f.u.check(),false);assert.deepEqual(f.calls,['/ccsv/api/iv/live']);f.u.close();
 f=fixture(mode);f.io.moduleBytes=Buffer.from('tampered');f.now(120000);assert.equal(await f.u.check(),false);assert.equal(f.state().loaded,0);assert.equal(f.puts.length,0);f.u.close();
 f=fixture(mode);f.info.modes[mode].shell=T;f.io.shellBytes=Buffer.from('corrupt shell');f.now(120000);assert.equal(await f.u.check(),false);assert(!f.puts.includes(f.shellPath));assert.equal(f.state().loaded,0);f.u.close();
 if(mode==='main'){f=fixture(mode);f.info.modes[mode].shell=T;f.io.engineBytes=Buffer.from('corrupt engine');f.now(120000);assert.equal(await f.u.check(),false);assert(!f.puts.includes(f.shellPath));f.u.close()}
 f=fixture(mode);f.info.modes[mode].shell=T;f.info.cacheAllowed=false;f.now(120000);assert.equal(await f.u.check(),true);assert.equal(f.puts.length,0);assert.equal(f.calls.length,2);f.u.close();
 f=fixture(mode);f.module.rev=A;f.now(120000);await f.u.check();f.safe(true);assert.equal(await f.u.applyPending(),false);assert.equal(f.state().applied,0);f.u.close();

 // Network error backs off until next scheduled 120 sec; pagehide aborts
 // in-flight work, no closed timers or apply, BFCache reopen respects deadline.
 f=fixture(mode);f.now(120000);f.fail(true);assert.equal(await f.u.check(),false);f.fail(false);f.now(239999);assert.equal(await f.u.check(),false);f.now(240000);assert.equal(await f.u.check(),true);f.u.close();
 f=fixture(mode);f.now(120000);f.hold({});const running=f.u.check();await Promise.resolve();f.u.close();assert.equal(await running,false);assert.equal(f.timers.size,0);f.now(240000);assert.equal(await f.u.check(),false);f.hold(null);f.u.reopen();await new Promise(r=>setImmediate(r));assert.equal(f.calls.filter(x=>x==='/ccsv/api/iv/live').length,2);f.u.close();
 // Suspended tab aborts in-flight download, and resumed polling re-aligns
 // to the actual wake time (not the older periodic timer alignment).
 f=fixture(mode);f.now(120000);f.hold({});const hidden=f.u.check();await Promise.resolve();f.visible(false);f.u.suspend();assert.equal(await hidden,false);f.now(250000);f.hold(null);f.visible(true);assert.equal(await f.u.check(),true);assert([...f.timers.values()].some(t=>t.delay===120000&&t.type==='timeout'));f.now(369999);assert.equal(await f.u.check(),false);f.u.close();
 f=fixture(mode);f.io.moduleBytes=Buffer.from('corrupt');for(const t of [120000,240000,360000]){f.now(t);assert.equal(await f.u.check(),false)}f.now(480000);assert.equal(await f.u.check(),false);assert.equal(f.calls.filter(x=>x===f.modulePath).length,3);f.u.close();
 console.log(mode,': verified exact 120s gate, staging, compatible menu-only commit, incompatible shell warm order, identity/hash faults, private cache, backoff, overlap and pagehide cancellation');
}
(async()=>{await run('main');await run('peace')})().catch(e=>{console.error(e);process.exitCode=1});
'''
_MODULE=r'''const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const data=JSON.parse(fs.readFileSync(0,'utf8')),source=data.source,ast=acorn.parse(source,{ecmaVersion:'latest'});
const fn=n=>{const f=ast.body.find(x=>x.type==='FunctionDeclaration'&&x.id.name===n);assert(f,n);return source.slice(f.start,f.end)};
const vars={};for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&['ivLiveMode','ivLiveShell','ivLiveNames'].includes(d.id.name))vars[d.id.name]=source.slice(d.init.start,d.init.end);
(async()=>{
 const mod=await import('data:text/javascript;base64,'+Buffer.from(data.module,'base64').toString('base64'));
 assert.equal(mod.mode,JSON.parse(vars.ivLiveMode.replaceAll("'",'"')));assert.equal(mod.shell,JSON.parse(vars.ivLiveShell.replaceAll("'",'"')));
 const nextRev='b'.repeat(20);assert.notEqual(mod.rev,nextRev);
 const actual={api:mod.api,rev:nextRev,mode:mod.mode,shell:mod.shell,css:mod.css,logic:mod.logic,default:mod.default};
 const base={css:'#old{}',chatTitle:'OLD',markers(){},bank(){}},style={textContent:base.css},sheet={textContent:base.css},header={textContent:'OLD'},player={x:17,z:22,cash:10000};
 const ctx=vm.createContext({console,base,ivStyle:style,ivSheet:sheet,document:{querySelector(){return header}},player,alive:{hp:100},$:()=>null,ivWantedHUD(){},ivRideLabel(){},drawMap(){}});
 vm.runInContext('let ivRevision='+JSON.stringify(mod.rev)+',ivFeatures=base,ivLiveFns,ivRejected="",ivPrevious=null,ivStationCache=null,ivLastMetro=0,ivTrip=null,mapOpen=false;const wanted=0,ivBaseFeatures=base,ivStartCSS=base.css;const ivLiveMode='+vars.ivLiveMode+',ivLiveShell='+vars.ivLiveShell+',ivLiveNames='+vars.ivLiveNames+';\n'+fn('ivInstall')+'\n'+fn('ivRevertLive')+'\n'+fn('ivUseLive')+'\nthis.use=ivUseLive;this.state=()=>({ivRevision,ivFeatures,ivLiveFns,ivRejected,ivPrevious,ivStationCache,ivLastMetro});',ctx);
 assert.equal(ctx.use(actual,nextRev),true);assert.equal(ctx.state().ivRevision,nextRev);assert.equal(ctx.state().ivFeatures,mod.default);assert.equal(ctx.state().ivLiveFns,mod.logic);assert.equal(ctx.state().ivPrevious.features,base);
 assert.equal(style.textContent,mod.default.css);assert.equal(header.textContent,mod.default.chatTitle);assert.equal(sheet.textContent,mod.css);
 assert.deepEqual(player,{x:17,z:22,cash:10000});assert.equal(ctx.alive.hp,100);
 const incompatible={...actual,rev:'c'.repeat(20),shell:'f'.repeat(24)};assert.equal(ctx.use(incompatible,incompatible.rev),false);assert.equal(ctx.state().ivRevision,nextRev);assert.deepEqual(player,{x:17,z:22,cash:10000});
 console.log(data.mode,'actual emitted live module exports and actual ivUseLive compatible commit/incompatible reject PASS; game state untouched');
})().catch(err=>{console.error(err);process.exitCode=1});
'''
class LiveUpdates(unittest.TestCase):
 def test_generated_poller(self):
  for mode,html in (('main',server.HTML),('peace',server.PEACEFUL_HTML)):
   with self.subTest(mode=mode):
    large=max(re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S),key=len)
    subprocess.run(['node','--expose-internals','-e',_NODE],input=large,check=True)
 def test_actual_compatible_module(self):
  for mode,html,module in (('main',server.HTML,server._IV_MAIN_MODULE),('peace',server.PEACEFUL_HTML,server._IV_PEACE_MODULE)):
   with self.subTest(mode=mode):
    large=max(re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S),key=len)
    data=json.dumps(dict(mode=mode,source=large.decode(),module=base64.b64encode(module).decode())).encode()
    subprocess.run(['node','--expose-internals','-e',_MODULE],input=data,check=True)
 def test_final_source_identity(self):
  oldrev=server._iv_provisional;rev=server._IV_REV.encode();digest=server._wc_live_assets
  sig=lambda mod:re.match(rb'^export const api=2, shell="([a-f0-9]{24})"',mod)[1]
  recovered={}
  for mode,html,module in (('main',server.HTML,server._IV_MAIN_MODULE),('peace',server.PEACEFUL_HTML,server._IV_PEACE_MODULE)):
   neutral=server._IV_LIVE_NEUTRAL[mode];old_sig=neutral['signature'].encode();new_sig=sig(module)
   raw=html.replace(rev,oldrev).replace(new_sig,old_sig)
   before=module.replace(rev,oldrev).replace(new_sig,old_sig)
   full,fullm=server._wc_final_live_identity(mode,raw,before,oldrev)
   self.assertEqual(full.replace(oldrev,rev),html);self.assertEqual(fullm.replace(oldrev,rev),module)
   recovered[mode]=(raw,before,full,fullm)
  af,amf=recovered['main'][2:];bf,bmf=recovered['peace'][2:]
  legacy=server._IV_MODULE.replace(rev,oldrev)
  def revision(a,b,am,bm,assets):return hashlib.sha256(b'\0'.join((a,b,am,bm,legacy,assets))).hexdigest()[:20]
  self.assertEqual(revision(af,bf,amf,bmf,digest),server._IV_REV)
  for mode,(raw,module,full,fullm) in recovered.items():
   with self.subTest(mode=mode):
    neutral=server._IV_LIVE_NEUTRAL[mode]
    bodies=[]
    for body in neutral['bodies']:
     visible=server._wcFullNamespace(server._wc_crown_visible_brand(body.encode()));original_module=visible.replace(b'function ivBase_',b'function ',1)
     if raw.count(visible)==1 and module.count(original_module)==1:bodies.append((body,visible,original_module))
    self.assertTrue(bodies)
    body,visible,original_module=bodies[0];changed=body.replace('{','{/* pure-live test change */',1)
    changed_visible=server._wcFullNamespace(server._wc_crown_visible_brand(changed.encode()));changed_module=changed_visible.replace(b'function ivBase_',b'function ',1)
    i=neutral['bodies'].index(body);neutral['bodies'][i]=changed
    try:lf,lm=server._wc_final_live_identity(mode,raw.replace(visible,changed_visible,1),module.replace(original_module,changed_module,1),oldrev)
    finally:neutral['bodies'][i]=body
    self.assertEqual(sig(lm),sig(fullm))
    self.assertNotEqual(revision(lf,bf,lm,bmf,digest) if mode=='main' else revision(af,lf,amf,lm,digest),server._IV_REV)
    late=raw.replace(b'</body>',b'<style>/* late HUD change */</style></body>',1);self.assertNotEqual(late,raw)
    latef,latem=server._wc_final_live_identity(mode,late,module,oldrev)
    self.assertNotEqual(sig(latem),sig(fullm))
    self.assertNotEqual(revision(latef,bf,latem,bmf,digest) if mode=='main' else revision(af,latef,amf,latem,digest),server._IV_REV)
    server._wc_live_assets=hashlib.sha256(digest+b'asset mutation').digest()
    try:assetf,assetm=server._wc_final_live_identity(mode,raw,module,oldrev);self.assertNotEqual(sig(assetm),sig(fullm))
    finally:server._wc_live_assets=digest

if __name__=='__main__':unittest.main()
