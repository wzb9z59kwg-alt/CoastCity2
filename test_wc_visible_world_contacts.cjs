const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(process.argv[2],'utf8'),tiles=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
function pick(n){let a=src.indexOf('function '+n+'(');assert(a>=0,n);let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}assert.equal(depth,0,n);return src.slice(a,p);}
const start=src.indexOf('const wcGeoCarHullMM='),end=src.indexOf('const oldPhysics=physics',start);assert(start>=0&&end>start);
const a=src.indexOf('physics=function(dt){if(!activated||roomAt)'),b=src.indexOf('releaseTick=function',a);assert(a>=0&&b>a);
const cx=vm.createContext({console,assert,tiles,Math,window:{}});
const setup=`let car=null,cars=[],player={x:0,z:0,a:0},clock=0,shot=0,physics=null,activated=true,roomAt=null,geoRide=null,flightHeight=0,flightTarget=0,geoFlight=false,input={x:0,y:1,fire:false},wcPad={sprint:false},keys=new Set(),wheelOpen=false,jump=0,jv=0,aim=false,yaw=0,walkPhase=0,TAU=Math.PI*2,wcNewCity=true,geoLastSafe=null,peers=new Map();const loaded=new Set(['fastback']);const wcLocalNewCityActive=()=>wcNewCity,wcMoreSourceKey=c=>c.wcSourceModel,wcAuthorNearReady=k=>loaded.has(k),wcAuthorReady=c=>loaded.has(c.wcSourceModel),geoFootprint=()=>true;const D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),boxHit=()=>false,wcGeoTick=()=>{},tickFX=()=>{},geoSwim=()=>false,geoDry=()=>false,wcPlayerImpact=()=>false,clampG=(v,a,b)=>Math.max(a,Math.min(v,b)),turn=(a,b)=>b,oldPhysics=()=>{},wcGeoEntryTick=()=>false;
const ts=new Map(),key=(x,z)=>Math.floor(x/512)+','+Math.floor(z/512),need=(x,z)=>ts.get(key(x,z)),within=(x,z)=>!!need(x,z);
`;
const fn=['bbox','inRing','inside','wcLocalTileDecode','wcLocalGridInsert','wcFacilityColliderGrid','wcGeoColliderPresent','wcGeoStaticPlayerCandidates','wcGeoStaticPlayerSeparation','wcGeoStaticPlayerPass','collides','geoClear','wcVehicleCollisionPresent'];
const code=setup+fn.map(pick).join('\n')+'\n'+src.slice(start,end)+'\n'+src.slice(a,b)+`
for(const r of tiles){const t=wcLocalTileDecode(r);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);wcFacilityColliderGrid(t);ts.set(t.tx+','+t.ty,t);}
const h=(x,z,a=0)=>({x,z,a,w:1.9,d:4.3,v:0,kind:0,wcSourceModel:'fastback'});
let samples=0,buildingBlocked=0,facilityBlocked=0,hiddenFacilityBlocked=0,liveFacilityBlocked=0,clear=0,road=null,walkSamples=0,walkBlocked=0;
for(const t of ts.values())for(const r of t.roads){const [A,B]=r.points,L=Math.hypot(B[0]-A[0],B[1]-A[1]);if(L<2||r.w<4)continue;const a=Math.atan2(B[0]-A[0],B[1]-A[1]);
 for(let s=.5;s<L;s+=2){const p=s/L,x=A[0]+(B[0]-A[0])*p,z=A[1]+(B[1]-A[1])*p;car=h(x,z,a);cars=[car];if(!wcGeoPlayerCarLoaded(car,x,z,a))continue;samples++;
 const all=wcGeoPlayerCarContacts(car,x,z,a),live=wcGeoPlayerCarContacts(car,x,z,a,true);if([...all.keys()].some(f=>!f.wcFacilityWall))buildingBlocked++;
 if([...all.keys()].some(f=>f.wcFacilityWall)){facilityBlocked++;if([...live.keys()].some(f=>f.wcFacilityWall))hiddenFacilityBlocked++;}
 if(!all.size){clear++;if(!road&&r.w>=7&&Math.abs(z%512)>30&&Math.abs(x%512)>30)road={x,z,a};}
 for(const side of [-1,1]){const xx=x+Math.cos(a)*side*(r.w/2+.75),zz=z-Math.sin(a)*side*(r.w/2+.75);if(!need(xx,zz))continue;walkSamples++;if(!geoClear(xx,zz))walkBlocked++;}
 }}
assert(road&&samples>2000&&clear>2000);assert.equal(hiddenFacilityBlocked,0);for(const t of ts.values())if(t.wcContactFacilityStatus)t.wcContactFacilityStatus.ready=true;
for(const t of ts.values())for(const r of t.roads){const [A,B]=r.points,L=Math.hypot(B[0]-A[0],B[1]-A[1]);if(L<2||r.w<4)continue;const a=Math.atan2(B[0]-A[0],B[1]-A[1]);for(let s=.5;s<L;s+=2){const p=s/L,x=A[0]+(B[0]-A[0])*p,z=A[1]+(B[1]-A[1])*p;car=h(x,z,a);if(!wcGeoPlayerCarLoaded(car,x,z,a))continue;if([...wcGeoPlayerCarContacts(car,x,z,a,true).keys()].some(f=>f.wcFacilityWall))liveFacilityBlocked++;}}
assert.equal(liveFacilityBlocked,facilityBlocked);
let duplicateLots=0;for(const t of [...ts.values()])for(const f of t.buildings)if(f.owned===false&&Number.isFinite(f.lotId)){const k=key(f.x,f.z),owner=ts.get(k);assert(owner&&wcGeoColliderPresent(f));ts.delete(k);assert(!wcGeoColliderPresent(f));assert(t.grid.size>0);ts.set(k,owner);assert(wcGeoColliderPresent(f));duplicateLots++;}assert(duplicateLots===58);
// Every actual facility ring remains in authoring/navigation, but player sees
// exactly the source readiness transition; no global collision disable.
let wallCount=0,wallLive=0;for(const t of ts.values())for(const f of new Set([...t.grid.values()].flat()))if(f.wcFacilityWall){wallCount++;assert(wcGeoColliderPresent(f));const status=f.wcContactFacilityStatus;status.ready=false;assert(!wcGeoColliderPresent(f));status.ready=true;wallLive++;}
assert(wallCount>20000&&wallCount===wallLive);
let sampledFacility=0;for(const t of ts.values()){const f=[...new Set([...t.grid.values()].flat())].find(f=>f.wcFacilityWall&&f.b[0]>t.bounds[0]+5&&f.b[2]<t.bounds[2]-5&&f.b[1]>t.bounds[1]+5&&f.b[3]<t.bounds[3]-5);if(!f)continue;const x=(f.b[0]+f.b[2])/2,z=(f.b[1]+f.b[3])/2;car=h(x,z,0);cars=[car];assert(wcGeoPlayerCarContacts(car,x,z,0).has(f));assert(wcGeoPlayerCarContacts(car,x,z,0,true).has(f));f.wcContactFacilityStatus.ready=false;assert(!wcGeoPlayerCarContacts(car,x,z,0,true).has(f));assert(wcGeoPlayerCarContacts(car,x,z,0).has(f));f.wcContactFacilityStatus.ready=true;sampledFacility++;}assert(sampledFacility>20);
// Actual emitted walking physics on an isolated loaded tile. One fixture
// collider is a narrow static prop ring, the other actual
// source vehicle footprint; movement output exercises the frame function.
const t={grid:new Map(),tx:0,ty:0};ts.set('0,0',t);const ring=[[24.15,27.8],[23.85,27.8],[23.85,28.2],[24.15,28.2]],f={base:0,b:bbox(ring),rings:[ring],wcTree:true,wcContactPlacement:{wcContactVisible:false}};wcLocalGridInsert(t,f);
const reset=(x,z,others=[])=>{car=null;cars=others;Object.assign(player,{x,z,a:0,walkSpeed:0});input={x:0,y:1,fire:false};};const walk=n=>{for(let i=0;i<n;i++)physics(1/30);};
reset(24,25);walk(30);assert(player.z>30.6);f.wcContactPlacement.wcContactVisible=true;reset(24,25);walk(30);assert(player.z<27.5);reset(24,28);walk(10);assert(player.z>28.5,'escape newly resident obstacle');
t.grid.clear();const parked=h(24,28,0);parked.wcSourceModel='not-loaded';reset(24,24,[parked]);walk(30);assert(player.z>29.6);parked.wcSourceModel='fastback';reset(24,24,[parked]);walk(30);assert(player.z<26);reset(24,28,[parked]);input.x=-1;input.y=0;walk(15);assert(player.x>25.4);
// Real source car hull remains blocked by visible mesh and can escape.
const wall={base:0,b:[23.7,30,24.3,30.6],rings:[[[23.7,30],[24.3,30],[24.3,30.6],[23.7,30.6]]],wcContactPlacement:{wcContactVisible:false}};wcLocalGridInsert(t,wall);car=h(24,28,0);cars=[car];assert(wcGeoPlayerCarClear(car,24,28.5,0));wall.wcContactPlacement.wcContactVisible=true;assert(!wcGeoPlayerCarClear(car,24,28.5,0));assert(wcGeoPlayerCarClear(car,24,27.8,0));
console.log(JSON.stringify({sourceRoadSamples:samples,sourceClearPoses:clear,visibleBuildingBlocked:buildingBlocked,loadedFacilityRoadContacts:facilityBlocked,pendingFacilityRoadContacts:hiddenFacilityBlocked,restoredFacilityRoadContacts:liveFacilityBlocked,sourceWalkingSideSamples:walkSamples,structuralSideBlocked:walkBlocked,crossTileBuildingReferences:duplicateLots,facilityWalls:wallCount,actualFacilityHullTransitions:sampledFacility,hiddenTreeAndParkedCarPass:true,visibleTreeAndParkedCarSolid:true,walkingOverlapEscape:true,playerVehicleMeshGate:true}));
`;
vm.runInContext(code,cx,{timeout:120000});
