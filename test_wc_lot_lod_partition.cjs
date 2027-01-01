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

// The actual far geometry ranges produced by wcLocalBuild must be an exact
// partition of the original owned source lots, plus the same original GPU data.
const tiles=vm.runInContext('allTiles',c);
let draws=[],nearDraws=[],ranges=[],checked=0,allOwned=0,highRange=0,oldDraws=0,newDraws=0;
vm.runInContext(`
 var originalMassing=wcLocalMassingDraw;
 wcLocalMassingDraw=(f)=>{recordNear(f);return false;};
 wcFurnitureDrawTile=()=>{};
 draw=(m)=>recordDraw(m);
 cc45Range=(...v)=>recordRange(v);
`,c);
c.recordNear=f=>nearDraws.push(f);c.recordDraw=m=>draws.push(m);c.recordRange=v=>ranges.push(v);
for(const t of tiles){
 const m=t.meshes.find(m=>m.wcFarLots);assert(m);
 const owned=t.buildings.filter(f=>f.owned);
 assert.equal(owned.length,m.wcFarLots.length);allOwned+=owned.length;
 let n=0;
 for(const r of m.wcFarLots){assert.equal(r.first,n);assert(r.count>0&&r.count%3===0);n+=r.count;}
 assert.equal(n,m.n);
 for(const f of owned)for(const d of [0,70,112,113,114,126,150,300]){
  for(const a of [0,Math.PI*.61]){
   // Walk a full set of real source lots across the old near/far boundary.
   c.t=t;c.eye=[f.x+Math.cos(a)*d,2,f.z+Math.sin(a)*d];
   draws=[];nearDraws=[];ranges=[];
   const rows=vm.runInContext('wcLocalOrderedBuildings(t,eye,true)',c);
   vm.runInContext('wcLocalDrawTile(t,eye,false)',c);
   const far=draws.filter(r=>r.b===m.b),selected=new Set(nearDraws);
   assert.equal(selected.size,nearDraws.length);
   for(const r of m.wcFarLots){
    const hits=far.filter(v=>(v.wcFirst||0)<=r.first&&(v.wcFirst||0)+v.n>=r.first+r.count);
    assert.equal(hits.length+Number(selected.has(r.f)),1,'lot overlapped or omitted');
   }
   for(const v of far){assert.equal(v.b,m.b);assert((v.wcFirst||0)+v.n<=m.n);}
   assert(ranges.every(r=>r.length===0),'fragment LOD masking still active');
   highRange=Math.max(highRange,far.length);oldDraws+=1+rows.length;newDraws+=far.length+selected.size;checked++;
  }
 }
}
assert.equal(allOwned,1260);
assert(newDraws<=oldDraws*1.35,`draw calls regressed: ${newDraws}/${oldDraws}`);
assert(engine.includes('gl.drawArrays(gl.TRIANGLES,m.wcFirst||0,m.n);if(m.wcOriginal)'));
console.log('PASS actual authored lot geometry',allOwned,'camera/LOD checks',checked,'new/old submitted lot draws',newDraws,oldDraws,'max contiguous far ranges',highRange);
