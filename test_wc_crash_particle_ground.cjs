const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
// Regression on actual installed particle runtime and original Wurst City V14
// road heights. CPU simulation only, not a live GPU or collision test.
const assetRoot=process.env.WC_TEST_ASSETS||__dirname;
const roads=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(assetRoot,'wc_world_v14.json.gz')))).roads;
const bridges=roads.filter(r=>r[7]===1&&Math.min(r[2],r[5])>400&&Math.hypot(r[3]-r[0],r[4]-r[1])>1200);
assert(bridges.length>3,'actual elevated bridge geometry exists');
const flat=bridges.reduce((a,b)=>Math.max(a[2],a[5])>Math.max(b[2],b[5])?a:b);
const grade=bridges.reduce((a,b)=>Math.abs(a[2]-a[5])>Math.abs(b[2]-b[5])?a:b);
assert(Math.abs(grade[2]-grade[5])>30,'actual inclined bridge geometry exists');
const makeRoad=r=>{
 const [x,z,h,X,Z,H,w,kind]=r.map((v,i)=>i===7?v:v*.01),l=Math.hypot(X-x,Z-z),dx=X-x,dz=Z-z;
 return {a:[x,z],dx,dz,l:l*l,w,src:{heights:[h,H],bridge:kind===1,airport:kind===2}};
};
const heightSource=fs.readFileSync(path.join(assetRoot,'wc_local_world.js'),'utf8'),hs=heightSource.indexOf('function wcLocalHeight('),he=heightSource.indexOf('\n}',hs)+2;
assert(hs>=0&&he>hs,'actual terrain sampler');
let seed=123456;const math=Object.create(Math);math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
function run(source){
 let now=1000,lookups=0,geo=true,chosen=makeRoad(flat),tile={wcRoadMaskAt:()=>[chosen]},floorError=false;
 const fixture={Math:math,Float32Array,location:{search:'?world=newcity'},active:()=>true,roomAt:null,regionIndex:0,clock:0,quality:2,cars:[],actor:()=>null,D:()=>0,worldClock:()=>0,currentClimate:()=>({wet:0}),performance:{now:()=>now},wcGeoRules:{active:()=>geo,heightAt(x,z){lookups++;return floorError?null:ctx.terrain(tile,x,z);}}};
 const ctx=vm.createContext(fixture);
 vm.runInContext('const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15;'+heightSource.slice(hs,he)+'\nthis.terrain=wcLocalHeight;',ctx);
 const a=source.indexOf('// Wurst City fictional game collision/environment VFX.'),b=source.indexOf('function damageCar(c,speed,other=null){',a);
 if(a>=0&&b>a){
  const hook=source.match(/wcGeoRules=\{active:\(\)=>activated,swimming:geoSwim,heightAt:\(x,z\)=>need\(x,z\)\?heightAt\(x,z\):null\};/);assert(hook,'actual terrain adapter rejects unloaded tiles');
  const adapter={activated:true,geoSwim(){},need:()=>null,heightAt(){throw Error('unloaded tile must not be sampled');},wcGeoRules:null};vm.runInNewContext(hook[0],adapter);assert.equal(adapter.wcGeoRules.heightAt(1,2),null);adapter.need=()=>({});adapter.heightAt=()=>3.2;assert.equal(adapter.wcGeoRules.heightAt(1,2),3.2);
  source=source.slice(a,b);
 }
 vm.runInContext(source+'\nthis.rt=wcCrashRuntime;this.make=wcCrashCreate;this.dustCall=wcCrashDust;this.tick=wcCrashTick;this.impactCall=wcCrashImpact;',ctx);
 const rt=ctx.rt;
 const at=(r,t)=>({x:r.a[0]+r.dx*t,z:r.a[1]+r.dz*t});
 function approx(v,e,n){assert(Math.abs(v-e)<1e-6,n+': '+v+' vs '+e);}
 // Actual in-game caller supplies .2 ground-relative offset. On a high bridge
 // the old implementation starts every particle 12 m under the road.
 let p=at(chosen,.5),g=ctx.terrain(tile,p.x,p.z);assert(g>4);const highBridge=g;
 ctx.tick(now,0);seed=100;assert(ctx.dustCall(p.x,.2,p.z,8));assert.equal(rt.p.length,8);
 assert(rt.p.every(q=>q.y>=g+.2-1e-9&&q.y<=g+.35+1e-9&&q.g===g),'high bridge ground-relative dust spawn, no below-road teleport');
 seed=100;const dryFlat=ctx.make(math.random);dryFlat.dust(p.x,.2,p.z,8,0,0);
 for(let i=0;i<8;i++){const a=rt.p[i],b=dryFlat.p[i];approx(a.y-g,b.y,'world-space height offset only');for(const k of ['vx','vy','vz','life','size','alpha'])approx(a[k],b[k],k+' unchanged');}
 // Contact point on an authored sloping bridge: the car centre and front
 // have different available floor heights. Dust and spark floor must use front.
 chosen=makeRoad(grade);p=at(chosen,.45);g=ctx.terrain(tile,p.x,p.z);
 const car={...p,a:Math.atan2(chosen.dx,chosen.dz),d:4.3,w:2.1,damage:0};
 const contact={x:p.x+Math.sin(car.a)*car.d*.47,z:p.z+Math.cos(car.a)*car.d*.47},front=ctx.terrain(tile,contact.x,contact.z);
 assert(Math.abs(front-g)>.02,'source slope causes distinct contact floor');
 rt.reset();now+=1000;seed=222;assert(ctx.impactCall(car,20,null,0));assert(rt.p.every(q=>Math.abs(q.g-front)<1e-9),'contact samples actual bridge at its point');
 assert(rt.p.filter(q=>q.kind===1).every(q=>q.y>=front+.13-1e-9),'dust emits above sloping bridge');
 let sparks=rt.p.filter(q=>q.kind===2);assert(sparks.length>0);
 const initial=rt.p.length;lookups=0;
 // Make an existing spark travel along the real authored slope near surface.
 const q=sparks[0],dir=grade[5]>grade[2]?1:-1;Object.assign(q,{x:p.x,z:p.z,y:g+.04,g,vx:dir*chosen.dx/Math.sqrt(chosen.l)*6,vz:dir*chosen.dz/Math.sqrt(chosen.l)*6,vy:-2,age:0,life:2});
 rt.step(.1,0,0,120,fixture.wcGeoRules.heightAt);
 assert(lookups<=initial,'surface queries capped at once per particle per outer frame');
 const moved=ctx.terrain(tile,q.x,q.z);approx(q.g,moved,'moving spark tracks real slope');assert(q.y>=moved+.018-1e-8,'spark cannot end below the actual bridge surface');
 // Missing terrain samples retain last known plane instead of becoming NaN.
 const prior=q.g;floorError=true;rt.step(.05,0,0,120,fixture.wcGeoRules.heightAt);approx(q.g,prior,'preserve last known plane');assert(rt.p.every(q=>Number.isFinite(q.y)&&Number.isFinite(q.g)));floorError=false;
 // Real Classic path uses the same local (.2) height and no geographic queries.
 rt.reset();geo=false;lookups=0;assert(ctx.dustCall(2,.2,3,8));assert(rt.p.every(q=>q.y>=.2&&q.y<=.35&&q.g===0));assert.equal(lookups,0);
 fixture.roomAt={};ctx.roomAt=fixture.roomAt;assert(!ctx.dustCall(2,.2,3,8));assert.equal(rt.p.length,8);
 console.log('PASS actual elevated bridge '+highBridge.toFixed(2)+' m, contact grade '+(front-g).toFixed(3)+' m, original spawn distributions, once-per-particle max '+initial+' lookups, classic zero queries, indoor guard');
}
for(const p of process.argv.slice(2)){console.log(path.basename(p));run(fs.readFileSync(p,'utf8'));}
assert(process.argv.length>=3,'provide source or actual generated mode engine script');
