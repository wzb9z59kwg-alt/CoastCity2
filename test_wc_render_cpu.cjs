// Exact render work regression: actual source pack and real streamed new-city
// tiles, with WebGL calls captured (no browser/device FPS claim).
// Run from the repository root: node --expose-internals test_wc_render_cpu.cjs
// Optional first CLI argument: an actual generated game script.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib'),crypto=require('node:crypto'),cp=require('node:child_process');
const acorn=require('internal/deps/acorn/acorn/dist/acorn');
const local=fs.readFileSync('wc_local_world.js','utf8'),asset=fs.readFileSync('wc_original_assets.js','utf8');
const py=(code,args=[])=>cp.execFileSync(process.env.PYTHON||'python',['-B','-c',code,...args],{maxBuffer:64*1024*1024,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}});
const data=JSON.parse(py("import json;from wc_new_city_tiles import world;w=world();print(json.dumps({'tiles':[w.tile(14,x,z) for x,z in sorted(w.houses)],'meta':w.meta()}))"));
assert.equal(data.tiles.reduce((n,t)=>n+t.houses.filter(h=>h[7]).length,0),1260);
// The previous loop sorted every row (including replicas/out-of-range) before
// clipping and then recalculated the centre distance for each draw.
const legacyOrder=`function legacyOrder(t,eye,newCity){const rows=[];
 for(const f of (newCity?t.buildings.slice().sort((a,b)=>wcLocalFacadeScore(a,eye)-wcLocalFacadeScore(b,eye)||Math.hypot(a.x-eye[0],a.z-eye[2])-Math.hypot(b.x-eye[0],b.z-eye[2])):t.buildings)){
  if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;const dist=Math.hypot(f.x-eye[0],f.z-eye[2]);rows.push({f,dist});
 }return rows;}`;
const orderCounts={old:{score:0,hypot:0,trig:0},next:{score:0,hypot:0,trig:0}};let side='old';
const measuredMath=Object.create(Math);
for(const k of ['hypot','cos','sin'])measuredMath[k]=(...args)=>{orderCounts[side][k==='hypot'?'hypot':'trig']++;return Math[k](...args);};
const order=vm.createContext({Math:measuredMath,wcFacadeView:null,onScore:()=>orderCounts[side].score++});
vm.runInContext(local.slice(local.indexOf('function wcLocalFacadeDistance('),local.indexOf('function wcGeoRenderSize('))+'\n'+legacyOrder+'\nconst score=wcLocalFacadeScore;wcLocalFacadeScore=(...a)=>{onScore();return score(...a);};',order);
const cameras=[[0,1.67,0],[-148,1.67,25.5],[-280,12,-100],[140,2,160],[-55,2,-300],[220,30,-100],[1138,2,1200],[120,2,399],[0,2,-145],[-511,2,0],[511,2,0]];
let comparisons=0,drawn=0;
for(const raw of data.tiles){
 const t={buildings:raw.houses.map(h=>({id:h[9],x:h[1],z:h[2],a:h[3],w:h[4],h:h[5],d:h[6],owned:h[7]}))};
 for(const eye of cameras)for(const view of [null,[1,0],[0,1],[-1,0],[0,-1]])for(const newCity of [true,false]){
  order.t=t;order.eye=eye;order.newCity=newCity;order.wcFacadeView=view;
  side='old';const old=vm.runInContext('JSON.stringify(legacyOrder(t,eye,newCity).map(r=>[r.f.id,r.dist]))',order);
  side='next';const next=vm.runInContext('JSON.stringify(wcLocalOrderedBuildings(t,eye,newCity).map(r=>[r.f.id,r.dist]))',order);
  assert.equal(next,old,'real tile draw order changed');comparisons++;drawn+=JSON.parse(next).length;
 }
}
// Exact ties, boundary 145 and foreign ownership preserve order/clipping.
order.t={buildings:[{id:1,x:0,z:0,a:0,w:8,d:6,owned:true},{id:2,x:0,z:0,a:0,w:8,d:6,owned:true},{id:3,x:145,z:0,a:0,w:8,d:6,owned:true},{id:4,x:145.0001,z:0,a:0,w:8,d:6,owned:true},{id:5,x:0,z:0,a:0,w:8,d:6,owned:false}]};order.eye=[0,0,0];order.newCity=true;order.wcFacadeView=null;
assert.equal(vm.runInContext('JSON.stringify(wcLocalOrderedBuildings(t,eye,newCity).map(r=>r.f.id))',order),'[1,2,3]');
assert(orderCounts.next.score<orderCounts.old.score*.18,JSON.stringify(orderCounts));
console.log('PASS actual 1260-lot tile ownership,',comparisons,'camera/tile permutations,',drawn,'identical selected rows',orderCounts);
// Construct original furniture placement lists using actual generated game
// functions and actual source tile data, with only GL upload/drawing stubbed.
let engine=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):py("import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');raw=server.HTML;s=[x for x in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',raw,re.S) if b'class Mesh{' in x];sys.stdout.buffer.write(s[0] if s else server._IV_MAIN_MODULE)").toString();
const ast=acorn.parse(engine,{ecmaVersion:'latest'}),decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>engine.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,engine.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&engine.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'new-city world IIFE missing');
for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(engine.slice(n.start,n.end));
const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(){},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);
vm.runInContext(engine.slice(meshDecl.start,meshDecl.end)+`
 Mesh.prototype.upload=function(){return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[]}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;
 `,c);
