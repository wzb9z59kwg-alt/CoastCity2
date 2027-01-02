const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');assert(geo.some(n=>n.type==='FunctionDeclaration'&&n.id?.name==='wcTrafficOverlap'),'traffic contact must be defined in the same geographic scope as wcGeoTick');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly','wcGeoColliderPresent'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){const walkTriangles=[];for(let i=0;i<this.v.length;i+=30){if(Math.abs(this.v[i+9]-9.65)<.001&&Math.min(this.v[i+1],this.v[i+11],this.v[i+21])>.11)walkTriangles.push([0,10,20].map(j=>[this.v[i+j],this.v[i+j+2]]));}return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[],walkTriangles}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};const local=src.slice(src.indexOf('// The large hand-drawn V14 world'),src.indexOf('async function elevation('));assert(local.includes('wcContactPlacement'));vm.runInContext(local+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[22,1.7,0])',c),2,'near wall despite distant centroid');
assert(Math.abs(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:Math.PI/2},[0,1.7,22])',c)-2)<1e-8,'rotated facade distance');
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[0,1.7,0])',c),0,'inside footprint');
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}


// Run exact emitted generator twice from the same existing-furniture grid:
// no hidden random state, and both resulting link identities must agree.
vm.runInContext(`const originalRestPockets=wcLocalStreetRestPockets;wcLocalStreetRestPockets=function*(t,p,near){
 const priorGrid=new Map([...t.grid].map(([k,v])=>[k,v.slice()])),priorOriginal=[...(p.wcOriginal||[])];
 const first=yield* originalRestPockets(t,p,near),after=JSON.stringify(first);
 t.grid=new Map([...priorGrid].map(([k,v])=>[k,v.slice()]));p.wcOriginal=priorOriginal.slice();
 const second=yield* originalRestPockets(t,p,near);
 if(JSON.stringify(second)!==after)throw new Error('non-deterministic source placements');
 return second;
};`,c);
const zlib=require('node:zlib'),pack=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz')),L=pack.readUInt32LE(0),assets=JSON.parse(pack.subarray(4,4+L));
for(const name of ['modular_street_seating_bench','modular_street_seating_bench_far','modular_street_seating_bench_tiny','metal_trash_can_bin','metal_trash_can_far','metal_trash_can_ultra']){
 const m=assets.find(a=>a.name===name);assert(m&&m.source.includes('CC0')&&m.count>0,name);
}
const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),results=[];
for(const raw of raws){c.raw=raw;let result;for(let i=0;i<100;i++)try{
 const t=vm.runInContext('(()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})()',c,{timeout:60000});c.t=t;
 result=vm.runInContext(`(()=>{
  const all=[...new Set([...t.grid.values()].flat())],out=t.wcStreetRestPockets,src=t.wcTreeOriginal,walks=t.meshes.flatMap(m=>m.walkTriangles||[]),walkGrid=new Map();
  for(const tri of walks){const B=[Math.min(...tri.map(p=>p[0])),Math.min(...tri.map(p=>p[1])),Math.max(...tri.map(p=>p[0])),Math.max(...tri.map(p=>p[1]))];for(let i=Math.floor(B[0]/4);i<=Math.floor(B[2]/4);i++)for(let j=Math.floor(B[1]/4);j<=Math.floor(B[3]/4);j++){const k=i+','+j;if(!walkGrid.has(k))walkGrid.set(k,[]);walkGrid.get(k).push(tri);}}
  const hasWalk=(x,z)=>{const sign=(a,b)=>(a[0]-x)*(b[1]-z)-(b[0]-x)*(a[1]-z);return (walkGrid.get(Math.floor(x/4)+','+Math.floor(z/4))||[]).some(p=>{const s=[sign(p[0],p[1]),sign(p[1],p[2]),sign(p[2],p[0])];return s.every(v=>v>=-1e-6)||s.every(v=>v<=1e-6);});};
  const errors=[],benches=out.filter(p=>p.kind==='bench'),bins=out.filter(p=>p.kind==='bin');let corners=0;
  for(const p of out){const matching=src.filter(a=>a.kind===p.kind&&a.x===p.x&&a.z===p.z),links=all.filter(f=>f.wcContactPlacement===matching[0]);
   if(matching.length!==1||links.length!==1){errors.push('source collision identity');continue;}
   const a=matching[0],f=links[0];if(wcGeoColliderPresent(f))errors.push('invisible asset collision');a.wcContactVisible=true;if(!wcGeoColliderPresent(f))errors.push('visible asset collision missing');delete a.wcContactVisible;
   if(p.x<t.bounds[0]+3||p.x>t.bounds[2]-3||p.z<t.bounds[1]+3||p.z>t.bounds[3]-3)errors.push('tile ownership');
   for(const [x,z] of [[p.x,p.z],...f.rings[0]]){corners++;const d=wcLocalRoadClearance(t,x,z);if(d<1.225||d>1.995||!hasWalk(x,z)||!wcLocalOnLand(t,x,z))errors.push('not on rendered sidewalk '+[x,z,d,hasWalk(x,z)]);}
   if(p.kind==='bench'&&(a.sx!==.76||a.sy!==.95||a.sz!==.96))errors.push('bench source dimensions');
   if(p.kind==='bin'&&(a.sx!==.90||a.sy!==.90||a.sz!==.90))errors.push('bin source dimensions');
   if(out.some(q=>q!==p&&q.kind==='bench'&&p.kind==='bench'&&Math.hypot(p.x-q.x,p.z-q.z)<32.999))errors.push('duplicate bench');
  }
  return {tx:t.tx,tz:t.ty,benches:benches.length,bins:bins.length,corners,errors,props:src.length};
 })()`,c);break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
 assert(result);results.push(result);console.log(JSON.stringify(result));assert.equal(result.errors.length,0);assert(result.benches<=18&&result.bins<=8);
}
const totals=results.reduce((a,b)=>({benches:a.benches+b.benches,bins:a.bins+b.bins,corners:a.corners+b.corners}),{benches:0,bins:0,corners:0});assert(totals.benches>=16&&totals.bins>=2,JSON.stringify(totals));console.log('PASS real source rest pockets, exact render/collision linkage and deterministic regeneration',totals);
