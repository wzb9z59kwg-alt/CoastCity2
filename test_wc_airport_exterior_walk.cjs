const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/wc_geo_traffic.js','utf8');
let newcity=true,sourceLand=true,blocked=false;
const sandbox={wcLocalWorld:true,wcLocalNewCityActive:()=>newcity,geoLife:new WeakMap(),wcAssetHash:(x,z,k)=>((Math.sin(x+z+k)*1234)%1+1)%1,wcLocalOnLand:()=>sourceLand,collides:()=>false,geoClear:()=>!blocked,wetAt:()=>false};
vm.createContext(sandbox);vm.runInContext(src+'\nthis.test={lifeFor,wcAirportExteriorStep,WC_AIRPORT_EXTERIOR_WALKS};',sandbox);const {lifeFor,wcAirportExteriorStep,WC_AIRPORT_EXTERIOR_WALKS:routes}=sandbox.test;
const tile=(ty,ready,z=14)=>({z,tx:2,ty,bounds:[1024,ty*512,1536,(ty+1)*512],roads:[],grid:new Map(),wcFacilityGrassReady:ready});
const old=tile(2,false);assert.equal(lifeFor(old).people.length,0);old.wcFacilityGrassReady=true;
const first=lifeFor(old),second=lifeFor(tile(3,true));assert(first.people.length>0&&second.people.length>0);const N=first.people.length;assert.equal(lifeFor(old).people.length,N);
newcity=false;assert.equal(lifeFor(tile(2,true)).people.length,0);newcity=true;assert.equal(lifeFor(tile(2,true,11)).people.length,0);
sourceLand=false;assert.equal(lifeFor(tile(2,true)).people.length,0);sourceLand=true;
let people=[...first.people,...second.people];assert(people.length>=20&&people.length<=32);assert.equal(new Set(people.map(q=>q.wcV2Seed)).size,people.length);assert.equal(first.traffic.length+second.traffic.length,0);
for(const q of people){assert.equal(q.wcSourceGround,.27);assert(routes.some(([x,a,b])=>q.a0[0]===x&&q.b0[0]===x&&q.a0[1]>=a&&q.b0[1]<=b));let turns=0,prev=q.wcSourceDir;
 for(let t=0;t<20000;t++){assert(wcAirportExteriorStep(q,.03,1.3));assert.equal(q.x,q.a0[0]);assert(q.z>=q.a0[1]-.000001&&q.z<=q.b0[1]+.000001);if(q.wcSourceDir!==prev){turns++;prev=q.wcSourceDir;}}
 assert(turns>=3);blocked=true;let p=q.z;for(let i=0;i<100;i++)wcAirportExteriorStep(q,.03,1.3);assert.equal(q.z,p);blocked=false;
}
assert(!wcAirportExteriorStep({wcSourceGround:0},.03,1.3));console.log('PASS',people.length,'deterministic source-ready NPCs, 600 seconds each, certified straight walks, bounded turns, no road drift, Classic/LOD guards');
