/* Exact Classic startup/traffic signal spatial acceleration. Source placement,
 * road thresholds, input, visuals and all source assets remain unchanged. */
function wcStartupPointIndex(rows=[],cell=16){
 const grid=new Map();
 function add(p){if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return;const k=Math.floor(p.x/cell)+','+Math.floor(p.z/cell);let a=grid.get(k);if(!a)grid.set(k,a=[]);a.push(p);}
 for(const p of rows)add(p);
 function near(q,r){if(!q||!Number.isFinite(q.x)||!Number.isFinite(q.z)||!Number.isFinite(r)||r<=0)return false;const x0=Math.floor((q.x-r)/cell),x1=Math.floor((q.x+r)/cell),z0=Math.floor((q.z-r)/cell),z1=Math.floor((q.z+r)/cell);
  for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++)for(const p of grid.get(x+','+z)||[]){if(Math.hypot(p.x-q.x,p.z-q.z)<r)return true;}return false;
 }
 return {add,near};
}
var wcStartupHouseRoadCache,wcStartupEntranceCache;
function wcStartupHouseRoadSegments(roads){
 // Only the Classic building emitter uses this cache. It calls after road
 // construction; append invalidates, and dynamic tile roads never use it.
 if(!Array.isArray(roads))return wcRoadSegments(roads);
 wcStartupHouseRoadCache||(wcStartupHouseRoadCache=new WeakMap());
 const old=wcStartupHouseRoadCache.get(roads);if(old&&old.length===roads.length)return old.segments;
 const segments=wcRoadSegments(roads);wcStartupHouseRoadCache.set(roads,{length:roads.length,segments});return segments;
}
function wcStartupEntrance(width){wcStartupEntranceCache||(wcStartupEntranceCache=new Map());let model=wcStartupEntranceCache.get(width);if(model)return model;model=wcFacadeDoor(width);if(wcStartupEntranceCache.size<256)wcStartupEntranceCache.set(width,model);return model;}
// A traffic signal is accepted only when the nearest historical centerline
// distance is within 5.98..7.42 m (legacy fixed 5.5m half-width + .48..1.92m).
// Every segment whose expanded AABB covers a queried grid cell is included.
// The exact original segment-distance formula still decides acceptance.
function wcSignalRoadIndex(roads){
 const cell=24,pad=7.42+1e-6,grid=new Map(),overflow=[];let segments=0,valid=true;
 for(const road of roads){const pts=road.pts||[];for(let i=1;i<pts.length;i++){
  const a=pts[i-1],b=pts[i],dx=b.x-a.x,dz=b.z-a.z,den=dx*dx+dz*dz||1;
  if(![a.x,a.z,b.x,b.z,dx,dz,den].every(Number.isFinite)){valid=false;continue;}
  const row={x:a.x,z:a.z,dx,dz,den};segments++;
  const x0=Math.floor((Math.min(a.x,b.x)-pad)/cell),x1=Math.floor((Math.max(a.x,b.x)+pad)/cell),z0=Math.floor((Math.min(a.z,b.z)-pad)/cell),z1=Math.floor((Math.max(a.z,b.z)+pad)/cell);
  if((x1-x0+1)*(z1-z0+1)>256){overflow.push(row);continue;}
  for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++){const k=x+','+z;let v=grid.get(k);if(!v)grid.set(k,v=[]);v.push(row);}
 }}
 return {grid,overflow,cell,segments,valid,queries:0,tested:0};
}
function ccSignalRoadDistance(x,z,roads,index=null){
 let best=Infinity;
 if(index?.valid&&Number.isFinite(x)&&Number.isFinite(z)){
  index.queries++;const rows=index.grid.get(Math.floor(x/index.cell)+','+Math.floor(z/index.cell))||[];
  // A finite result outside the band and Infinity both reject placement.
  const scan=list=>{for(const r of list){index.tested++;const t=Math.max(0,Math.min(1,((x-r.x)*r.dx+(z-r.z)*r.dz)/r.den));best=Math.min(best,Math.hypot(x-r.x-t*r.dx,z-r.z-t*r.dz)-5.5);}};
  scan(rows);scan(index.overflow);return best;
 }
 for(const road of roads){const pts=road.pts;for(let i=1;i<pts.length;i++){
  const a=pts[i-1],b=pts[i],dx=b.x-a.x,dz=b.z-a.z;
  const t=Math.max(0,Math.min(1,((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz||1)));
  best=Math.min(best,Math.hypot(x-a.x-t*dx,z-a.z-t*dz)-5.5);
 }}
 return best;
}
function ccSignalFind(e,sample,roads,blocked,placed,roadIndex=null,placedIndex=null){
 for(const back of [6.5,8,9,10.5,12,14,16,19,23]) {
  if(e.L<back+3)continue;
  for(const lane of [6.7,7.15,-6.7,-7.15]){
   const q=sample(e,e.L-back,lane);
   if(q.x<=-359||q.x>=171||Math.abs(q.z)>=359)continue;
   const d=ccSignalRoadDistance(q.x,q.z,roads,roadIndex);
   if(d<.48||d>1.92||blocked(q)||(placedIndex?placedIndex.near(q,1.2):placed.some(p=>Math.hypot(p.x-q.x,p.z-q.z)<1.2)))continue;
   return q;
  }
 }
 return null;
}
function ccSignals(){
 if(regionWorld.ccSignals)return regionWorld.ccSignals;
 const started=performance.now(),map=new Map(),placed=[],roadIndex=wcSignalRoadIndex(roads),placedIndex=wcStartupPointIndex(),propIndex=wcStartupPointIndex(regionWorld.streetProps.filter(b=>!b.moving)),nearBlocks=wcSpatialBuildings(blocks,wcRectBounds);
 for(const n of nodes){if(n.links.length<3)continue;for(const out of n.links){
  const e=edges[out.id^1];if(!e)continue;
  const q=ccSignalFind(e,sample,roads,q=>nearBlocks(q.x,q.z,.42).some(b=>boxHit(q.x,q.z,.42,b))||propIndex.near(q,.65),placed,roadIndex,placedIndex);
  if(!q)continue;
  const pole={...q,node:n,edge:e,w:.38,d:.38,brokenAt:null,fallA:q.a};map.set(e.id,pole);placed.push(pole);placedIndex.add(pole);
 }}
 // Diagnostics report actual queries, not a fabricated speedup or FPS.
 if(typeof window!=='undefined')window.wcSignalBuildStats={ms:performance.now()-started,segments:roadIndex.segments,queries:roadIndex.queries,tested:roadIndex.tested,poles:placed.length};
 return regionWorld.ccSignals={map,placed};
}
