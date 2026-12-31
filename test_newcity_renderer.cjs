const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2]||'large-main.js','utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');assert(geo.some(n=>n.type==='FunctionDeclaration'&&n.id?.name==='wcTrafficOverlap'),'traffic contact must be defined in the same geographic scope as wcGeoTick');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[]}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};vm.runInContext(fs.readFileSync('wc_local_world.js','utf8')+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[22,1.7,0])',c),2,'near wall despite distant centroid');
assert(Math.abs(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:Math.PI/2},[0,1.7,22])',c)-2)<1e-8,'rotated facade distance');
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[0,1.7,0])',c),0,'inside footprint');
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
// Real generated streaming-city actor initialization, not hand-authored counts.
for(const n of geo)if(n.type==='FunctionDeclaration'&&['lifeFor','wcGeoSidewalkRoute','wcGeoPose','wcGeoTick','boxHit'].includes(n.id.name))vm.runInContext(src.slice(n.start,n.end),c);
vm.runInContext('const wcLocalWorld=true;const geoLife=new WeakMap();function makeCar(x,z,a){return {x,z,a,w:1.9,d:4.3}};function heightAt(x,z){return wcLocalHeight(t,x,z)};function wetAt(x,z){return !wcLocalOnLand(t,x,z)};function geoCarClear(o,x,z,a){return [0,-.8,.8].every(side=>[0,-1.7,1.7].every(d=>{const X=x+Math.cos(a)*side+Math.sin(a)*d,Z=z-Math.sin(a)*side+Math.cos(a)*d;return wcLocalOnLand(t,X,Z)&&!(t.grid.get(Math.floor(X/32)+","+Math.floor(Z/32))||[]).some(f=>wcPointRing(X,Z,f.rings[0]));}))}',c);

