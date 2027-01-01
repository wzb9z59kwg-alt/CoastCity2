const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');assert(geo.some(n=>n.type==='FunctionDeclaration'&&n.id?.name==='wcTrafficOverlap'),'traffic contact must be defined in the same geographic scope as wcGeoTick');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({assert,console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){const walkTriangles=[];for(let i=0;i<this.v.length;i+=30){if(Math.abs(this.v[i+9]-9.65)<.001&&Math.min(this.v[i+1],this.v[i+11],this.v[i+21])>.11)walkTriangles.push([0,10,20].map(j=>[this.v[i+j],this.v[i+j+2]]));}return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[],walkTriangles}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};vm.runInContext(fs.readFileSync('wc_local_world.js','utf8')+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[22,1.7,0])',c),2,'near wall despite distant centroid');
assert(Math.abs(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:Math.PI/2},[0,1.7,22])',c)-2)<1e-8,'rotated facade distance');
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[0,1.7,0])',c),0,'inside footprint');
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
// Real generated streaming-city actor initialization, not hand-authored counts.
const start=src.indexOf('function wcGeoSidewalkRoute'),end=src.indexOf('physics=function(dt){if(!activated',start);assert(start>=0&&end>start);vm.runInContext(src.slice(start,end),c);
vm.runInContext('const wcLocalWorld=true;const geoLife=new WeakMap();function makeCar(x,z,a){return {x,z,a,w:1.9,d:4.3}};function heightAt(x,z){return wcLocalHeight(t,x,z)};function wetAt(x,z){return !wcLocalOnLand(t,x,z)};function geoCarClear(o,x,z,a){return [0,-.8,.8].every(side=>[0,-1.7,1.7].every(d=>{const X=x+Math.cos(a)*side+Math.sin(a)*d,Z=z-Math.sin(a)*side+Math.cos(a)*d;return wcLocalOnLand(t,X,Z)&&!(t.grid.get(Math.floor(X/32)+","+Math.floor(Z/32))||[]).some(f=>wcPointRing(X,Z,f.rings[0]));}))}',c);


vm.runInContext('function collides(x,z){return (t.grid.get(Math.floor(x/32)+","+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0]));}function geoClear(x,z){return wcLocalOnLand(t,x,z)&&!collides(x,z);}function D(a,b){return Math.hypot(a.x-b.x,a.z-b.z)}',c);
const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),results=[];
for(const raw of raws){c.raw=raw;let result;for(let i=0;i<80;i++)try{
 const t=vm.runInContext('(()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})()',c,{timeout:30000});c.t=t;
 result=vm.runInContext(`(()=>{
  const start=performance.now(),v=lifeFor(t),lifeMs=performance.now()-start;const ordinary=v.people.filter(p=>p.wcSourceGround==null);
  const props=[...new Set([...t.grid.values()].flat())].map(f=>f.rings[0]);
  globalThis.clock=0;wcCityLoopRefresh(t,v,{x:(t.bounds[0]+t.bounds[2])*.5,z:(t.bounds[1]+t.bounds[3])*.5},160);assert(v.wcCityRoster,'source signature mismatch');const poses=v.wcCityRoster,rs=[...new Set(poses.map(q=>q.wcCityLoop))];
 const paths=rs.map(r=>Array.from({length:r.xy.length/2},(_,i)=>[r.xy[i*2],r.xy[i*2+1]]));const roads=t.roadMask.map(r=>[r.points,r.w]);
 let maxActive=v.people.length;for(const x of [t.bounds[0]+45,t.bounds[0]+250,t.bounds[2]-45])for(const z of [t.bounds[1]+45,t.bounds[1]+250,t.bounds[3]-45]){clock+=.30;wcCityLoopRefresh(t,v,{x,z},160);assert(v.people.length<=140);maxActive=Math.max(maxActive,v.people.length);}
 let steps=0;for(const r of rs){const q=r.actors[0];for(const o of r.actors)o.wcCityLive=o===q;let prev=q.wcCityS,wrapped=false,advance=0;const max=Math.ceil((r.length+2)/(r.pace*.1));for(let i=0;i<max;i++){clock+=.10;wcCityLoopStep(q,.1,(x,z)=>geoClear(x,z)&&!wetAt(x,z));const delta=(q.wcCityS-prev+r.length)%r.length;if(delta>1e-5){assert(delta<=r.pace*.1+1e-5);advance+=delta;if(q.wcCityS<prev)wrapped=true;}prev=q.wcCityS;steps++;}assert(wrapped&&advance>r.length,'route failed full forward lap '+r.length+' / '+advance);}
 const ids=poses.map(q=>q.wcV2Seed);const routeCaps=rs.map(r=>r.cap);const routeCounts=rs.map(r=>r.actors.length);
  const walk=t.meshes.flatMap(m=>m.walkTriangles||[]);
  return {tx:t.tx,tz:t.ty,paths,roads,props,land:t.land,walk,n:v.people.length,cars:v.traffic.length,lifeMs,ids,routeCounts,routeCaps,maxActive,steps};
 })()`,c);break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
 assert(result);results.push(result);console.log('actual generated tile',raw.tx,raw.ty,'ordinary paths',result.paths.length,'pavement tris',result.walk.length,'lifeFor ms',result.lifeMs);
}
fs.writeFileSync(process.argv[5],JSON.stringify(results));
