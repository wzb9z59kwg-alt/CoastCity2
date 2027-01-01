// Use actual generated main/peace engine script (HTTP fixture), or raw JS
// module for a lightweight source-only check when no full checkout is available.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const file=process.argv[2]||__dirname+'/wc_geo_traffic.js',raw=fs.readFileSync(file,'utf8');let source=raw;
if(raw.includes('physics=function(dt){if(!activated')){const a=raw.indexOf('function wcGeoSidewalkRoute'),b=raw.indexOf('physics=function(dt){if(!activated',a);assert(a>=0&&b>a);source=raw.slice(a,b);assert(raw.includes("if(kind==='harbor'&&wcLocalNewCityActive())r.t.wcFacilityHarborReady=true;"));assert(raw.includes('geoY=q.wcSourceGround??heightAt(q.x,q.z)'));assert(raw.includes('wcAirportExteriorStep(q,dt,identity.pace)'));}
let newcity=true,blocked=false;
const sandbox={wcLocalWorld:true,wcLocalNewCityActive:()=>newcity,geoLife:new WeakMap(),wcAssetHash:(x,z,k)=>((Math.sin(x+z+k)*1234)%1+1)%1,wcLocalOnLand:()=>true,collides:()=>false,geoClear:()=>!blocked,wetAt:()=>false};
vm.createContext(sandbox);vm.runInContext(source+'\nthis.F={lifeFor,wcAirportExteriorStep,wcHarborWalkPose,WC_HARBOR_EXTERIOR_WALKS};',sandbox);const F=sandbox.F;
const tile=(tx,ty,ready,z=14)=>({z,tx,ty,bounds:[tx*512,ty*512,(tx+1)*512,(ty+1)*512],roads:[],grid:new Map(),wcFacilityHarborReady:ready});
const t=tile(0,-1,false),v=F.lifeFor(t);assert.equal(v.people.length,0);t.wcFacilityHarborReady=true;assert.strictEqual(F.lifeFor(t),v);assert(v.people.length>0);const n=v.people.length;assert.equal(F.lifeFor(t).people.length,n);
newcity=false;assert.equal(F.lifeFor(tile(1,0,true)).people.length,0);newcity=true;assert.equal(F.lifeFor(tile(1,0,true,11)).people.length,0);
const tiles=[t,tile(0,0,true),tile(1,-1,true),tile(1,0,true)],people=tiles.flatMap(t=>F.lifeFor(t).people);assert.equal(people.length,38);assert.equal(new Set(people.map(q=>q.wcHarborId)).size,38);assert.equal(new Set(people.map(q=>q.wcV2Seed)).size,38);assert(tiles.every(t=>F.lifeFor(t).traffic.length===0));
let turns=0,maxMove=0,maxYaw=0;for(const q of people){assert.equal(q.wcSourceGround,.33);const [tx,tz,p]=F.WC_HARBOR_EXTERIOR_WALKS[q.wcHarborId];assert(q.wcHarborWalk.p===p);let oldDir=q.wcHarborDir,ownTurns=0;
 for(let f=0;f<20000;f++){const x=q.x,z=q.z,a=q.a;assert(F.wcAirportExteriorStep(q,.03,1.3));const pos=F.wcHarborWalkPose(q.wcHarborWalk,q.wcHarborS,q.wcHarborDir);assert(Math.hypot(q.x-pos[0],q.z-pos[1])<1e-6);assert(q.wcHarborS>=0&&q.wcHarborS<=q.L);assert(q.x>=tx*512+.45&&q.x<=(tx+1)*512-.45&&q.z>=tz*512+.45&&q.z<=(tz+1)*512-.45);let move=Math.hypot(q.x-x,q.z-z),yaw=Math.abs(Math.atan2(Math.sin(q.a-a),Math.cos(q.a-a)));maxMove=Math.max(maxMove,move);maxYaw=Math.max(maxYaw,yaw);assert(move<=.05&&yaw<=.121);if(q.wcHarborDir!==oldDir){turns++;ownTurns++;oldDir=q.wcHarborDir;}}
 assert(ownTurns>=4);blocked=true;const x=q.x,z=q.z,S=q.wcHarborS;for(let i=0;i<100;i++)F.wcAirportExteriorStep(q,.03,1.3);assert.equal(q.x,x);assert.equal(q.z,z);assert.equal(q.wcHarborS,S);blocked=false;
}
assert(!F.wcAirportExteriorStep({wcSourceGround:0},.03,1.3));console.log('PASS 38 deterministic source-ready harbor pedestrians, 760000 runtime steps,',turns,'bounded turns, max step',maxMove,'max yaw',maxYaw, 'no path drift, no duplicate seam spawns, Classic/LOD guards');
