// Actual generated traffic functions and source map/bridge routes, exact
// per-frame car states. Building/facility wall collision grid for core city;
// source lane certification tests use their existing permissive map oracle
// with real oriented car overlap. No GPU or measured device FPS claim.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const patch=[["function wcNaturalRank(opts,c,q){const salt=(c.wcNaturalTurns||0)*13+(c.wcNaturalSeed||0)*97,random=v=>{const a=Math.sin(v.r.a[0]*12.9898+v.r.a[1]*78.233+v.d*8.373+salt)*43758.5453;return a-Math.floor(a);},turnChoice=Math.sin(salt*2.83+q.a[0]*.317+q.b[1]*.139);opts.sort((a,b)=>{const score=v=>Math.abs(v.angle)*(turnChoice>.45?.20:1.55)+v.gap*2+random(v)*(turnChoice>.45?1.80:.32);return score(a)-score(b)||a.key.localeCompare(b.key)||a.d-b.d;});return opts;}\n","function wcNaturalRank(opts,c,q){\n if(opts.length<2)return opts;\n const salt=(c.wcNaturalTurns||0)*13+(c.wcNaturalSeed||0)*97,random=v=>{const a=Math.sin(v.r.a[0]*12.9898+v.r.a[1]*78.233+v.d*8.373+salt)*43758.5453;return a-Math.floor(a);},turnChoice=Math.sin(salt*2.83+q.a[0]*.317+q.b[1]*.139);\n // The deterministic score depends on the route and car state, not sort\n // position. Keep the original stable comparator and in-place result.\n const score=v=>Math.abs(v.angle)*(turnChoice>.45?.20:1.55)+v.gap*2+random(v)*(turnChoice>.45?1.80:.32);\n if(opts.length===2)return opts.sort((a,b)=>score(a)-score(b)||a.key.localeCompare(b.key)||a.d-b.d);\n const ranked=opts.map(v=>({v,score:score(v)}));\n ranked.sort((a,b)=>a.score-b.score||a.v.key.localeCompare(b.v.key)||a.v.d-b.v.d);\n for(let i=0;i<opts.length;i++)opts[i]=ranked[i].v;\n return opts;\n}\n"],[" for(const o of near){const dx=o.x-c.x,dz=o.z-c.z,front=fx*dx+fz*dz,side=Math.abs(fz*dx-fx*dz),along=Math.cos(c.a-(o.a||0)),otherV=Math.max(0,o.v||0),gap=front-(d+(o.d||4.3))*.5;\n  if(front<=0||front>32)continue;\n  if(side<((c.w||1.9)+(o.w||1.9))*.52+.32&&(along>-.35||otherV<.2)){"," for(const o of near){const dx=o.x-c.x,dz=o.z-c.z,front=fx*dx+fz*dz;\n  if(front<=0||front>32)continue;\n  const side=Math.abs(fz*dx-fx*dz),lane=side<((c.w||1.9)+(o.w||1.9))*.52+.32;\n  // Neither lane following nor crossing priority can use a car outside\n  // both unchanged lateral/front envelopes. Avoid its orientation trig.\n  if(!lane&&!(side<12&&front<16))continue;\n  const along=Math.cos(c.a-(o.a||0)),otherV=Math.max(0,o.v||0);\n  if(lane&&(along>-.35||otherV<.2)){\n   const gap=front-(d+(o.d||4.3))*.5;"],["function wcNaturalStep(c,dt,graph,grid){","// Prior pose overlap only matters once the proposed pose exceeds the\n// existing minimum contact threshold. Keep the same oriented contact test.\nfunction wcNaturalContactWorsens(c,o,prev){\n if(!(Math.abs(c.x-o.x)<7&&Math.abs(c.z-o.z)<7))return false;\n const overlap=wcTrafficOverlap(c,o);\n if(!(overlap>.015))return false;\n return overlap>Math.max(.015,wcTrafficOverlap({...c,x:prev.x,z:prev.z,a:prev.a},o)+.0001);\n}\nfunction wcNaturalStep(c,dt,graph,grid){"],["near.some(o=>Math.abs(c.x-o.x)<7&&Math.abs(c.z-o.z)<7&&wcTrafficOverlap(c,o)>Math.max(.015,wcTrafficOverlap({...c,x:prev.x,z:prev.z,a:prev.a},o)+.0001))","near.some(o=>wcNaturalContactWorsens(c,o,prev))"]];
const raw=fs.readFileSync(process.argv[2]||'generated_main.mjs','utf8');
let previous=raw;for(const [a,b] of patch){assert.equal(previous.split(b).length,2,b.slice(0,100));previous=previous.replace(b,a);}
const map=JSON.parse(cp.execFileSync('python',['-B','-c',`import json
from wc_new_city_tiles import world
from wc_expansion_landmarks import AIR_PATH,HARBOR_PATH,rounded_path,subdivide
w=world()
def bridge(path,width):
 c=rounded_path(path);out=[]
 for i,(a,b) in enumerate(zip(c,c[1:])):out+=subdivide(a,b,width,0 if i<1 else 1)
 assert all(r in w.segments for r in out)
 return out
print(json.dumps({'meta':w.meta(),'tiles':[w.tile(14,x,z) for x in range(-1,4) for z in range(-1,4)],'airportBridge':bridge(AIR_PATH,10),'harborBridge':bridge(HARBOR_PATH,8)}))
`],{maxBuffer:24*1024*1024}));
assert.equal(map.airportBridge.length,108);assert.equal(map.harborBridge.length,43);
function pick(src,name){
 const a=src.indexOf('function '+name+'(');assert(a>=0,'missing '+name);
 let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}
 assert.equal(depth,0,name);return src.slice(a,p);
}
function makeHarness(source,kind){
 const count={rank:{calls:0,sin:0,cos:0,hypot:0},desired:{calls:0,sin:0,cos:0,hypot:0},overlap:{calls:0,sin:0,cos:0,hypot:0},other:{calls:0,sin:0,cos:0,hypot:0}};
 let phase='other',blocked=false;
 const M=Object.create(Math);for(const k of ['sin','cos','hypot'])M[k]=(...a)=>{count[phase][k]++;return Math[k](...a);};
 const colors=[[.2,.3,.4],[.9,.9,.9],[.1,.1,.1],[.5,.1,.2]],makeCar=(x,z,a)=>({x,z,a,w:2.1,d:4.3,v:0,kind:0,t:colors[0],mode:'park'});
 const ctx=vm.createContext({Math:M,console,wcLocalWorld:true,wcLocalNewCityActive:()=>true,wcLocalMetadata:map.meta,range:[-512,2560,-1024,4608],geoLife:new WeakMap(),colors,makeCar,D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),clock:0,tiles:new Map(),overviewTiles:new Map(),wcLocalReserved:()=>false,blocked:()=>blocked,kind,enter(name){const old=phase;phase=name;count[name].calls++;return old;},exit(old){phase=old;},fixture:JSON.parse(JSON.stringify(map.tiles))});
 const names=['wcAssetHash','wcRoadDistance','wcLocalRoadSegments','wcLocalRoadMaskIndex','wcLocalRoadClearance','wcLocalJunctionIndex','wcLocalGridInsert','wcFacilityColliderGrid','wcLocalTileDecode','bbox','tileXY','tileBounds','need','inRing','inside','wcLocalHarborZone','wcLocalOnLand','wcLocalHeight','collides','geoClear','geoCarClear','wetAt'];
 const a=source.indexOf('function wcGeoSidewalkRoute'),b=source.indexOf('function wcGeoTick(dt,p)',a);assert(a>=0&&b>a);
 const terrainHelpers=source.includes('const wcLocalLandIndex=')?source.slice(source.indexOf('const wcLocalLandIndex='),source.indexOf('function wcLocalOnLand(')):'';
 vm.runInContext(names.map(n=>pick(source,n)).join('\n')+'\n'+terrainHelpers+'\n'+source.slice(a,b)+`
 const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15,key=(x,y,z)=>z+'/'+x+'/'+y,within=(x,z)=>x>=range[0]&&x<=range[1]&&z>=range[2]&&z<=range[3],heightAt=(x,z)=>wcLocalHeight(need(x,z),x,z);
 // Core uses actual road masks/junctions, building and facility walls. Only
 // the pedestrian spawn routine is skipped (traffic selection is independent).
 wcGeoSidewalkRoute=()=>null;
 for(const r of fixture){const t=wcLocalTileDecode(r);t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));t.wcRoadAt=t.wcRoadMaskAt;t.wcJunctionNodes=wcLocalJunctionIndex(t);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);wcFacilityColliderGrid(t);tiles.set(key(t.tx,t.ty,14),t);}
 // As in the original airport/harbor certified source-lane tests, those
 // routes use a deterministic permissive environment oracle. Actual SAT body
 // overlap and route planner are unmodified. The core uses real collision grid.
 const coreClear=geoCarClear,coreWet=wetAt;
 if(!kind.startsWith('core')){geoCarClear=()=>!blocked();wetAt=()=>false;wcLocalOnLand=()=>true;collides=()=>false;geoClear=()=>true;}
 else geoCarClear=(...a)=>!blocked()&&coreClear(...a);
 function wrap(fn,name){return (...a)=>{const prev=enter(name);try{return fn(...a);}finally{exit(prev);}};}
 wcNaturalRank=wrap(wcNaturalRank,'rank');wcNaturalDesired=wrap(wcNaturalDesired,'desired');wcTrafficOverlap=wrap(wcTrafficOverlap,'overlap');
 this.F={lifeFor,wcNaturalGraph,wcNaturalGrid,wcNaturalStep,wcTrafficOverlap,wcNaturalLane,wcNaturalPlan,wcNaturalOptions,wcNaturalRank,wcNaturalDesired,wcNaturalRoadId,contact:typeof wcNaturalContactWorsens==='function'?wcNaturalContactWorsens:(c,o,p)=>Math.abs(c.x-o.x)<7&&Math.abs(c.z-o.z)<7&&wcTrafficOverlap(c,o)>Math.max(.015,wcTrafficOverlap({...c,x:p.x,z:p.z,a:p.a},o)+.0001)};
 `,ctx);
 const F=ctx.F;
 function routeRows(rows){return rows.map(([a,b,w,kind])=>({a:a.slice(0,2),b:b.slice(0,2),L:Math.hypot(b[0]-a[0],b[1]-a[1]),dir:Math.atan2(b[0]-a[0],b[1]-a[1]),w,bridge:kind===1,airport:false}));}
 const carOn=(r,at,seed,w=2.3,d=4.36)=>{const c={...makeCar(0,0,0),w,d,geoTraffic:true,mode:'traffic',v:5,wcRoute:r,wcDir:1,wcS:at,wcNaturalSeed:seed};[c.x,c.z,c.a]=F.wcNaturalLane(r,1,at);return c;};
 let graph,cars=[],sourceRoutes=[],population=0;
 if(kind.startsWith('core')){
   const groups=[];for(const x of [-1,0])for(const z of [-1,0]){
    const v=F.lifeFor(ctx.tiles.get('14/'+x+'/'+z));groups.push(v.routeSegments);cars.push(...v.traffic);
   }
   graph=F.wcNaturalGraph(groups);population=cars.length;assert(population>=100,'real core population too small '+population);
   // Match the current high-quality active traffic radius around downtown,
   // plus the separate full-tile stress pass. No population limit changed.
   if(kind==='coreActive')cars=cars.filter(c=>Math.hypot(c.x,c.z)<=240);
 }else{
   const airport=kind==='airport',tiles=airport?[[2,1],[2,2]]:[[0,-1],[1,-1]];
   const groups=[];for(const [x,z] of tiles){
    // Separate actual source-ready per-tile routes, as in production
    // certificate fixtures; ordinary bridge segments supplied separately.
    const t={z:14,tx:x,ty:z,bounds:[x*512,z*512,(x+1)*512,(z+1)*512],roads:[],grid:new Map(),wcFacilityGrassReady:airport,wcFacilityHarborReady:!airport};
    const v=F.lifeFor(t);groups.push(v.routeSegments);population+=v.traffic.length;
   }
   sourceRoutes=groups.flat().sort((a,b)=>a.sourceId-b.sourceId);assert.equal(sourceRoutes.length,airport?108:52);
   const bridge=routeRows(airport?map.airportBridge:map.harborBridge);
   graph=F.wcNaturalGraph([bridge,...groups]);
   const selected=airport?sourceRoutes.slice(23,35):sourceRoutes.filter(r=>r.a[0]<r.b[0]&&r.a[0]>=408&&r.b[0]<=665&&r.L>=8).slice(0,12);
   assert(selected.length>=10);
   cars=selected.map((r,i)=>carOn(r,r.L*(airport?.3:.35),i/12));
 }
 for(const v of Object.values(count))for(const k of Object.keys(v))v[k]=0;
 let traveled=0,stops=0,frames=0;const turned=new Set(),exited=new Set();
 const initial=JSON.stringify(cars);
 function step(f,dt){
  ctx.clock=f*dt;
  const grid=F.wcNaturalGrid(cars);
  blocked=kind.startsWith('core')&&f>=100&&f<104; // deterministic shared obstruction
  for(let i=0;i<cars.length;i++){
   const c=cars[i];if(!kind.startsWith('core')&&i===cars.length-1&&f>300&&f<500){c.v=0;continue;}
   const x=c.x,z=c.z;
   F.wcNaturalStep(c,dt,graph,grid);
   traveled+=Math.hypot(c.x-x,c.z-z);if(c.v<.05)stops++;
   if(!kind.startsWith('core')){if(c.wcRoute.sourceTraffic&&(kind==='airport'?c.z>1240:c.x>677))turned.add(i);if(!c.wcRoute.sourceTraffic&&c.wcDir<0)exited.add(i);}
  }
  frames++;
  return JSON.stringify(cars);
 }
 return {F,graph,cars,initial,population,routeCount:graph.total,step,stats:()=>({count,traveled,stops,frames,turned:turned.size,exited:exited.size})};
}
function edges(A,B){
 const car={x:0,z:0,a:0,v:5,w:2.1,d:4.3};
 for(const front of [-1,0,.001,15.999,16,31.999,32,32.001])for(const side of [0,2.503999999,2.504,2.50400001,11.999,12,12.001])for(const angle of [0,Math.PI/2,Math.PI,-Math.PI/2])for(const v of [0,.19,.2,7]){
  const o={x:side,z:front,a:angle,v,w:2.1,d:4.3};
  assert(Object.is(A.wcNaturalDesired(car,[o],11),B.wcNaturalDesired(car,[o],11)),'desired boundary');
 }
 for(const x of [0,1.98,1.985,1.986,6.99,7,7.01])for(const z of [-7,-4.29,0,4.29,7])for(const a of [0,.01,Math.PI/2]){
  const q={x,z,a,w:2,d:4.3};
  assert.equal(A.contact(car,q,{x:.01,z:-.05,a:.01}),B.contact(car,q,{x:.01,z:-.05,a:.01}),'contact boundary');
 }
 const route={a:[1,2],b:[3,4]},opts=[0,1,2,3].map(tag=>({r:route,d:1,key:'same',angle:.4,gap:.1,tag}));
 const opts2=JSON.parse(JSON.stringify(opts));assert.strictEqual(A.wcNaturalRank(opts,{},route),opts);assert.strictEqual(B.wcNaturalRank(opts2,{},route),opts2);
 assert.deepEqual(opts.map(x=>x.tag),[0,1,2,3]);assert.deepEqual(opts2.map(x=>x.tag),[0,1,2,3]);
}
for(const kind of (process.argv[3]?process.argv[3].split(','):['core','coreActive','airport','harbor'])){
 const a=makeHarness(previous,kind),b=makeHarness(raw,kind);assert.equal(a.initial,b.initial);assert.equal(a.population,b.population);assert.equal(a.routeCount,b.routeCount);
 const frames=kind.startsWith('core')?480:6500,dt=.05,hash=crypto.createHash('sha256');
 // Compare every full car object after every traffic update, not merely
 // endpoints or rounded coordinates. Source route topology and all plans
 // (including preview, lengths, control points and steering) are included.
 for(let f=0;f<frames;f++){const A=a.step(f,dt),B=b.step(f,dt);assert.equal(B,A,kind+' trajectory divergence frame '+f);hash.update(A);}
 const A=a.stats(),B=b.stats();assert.equal(A.traveled,B.traveled);assert.equal(A.stops,B.stops);assert(A.traveled>0);assert.equal(A.turned,B.turned);assert.equal(A.exited,B.exited);
 assert(B.count.desired.cos<A.count.desired.cos&&B.count.overlap.calls<A.count.overlap.calls&&B.count.rank.sin<=A.count.rank.sin,'hot path counters not reduced');
 if(!kind.startsWith('core'))assert(A.turned>=10&&A.exited>=10,'source ring traversal/bridge return insufficient');
 console.log('PASS exact',kind,JSON.stringify({population:a.population,simulated:a.cars.length,routes:a.routeCount,frames,carSteps:A.count.desired.calls,nominalCarFrames:frames*a.cars.length,turned:A.turned,exited:A.exited,trajectorySHA256:hash.digest('hex'),distance:A.traveled,stops:A.stops,old:A.count,next:B.count}));
 if(kind==='core')edges(a.F,b.F);
}
