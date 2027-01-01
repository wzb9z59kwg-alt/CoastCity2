const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tile=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),a=raw.indexOf('function wcGeoSidewalkRoute'),b=raw.indexOf('physics=function(dt){if(!activated',a);assert(a>=0&&b>a);assert(raw.includes('poly(ground,[p],.025')&&raw.includes('geoY=q.wcSourceGround??heightAt(q.x,q.z)'));
let newcity=true,blocked=false;
function ring(x,z,p){let ok=false;for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[i],b=p[j];if((a[1]>z)!==(b[1]>z)&&x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])ok=!ok;}return ok;}
const dist=(x,z,a,b)=>{const dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz);};
const sandbox={wcLocalWorld:true,wcLocalNewCityActive:()=>newcity,geoLife:new WeakMap(),wcAssetHash:(x,z,k)=>((Math.sin(x+z+k)*1234)%1+1)%1,wcLocalOnLand:(t,x,z)=>t.land.some(p=>ring(x,z,p)),wcPointRing:ring,wcLocalRoadClearance:(t,x,z)=>Math.min(...t.roadMask.map(([a,b,w])=>dist(x,z,a,b)-w/2)),collides:()=>false,geoClear:()=>!blocked,wetAt:()=>false};
vm.createContext(sandbox);vm.runInContext(raw.slice(a,b)+'\nthis.F={lifeFor,wcTransferPlazaPeople,wcAirportExteriorStep,wcHarborWalkPose,WC_TRANSFER_PLAZA_WALKS};',sandbox);const F=sandbox.F;
const fresh=(ready=true,z=14)=>({...tile,z,roads:[],grid:new Map(),meshes:ready?[{}]:[]});
const t=fresh(false),v=F.lifeFor(t);assert.equal(v.people.length,0);t.meshes.push({});assert.equal(F.lifeFor(t).people.length,8);assert.strictEqual(F.lifeFor(t),v);assert.equal(F.lifeFor(t).people.length,8);
newcity=false;assert.equal(F.lifeFor(fresh()).people.length,0);newcity=true;assert.equal(F.lifeFor(fresh(true,11)).people.length,0);blocked=true;assert.equal(F.lifeFor(fresh()).people.length,0);blocked=false;
const p=v.people;assert.equal(new Set(p.map(q=>q.wcV2Seed)).size,8);let turns=0,steps=0;
for(const q of p){const row=F.WC_TRANSFER_PLAZA_WALKS[q.wcTransferPlazaId];assert.equal(q.wcSourceGround,.025);assert.equal(q.wcTransferPlazaSite,row[0]);let dir=q.wcHarborDir;
 for(let f=0;f<20000;f++){const x=q.x,z=q.z,A=q.a;assert(F.wcAirportExteriorStep(q,.03,1.3));const pos=F.wcHarborWalkPose(q.wcHarborWalk,q.wcHarborS,q.wcHarborDir);assert(Math.hypot(q.x-pos[0],q.z-pos[1])<1e-6);assert(ring(q.x,q.z,t.accessPlazas[row[0]==='airport'?0:1]));assert(Math.hypot(q.x-x,q.z-z)<=.05);assert(Math.abs(Math.atan2(Math.sin(q.a-A),Math.cos(q.a-A)))<=.121);if(dir!==q.wcHarborDir){turns++;dir=q.wcHarborDir;}steps++;}
 blocked=true;const x=q.x,z=q.z;for(let i=0;i<100;i++)F.wcAirportExteriorStep(q,.03,1.3);assert.equal(q.x,x);assert.equal(q.z,z);blocked=false;
}
console.log('PASS actual tile fixture 8 patrols',steps,'steps',turns,'bounded turns, no drift/duplicate, readiness, blocked stop, Classic/LOD guards');