c.meta=data.meta;vm.runInContext(local+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
vm.runInContext(fs.readFileSync('wc_facade_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_complete_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_runtime.js','utf8')+'\n'+asset+'\nvar quality=3,fps=60,allTiles=[];',c);
for(const raw of data.tiles){c.raw=raw;for(let i=0;i<70;i++)try{vm.runInContext('allTiles.push((()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})())',c,{timeout:30000});break;}
 catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}
const fixtures=JSON.parse(vm.runInContext('JSON.stringify(allTiles.map(t=>({wcTreeOriginal:t.wcTreeOriginal,bounds:t.bounds})))',c));
assert.equal(fixtures.length,4);let placements=fixtures.reduce((n,t)=>n+t.wcTreeOriginal.length,0);assert(placements>100);
console.log('Fixtures from original in-game construction:',fixtures.length,'tiles',placements,'actual source furniture placements');
const bytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));
const legacyMeta="function wcOriginalMeta(name){return wcOriginalPack?.meta.find(m=>m.name===name)||null;}\n";
const legacyDraw="function wcFurnitureDrawTile(t,eye,shadow=false){\n wcOriginalLoad();if(!wcTreeLeafBind()||!wcOriginalPack)return;\n const tier=wcFurnitureTier(),radius=shadow?62:tier===3?142:tier===2?123:94;\n const threshold=shadow?20:tier===3?34:tier===2?25:16;\n const farRing=shadow?36:tier===3?73:tier===2?58:32;\n const cells=wcFurnitureCells(t).map(c=>[c,wcFurnitureCellDistance(c,eye)]).filter(x=>x[1]<=radius+5).sort((a,b)=>a[1]-b[1]);\n const budget={tree:tier===3?2:tier===2?1:0,lamp:tier===3?3:tier===2?1:0,bin:tier===3?2:tier===2?1:0,hydrant:tier===3?2:0,bench:tier===3?2:0};\n let builds=shadow?5:tier===3?9:7;\n // Distance fade is continuous toward fog, rather than pixel-level reveal;\n // each spatial cell owns every source placement exactly once.\n cc45Range(shadow?0:radius-21,radius);\n for(const [cell,d] of cells){\n  if(d<threshold){\n   const near=cell.list.map(a=>[a,Math.hypot(a.x-eye[0],a.z-eye[2])]).sort((a,b)=>a[1]-b[1]);\n   for(const [a,dist] of near){\n    if(dist>radius+5||(a.kind==='bin'&&dist>65))continue;\n    let m=wcFurniturePick(a,dist,tier,shadow);if(!m)continue;\n    const full=['tree_near','street_lamp_01_lamp','metal_trash_can_bin','fire_hydrant_hydrant','modular_street_seating_bench'].includes(m.name);\n    if(full&&budget[a.kind]--<=0)m=wcFurniturePick(a,Math.max(dist,a.kind==='tree'?(tier===3?17:10):a.kind==='lamp'?(tier===3?14:10):9),tier,shadow);\n    wcFurnitureIndividual(a,m);\n   }\n   continue;\n  }\n  // Cells outside detailed radius are merged into one static GPU draw.\n  // Source minimum distance selects one complete tier, no double-render.\n  const tiny=d>=farRing,items=[];\n  for(const a of cell.list){\n   if((a.kind==='bin'||a.kind==='hydrant')&&d>55||a.kind==='bench'&&d>78)continue;\n   const m=tiny||a.kind==='hydrant'||a.kind==='bench'?wcFurnitureTiny(a):a.kind==='tree'?wcOriginalMeta('tree_ultra'):a.kind==='lamp'?wcOriginalMeta('street_lamp_01_ultra'):wcOriginalMeta('metal_trash_can_ultra');\n   if(m)items.push([a,m]);\n  }\n  if(!items.length)continue;\n  const key=(tiny?'tiny':'ultra')+(d>78?'-no-small':d>55?'-no-bins':'-bins');\n  let r=cell.gpu.get(key),mesh=null;\n  // Cold entry must not issue hundreds of individual far draws. Every cell\n  // has an original silhouette batch immediately; promote a bounded number\n  // of those small batches to the richer ultra tier per frame.\n  if(r||tiny||builds>0){if(!r&&!tiny)builds--;mesh=wcFurnitureBatch(cell,key,items);}\n  else{\n   const fallback=items.map(([a])=>[a,wcFurnitureTiny(a)]).filter(x=>x[1]);\n   mesh=wcFurnitureBatch(cell,'tiny'+(d>78?'-no-small':d>55?'-no-bins':'-bins'),fallback);\n  }\n  if(mesh)draw(mesh);\n }\n cc45Range();\n}\n";
function renderer(old){
 const stats={lookups:0,metaScans:0,indexRows:0,uploads:0,draws:0},list=[],uploads=[];let serial=0,active=null;
 const g={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return {id:++serial}},bindBuffer(_,b){active=b},bufferData(_,v){stats.uploads++;uploads.push([active.id,v.byteLength,crypto.createHash('sha256').update(Buffer.from(v.buffer,v.byteOffset,v.byteLength)).digest('hex')]);},deleteBuffer(){}};
 const box=vm.createContext({console,Math,performance,TextDecoder,Map,Float32Array,Uint8Array,DataView,quality:3,fps:60,white:[1,1,1],bound:null,wcHouseVertices:(_a,v)=>v,gl:g,stats,bytes,cc45Range(){},draw:(m,...a)=>{stats.draws++;list.push([m.b.id,m.n,a]);}});
 vm.runInContext(asset+(old?'\n'+legacyMeta+'\n'+legacyDraw:'')+`
  wcOriginalLoad=()=>Promise.resolve(!!wcOriginalPack);wcTreeLeafBind=()=>true;
  const origMeta=wcOriginalMeta;wcOriginalMeta=(...a)=>{stats.lookups++;return origMeta(...a);};
  function freshPack(){
   const dv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),L=dv.getUint32(0,true);
   const meta=JSON.parse(new TextDecoder().decode(bytes.subarray(4,4+L)));
   meta.find=function(cb){return Array.prototype.find.call(this,(v,i,a)=>{stats.metaScans++;return cb(v,i,a);});};
   meta[Symbol.iterator]=function*(){for(let i=0;i<this.length;i++){stats.indexRows++;yield this[i];}};
   return {dv,meta,start:4+L};
  }
  wcOriginalPack=null;
 `,box);
 box.fixtures=JSON.parse(JSON.stringify(fixtures));
 const invoke=expr=>vm.runInContext(expr,box,{timeout:30000});
 invoke('for(const t of fixtures)wcFurnitureDrawTile(t,[0,1.67,0]);');
 assert.equal(stats.draws,0,'unloaded source must not draw');
 invoke('wcOriginalPack=freshPack();');
 const frame=(eye,q,fps,shadow)=>{
  list.length=0;uploads.length=0;box.eye=eye;box.q=q;box.rate=fps;box.shadow=shadow;
  const before={...stats};
  invoke('quality=q;fps=rate;for(const t of fixtures)wcFurnitureDrawTile(t,eye,shadow);');
  const cache=invoke('JSON.stringify([...wcFurnitureBatchCache.keys()].map(r=>[r.cell.x,r.cell.z,r.key,r.mesh.b.id,r.bytes]))');
  return {draws:JSON.stringify(list),uploads:JSON.stringify(uploads),cache,operations:Object.fromEntries(Object.keys(stats).map(k=>[k,stats[k]-before[k]]))};
 };
 const rebuild=()=>{invoke('for(const t of fixtures)wcFurnitureDisposeTile(t);');assert.equal(invoke('wcFurnitureBatchBytes'),0);};
 const metaReload=()=>{
  // The actual loader only publishes a new immutable pack once per page; ensure
  // lookup remains correct for a different object, duplicate key, and loading.
  assert.equal(invoke('wcOriginalMeta("tree_near").name'),'tree_near');
  assert.equal(invoke('wcOriginalPack=null;wcOriginalMeta("tree_near")'),null);
  assert.equal(invoke('wcOriginalPack={meta:[{name:"duplicate",v:1},{name:"duplicate",v:2}]};wcOriginalMeta("duplicate").v'),1);
  assert.equal(invoke('wcOriginalMeta("tree_near")'),null);
 };
 return {frame,rebuild,metaReload,stats};
}
const old=renderer(true),next=renderer(false),summary={old:{lookups:0,metaScans:0,indexRows:0,uploads:0,draws:0},next:{lookups:0,metaScans:0,indexRows:0,uploads:0,draws:0}},warm={old:0,next:0};
let frames=0,warmFrames=0;
function frame(args,isWarm=false){
 const a=old.frame(...args),b=next.frame(...args);
 assert.equal(b.draws,a.draws,'draw list/pose changed');
 assert.equal(b.uploads,a.uploads,'uploaded geometry bytes changed');
 assert.equal(b.cache,a.cache,'GPU batch LRU changed');
 for(const k in a.operations){summary.old[k]+=a.operations[k];summary.next[k]+=b.operations[k];}
 if(isWarm){warm.old+=a.operations.lookups;warm.next+=b.operations.lookups;warmFrames++;}
 frames++;
}
for(const [q,fps] of [[3,60],[3,20],[2,30],[2,12],[1,15]]){
 const params=[[-148,1.67,25.5],q,fps,false];for(let i=0;i<8;i++)frame(params,i>=5);
 frame([[140,1.67,160],q,fps,false]);frame([[-148,6,25.5],q,fps,true]);
}
old.rebuild();next.rebuild();frame([[-148,1.67,25.5],3,60,false]);old.metaReload();next.metaReload();
assert(warm.next<warm.old*.65,{warm});
assert.equal(summary.old.uploads,summary.next.uploads);assert.equal(summary.old.draws,summary.next.draws);
console.log('PASS identical mesh SHA256, world poses, draw order and LRU over',frames,'frames;',warmFrames,'warm frames metadata calls',warm,summary);
