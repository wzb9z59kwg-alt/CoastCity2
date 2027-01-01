const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/wc_local_world.js','utf8');
const start=source.indexOf('function wcLocalStreetNight(day,hour){'),end=source.indexOf('// CC0 Poly Haven modular_street_seating',start);
assert(start>=0&&end>start,'actual geographic street-light functions must exist');
const code=source.slice(start,end);
assert(source.includes('headY:y+(referenceLamp?3.26445*1.25:5.52)'),'source and legacy street head heights');
assert(source.includes('headY:3.34,ground:0,side:0'),'park head height');
assert(source.includes('headY:y+3.324,ground:y'),'facility head height');
const state={scans:0,draws:[],uniforms:{},blend:0,mesh:0};
const gl={BLEND:1,SRC_ALPHA:2,ONE:3,ONE_MINUS_SRC_ALPHA:4,
 uniform4fv(k,v){state.uniforms[k]=Array.from(v)},uniform1f(k,v){state.uniforms[k]=v},
 enable(){state.blend++},disable(){},blendFunc(){},depthMask(){}};
class Mesh{
 floor(a,b,c,d,e,color,tag){assert.equal(tag,30.2)}
 upload(){state.mesh++;return {}}
}
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const smoothstepReal=(a,b,v)=>{const x=clamp((v-a)/(b-a),0,1);return x*x*(3-2*x)};
const make=(x,headX,h,y=0,z=0)=>({x,z,y,headX,headZ:z,headY:y+h,ground:y,side:0});
const cityH=3.26445*1.25,parkH=3.34,legacyH=5.52,facilityH=3.324;
const lamps=[1,2,3,4,5,6].map(x=>make(x,x,cityH,.12));
lamps.push(make(9,7.1,legacyH,.20),make(7.9,7.9,cityH,.12));
lamps.push(make(8.5,8.5,cityH,.12),make(9.5,9.5,parkH,0),make(10.2,11.3,legacyH,.30),make(12.4,12.4,facilityH,.06));
for(let i=0;i<32;i++)lamps.push(make(13.5+i*1.02,13.5+i*1.02,cityH,.12));
const duplicate={...lamps[2]};
let rows=[{wcLamps:[...lamps.slice(0,20)]},{wcLamps:[duplicate,...lamps.slice(20)]}];
const context={gl,Mesh,white:[1,1,1],nightPoolMesh:null,U:{'wcLamp[0]':'lamp',wcStreetNight:'night'},ivBindSceneLights:{u:'scene'},smoothstepReal,
 tiles:{values(){state.scans++;return rows}},
 draw(mesh,x,y,z,a,tint,scale){state.draws.push({x,y,z,scale:Array.from(scale)})}};
vm.createContext(context);vm.runInContext(code,context);
const clear=()=>{state.scans=0;state.draws=[];state.uniforms={};state.blend=0};
const run=(p={x:0,z:0},day=.36,hour=18.5)=>{clear();context.wcLocalBindStreetLights(p,day,hour);context.wcLocalNightPools(p,day,hour)};
const key=(x,z)=>x.toFixed(2)+','+z.toFixed(2);
const active=()=>Array.from({length:8},(_,i)=>state.uniforms.lamp.slice(i*4,i*4+4)).filter(a=>a[3]>.0001);
const directKeys=()=>active().map(a=>key(a[0],a[2])),poolKeys=()=>state.draws.map(a=>key(a.x,a.z));
const expectedRows=(p)=>{
 const seen=new Set(),out=[];
 for(const a of rows.flatMap(t=>t.wcLamps).sort((a,b)=>Math.hypot(a.headX-p.x,a.headZ-p.z)-Math.hypot(b.headX-p.x,b.headZ-p.z))){
  const k=key(a.headX,a.headZ);if(seen.has(k))continue;seen.add(k);out.push(a);
 }
 return out;
};
run();
const expected=expectedRows({x:0,z:0});
assert.equal(state.scans,1,'near and far share one frame collection, not two scans');
assert.equal(active().length,8);assert.equal(state.draws.length,14,'unchanged draw bound');
assert.equal(new Set([...directKeys(),...poolKeys()]).size,22,'unique lamps across both representations');
assert.deepEqual(directKeys(),expected.slice(0,8).map(a=>key(a.headX,a.headZ)));
assert.deepEqual(poolKeys(),expected.slice(8,22).map(a=>key(a.headX,a.headZ)));
assert(Math.abs(state.uniforms.night-.5)<1e-8);
assert(active().every(a=>Math.abs(a[3]-.5)<1e-7),'direct hours unchanged');
for(const row of state.draws){
 const a=expected.find(v=>key(v.headX,v.headZ)===key(row.x,row.z));
 const radius=Math.max(.65,Math.min(4.8,(a.headY-a.y)*Math.sqrt(1-.77*.77)/.77));
 assert(Math.abs(radius-row.scale[0])<1e-8&&row.scale[0]===row.scale[2],'pool radius uses actual source head height');
 assert.equal(row.y,a.y-.008,'no surface placement regression');
}
assert(state.draws.some(x=>Math.abs(x.scale[0]-parkH*Math.sqrt(1-.77*.77)/.77)<1e-8),'park cone tested');
assert(state.draws.some(x=>Math.abs(x.scale[0]-legacyH*Math.sqrt(1-.77*.77)/.77)<1e-8),'legacy arm lamp cone tested');
assert(state.draws.some(x=>Math.abs(x.scale[0]-cityH*Math.sqrt(1-.77*.77)/.77)<1e-8),'source city cone tested');
assert(state.draws.some(x=>Math.abs(x.scale[0]-facilityH*Math.sqrt(1-.77*.77)/.77)<1e-8),'facility cone tested');
assert.equal(state.mesh,1,'reuse existing pool mesh');
run({x:0,z:0},.22,12);assert.equal(state.scans,0);assert.equal(state.draws.length,0);assert.equal(state.blend,0);assert(state.uniforms.lamp.every(x=>x===0));assert.equal(state.uniforms.night,0);
run({x:0,z:0},.62,2);assert.equal(state.scans,1);assert.equal(state.draws.length,14);assert(active().every(a=>a[3]===1));assert.equal(state.uniforms.night,1);assert.equal(state.mesh,1);
clear();context.wcLocalBindStreetLights({x:0,z:0},.2,2);context.wcLocalNightPools({x:3,z:0},.2,2);assert.equal(state.scans,2,'stale actor position triggers fresh selection');
rows=[{wcLamps:lamps.slice(0,4)}];run();assert.equal(state.scans,1);assert.equal(state.draws.length,0);assert.equal(state.blend,0,'no empty GL state work');
clear();rows=[{wcLamps:lamps}];context.wcLocalNightPools({x:0,z:0},.2,2);assert.equal(state.scans,1,'consumed frame cannot be reused after tiles change');assert.equal(state.draws.length,14);
console.log('PASS actual one-scan street light split: 8 direct + 14 unique pools, head order, four real source/park/legacy/facility radii, hour gates, stale-frame and empty-GL guards.');