// Exercise the exact compiled geographic traffic/route loop in the CPU tile harness.
function findFunction(node,name){if(!node||typeof node!=='object')return null;if(node.type==='FunctionDeclaration'&&node.id?.name===name)return node;for(const value of Object.values(node)){if(Array.isArray(value)){for(const item of value){const found=findFunction(item,name);if(found)return found;}}else if(value&&typeof value==='object'){const found=findFunction(value,name);if(found)return found;}}return null;}
for(const name of ['boxHit','wcTrafficOverlap']){const f=findFunction(ast,name);assert(f,name);vm.runInContext(src.slice(f.start,f.end),c);}
c.WCLivingNPC=require('./WurstCityLivingNPC.js');
vm.runInContext(`
var cars=[],car=null,tiles=new Map(),wcGeoPedestrians=[],quality=3,clock=0,TAU=Math.PI*2;
var identities=new WeakMap();
function cc91Sim(){return false;}function wcV2GeoWorld(){return {};}function wcV2GeoCaption(){}
function personProfile(p){if(!identities.has(p))identities.set(p,{pace:1.28,walk:0,phase:0});return identities.get(p);}
function geoClear(x,z){return wcLocalOnLand(t,x,z)&&!(t.grid.get(Math.floor(x/32)+','+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0]));}
function wcCanImpact(){return false;} // no combat: the test verifies ordinary travel
`,c);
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
 assert(life.people.length<=140&&life.traffic.length<=78,'per-tile population budgets');
 if(raw.houses.length){
  const occupied=(arr)=>new Set(arr.map(p=>Math.floor(p.x/32)+','+Math.floor(p.z/32))).size;
  const roadCells=new Set(life.segments.map(q=>Math.floor((q.a[0]+q.b[0])/64)+','+Math.floor((q.a[1]+q.b[1])/64)));
  console.log('spatial coverage',t.tx,t.ty,roadCells.size,occupied(life.people),occupied(life.traffic));
  for(const p of life.people){c.ped=p;assert(vm.runInContext('wcLocalRoadClearance(t,ped.x,ped.z)>.35&&wcLocalRoadClearance(t,ped.x,ped.z)<1.9&&wcLocalOnLand(t,ped.x,ped.z)',c),'pedestrian starts on actual sidewalk');}
  for(const v of life.traffic){c.vCar=v;assert(vm.runInContext('vCar.wcRoute.bridge||[-vCar.d*.48,0,vCar.d*.48].every(d=>[-vCar.w*.48,vCar.w*.48].every(w=>wcLocalRoadClearance(t,vCar.x+Math.sin(vCar.a)*d+Math.cos(vCar.a)*w,vCar.z+Math.cos(vCar.a)*d-Math.sin(vCar.a)*w)<=-.12))',c),'car body on roadway');}
  for(let i=0;i<life.traffic.length;i++)for(let j=i+1;j<life.traffic.length;j++)assert(Math.hypot(life.traffic[i].x-life.traffic[j].x,life.traffic[i].z-life.traffic[j].z)>=5.5,'no overlapping traffic spawns');
 }
 if(t.tx===-1&&t.ty===0){
  const spawn=vm.runInContext('wcLocalChooseSpawn(t,[-306.425,82.222],(x,z)=>!(t.grid.get(Math.floor(x/32)+","+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0])))',c);
  assert(spawn&&Math.abs(spawn.edge-1.15)<.6,'sidewalk spawn missing');
  assert(Math.hypot(spawn.x+306.425,spawn.z-82.222)<30);
  const people=life.people.filter(p=>Math.hypot(p.x-spawn.x,p.z-spawn.z)<120),traffic=life.traffic.filter(p=>Math.hypot(p.x-spawn.x,p.z-spawn.z)<150);
  assert(people.length>=4,'spawn pedestrian count '+people.length);assert(traffic.length>=3,'spawn car count '+traffic.length);
  for(const q of people){c.q=q;const edge=vm.runInContext('wcLocalRoadClearance(t,q.x,q.z)',c);assert(edge>.3&&edge<1.9,'sidewalk pedestrian '+edge);}
  console.log('actual renderer sidewalk spawn',spawn,'nearby people',people.length,'traffic',traffic.length);
  c.spawn=spawn;
  let movement;
  for(let trial=0;trial<40;trial++)try{movement=vm.runInContext(`(()=>{
   tiles.clear();tiles.set('test',t);cars=[];const L=lifeFor(t),initial=L.traffic.map(q=>[q.x,q.z]),startPeople=L.people.map(q=>[q.x,q.z]);
   const nearCars=L.traffic.map((q,i)=>Math.hypot(q.x-spawn.x,q.z-spawn.z)<135?i:-1).filter(i=>i>=0),nearPeople=L.people.map((q,i)=>Math.hypot(q.x-spawn.x,q.z-spawn.z)<100?i:-1).filter(i=>i>=0);
   let maxSnap=0,offRoadTicks=0;
   for(let frame=0;frame<160;frame++){const before=new Map(cars.map(q=>[q,[q.x,q.z]]));clock+=.05;wcGeoTick(.05,spawn);for(const q of cars){const p=before.get(q);if(p)maxSnap=Math.max(maxSnap,Math.hypot(q.x-p[0],q.z-p[1]));if(!q.wcRoute.bridge&&q.x>=t.bounds[0]&&q.x<t.bounds[2]&&q.z>=t.bounds[1]&&q.z<t.bounds[3]&&wcLocalRoadClearance(t,q.x,q.z)>.10)offRoadTicks++;}}
   const movedCars=nearCars.filter(i=>Math.hypot(L.traffic[i].x-initial[i][0],L.traffic[i].z-initial[i][1])>1).length;
   const movedPeople=nearPeople.filter(i=>Math.hypot(L.people[i].x-startPeople[i][0],L.people[i].z-startPeople[i][1])>.35).length;
   return {cars:nearCars.length,movedCars,people:nearPeople.length,movedPeople,maxSnap,offRoadTicks,activeCars:cars.length};
  })()`,c,{timeout:60000});break;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
  assert(movement&&movement.movedCars>=Math.max(3,movement.cars*.45)&&movement.movedPeople>=Math.max(3,movement.people*.50),'ordinary route travel');
  assert(movement.maxSnap<1.6,'route transition bounded');assert.equal(movement.offRoadTicks,0,'car centers remain on road');
  console.log('8s actual compiled geo tick CPU movement audit',movement);
 }
 totalBuildings+=raw.houses.filter(h=>h[7]).length;totalCars+=life.traffic.length;totalPeople+=life.people.length;
 console.log('tile',t.tx,t.ty,'buildings',raw.houses.filter(h=>h[7]).length,'trees',t.wcTrees.length,'lamps',t.wcLamps.length,'NPs',life.people.length,'traffic',life.traffic.length);break;
}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}}
assert.equal(totalBuildings,1260);assert(totalCars>=275);assert(totalPeople>=500);
console.log('PASS actual generated tile builder and lifeFor:',totalBuildings,'buildings',totalPeople,'pedestrians',totalCars,'traffic vehicles (CPU/stub GL, not rendered gameplay)');

assert(totalHydrants>=12);assert(totalBenches>=4);console.log('PASS source fixture placement and collision',totalHydrants,'original hydrants',totalBenches,'original benches');
