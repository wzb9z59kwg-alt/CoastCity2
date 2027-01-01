// Actual emitted player car hulls and Classic recovery/launch handlers.
// Real source New City roads/building/facility rings; fixture legacy blockers
// model an unrelated map at same coordinates. No browser/GPU or FPS claim.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(process.argv[2],'utf8'),tiles=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),legacy=process.argv[4]&&fs.existsSync(process.argv[4])?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):[];
const patched=src.includes('function wcClassicRecoveryContacts(');
function pick(n){let a=src.indexOf(n==='clearCar'?'function clearCar(c,x,z,a,impact=false)':'function '+n+'(');assert(a>=0,n);let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}assert.equal(depth,0,n);return src.slice(a,p);}
const start=src.indexOf('const wcGeoCarHullMM='),end=src.indexOf('const oldPhysics=physics',start);assert(start>=0&&end>start);
const recovery=src.slice(src.indexOf('cc101Recover=function(c,dt,th){'),src.indexOf('const cc102Crash=cc84Crash;'));
const crash=src.slice(src.indexOf('const cc102Crash=cc84Crash;'),src.indexOf('const cc102Water=cc93WaterStep;'));
const setup=`let car=null,cars=[],blocks=[],geo=true,clock=1,race=null,mpPassenger=false,cc101Recover=null,launches=[];const loaded=new Set(['fastback','grandtourer']);const window={wcV3GeoActive:()=>geo};const wcLocalNewCityActive=()=>geo,wcMoreSourceKey=c=>c.wcSourceModel,wcAuthorNearReady=k=>loaded.has(k),wcAuthorReady=c=>loaded.has(c.wcSourceModel),geoFootprint=()=>true;
const D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),dot=(a,b)=>a.reduce((s,n,i)=>s+n*b[i],0),cc93Land=()=>true,localProps=()=>[],ccSignals=()=>({placed:[]}),cc36Nearby=(list,x,z,r)=>list,release=()=>{},cc84Launch=(c,v,y,spin)=>launches.push({c,v,y,spin}),geoClear=()=>true,boxHit=()=>false,ccSignalCrash=()=>{},damageCar=()=>{},ccSignalHit=()=>true,propHits=()=>[],hitStreetProps=()=>true;
const ts=new Map(),key=(x,z)=>Math.floor(x/512)+','+Math.floor(z/512),need=(x,z)=>ts.get(key(x,z)),within=(x,z)=>!!need(x,z);
`;
const cx=vm.createContext({console,Math,assert,tiles,legacy,patched});
const helpers=['bbox','wcLocalTileDecode','wcLocalGridInsert','wcFacilityColliderGrid','wcGeoBoxOverlap','cc101Depth','cc102Retreat','cc101Blocks','cc101PropShape','cc102Bounds','cc102Score','overlaps','cc84Crash','clearCar'];
const code=setup+helpers.filter(n=>n!=='wcGeoBoxOverlap').map(pick).join('\n')+'\n'+(patched?pick('wcVehicleCollisionPresent')+'\n'+pick('wcClassicRecoveryContacts'):'')+ '\n'+src.slice(start,end)+'\nlet cc101Retreat=cc102Retreat;\n'+recovery+'\n'+crash+`\nfor(const r of tiles){const t=wcLocalTileDecode(r);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);wcFacilityColliderGrid(t);ts.set(t.tx+','+t.ty,t);}
const h=(x,z,a=0)=>({x,z,a,w:1.9,d:4.3,v:0,kind:0,wcSourceModel:'fastback'});
let samples=0,clear=0,legacyOverlaps=0,legacyJumps=0,maxDisplacement=0,realWallHits=0,road=null;
// Use actual road centreline poses where the full authored source hull is clear.
for(const t of ts.values())for(const r of t.roads){const [A,B]=r.points,L=Math.hypot(B[0]-A[0],B[1]-A[1]);if(L<8||r.w<7)continue;const a=Math.atan2(B[0]-A[0],B[1]-A[1]);for(const f of [.25,.5,.75]){const x=A[0]+(B[0]-A[0])*f,z=A[1]+(B[1]-A[1])*f;car=h(x,z,a);cars=[car];samples++;if(!wcGeoPlayerCarLoaded(car,x,z,a)||wcGeoPlayerCarContacts(car,x,z,a).size)continue;clear++;if(!road)road={x,z,a};
 // In the deployed application old Classic blocks coexist with New City.
 // If actual generated legacy blocks were available, compare their real geometry.
 const old=legacy.filter(o=>Number.isFinite(o.x+o.z)&&Math.abs(o.x-x)<(o.w||0)/2+4&&Math.abs(o.z-z)<(o.d||0)/2+4&&cc101Depth(car,o)>0);if(!old.length)continue;legacyOverlaps++;blocks=old;const before={...car};for(let k=0;k<8;k++)cc101Recover(car,.05,1);const d=D(car,before);if(d>.001)legacyJumps++;maxDisplacement=Math.max(maxDisplacement,d);}}
assert(samples>100&&clear>100&&road);for(const t of ts.values())for(const f of t.buildings.slice(0,5)){car=h(f.x,f.z,f.a);cars=[car];if(wcGeoPlayerCarContacts(car,car.x,car.z,car.a).size)realWallHits++;}assert(realWallHits>0);
// Reproducible cross-map block at a verified clear real road pose, even when
// Classic source extraction is unavailable. Actual geographic hull stays clear.
car=h(road.x,road.z,road.a);cars=[car];blocks=[{x:road.x+.4,z:road.z,a:0,w:.8,d:2,h:5}];const initial={...car};for(let k=0;k<8;k++)cc101Recover(car,.05,1);const phantomMove=D(car,initial);if(patched)assert.equal(phantomMove,0);else assert(phantomMove>.1);
// Actual source vehicle hull contacts: unready source is invisible, loaded
// source is solid, and retreat remains available.
car=h(road.x,road.z,0);let other=h(car.x,car.z+3.9,0);other.wcSourceModel='not-loaded';cars=[car,other];const invisible=wcGeoPlayerVehicleContact(car,car.x,car.z+.2,0)===other;if(patched)assert(!invisible);else assert(invisible);other.wcSourceModel='fastback';assert(wcGeoPlayerVehicleContact(car,car.x,car.z+.2,0)===other);assert.equal(wcGeoPlayerVehicleContact(car,car.x,car.z-.4,0),null);
// Classic automatic depenetration cannot jump a car several metres.
geo=false;car=h(road.x,road.z,0);cars=[car];blocks=[{x:car.x+.4,z:car.z,a:0,w:.8,d:2,h:5}];let stepMax=0,previousDepth=cc101Depth(car,blocks[0]);for(let k=0;k<40;k++){const before={...car};cc101Recover(car,.05,1);stepMax=Math.max(stepMax,D(car,before));const depth=cc101Depth(car,blocks[0]);if(patched)assert(depth<=previousDepth+1e-6);previousDepth=depth;}if(patched)assert(stepMax<=.050001);
// Original Classic arcade crash launch: matching speeds must never generate
// artificial backwards velocity; significant impact still takes old path.
blocks=[];car=h(road.x,road.z,0);other=h(car.x,car.z+4.0,0);cars=[car,other];car.v=12;other.v=11;launches=[];const gentle=cc84Crash(car,car.x,car.z+.2,0);if(patched){assert(!gentle);assert(car.v>=0);assert.equal(launches.length,0);}else{assert(gentle);assert(car.v<0);}
// Real Classic clearCar dampens the other car before the stunt response.
// A same-frame stored contact speed must retain the pre-damping relative value.
car.v=25;other.v=24;car.wcContactImpact=null;launches=[];assert.equal(clearCar(car,car.x,car.z+.2,0,true),false);assert(Math.abs(other.v-24*.55)<1e-6);if(patched)assert.equal(car.wcContactImpact.relative,1);const fastCoMove=cc84Crash(car,car.x,car.z+.2,0);if(patched)assert(!fastCoMove);else assert(fastCoMove);
car.wcContactImpact=null;car.v=12;other.v=0;launches=[];assert(cc84Crash(car,car.x,car.z+.2,0));assert(car.v<0&&launches.length>0);
console.log(JSON.stringify({patched,sourceRoadSamples:samples,sourceClearPoses:clear,actualBuildingWallContacts:realWallHits,actualClassicBlocks:legacy.length,legacyOverlapPoses:legacyOverlaps,legacyRecoveryJumps:legacyJumps,legacyMaxDisplacement:maxDisplacement,fixturePhantomMove:phantomMove,invisibleCarBlocked:invisible,classicRecoveryMaxStep:stepMax,gentleLaunch:gentle,highImpactPreserved:true}));`;
vm.runInContext(code,cx,{timeout:120000});
