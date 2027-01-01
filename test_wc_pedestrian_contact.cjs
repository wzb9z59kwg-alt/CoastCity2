const fs=require('fs'),vm=require('vm'),assert=require('assert'),src=fs.readFileSync(process.argv[2],'utf8');
// Actual emitted functions and constants, not source fixture implementations.
const a=src.indexOf('const wcBodyRest='),b=src.indexOf('function wcDrawRagdoll',a);assert(a>=0&&b>a);const hullA=src.indexOf('const wcGeoCarHullMM='),hullB=src.indexOf('function wcGeoHullBox',hullA);assert(hullA>=0&&hullB>hullA);
const ctx=vm.createContext({console,Math,clock:0,car:null,player:{x:9999,z:9999},wcMoreSourceKey:c=>c.model,wcV2Emit(){},hp:100});vm.runInContext(src.slice(a,b)+'\n'+src.slice(hullA,hullB)+'\nthis.x={wcPedContact,wcPedContactDepth,wcCreateRagdoll,wcTickRagdoll,wcCanImpact,wcGeoPlayerHull,wcGeoCarHull};',ctx);
const {wcPedContact,wcPedContactDepth,wcCreateRagdoll,wcTickRagdoll,wcCanImpact,wcGeoPlayerHull,wcGeoCarHull}=ctx.x;
function make(p={}){return {x:0,z:0,a:0,hp:100,civilian:true,wcV2Seed:123,...p};}
function car(c={}){return {x:0,z:0,a:0,v:12,w:2,d:4.3,...c};}
// Sweep through candidate contact, reject movement with actual source hull.
let verified=0;
for(const model of Object.keys(wcGeoCarHull))for(const angle of [0,.83,Math.PI,4.9]){
 const C=car({model,a:angle}),radius=wcGeoPlayerHull(C,0,0,angle).reduce((m,[x,z])=>Math.max(m,x*Math.sin(angle)+z*Math.cos(angle)),0),p=make({x:Math.sin(angle)*(radius+.8),z:Math.cos(angle)*(radius+.8)}),next={x:Math.sin(angle)*1.5,z:Math.cos(angle)*1.5,a:angle};
 assert(wcPedContact(C,next,[p],C,wcGeoPlayerHull));assert.equal(C.v,0);assert(p.wcRagdoll);assert.equal(p.wcV2Seed,123);assert.equal(C.x,0);assert.equal(C.z,0);assert(!wcCanImpact(p));verified++;
}
// A corner miss, ordinary normal path, stopped slow car and overlap escape.
 let C=car(),p=make({x:2,z:1});assert(!wcPedContact(C,{x:0,z:.6,a:0},[p]));assert(!p.wcRagdoll);assert.equal(C.v,12);
 C=car({v:.3});p=make({x:0,z:2.7});assert(wcPedContact(C,{x:0,z:.3,a:0},[p]));assert(!p.wcRagdoll);assert.equal(C.v,0);
 C=car();p=make({x:0,z:2.28});assert(!wcPedContact(C,{x:0,z:-.35,a:0},[p]));assert(!p.wcRagdoll);
 C=car({v:-8});p=make({x:0,z:-2.7});assert(wcPedContact(C,{x:0,z:-.6,a:0},[p]));assert(p.wcRagdoll);assert(p.wcRagdoll.nodes[0].vz<0);
 // Active down body has a short bounded contact window; escape remains allowed.
 C=car();p=make({x:0,z:2.8});assert(wcPedContact(C,{x:0,z:.6,a:0},[p]));C.v=2;assert(wcPedContact(C,{x:0,z:.6,a:0},[p]));assert.equal(C.v,0);assert(!wcPedContact(C,{x:0,z:-.6,a:0},[p]));p.wcRagdoll.age=1.1;C.v=2;assert(!wcPedContact(C,{x:0,z:.6,a:0},[p]));
 // High-speed contact has larger bounded displacement than a slow one, same identity persists.
 function simulate(speed){const C=car({v:speed}),p=make({x:0,z:2.8});assert(wcPedContact(C,{x:0,z:.6,a:0},[p]));const origin=p.z,r=p.wcRagdoll;let max=0;
  for(let i=0;i<600;i++){ctx.clock+=1/60;wcTickRagdoll(p,1/60,()=>true);assert(p.wcRagdoll===r);assert(Number.isFinite(p.x+p.z));max=Math.max(max,p.z-origin);}
  assert(r.wcSettled);assert(r.nodes.every(q=>q.vx===0&&q.vy===0&&q.vz===0));const last=[p.x,p.z,r.age];for(let i=0;i<500;i++)wcTickRagdoll(p,1/60,()=>true);assert.deepEqual([p.x,p.z,r.age],last);assert.equal(p.wcV2Seed,123);return max;}
 const slow=simulate(2),fast=simulate(16);assert(slow>0&&fast>slow&&fast<40);
 // Active player can still recover; no permanent invisible obstacle from a down NPC.
 C=car();p=make({x:0,z:2.8});ctx.player=p;assert(wcPedContact(C,{x:0,z:.6,a:0},[]));for(let i=0;i<600&&p.wcRagdoll;i++)wcTickRagdoll(p,1/60,()=>true);assert(!p.wcRagdoll);
 // Verify actual integration sites plus the same modern identity renderer.
 assert(src.includes('if(wcPedContact(car,{x,z,a},[...people,...guards]))break;'));assert(src.includes('if(wcPedContact(car,{x,z,a},wcGeoPedestrians,car,wcGeoSourceCollisionActive(car)?wcGeoPlayerHull:null))break;'));assert(src.includes('wcNaturalStep(c,dt,wcNaturalRoadGraph,wcNaturalRoadGrid);continue;'));assert(src.includes('if(r.wcSettled)return true;'));assert(src.includes('wcNPCModel(p,wcHumanNearby(p))'));assert(src.includes('fall:phase'));assert(src.includes('wcCoast(c,dt,geoCarClear,ped,newCity?wcGeoPlayerHull:null)'));
 console.log('PASS actual emitted swept source hulls',verified,'reverse/corner/slow/escape; stable non-graphic down state, bounded speed-dependent displacement',slow.toFixed(3),fast.toFixed(3),'m, player recovery preserved');
