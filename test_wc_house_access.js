const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2]||'assembled-access-main.html','utf8');
const mesh=html.slice(html.indexOf('class Mesh{'),html.indexOf('let bound=null;const white=',html.indexOf('class Mesh{')));
let boundBuffer,uploads=0,last;
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer:()=>({}),bindBuffer:(_,b)=>{boundBuffer=b},bufferData:(_,v)=>{boundBuffer.data=v;last=v;uploads++}};
const ctx=vm.createContext({console,Math,Float32Array,Uint8Array,DataView,TextDecoder,Map,Set,gl,quality:2,white:[1,1,1],unit:[1,1,1],bound:null,draw(){},fetch:async()=>({ok:true,arrayBuffer:async()=>{const v=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));return v.buffer.slice(v.byteOffset,v.byteOffset+v.byteLength);}})});
vm.runInContext('const PI=Math.PI,TAU=2*PI,sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)},clamp=(v,l,h)=>Math.max(l,Math.min(h,v)),mix=(a,b,t)=>a+(b-a)*t;\n'+fs.readFileSync('wc_original_assets.js','utf8')+'\n'+fs.readFileSync('wc_house_access.js','utf8')+'\n'+fs.readFileSync('wc_landscape.js','utf8')+'\n'+mesh,ctx);
function rect(x,z,w,d,a=0,reverse=false){let r=[[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]].map(([X,Z])=>[x+Math.cos(a)*X+Math.sin(a)*Z,z-Math.sin(a)*X+Math.cos(a)*Z]);if(reverse)r.reverse();return {rings:[r],base:0,h:11,b:[Math.min(...r.map(p=>p[0])),Math.min(...r.map(p=>p[1])),Math.max(...r.map(p=>p[0])),Math.max(...r.map(p=>p[1]))]}}
const road=(x,z,a)=>({points:[[x-30*Math.cos(a),z+30*Math.sin(a)],[x+30*Math.cos(a),z-30*Math.sin(a)]],w:6});
(async()=>{
 assert(await ctx.wcOriginalLoad());
 let fixed=0,side=0,services=0;
 for(const m of ctx.wcOriginalPack.meta.filter(q=>q.kind==='house')){
  const result=ctx.wcOriginalMesh(m);const buffer=result.b.data;
  assert.equal(buffer.length/10,result.n);assert(buffer.every(Number.isFinite));
  for(let i=0;i<m.count*10;i+=10)assert(Math.hypot(buffer[i+3],buffer[i+4],buffer[i+5])>.90);
  fixed++;const windows=ctx.wcHouseSideMesh(m).v.length,service=ctx.wcHouseServiceMesh(m).v.length;if(windows)side++;if(service)services++;assert.equal(result.n,m.count+(windows+service)/10);
 }
 assert.equal(fixed,27);assert.equal(side,24);assert.equal(services,27);console.log('PASS',fixed,'original house meshes with normals,',side,'with new windows on both formerly blank sides');
 for(const a of [0,.45,Math.PI/2,Math.PI,-Math.PI/2,-1.05])for(const winding of [false,true]){
  const f=rect(0,0,12,8,a,winding),roads=ctx.wcRoadSegments([road(Math.sin(a)*10,Math.cos(a)*10,a)]),near=ctx.wcSpatialBuildings([f],o=>o.b),e=ctx.wcGeoAccess(f,near,roads,()=>false);
  assert(e);assert(Math.cos(e.a-a)>.99);assert(!ctx.wcPointRing(e.p.x,e.p.z,f.rings[0]));assert(ctx.wcHouseLot(f,roads,[f],e));assert(ctx.wcHouseLot(f,roads,[f],e).a===e.a);
 }
 let f=rect(0,0,10,10),block=rect(0,8,10,6),roads=ctx.wcRoadSegments([road(0,12,0),road(12,0,Math.PI/2)]);
 let e=ctx.wcGeoAccess(f,ctx.wcSpatialBuildings([f,block],o=>o.b),roads,()=>false);assert(e);assert(Math.cos(e.a)<.1);console.log('PASS 12 rotated/reversed frontage cases, blocked front and fitted lot');
 const hit=(x,z,r,o)=>Math.abs(x-o.x)<o.w/2+r&&Math.abs(z-o.z)<o.d/2+r,late=[];for(let i=0;i<30;i++)late.push({x:i*15,z:0,w:8,d:8,h:6,cc37Suburb:true});const extra=[],chunks=[];
 let stat=ctx.wcAttachLateHomes(late,extra,late,chunks,[road(0,12,0)],()=>true,hit);assert.equal(stat.entrances,30);assert.equal(stat.blocked,0);assert(extra.every(o=>o.door&&!late.some(q=>q!==o&&hit(o.door.x,o.door.z,.3,q))));console.log('PASS 30 previously inaccessible late buildings receive real doors');
 for(let i=0;i<12;i++){
  const room=ctx.wcDetailedHome(i),obs=room.obs;assert(room.m.n>1000);assert(obs.length>20);
  // Walk on a 0.25m grid, checking real furniture/wall collision rectangles and the unchanged room limits.
  const safe=(x,z)=>Math.abs(x)<7.6&&z>-6.7&&z<6.7&&!obs.some(o=>Math.hypot(Math.max(0,Math.abs(x-o.x)-o.w/2),Math.max(0,Math.abs(z-o.z)-o.d/2))<.3);
  assert(safe(0,-5.4));const seen=new Set(),queue=[[0,-21]];while(queue.length){const [x,z]=queue.pop(),k=x+','+z;if(seen.has(k)||!safe(x/4,z/4))continue;seen.add(k);for(const [dx,dz] of [[0,1],[0,-1],[1,0],[-1,0]])queue.push([x+dx,z+dz]);}
  for(const [x,z] of [[-3,-3],[3,-3],[-3,2.6],[3,2.6],[0,-6]])assert([...seen].some(k=>{const [X,Z]=k.split(',').map(Number);return Math.hypot(X/4-x,Z/4-z)<.65}), 'unreachable '+i+' '+x+','+z);
 }
 console.log('PASS 12 complete interior variants: spawn, both front rooms, both back rooms and exit reachable');
})().catch(err=>{console.error(err);process.exit(1)});
// The game's forward axis is +Z, so a driver looking forward has +X to their left.
{
 const seatCalls=[],rayCalls=[],c={x:0,z:0,a:0,kind:0,mode:'traffic'};
 const cx=vm.createContext({console,Math,window:{wcV3DrawDriver:(...args)=>seatCalls.push(args)},car:null,white:[1,1,1],draw:()=>{throw Error('Legacy occupant');},carLightPoint:(c,x,z)=>({x:c.x+Math.cos(c.a)*x+Math.sin(c.a)*z,z:c.z-Math.sin(c.a)*x+Math.cos(c.a)*z}),cc97Ray:(...args)=>{rayCalls.push(args);return {t:1}}});
 vm.runInContext(fs.readFileSync('wc_vehicle_physics.js','utf8')+'\nthis.driverTest={wcDrawCarOccupant,wcDriverRay};',cx);
 cx.driverTest.wcDrawCarOccupant(c);cx.driverTest.wcDrawCarOccupant({...c,kind:1,a:Math.PI});cx.driverTest.wcDriverRay(c,[0,1,3],[0,0,-1],10);
 assert.equal(seatCalls[0][1],.4);assert.equal(seatCalls[0][2],.38);assert(Math.abs(seatCalls[1][1]+.4)<1e-8);assert.equal(seatCalls[1][2],.69);assert(rayCalls[0][3][0]>0);console.log('PASS: driver, steering-side targeting and raised seating for sedan/SUV');
}
