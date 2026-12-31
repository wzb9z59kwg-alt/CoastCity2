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
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[22,1.7,0])',c),2,'near wall despite distant centroid');
assert(Math.abs(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:Math.PI/2},[0,1.7,22])',c)-2)<1e-8,'rotated facade distance');
assert.equal(vm.runInContext('wcLocalFacadeDistance({x:0,z:0,w:40,d:12,a:0},[0,1.7,0])',c),0,'inside footprint');
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}

const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));let total=0,parks=0,occupiedRoad=0,minimum=Infinity,maximum=0;const points=[];
for(const raw of raws){c.raw=raw;let t;
 for(let i=0;i<80;i++){try{t=vm.runInContext('(()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})()',c,{timeout:60000});break}catch(e){const m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}
 assert(t,'tile did not build');c.t=t;
 const audit=vm.runInContext(`(()=>{
  const near=wcSpatialBuildings(t.buildings,f=>f.b),result=[];
  for(const o of t.wcLamps){
   if(o.side===0)continue;
   const clearance=wcLocalRoadClearance(t,o.x,o.z);
   if(!wcLocalLampClear(t,near,o.x,o.z,o.roadX,o.roadZ))throw Error('obstructed pole or road sightline at '+o.x+','+o.z);
   if(clearance<.36||clearance>1.16)throw Error('outside curb zone: '+clearance);
   if(!t.wcTreeOriginal.some(p=>p.kind==='lamp'&&Math.abs(p.x-o.x)<.001&&Math.abs(p.z-o.z)<.001))throw Error('source lamp absent');
   if(t.wcTrees.some(p=>Math.hypot(p.x-o.x,p.z-o.z)<2.1-.00001))throw Error('tree intersects lamp');
   if(![...t.grid.values()].flat().some(f=>f.wcLamp&&Math.abs(f.b[0]+.15-o.x)<.00001&&Math.abs(f.b[1]+.15-o.z)<.00001))throw Error('pole collider absent');
   if(Math.abs(o.y-wcLocalHeight(t,o.x,o.z))>1e-5)throw Error('floating/buried base');
   result.push([o.x,o.z,clearance,o.headY-o.y,o.roadX,o.roadZ]);
  }return result;
 })()`,c,{timeout:60000});
 for(const p of audit){minimum=Math.min(minimum,p[2]);maximum=Math.max(maximum,p[2]);assert(Math.abs(p[3]-3.26445*1.25)<1e-6);points.push(p);}
 total+=audit.length;parks+=t.wcLamps.filter(o=>o.side===0).length;
 if(raw.houses.length)assert(audit.length>10,'built district has almost no street lamps');
 console.log('tile',t.tx,t.ty,'street lights',audit.length,'park lights',t.wcLamps.length-audit.length);
}
assert(total>120);assert(parks>0);
console.log('PASS actual tile placement, source lamps, curb, pole collisions and unobstructed road sightline:',total,'street lamps,',parks,'park lamps; curb',minimum.toFixed(2),maximum.toFixed(2));
for(let a=0;a<points.length;a++)for(let b=a+1;b<points.length;b++)assert(Math.hypot(points[a][0]-points[b][0],points[a][1]-points[b][1])>.30,'overlapping lamps across tiles');
load("clamp");c.poles=points.slice(0,20).map(p=>({x:p[0],z:p[1],headX:p[0],headZ:p[1],headY:p[3]}));
vm.runInContext(`var tiles=new Map([['a',{wcLamps:poles}]]),U={'wcLamp[0]':1,wcStreetNight:2};var values,dimmer;gl.uniform4fv=(u,v)=>{values=Array.from(v)};gl.uniform1f=(u,v)=>{dimmer=v};var ivBindSceneLights={u:null};function sampleNight(day,hour){wcLocalBindStreetLights({x:poles[0].x,z:poles[0].z},day,hour);return values;}`,c);
const n=vm.runInContext('sampleNight(.26,23)',c),d=vm.runInContext('sampleNight(.42,12)',c);
assert(n[3]>.95,'ambient floor must not dim direct streetlight');assert(d.every(v=>v===0),'street lamps off at noon even when dark weather');
assert(vm.runInContext('wcLocalStreetNight(.26,2)',c)===1);
assert(vm.runInContext('wcLocalStreetNight(.7,12)',c)===0);
assert(vm.runInContext('wcLocalStreetNight(.4,18.5)',c)>.1);
console.log('PASS real binding: up to eight brightest nearest lamps, true night clock, rainy noon off, twilight blend');
