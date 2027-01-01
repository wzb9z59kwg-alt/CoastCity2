// Exact footprint probe coordinates and early exits from actual generated
// geoCarClear. Uses original core/bridge/source lane routes and deterministic
// collision-oracle answers; no device FPS measurement.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict');
const patch=["function geoCarClear(c,x,z,a){for(let side of [-1,0,1])for(let f of [-1,0,1]){const xx=x+Math.cos(a)*side*c.w*.48+Math.sin(a)*f*c.d*.48,zz=z-Math.sin(a)*side*c.w*.48+Math.cos(a)*f*c.d*.48;if(!geoClear(xx,zz))return false;}return true;}","function geoCarClear(c,x,z,a){const C=Math.cos(a),S=Math.sin(a);for(let side of [-1,0,1])for(let f of [-1,0,1]){const xx=x+C*side*c.w*.48+S*f*c.d*.48,zz=z-S*side*c.w*.48+C*f*c.d*.48;if(!geoClear(xx,zz))return false;}return true;}"];
const source=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):cp.execFileSync('python',['-B','-c',"import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');m=[s for s in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',server.HTML,re.S) if b'class Mesh{' in s];sys.stdout.buffer.write(m[0] if m else server._IV_MAIN_MODULE)"],{maxBuffer:24*1024*1024}).toString();
const start=source.indexOf('function geoCarClear(c,x,z,a){'),end=source.indexOf('const oldPhysics=physics',start);assert(start>=0&&end>start,'actual installed function missing');const current=source.slice(start,end).trim();assert(current.includes(patch[1].slice('function geoCarClear(c,x,z,a){'.length,-1)),'legacy/AI probe body changed');
const actual=JSON.parse(cp.execFileSync('python',['-B','-c',`import json
from wc_new_city_tiles import world
from wc_expansion_landmarks import AIR_PATH,HARBOR_PATH,rounded_path,subdivide
w=world()
print(json.dumps(w.segments))
`],{maxBuffer:16*1024*1024}).toString());
function sourcePoints(name){
 const a=source.match(new RegExp('const '+name+'=(\\[[\\s\\S]*?\\]);'));assert(a,name);
 return JSON.parse(a[1]);
}
const ap=sourcePoints('WC_AIRPORT_TRAFFIC_POINTS'),hp=sourcePoints('WC_HARBOR_TRAFFIC_POINTS');
assert.equal(ap.length,109);assert.equal(hp.length,53);
const routes=actual.map(([a,b,w,kind])=>({a,b,w,source:false}));for(const points of [ap,hp])for(let i=1;i<points.length;i++)routes.push({a:points[i-1],b:points[i],w:5.2,source:true});
function harness(code){
 const calls={sin:0,cos:0,checks:0};let points=[],block=0;
 const M=Object.create(Math);M.sin=a=>{calls.sin++;return Math.sin(a)};M.cos=a=>{calls.cos++;return Math.cos(a)};
 const c=vm.createContext({Math:M,wcGeoSourceCollisionActive:()=>false,geoClear:(x,z)=>{points.push([x,z]);calls.checks++;return !block||points.length<block;}});
 vm.runInContext(code+'\nthis.run=geoCarClear;',c);
 return {calls,run(car,x,z,a,stop){points=[];block=stop;const ok=c.run(car,x,z,a);return {ok,points};}};
}
const old=harness(patch[0]),next=harness(current);
let cases=0,probes=0,blockedCases=0;
function check(car,x,z,a,stop){
 const A=old.run(car,x,z,a,stop),B=next.run(car,x,z,a,stop);
 assert.equal(A.ok,B.ok);assert.equal(A.points.length,B.points.length);
 for(let i=0;i<A.points.length;i++){assert(Object.is(A.points[i][0],B.points[i][0]),'X probe bit changed');assert(Object.is(A.points[i][1],B.points[i][1]),'Z probe bit changed');}
 assert.equal(A.points.length,stop||9);assert.equal(A.ok,!stop);
 cases++;probes+=A.points.length;if(stop)blockedCases++;
}
const bodies=[{w:2.1,d:4.3},{w:2.30,d:4.36}];
for(const r of routes){
 const dx=r.b[0]-r.a[0],dz=r.b[1]-r.a[1];if(Math.hypot(dx,dz)<.001)continue;
 for(const direction of [1,-1]){
  const a=Math.atan2(dx,dz)+(direction<0?Math.PI:0),off=r.source?0:Math.min(1.7,r.w*.23);
  for(const progress of [.05,.5,.95]){
   const k=direction>0?progress:1-progress,x=r.a[0]+dx*k+Math.cos(a)*off,z=r.a[1]+dz*k-Math.sin(a)*off;
   for(const body of bodies)for(let stop=0;stop<=9;stop++)check(body,x,z,a,stop);
  }
 }
}
// Include valid asymmetric bodies and exact signed-zero/axis boundary cases.
for(const x of [0,-0,1e-14,-1e-14,2400.123456])for(const z of [0,-0,-431.234567])for(const a of [0,-0,Math.PI/2,Math.PI,-Math.PI,1e-14])for(let stop=0;stop<=9;stop++)check({w:1.75,d:4.93},x,z,a,stop);
assert.equal(old.calls.checks,probes);assert.deepEqual(next.calls.checks,old.calls.checks);
assert.equal(old.calls.sin,probes*2);assert.equal(old.calls.cos,probes*2);
assert.equal(next.calls.sin,cases);assert.equal(next.calls.cos,cases);
console.log('PASS bit-exact geoCarClear points/result/order/early exits',JSON.stringify({roadSegments:routes.length,sourceAirport:ap.length-1,sourceHarbor:hp.length-1,cases,blockedCases,probes,old:old.calls,next:next.calls}));
