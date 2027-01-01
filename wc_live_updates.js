/* Crown City live updates: one verified check per 120 seconds, no forced reload. */
function wcCreateLiveUpdater(io){
 const PERIOD=120000,TIMEOUT=45000,MAX_MODULE=2*1024*1024,MAX_ENGINE=16*1024*1024,MAX_TOTAL=48*1024*1024;
 let due=io.now()+PERIOD,active=true,busy=false,applying=false,pending=null,controller=null,pollTimer=null,applyTimer=null,staged='',bad='',attemptRev='',attempts=0;
 const validRev=x=>typeof x==='string'&&/^[a-f0-9]{20}$/.test(x);
 const validHash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
 const validShell=x=>typeof x==='string'&&/^[a-f0-9]{24}$/.test(x);
 const responseOK=(r,path,type)=>r&&r.ok&&(!r.url||new URL(r.url,io.origin).origin===io.origin&&new URL(r.url,io.origin).pathname===new URL(path,io.origin).pathname)&&String(r.headers.get('Content-Type')||'').includes(type);
 const publicResponse=r=>r.headers.get('X-Caventra-Cache')==='public';
 function request(path,signal,cache='no-store'){
  if(typeof path!=='string'||path[0]!=='/'||path.startsWith('//'))throw Error('Update path');
  return io.fetch(path,{cache,credentials:'same-origin',redirect:'error',signal});
 }
 async function checked(path,sha,type,max,signal,cache='force-cache',hit=null){
  const r=hit||await request(path,signal,cache);
  if(!responseOK(r,path,type))throw Error('Update response');
  const contentLength=Number(r.headers.get('Content-Length')||0);if(contentLength>max)throw Error('Update size');
  const saved=publicResponse(r)?r.clone():null;
  const bytes=await r.arrayBuffer();
  if(bytes.byteLength>max||await io.hash(bytes)!==sha)throw Error('Update integrity');
  return {bytes,response:saved,etag:r.headers.get('ETag')};
 }
 async function manifest(signal){
  const r=await request('/api/iv/live',signal);
  if(!responseOK(r,'/api/iv/live','application/json'))throw Error('Update manifest');
  const text=await r.text();if(text.length>32768)throw Error('Update manifest size');
  const info=JSON.parse(text),m=info.modes?.[io.mode];
  if(!validRev(info.rev)||!m||!validShell(m.shell)||!validHash(m.sha256)||m.path!=='/iv-live/'+io.mode+'-'+info.rev+'.mjs'||!Number.isInteger(m.bytes)||m.bytes<=0||m.bytes>MAX_MODULE)throw Error('Update manifest schema');
  return {rev:info.rev,mode:m,cacheAllowed:info.cacheAllowed===true,enginePaths:info.enginePaths,shell:info.shells?.[io.mode]};
 }
 async function store(cache,path,result){
  if(cache&&result.response)await cache.put(path,result.response);
 }
 async function prune(cache,keep=[],modulesOnly=false){
  if(!cache||typeof cache.keys!=='function'||typeof cache.delete!=='function')return;
  try{
   const keys=await cache.keys();
   const trim=async(prefix,max)=>{
    const rows=keys.filter(k=>new URL(k.url||String(k),io.origin).pathname.startsWith(prefix));
    let count=rows.length;
    for(const entry of rows){if(count<=max)break;const path=new URL(entry.url||String(entry),io.origin).pathname;if(keep.includes(path))continue;if(await cache.delete(entry))count--}
   };
   await trim('/iv-live/',12);if(!modulesOnly)await trim('/engine/',48);
  }catch(_){}
 }
 async function warm(info,result,signal){
  if(!info.cacheAllowed||!io.cacheOpen)return;
  const cache=await io.cacheOpen();if(!cache)return;
  await store(cache,info.mode.path,result);
  const shell=info.shell,expected=io.mode==='main'?'/?app=1':'/peaceful';
  if(!shell||shell.path!==expected||!validHash(shell.sha256)||!Array.isArray(shell.etags)||!shell.etags.length||shell.etags.length>2)return;
  const paths=io.mode==='main'?info.enginePaths:[];
  if(!Array.isArray(paths)||paths.length>40||(io.mode==='main'&&!paths.length)||!paths.every(p=>/^\/engine\/[a-f0-9]{64}\.js$/.test(p))||new Set(paths).size!==paths.length)return;
  let total=0;
  for(const path of paths){
   if(signal.aborted)throw Error('Update cancelled');
   const sha=path.slice(8,-3),hit=await cache.match(path);let asset;
   try{if(hit&&publicResponse(hit))asset=await checked(path,sha,'javascript',MAX_ENGINE,signal,'force-cache',hit)}catch(_){}
   if(!asset){asset=await checked(path,sha,'javascript',MAX_ENGINE,signal);if(!asset.response)throw Error('Update private engine');await store(cache,path,asset)}
   total+=asset.bytes.byteLength;if(total>MAX_TOTAL)throw Error('Update total size');
  }
  const next=await checked(expected,shell.sha256,'text/html',MAX_ENGINE,signal,'reload');
  if(!next.response||!shell.etags.includes(next.etag)||total+next.bytes.byteLength>MAX_TOTAL)throw Error('Update shell mismatch');
  // Publish a cached shell last, never before all content-addressed scripts passed.
  // Normal browser navigation still follows the existing network/revalidation rules.
  if(signal.aborted)throw Error('Update cancelled');
  await store(cache,expected,next);
  await prune(cache,[...paths,info.mode.path]);
 }
 function stopApplyTimer(){if(applyTimer!==null){io.clearInterval(applyTimer);applyTimer=null}}
 function ensureApplyTimer(){if(active&&pending&&applyTimer===null)applyTimer=io.setInterval(()=>{void applyPending()},1000)}
 async function applyPending(){
  if(!active||applying||!pending||!io.safe())return false;
  const item=pending;applying=true;
  try{
   if(!item.module)item.module=await io.load(item.bytes);
   if(!active||pending!==item||!io.safe())return false;
   const mod=item.module;
   if(mod.api!==2||mod.rev!==item.rev||mod.mode!==io.mode||mod.shell!==io.shell)throw Error('Update module identity');
   if(io.apply(mod,item.rev)!==true)throw Error('Update apply rejected');
   pending=null;stopApplyTimer();return true;
  }catch(_){if(pending===item){bad=item.rev;pending=null;stopApplyTimer()}return false}
  finally{applying=false}
 }
 async function check(){
  const now=io.now();
  if(!active||busy||!io.visible()||!io.online()||now<due)return false;
  due=now+PERIOD;busy=true;arm();controller=io.controller();
  const ctl=controller,timer=io.setTimeout(()=>ctl.abort(),TIMEOUT);
  try{
   const info=await manifest(ctl.signal);
   if(!active||ctl.signal.aborted)return false;
   if(info.rev===io.current()||info.rev===io.rejected()||info.rev===bad||info.rev===staged||info.rev===pending?.rev)return false;
   if(info.rev!==attemptRev){attemptRev=info.rev;attempts=0}
   if(attempts>=3)return false;attempts++;
   // A newer verified manifest supersedes a queued older revision.
   pending=null;stopApplyTimer();
   const result=await checked(info.mode.path,info.mode.sha256,'javascript',MAX_MODULE,ctl.signal);
   if(result.bytes.byteLength!==info.mode.bytes||!active||ctl.signal.aborted)throw Error('Update module size/cancelled');
   if(info.mode.shell===io.shell){
    if(info.cacheAllowed&&io.cacheOpen)try{const cache=await io.cacheOpen();await store(cache,info.mode.path,result);await prune(cache,[info.mode.path],true)}catch(_){}
    if(!active||ctl.signal.aborted)return false;
    pending={rev:info.rev,bytes:result.bytes,module:null};ensureApplyTimer();
    void applyPending();return true;
   }
   // Incompatible modules are never loaded into the running game.
   // Warm the next full game only when public cache storage is permitted.
   await warm(info,result,ctl.signal);
   if(!active||ctl.signal.aborted)return false;
   staged=info.rev;return true;
  }catch(_){return false}
  finally{io.clearTimeout(timer);if(controller===ctl)controller=null;busy=false}
 }
 function arm(){
  if(pollTimer!==null){io.clearTimeout(pollTimer);pollTimer=null}
  if(!active)return;
  let delay=Math.max(1,due-io.now());
  if(delay<=1&&(!io.visible()||!io.online()||busy))delay=PERIOD;
  pollTimer=io.setTimeout(()=>{pollTimer=null;void check().finally(arm)},delay);
 }
 function close(){active=false;if(pollTimer!==null){io.clearTimeout(pollTimer);pollTimer=null}stopApplyTimer();if(controller)controller.abort()}
 function suspend(){stopApplyTimer();if(controller)controller.abort()}
 function reopen(){if(active)return;active=true;arm();wake()}
 function wake(){if(active){ensureApplyTimer();void check();void applyPending()}}
 arm();
 return {check,close,suspend,reopen,wake,applyPending};
}
const ivUpdater=wcCreateLiveUpdater({
 now:()=>performance.now(),origin:location.origin,mode:ivLiveMode,shell:ivLiveShell,
 current:()=>ivRevision,rejected:()=>ivRejected,visible:()=>window.ccReady===true&&!document.hidden,
 online:()=>navigator.onLine!==false,
 safe:()=>window.ccReady===true&&!document.hidden&&scene==='menu'&&!onlineSession&&!onlineBusy&&!releaseBusy&&!mapOpen&&!phoneOpen,
 fetch:(...a)=>fetch(...a),hash:async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join(''),
 cacheOpen:typeof caches==='undefined'?null:()=>caches.open('wurst-app-v9'),
 controller:()=>new AbortController(),setInterval:(...a)=>setInterval(...a),clearInterval:id=>clearInterval(id),setTimeout:(...a)=>setTimeout(...a),clearTimeout:id=>clearTimeout(id),
 load:async bytes=>{const url=URL.createObjectURL(new Blob([bytes],{type:'text/javascript'}));try{return await import(url)}finally{URL.revokeObjectURL(url)}},
 apply:(mod,rev)=>ivUseLive(mod,rev)
});
function ivRefresh(){return ivUpdater.check()}
document.addEventListener('visibilitychange',()=>{if(document.hidden)ivUpdater.suspend();else ivUpdater.wake()});
window.addEventListener('pagehide',()=>ivUpdater.close());
window.addEventListener('pageshow',e=>{if(e.persisted)ivUpdater.reopen()});
window.addEventListener('online',()=>ivUpdater.wake());
