// Real authored NewCity JSON routes; deterministic network/clock, actual
// generated stream plans and tile decoder; GPU build is instrumented, not FPS.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const patch=[["async function pump(){if(!template)return;while(busy.size<2&&requests.length){const urgent=requests.findIndex(q=>q.z===14);const q=requests.splice(urgent<0?0:urgent,1)[0];busy.add(q.k);(async()=>{try{const url=template.replace('{z}',q.z).replace('{x}',q.tx).replace('{y}',q.ty);const res=await fetchTimeout(url),dem=null;let tile;if(wcLocalWorld)tile=wcLocalTileDecode(await res.json());else{const buf=new Uint8Array(await res.arrayBuffer()),raw=new VectorTile(new PbfReader(buf));tile=extract(raw,q.tx,q.ty,q.z,dem);}if(q.z===14){if(wcLocalWorld)wcLocalBuild(tile);else build(tile);tiles.set(q.k,tile);if(wcLocalWorld)wcLocalLoadAirport(tile);loaded++;if(!readyGeo&&need(...spawn)){readyGeo=true;soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;wcGeoSaveController?.refresh();stat((wcNewCity?'Neue Stadt - Vorschau geladen':wcLocalWorld?'Wurst City V14 geladen':'Miami-Daten geladen')+' · '+tile.buildings.length+' Gebäude in der Startkachel.');}}else overviewTiles.set(q.k,tile);mapDirty=true;retry.delete(q.k);}catch(e){retry.set(q.k,performance.now()+12000);if(!readyGeo)stat('Geodaten konnten nicht geladen werden: '+e.message+' · neuer Versuch automatisch.');}finally{busy.delete(q.k);pump();}})();}}","// Local tile requests own their AbortController through headers and JSON body.\n// Only detail tiles that leave the unchanged stream plan are canceled; existing\n// resident meshes and overview/minimap requests are never evicted here.\nconst wcTileFlights=new Map();let wcTileWanted=new Set();\nfunction wcTileStreamWanted(desired,prune=true){\n if(!wcLocalWorld)return;wcTileWanted=desired;\n if(prune)for(let i=requests.length-1;i>=0;i--)if(requests[i].z===14&&!desired.has(requests[i].k))requests.splice(i,1);\n for(const [k,f] of wcTileFlights)if(f.z===14&&!desired.has(k)&&!f.cancelled){f.cancelled=true;f.controller.abort();}\n}\nasync function wcTileLocalRead(f,url){\n const c=f.controller;let timer=setTimeout(()=>c.abort(),16000);\n try{\n  const res=await fetch(url,{signal:c.signal});clearTimeout(timer);\n  if(!res.ok)throw Error('HTTP '+res.status);\n  if(c.signal.aborted)throw Error('Kacheltransfer abgebrochen');\n  // Preserve the existing header timeout; also bound a stalled response body.\n  timer=setTimeout(()=>c.abort(),60000);\n  const raw=await res.json();\n  if(c.signal.aborted)throw Error('Kacheltransfer abgebrochen');\n  return wcLocalTileDecode(raw);\n }finally{clearTimeout(timer);}\n}\nasync function pump(){\n if(!template)return;\n while(busy.size<2&&requests.length){\n  const urgent=requests.findIndex(q=>q.z===14),q=requests.splice(urgent<0?0:urgent,1)[0];busy.add(q.k);\n  const flight=wcLocalWorld?{z:q.z,controller:new AbortController(),cancelled:false}:null;\n  if(flight)wcTileFlights.set(q.k,flight);\n  (async()=>{try{\n   const url=template.replace('{z}',q.z).replace('{x}',q.tx).replace('{y}',q.ty),dem=null;let tile;\n   if(wcLocalWorld)tile=await wcTileLocalRead(flight,url);\n   else{const res=await fetchTimeout(url),buf=new Uint8Array(await res.arrayBuffer()),raw=new VectorTile(new PbfReader(buf));tile=extract(raw,q.tx,q.ty,q.z,dem);}\n   if(flight?.cancelled)return;\n   if(q.z===14){\n    if(wcLocalWorld){if(!await wcLocalBuildAsync(tile,()=>flight.cancelled))return;}else build(tile);\n    if(flight?.cancelled)return;\n    tiles.set(q.k,tile);if(wcLocalWorld)wcLocalLoadAirport(tile);loaded++;\n    if(!readyGeo&&need(...spawn)){readyGeo=true;soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;wcGeoSaveController?.refresh();stat((wcNewCity?'Neue Stadt - Vorschau geladen':wcLocalWorld?'Wurst City V14 geladen':'Miami-Daten geladen')+' · '+tile.buildings.length+' Gebäude in der Startkachel.');}\n   }else overviewTiles.set(q.k,tile);\n   mapDirty=true;retry.delete(q.k);\n  }catch(e){if(!flight?.cancelled){retry.set(q.k,performance.now()+12000);if(!readyGeo)stat('Geodaten konnten nicht geladen werden: '+e.message+' · neuer Versuch automatisch.');}}\n  finally{\n   if(flight)wcTileFlights.delete(q.k);busy.delete(q.k);\n   // Rapid A→B→A may make a canceled in-flight tile wanted again before\n   // the abort settles. Queue it without the 12s actual-failure cooldown.\n   if(flight?.cancelled&&wcTileWanted.has(q.k))enqueue(q.tx,q.ty,q.z);\n   pump();\n  }})();\n }\n}"],[" for(let i=requests.length-1;i>=0;i--)if(requests[i].z===14&&!desired.has(requests[i].k))requests.splice(i,1);"," for(let i=requests.length-1;i>=0;i--)if(requests[i].z===14&&!desired.has(requests[i].k))requests.splice(i,1);\n wcTileStreamWanted(desired,false);"],["let [tx,ty]=tileXY(x,z,14);enqueue(tx,ty,14);const b=tileBounds(tx,ty,14);","let [tx,ty]=tileXY(x,z,14);const desired=new Set(),desire=(X,Y)=>{desired.add(key(X,Y,14));enqueue(X,Y,14);};desire(tx,ty);const b=tileBounds(tx,ty,14);"],["if(dx||dz)enqueue(tx+dx,ty+dz,14);if(mapOpen||overviewTiles.size===0)","if(dx||dz)desire(tx+dx,ty+dz);wcTileStreamWanted(desired);if(mapOpen||overviewTiles.size===0)"]];
let next=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):cp.execFileSync('python',['-B','-c',"import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');m=[s for s in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',server.HTML,re.S) if b'class Mesh{' in s];sys.stdout.buffer.write(m[0] if m else server._IV_MAIN_MODULE)"],{maxBuffer:24*1024*1024}).toString();
let prev=next;assert(next.includes(patch[0][1]));for(const [a,b] of patch){if(prev.includes(b)){assert.equal(prev.split(b).length,2);prev=prev.replace(b,a);}}
const dev=next.includes('const plan=wcStreamPlan(tx,ty,x,z');
const raw=JSON.parse(cp.execFileSync('python',['-B','-c',`import json
from wc_new_city_tiles import world
w=world();out={}
for x in range(-3,6):
 for z in range(-3,9):
  out[f'14/{x}/{z}']=json.dumps(w.tile(14,x,z),separators=(',',':'))
for x in range(-1,2):
 for z in range(-1,3):
  out[f'11/{x}/{z}']=json.dumps(w.tile(11,x,z),separators=(',',':'))
print(json.dumps(out))`],{maxBuffer:40*1024*1024}).toString());
function pick(src,name){
 const a=src.indexOf('function '+name+'(');assert(a>=0,'missing '+name);
 let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}
 assert.equal(depth,0,name);return src.slice(a,p);
}
function harness(source,isNext,ready=true){
 const tiles=new Map(),overviewTiles=new Map(),requests=[],busy=new Set(),retry=new Map(),timers=new Map(),net=[],built=[],removed=[],facility=[],status=[];
 let now=0,timerSerial=0,bytesDelivered=0,refreshes=0,decodes=0,holdBuild=false;const gates=[];
 const schedule=(fn,ms=0)=>{const id=++timerSerial;timers.set(id,{fn,at:now+Math.max(0,Number(ms)||0)});return id;},clear=id=>timers.delete(id);
 async function settle(){for(let i=0;i<32;i++)await Promise.resolve();}
 async function advance(ms){let target=now+ms,guard=0;await settle();while(true){
  const due=[...timers].filter(([,v])=>v.at<=target).sort((a,b)=>a[1].at-b[1].at||a[0]-b[0])[0];
  if(!due)break;assert(++guard<10000);timers.delete(due[0]);now=due[1].at;due[1].fn();await settle();
 }now=target;await settle();}
 function fetch(url,options={}){
  const match=url.match(/tile\/(11|14)\/(-?\d+)\/(-?\d+)$/);assert(match,url);
  const k=match.slice(1).join('/'),r={url,k,at:now,signal:options.signal,aborted:false,header:null,body:null,done:false};assert(Object.hasOwn(raw,k),k);net.push(r);
  const promise=new Promise((resolve,reject)=>{r.header={resolve,reject};});
  const abort=()=>{r.aborted=true;r.done=true;const e=Object.assign(new Error('aborted'),{name:'AbortError'});if(r.body)r.body.reject(e);else r.header.reject(e);};
  if(r.signal){r.signal.addEventListener('abort',abort,{once:true});if(r.signal.aborted)abort();}
  return promise;
 }
 async function headers(r,statusCode=200){assert(!r.aborted&&!r.headerDone);r.headerDone=true;
  if(statusCode!==200)r.done=true;
  r.header.resolve({ok:statusCode===200,status:statusCode,json(){return new Promise((resolve,reject)=>{r.body={resolve,reject};});}});await settle();
 }
 async function body(r){assert(r.body&&!r.aborted&&!r.done);r.done=true;const data=raw[r.k];bytesDelivered+=Buffer.byteLength(data);r.body.resolve(JSON.parse(data));await settle();}
 async function complete(r){if(!r.headerDone)await headers(r);await body(r);}
 function build(t){const k=t.z+'/'+t.tx+'/'+t.ty;built.push({k,houses:t.buildings.length,roads:t.roads.length,sha:crypto.createHash('sha256').update(JSON.stringify([t.land,t.renderLand,t.buildings,t.roads,t.roadMask])).digest('hex')});t.meshes.push({b:k});}
 const ctx=vm.createContext({wcLocalWorld:true,wcNewCity:true,template:'/api/wc-new-city/tile/{z}/{x}/{y}',tiles,overviewTiles,requests,busy,retry,range:[-512,2560,-1024,4608],mapOpen:false,activated:true,car:null,yaw:0,spawn:[100,100],readyGeo:ready,loaded:0,mapDirty:false,soloButton:{disabled:!ready},onlineButton:{disabled:false},wcGeoSaveController:{refresh(){refreshes++;}},stat:s=>status.push(s),performance:{now:()=>now},setTimeout:schedule,clearTimeout:clear,fetch,AbortController,wcLocalBuild:build,wcLocalBuildAsync:async(t,cancelled)=>{if(holdBuild)await new Promise(resolve=>gates.push(resolve));if(cancelled())return false;build(t);return true;},wcLocalLoadAirport:t=>facility.push(t.z+'/'+t.tx+'/'+t.ty),wcFacilityCancelTile:t=>removed.push('cancel:'+t.tx+','+t.ty),wcFurnitureDisposeTile:t=>removed.push('dispose:'+t.tx+','+t.ty),gl:{deleteBuffer(b){removed.push('delete:'+b);}},bound:null,onDecode(){decodes++;}});
 const names=['tileXY','tileBounds','bbox','need','fetchTimeout','wcLocalTileDecode'];
 const section=source.slice(source.indexOf('function enqueue(tx,ty,z)'),source.indexOf('async function setup(){',source.indexOf('function enqueue(tx,ty,z)')));
 vm.runInContext('const key=(x,y,z)=>z+"/"+x+"/"+y;\n'+names.map(x=>pick(source,x)).join('\n')+'\n'+(dev?pick(source,'wcStreamPlan'):'')+'\n'+section+'\nconst originalDecode=wcLocalTileDecode;wcLocalTileDecode=(...a)=>{onDecode();return originalDecode(...a)};this.go=stream;this.enq=enqueue;this.run=pump;this.setWanted=typeof wcTileStreamWanted==="function"?wcTileStreamWanted:null;',ctx);
 const go=(x,z)=>ctx.go(x,z);
 const single=(tx,ty,z)=>{ctx.enq(tx,ty,z);if(isNext)ctx.setWanted(new Set([z+'/'+tx+'/'+ty]));ctx.run();};
 const pending=()=>net.filter(r=>!r.done&&!r.aborted);
 const requestsNow=()=>[...pending().map(r=>r.k),...requests.map(r=>r.k)];
 async function drain(){let guard=0;while(pending().length){assert(++guard<1000,'endless requests');await complete(pending()[0]);}await settle();assert.equal(busy.size,0);}
 const report=()=>({net:net.map(r=>({k:r.k,at:r.at,aborted:r.aborted})),built,removed,facility,status,bytesDelivered,decodes,refreshes,readyGeo:ctx.readyGeo,soloDisabled:ctx.soloButton.disabled,overview:[...overviewTiles.keys()].sort(),overviewHashes:[...overviewTiles].map(([k,t])=>[k,crypto.createHash('sha256').update(JSON.stringify([t.land,t.roads,t.buildings])).digest('hex')]).sort(),timers:timers.size,retry:[...retry.keys()]});
 return {go,single,settle,advance,headers,body,complete,drain,pending,requestsNow,report,tiles,overviewTiles,retry,ctx,holdBuild(v){holdBuild=v;},releaseBuild(){for(const f of gates.splice(0))f();}};
}
(async()=>{
 // Normal startup, stationary warm stream and overview are unchanged exactly.
 const cold=async(s,n)=>{const h=harness(s,n,false);h.go(100,100);const wanted=h.requestsNow();await h.drain();const ref=h.tiles.get('14/0/0');h.go(100,100);await h.drain();assert.strictEqual(h.tiles.get('14/0/0'),ref);return {wanted,...h.report()};};
 const coldOld=await cold(prev,false),coldNext=await cold(next,true);assert.deepEqual(coldOld,coldNext);assert(coldNext.readyGeo&&!coldNext.soloDisabled);assert.equal(coldNext.refreshes,1);assert.equal(coldNext.timers,0);
 console.log('PASS',dev?'dev plan':'prod plan','cold/warm startup, exact wanted/order/decoded hashes and overview; detail builds',coldNext.built.length,'overview',coldNext.overview.length);
 // Disjoint travel from core city to original airport. Two stale body
 // flights block the old scheduler; the revised one starts new detail
 // immediately without downloading or decoding/building abandoned tiles.
 const baseline=harness(next,true);baseline.go(1200,2600);const desired=baseline.requestsNow().filter(k=>k.startsWith('14/'));await baseline.drain();
 const travel=async(s,n)=>{const h=harness(s,n);h.go(100,100);const stale=[...h.pending()];assert.equal(stale.length,2);
  for(const r of stale)await h.headers(r);
  h.go(1200,2600);await h.settle();const starts=h.report().net.length;
  if(n){assert.equal(starts,4);assert(stale.every(r=>r.aborted));}
  else {assert.equal(starts,2);for(const r of stale)await h.body(r);}
  await h.drain();return {starts,...h.report()};
 };
 const A=await travel(prev,false),B=await travel(next,true),nonWanted=d=>d.built.filter(b=>!desired.includes(b.k));
 assert(nonWanted(A).length>=2);assert.equal(nonWanted(B).length,0);
 assert.deepEqual(B.built,baseline.report().built);assert.deepEqual(A.built.filter(b=>desired.includes(b.k)).sort((a,b)=>a.k.localeCompare(b.k)),B.built.slice().sort((a,b)=>a.k.localeCompare(b.k)));
 assert.deepEqual(A.overview,B.overview);assert.deepEqual(A.overviewHashes,B.overviewHashes);assert.equal(B.timers,0);assert.equal(B.retry.length,0);
 assert(A.bytesDelivered>B.bytesDelivered&&A.decodes>B.decodes);
 console.log('PASS stale detail travel',JSON.stringify({oldStartsBeforeBody:A.starts,newStartsBeforeBody:B.starts,oldBuilds:A.built.length,newBuilds:B.built.length,staleBuildsAvoided:nonWanted(A).length,oldDecodes:A.decodes,newDecodes:B.decodes,avoidedPayloadBytes:A.bytesDelivered-B.bytesDelivered,oldNetworkStarts:A.net.length,newNetworkStarts:B.net.length,desiredTiles:desired.length,overview:B.overview.length}));
 // A→B→A in one task: canceled A keys must be re-enqueued promptly
 // after abort settles, without the actual failure cooldown.
 const re=harness(next,true);re.go(100,100);const stale=[...re.pending()];re.go(1200,2600);re.go(100,100);await re.settle();assert(stale.every(r=>r.aborted));assert.equal(re.report().retry.length,0);
 await re.drain();assert.deepEqual(re.report().built.slice().sort((a,b)=>a.k.localeCompare(b.k)),coldNext.built.slice().sort((a,b)=>a.k.localeCompare(b.k)));assert.equal(re.report().timers,0);
 // Cancel a tile after its JSON decoded but before cooperative geometry completes.
 const inBuild=harness(next,true);inBuild.holdBuild(true);inBuild.go(100,100);
 const buildRequest=inBuild.pending()[0];await inBuild.complete(buildRequest);
 assert.equal(inBuild.tiles.size,0,'incomplete collider tile was published');
 inBuild.go(1200,2600);await inBuild.settle();inBuild.holdBuild(false);inBuild.releaseBuild();
 await inBuild.settle();assert(!inBuild.tiles.has(buildRequest.k),'canceled build published');
 await inBuild.drain();assert(inBuild.report().built.every(b=>b.k!==buildRequest.k));
 console.log('PASS cancellation during cooperative build: no partial publication or stale tile');
 // A resident desired mesh survives normal repeated stream calls; no extra
 // dispose/upload on warm path (cold scenario strict identity and logs above).
 // Overview flights must survive a moving player's detail-plan replacement.
 const over=harness(next,true);over.single(0,0,11);const o=over.pending()[0];await over.headers(o);over.go(1200,2600);await over.settle();assert(!o.aborted);await over.body(o);await over.drain();assert(over.report().overview.includes('11/0/0'));
 // A real transient HTTP error gets the original 12s cooldown; a live body
 // timeout 60s and header timeout 16s cannot permanently occupy a slot.
 const fail=harness(next,true);fail.single(0,0,14);await fail.headers(fail.pending()[0],503);assert(fail.retry.has('14/0/0'));fail.single(0,0,14);assert.equal(fail.report().net.length,1);await fail.advance(12000);fail.single(0,0,14);assert.equal(fail.report().net.length,2);
 const r=fail.pending()[0];await fail.headers(r);await fail.advance(59999);assert(!r.aborted);await fail.advance(1);assert(r.aborted&&fail.retry.has('14/0/0'));assert.equal(fail.report().timers,0);await fail.advance(12000);fail.single(0,0,14);const header=fail.pending()[0];await fail.advance(15999);assert(!header.aborted);await fail.advance(1);assert(header.aborted);await fail.advance(12000);fail.single(0,0,14);await fail.drain();assert.equal(fail.report().retry.length,0);assert.equal(fail.report().built.length,1);
 console.log('PASS rapid return no cooldown, overview survives travel, 16s header/60s body timeout and original 12s actual-error cooldown, subsequent recovery');
})().catch(e=>{console.error(e);process.exit(1)});
