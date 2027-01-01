// Real packed source facility triangles, controlled network and clock.
// Verifies scheduler/transfer lifecycle and exact decoded upload hashes;
// does not measure renderer FPS or actual internet latency.
const fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const patch=["// Loading one original facility tile at a time avoids several 100 MB vertex\n// buffers being constructed simultaneously. Discard stale requests after travel.\nconst wcFacilityPending=new Map();let wcFacilityLoading=false;\nfunction wcFacilityQueue(t,url,x,z){\n wcFacilityPending.set(url,{t,url,x,z});wcFacilityPump();\n}\nfunction wcFacilityPump(){\n if(wcFacilityLoading||!wcFacilityPending.size)return;\n for(const [url,r] of wcFacilityPending)if(tiles.get(key(r.t.tx,r.t.ty,14))!==r.t)wcFacilityPending.delete(url);\n if(!wcFacilityPending.size)return;\n const pos=activated?(car||player):{x:spawn[0],z:spawn[1]},rank=r=>Math.hypot((r.t.bounds[0]+r.t.bounds[2])*.5-pos.x,(r.t.bounds[1]+r.t.bounds[3])*.5-pos.z);\n const r=[...wcFacilityPending.values()].sort((a,b)=>rank(a)-rank(b))[0];wcFacilityPending.delete(r.url);wcFacilityLoading=true;\n fetch(r.url).then(res=>res.ok?res.arrayBuffer():null).then(async buf=>{\n  if(!buf||tiles.get(key(r.t.tx,r.t.ty,14))!==r.t)return;\n  const kind=r.url.includes(\"/airport/\")?\"airport\":r.url.includes(\"/landmark/harbor/\")?\"harbor\":null;const valid=()=>tiles.get(key(r.t.tx,r.t.ty,14))===r.t;\n  const mesh=await wcFacilityMeshFastAsync(buf,r.x,r.z,kind,valid);\n  if(!mesh)return;if(!valid()){gl.deleteBuffer(mesh.b);return;}mesh.wcFacility=true;r.t.meshes.push(mesh);\n  if(kind==='harbor'&&wcLocalNewCityActive())r.t.wcFacilityHarborReady=true;\n  if(kind==='airport'&&wcLocalNewCityActive()&&WC_AIRPORT_SOURCE_GRASS[r.t.tx+','+r.t.ty]){\n   r.t.wcFacilityGrassReady=true;\n   // Rebuild only grass chunks of this newly resident original source tile.\n   if(typeof wcGrassGeo!=='undefined')wcGrassGeo.invalidateTile?.(r.t.tx,r.t.ty);\n  }\n }).catch(e=>console.warn('Facility tile',e.message)).finally(()=>{wcFacilityLoading=false;wcFacilityPump();});\n}\n","// Loading one original facility tile at a time avoids several 100 MB vertex\n// buffers being constructed simultaneously. Cancel stale network/body transfers\n// immediately on tile eviction; current decoding keeps the same validity guard.\nconst wcFacilityPending=new Map(),wcFacilityDone=new WeakMap();let wcFacilityCurrent=null,wcFacilityWake=null;\nconst WC_FACILITY_TIMEOUT=60000,WC_FACILITY_RETRY_DELAY=1200;\nfunction wcFacilityValid(r){return !r.cancelled&&tiles.get(key(r.t.tx,r.t.ty,14))===r.t;}\nfunction wcFacilityQueue(t,url,x,z){\n if(tiles.get(key(t.tx,t.ty,14))!==t||wcFacilityDone.get(t)?.has(url))return;\n if(wcFacilityCurrent?.t===t&&wcFacilityCurrent.url===url&&!wcFacilityCurrent.cancelled)return;\n if(wcFacilityPending.get(url)?.t===t)return;\n wcFacilityPending.set(url,{t,url,x,z,attempt:0,readyAt:0,cancelled:false});wcFacilityPump();\n}\nfunction wcFacilityCancelTile(t){\n for(const [url,r] of wcFacilityPending)if(r.t===t)wcFacilityPending.delete(url);\n const r=wcFacilityCurrent;if(r?.t===t){r.cancelled=true;r.controller.abort();}\n wcFacilityPump();\n}\nfunction wcFacilityPump(){\n if(wcFacilityWake!==null){clearTimeout(wcFacilityWake);wcFacilityWake=null;}\n if(wcFacilityCurrent){\n  if(!wcFacilityValid(wcFacilityCurrent)){wcFacilityCurrent.cancelled=true;wcFacilityCurrent.controller.abort();}\n  return;\n }\n for(const [url,r] of wcFacilityPending)if(!wcFacilityValid(r))wcFacilityPending.delete(url);\n if(!wcFacilityPending.size)return;\n const now=performance.now(),ready=[...wcFacilityPending.values()].filter(r=>r.readyAt<=now);\n if(!ready.length){\n  const next=Math.min(...[...wcFacilityPending.values()].map(r=>r.readyAt));\n  wcFacilityWake=setTimeout(()=>{wcFacilityWake=null;wcFacilityPump();},Math.max(1,next-now));return;\n }\n const pos=activated?(car||player):{x:spawn[0],z:spawn[1]},rank=r=>Math.hypot((r.t.bounds[0]+r.t.bounds[2])*.5-pos.x,(r.t.bounds[1]+r.t.bounds[3])*.5-pos.z);\n const r=ready.sort((a,b)=>rank(a)-rank(b))[0];wcFacilityPending.delete(r.url);\n r.controller=new AbortController();wcFacilityCurrent=r;wcFacilityRun(r);\n}\nasync function wcFacilityRun(r){\n let retry=false,network=true;\n const valid=()=>wcFacilityValid(r),timer=setTimeout(()=>r.controller.abort(),WC_FACILITY_TIMEOUT);\n try{\n  const res=await fetch(r.url,{signal:r.controller.signal});\n  if(!res.ok){retry=res.status===408||res.status===429||res.status>=500;return;}\n  const buf=await res.arrayBuffer();clearTimeout(timer);network=false;\n  if(r.controller.signal.aborted){retry=true;return;}\n  if(!buf||!valid())return;\n  const kind=r.url.includes(\"/airport/\")?\"airport\":r.url.includes(\"/landmark/harbor/\")?\"harbor\":null;\n  const mesh=await wcFacilityMeshFastAsync(buf,r.x,r.z,kind,valid);\n  if(!mesh)return;if(!valid()){gl.deleteBuffer(mesh.b);return;}mesh.wcFacility=true;r.t.meshes.push(mesh);\n  let done=wcFacilityDone.get(r.t);if(!done){done=new Set();wcFacilityDone.set(r.t,done);}done.add(r.url);\n  if(kind==='harbor'&&wcLocalNewCityActive())r.t.wcFacilityHarborReady=true;\n  if(kind==='airport'&&wcLocalNewCityActive()&&WC_AIRPORT_SOURCE_GRASS[r.t.tx+','+r.t.ty]){\n   r.t.wcFacilityGrassReady=true;\n   // Rebuild only grass chunks of this newly resident original source tile.\n   if(typeof wcGrassGeo!=='undefined')wcGrassGeo.invalidateTile?.(r.t.tx,r.t.ty);\n  }\n }catch(e){retry=network;if(valid())console.warn('Facility tile',e.message);}\n finally{\n  clearTimeout(timer);wcFacilityCurrent=null;\n  // Retry one live transient failure, never an obsolete/corrupt/404 tile.\n  // Cooldown does not block ready requests for other tiles.\n  if(retry&&valid()&&r.attempt<1&&!wcFacilityPending.has(r.url)){\n   r.attempt++;r.readyAt=performance.now()+WC_FACILITY_RETRY_DELAY;wcFacilityPending.set(r.url,r);\n  }\n  wcFacilityPump();\n }\n}\n"];
const next=fs.readFileSync(process.argv[2]||'wc_local_world.js','utf8');
assert.equal(next.split(patch[1]).length,2,'candidate source changed');
const previous=next.replace(patch[1],patch[0]);
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
function fixtures(){
 const rows=[];
 for(const file of fs.readdirSync('.').filter(f=>f==='wc_landmarks.pack'||/^wc_airport_v4_\d+\.pack$/.test(f))){
  const fd=fs.openSync(file,'r'),headerLen=Buffer.alloc(4);fs.readSync(fd,headerLen,0,4,0);const n=headerLen.readUInt32LE(0),head=Buffer.alloc(n);fs.readSync(fd,head,0,n,4);fs.closeSync(fd);
  for(const [key,[off,sz,tri]] of Object.entries(JSON.parse(head)))if(file!=='wc_landmarks.pack'||key.startsWith('harbor/'))rows.push({file,key,off:off+n+4,sz,tri,kind:file==='wc_landmarks.pack'?'harbor':'airport'});
 }
 function load(r){assert(r);const fd=fs.openSync(r.file,'r'),b=Buffer.alloc(r.sz);fs.readSync(fd,b,0,r.sz,r.off);fs.closeSync(fd);const bytes=zlib.gunzipSync(b);assert.equal(bytes.length,r.tri*21);return {...r,bytes,sha:hash(bytes)};}
 // These source pack keys are the existing new-city route mapping:
 // airport/1/1 <- 25/16 (shift -24,-15); harbor/0/-1 <- 35/-5,
 // harbor/1/0 <- 36/-4; harbor/1/-1 <- 36/-5 (shift -35,+4).
 return {harbor:load(rows.find(r=>r.key==='harbor/35/-5')),harborC:load(rows.find(r=>r.key==='harbor/36/-4')),large:load(rows.find(r=>r.key==='harbor/36/-5')),airport:load(rows.find(r=>r.kind==='airport'&&r.key==='25/16'))};
}
const F=fixtures();
assert(F.large.tri>10000,'multi-chunk real source fixture required');
console.log('Real source fixtures',Object.fromEntries(Object.entries(F).map(([k,r])=>[k,{file:r.file,key:r.key,tri:r.tri,sourceBytes:r.bytes.length,sha:r.sha}])));
const urls={A:'/api/wc-new-city/airport/1/1',B:'/api/wc-new-city/landmark/harbor/0/-1',C:'/api/wc-new-city/landmark/harbor/1/0',D:'/api/wc-new-city/airport/2/4',L:'/api/wc-new-city/landmark/harbor/1/-1'};
function harness(source,isNext){
 let now=0,timerSerial=0,serial=0,active=null;const timers=new Map(),requests=[],uploads=[],deleted=[],invalidations=[],warnings=[],tiles=new Map();
 let bytesDelivered=0;
 const schedule=(fn,ms=0)=>{const id=++timerSerial;timers.set(id,{fn,at:now+Math.max(0,Number(ms)||0)});return id;},clear=id=>timers.delete(id);
 async function settle(){for(let i=0;i<24;i++)await Promise.resolve();}
 // All timers use a deterministic fake clock. Decode yield timers advance
 // normally; timeout and retry clocks do not make test wall time 60 seconds.
 async function advance(ms){let target=now+ms,guard=0;await settle();while(true){
  const due=[...timers].filter(([,v])=>v.at<=target).sort((a,b)=>a[1].at-b[1].at||a[0]-b[0])[0];
  if(!due)break;assert(++guard<10000,'timer loop');timers.delete(due[0]);now=due[1].at;due[1].fn();await settle();
 }now=target;await settle();}
 function fetch(url,options={}){
  const r={url,signal:options.signal,at:now,aborted:false,header:null,body:null};requests.push(r);
  const promise=new Promise((resolve,reject)=>{r.header={resolve,reject};});
  const abort=()=>{r.aborted=true;const e=Object.assign(new Error('aborted'),{name:'AbortError'});if(r.body)r.body.reject(e);else r.header.reject(e);};
  if(r.signal){r.signal.addEventListener('abort',abort,{once:true});if(r.signal.aborted)abort();}
  return promise;
 }
 async function headers(r,status=200){assert(!r.aborted);r.header.resolve({ok:status>=200&&status<300,status,arrayBuffer(){return new Promise((resolve,reject)=>{r.body={resolve,reject};});}});await settle();}
 async function body(r,f){assert(r.body&&!r.aborted);bytesDelivered+=f.bytes.length;const bytes=f.bytes;r.body.resolve(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));await settle();}
 async function deliver(r,f){await headers(r);await body(r,f);await advance(0);}
 const g={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return{id:++serial}},bindBuffer(_,b){active=b},bufferData(_,v){uploads.push({id:active.id,n:v.length/10,bytes:v.byteLength,sha:hash(Buffer.from(v.buffer,v.byteOffset,v.byteLength))});},deleteBuffer(b){deleted.push(b.id);}};
 const sandbox={fetch,tiles,key:(x,z,l)=>x+','+z+','+l,activated:true,player:{x:0,z:0},car:null,spawn:[0,0],performance:{now:()=>now},setTimeout:schedule,clearTimeout:clear,AbortController,console:{warn:(...x)=>warnings.push(x)},gl:g,bound:null,wcLocalNewCityActive:()=>true,WC_AIRPORT_SOURCE_GRASS:{'2,4':true,'1,1':true},wcGrassGeo:{invalidateTile:(...a)=>invalidations.push(a)}};
 vm.createContext(sandbox);
 const a=source.indexOf('const wcFacilityRGB='),b=source.indexOf('function wcLocalLoadAirport',a);assert(a>=0&&b>a);
 vm.runInContext(source.slice(a,b)+'\nthis.queue=wcFacilityQueue;this.cancel=typeof wcFacilityCancelTile==="function"?wcFacilityCancelTile:null;',sandbox);
 const make=(tx,ty)=>{const t={tx,ty,bounds:[tx*512,ty*512,(tx+1)*512,(ty+1)*512],meshes:[]};tiles.set(sandbox.key(tx,ty,14),t);return t;};
 const queue=(t,url)=>sandbox.queue(t,url,url.includes('airport')?1173:680,url.includes('airport')?2415:-85.32999999999993);
 const evict=t=>{if(isNext)sandbox.cancel(t);tiles.delete(sandbox.key(t.tx,t.ty,14));};
 const last=()=>requests[requests.length-1];
 const data=()=>({requests:requests.map(r=>({url:r.url,at:r.at,aborted:r.aborted})),uploads,deleted,invalidations,warnings,bytesDelivered,timers:timers.size});
 return {make,queue,evict,settle,advance,headers,body,deliver,last,data};
}
function ready(t,kind){return kind==='harbor'?t.wcFacilityHarborReady:t.wcFacilityGrassReady;}
(async()=>{
 // An in-flight old airport body blocks nearer queued facilities. Eviction
 // must free the scheduler even if it is waiting after HTTP headers.
 const travel=async(source,isNext)=>{
  const h=harness(source,isNext),a=h.make(1,1),b=h.make(0,-1),c=h.make(1,0);h.queue(a,urls.A);const stale=h.last();await h.headers(stale);
  h.queue(c,urls.C);for(let i=0;i<12;i++)h.queue(b,urls.B);h.evict(a);await h.settle();
  const afterEvict=h.data().requests.length;
  if(!isNext){assert.equal(afterEvict,1);await h.body(stale,F.airport);await h.advance(0);}
  else{assert.equal(afterEvict,2);assert(stale.aborted);}
  // Nearest tile wins despite C queued first.
  assert.equal(h.last().url,urls.B);await h.deliver(h.last(),F.harbor);assert(ready(b,'harbor'));assert.equal(b.meshes.length,1);
  assert.equal(h.last().url,urls.C);await h.deliver(h.last(),F.harborC);assert(ready(c,'harbor'));assert.equal(c.meshes.length,1);
  assert.equal(a.meshes.length,0);assert(!ready(a,'airport'));
  const d=h.data();assert.equal(d.uploads.length,2);assert.equal(d.timers,0);return {afterEvict,...d};
 };
 const old=await travel(previous,false),fresh=await travel(next,true);
 assert.deepEqual(old.uploads,fresh.uploads);assert.deepEqual(old.invalidations,fresh.invalidations);
 assert.equal(old.bytesDelivered-fresh.bytesDelivered,F.airport.bytes.length);
 console.log('PASS stale body eviction; queued nearest starts immediately',old.afterEvict,'->',fresh.afterEvict,'requests started; stale source bytes avoided',old.bytesDelivered-fresh.bytesDelivered,'exact surviving geometry hashes',fresh.uploads.map(x=>x.sha));
 // Duplicate calls while active, queued, and after successful residency
 // must not cause another transfer or double mesh. This is a stress case,
 // not evidence that the game normally invokes this path more than once.
 const duplicate=async(source,isNext)=>{
  const h=harness(source,isNext),a=h.make(1,1);h.queue(a,urls.A);const one=h.last();
  for(let i=0;i<17;i++)h.queue(a,urls.A);await h.deliver(one,F.airport);assert(ready(a,'airport'));
  if(!isNext)await h.deliver(h.last(),F.airport);
  for(let i=0;i<10;i++)h.queue(a,urls.A);await h.settle();
  if(!isNext){await h.deliver(h.last(),F.airport);await h.deliver(h.last(),F.airport);}
  const d=h.data();assert(a.meshes.every(m=>m.wcFacility));assert.equal(d.timers,0);return {...d,meshCount:a.meshes.length};
 };
 const dupOld=await duplicate(previous,false),dupNew=await duplicate(next,true);
 assert.equal(dupOld.requests.length,4);assert.equal(dupNew.requests.length,1);assert.equal(dupOld.meshCount,4);assert.equal(dupNew.meshCount,1);
 assert.deepEqual(dupOld.uploads[0],dupNew.uploads[0]);assert.deepEqual(dupNew.invalidations,[[1,1]]);
 console.log('PASS duplicate source request stress',dupOld.requests.length,'->',dupNew.requests.length,'uploads',dupOld.meshCount,'->',dupNew.meshCount,'source bytes',dupOld.bytesDelivered,'->',dupNew.bytesDelivered);
 // Failed live requests cool down, never monopolizing the only decoder.
 const h=harness(next,true),a=h.make(1,1),b=h.make(0,-1);h.queue(a,urls.A);await h.headers(h.last(),503);
 h.queue(b,urls.B);assert.equal(h.last().url,urls.B);await h.deliver(h.last(),F.harbor);assert(ready(b,'harbor'));
 assert.equal(h.data().requests.length,2);await h.advance(1199);assert.equal(h.data().requests.length,2);await h.advance(1);
 assert.equal(h.last().url,urls.A);await h.deliver(h.last(),F.airport);assert(ready(a,'airport'));assert.equal(a.meshes.length,1);assert.equal(h.data().timers,0);
 // A 60-second body timeout is tested with fake clock (no real-minute wait).
 const timeout=harness(next,true),t=timeout.make(1,1);timeout.queue(t,urls.A);const hung=timeout.last();await timeout.headers(hung);
 await timeout.advance(59999);assert(!hung.aborted);await timeout.advance(1);assert(hung.aborted);assert.equal(timeout.data().requests.length,1);
 await timeout.advance(1200);assert.equal(timeout.data().requests.length,2);await timeout.headers(timeout.last(),503);await timeout.advance(10000);assert.equal(timeout.data().requests.length,2);assert.equal(t.meshes.length,0);assert.equal(timeout.data().timers,0);
 // 404 never retries; evicted tile during cooldown never restarts.
 const no=harness(next,true),bad=no.make(1,1),gone=no.make(2,4);
 no.queue(bad,urls.A);await no.headers(no.last(),404);no.queue(gone,urls.D);await no.headers(no.last(),503);no.evict(gone);await no.advance(10000);
 assert.equal(no.data().requests.length,2);assert.equal(no.data().timers,0);
 console.log('PASS transient cooldown, live timeout, bounded retry, no 404 or evicted retry');
 // Evict after first decode slice using a real multi-chunk source. No GPU
 // transfer or ready flag may be emitted for the stale tile.
 const decode=harness(next,true),d=decode.make(1,-1),e=decode.make(1,0);decode.queue(d,urls.L);await decode.headers(decode.last());await decode.body(decode.last(),F.large);
 assert.equal(decode.data().uploads.length,0,'large real source should have yielded after first slice');
 decode.queue(e,urls.C);decode.evict(d);await decode.advance(0);assert.equal(d.meshes.length,0);assert(!ready(d,'harbor'));assert.equal(decode.data().uploads.length,0);assert.equal(decode.last().url,urls.C);
 await decode.deliver(decode.last(),F.harborC);assert(ready(e,'harbor'));assert.equal(decode.data().uploads.length,1);
 // Same URL, new tile object after eviction. Completion belongs only to it.
 const replacement=decode.make(1,-1);decode.queue(replacement,urls.L);await decode.deliver(decode.last(),F.large);
 assert(ready(replacement,'harbor'));assert.equal(replacement.meshes.length,1);assert.equal(d.meshes.length,0);assert.equal(decode.data().timers,0);
 console.log('PASS real multi-slice decode stale cancellation, no stale upload/flags, replacement tile and nearest queue recover');
})().catch(e=>{console.error(e);process.exit(1);});
