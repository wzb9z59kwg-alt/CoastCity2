const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2]||'large-main.js','utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[]}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};vm.runInContext(fs.readFileSync('wc_local_world.js','utf8')+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
// Real generated streaming-city actor initialization, not hand-authored counts.
for(const n of geo)if(n.type==='FunctionDeclaration'&&['lifeFor','wcGeoSidewalkRoute','wcGeoPose'].includes(n.id.name))vm.runInContext(src.slice(n.start,n.end),c);
vm.runInContext('const wcLocalWorld=true;const geoLife=new WeakMap();function makeCar(x,z,a){return {x,z,a,w:1.9,d:4.3}};function heightAt(x,z){return wcLocalHeight(t,x,z)};function wetAt(x,z){return !wcLocalOnLand(t,x,z)};function geoCarClear(o,x,z,a){return [0,-.8,.8].every(side=>[0,-1.7,1.7].every(d=>{const X=x+Math.cos(a)*side+Math.sin(a)*d,Z=z-Math.sin(a)*side+Math.cos(a)*d;return wcLocalOnLand(t,X,Z)&&!(t.grid.get(Math.floor(X/32)+","+Math.floor(Z/32))||[]).some(f=>wcPointRing(X,Z,f.rings[0]));}))}',c);

const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));let totalBuildings=0,totalCars=0,totalPeople=0;let totalHydrants=0,totalBenches=0;
for(const raw of raws){c.raw=raw;for(let i=0;i<60;i++){try{
 const t=vm.runInContext('(()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})()',c,{timeout:30000});c.t=t;
 assert.equal(t.buildings.length,raw.houses.length);assert.equal(t.wcAccessAudit.houses,raw.houses.filter(h=>h[7]).length);assert(t.meshes.length);assert.equal(t.wcAccessAudit.entrances,t.wcAccessAudit.houses);assert.equal(t.wcAccessAudit.blocked,0);

 if(raw.houses.length)assert(t.wcTrees.length>0&&t.wcLamps.length>0);
 const walls=new Set([...t.grid.values()].flat().filter(f=>f.wcFacilityWall));assert.equal(walls.size,(raw.facilityWalls||[]).length);
 if(t.tx===0&&t.ty===0){assert(t.wcLuna?.solids>=90,'missing Luna Pier mesh/colliders');}
 const parkCells=[...t.grid.values()].flat().filter(f=>f.wcPark);
 if(t.ty===-1&&(t.tx===-1||t.tx===0))assert(parkCells.length>0,'missing Central Park geometry/colliders');

 for(const h of t.wcHydrants||[]){c.h=h;const clearance=vm.runInContext('wcLocalRoadClearance(t,h.x,h.z)',c);assert(clearance>=.35&&clearance<=.70,'hydrant road clearance');assert(t.wcTreeOriginal.some(o=>o.kind==='hydrant'&&o.x===h.x&&o.z===h.z),'original source hydrant placement');assert([...t.grid.values()].flat().some(f=>f.wcPark==='street-hydrant'&&h.x>=f.b[0]&&h.x<=f.b[2]&&h.z>=f.b[1]&&h.z<=f.b[3]),'hydrant collider');}
 const benches=t.wcTreeOriginal.filter(o=>o.kind==='bench');for(const b of benches){assert(b.sx<=.76&&b.sz<=.96,'bench footprint fits prior collider');}
 totalHydrants+=(t.wcHydrants||[]).length;totalBenches+=benches.length;
 const life=raw.houses.length?vm.runInContext('lifeFor(t)',c):{people:[],traffic:[]};
 if(t.tx===-1&&t.ty===0){
  const spawn=vm.runInContext('wcLocalChooseSpawn(t,[-306.425,82.222],(x,z)=>!(t.grid.get(Math.floor(x/32)+","+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0])))',c);
  assert(spawn&&Math.abs(spawn.edge-1.15)<.6,'sidewalk spawn missing');
  assert(Math.hypot(spawn.x+306.425,spawn.z-82.222)<30);
  const people=life.people.filter(p=>Math.hypot(p.x-spawn.x,p.z-spawn.z)<120),traffic=life.traffic.filter(p=>Math.hypot(p.x-spawn.x,p.z-spawn.z)<150);
  assert(people.length>=4,'spawn pedestrian count '+people.length);assert(traffic.length>=3,'spawn car count '+traffic.length);
  for(const q of people){c.q=q;const edge=vm.runInContext('wcLocalRoadClearance(t,q.x,q.z)',c);assert(edge>.3&&edge<1.9,'sidewalk pedestrian '+edge);}
  console.log('actual renderer sidewalk spawn',spawn,'nearby people',people.length,'traffic',traffic.length);
 }
 totalBuildings+=raw.houses.filter(h=>h[7]).length;totalCars+=life.traffic.length;totalPeople+=life.people.length;
 console.log('tile',t.tx,t.ty,'buildings',raw.houses.filter(h=>h[7]).length,'trees',t.wcTrees.length,'lamps',t.wcLamps.length,'NPs',life.people.length,'traffic',life.traffic.length);break;
}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}}
assert.equal(totalBuildings,1260);assert(totalCars>10);assert(totalPeople>20);
console.log('PASS actual generated tile builder and lifeFor:',totalBuildings,'buildings',totalPeople,'pedestrians',totalCars,'traffic vehicles (CPU/stub GL, not rendered gameplay)');

assert(totalHydrants>=12);assert(totalBenches>=4);console.log('PASS source fixture placement and collision',totalHydrants,'original hydrants',totalBenches,'original benches');
