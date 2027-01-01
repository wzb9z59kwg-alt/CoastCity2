// Real tile construction and exact ordered candidate query regression.
// Node --expose-internals test_wc_spatial_cpu.cjs [generated engine]
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),cp=require('node:child_process');
const acorn=require('internal/deps/acorn/acorn/dist/acorn');
const local=fs.readFileSync('wc_local_world.js','utf8'),asset=fs.readFileSync('wc_original_assets.js','utf8'),access=fs.readFileSync('wc_house_access.js','utf8');
const py=(code,args=[])=>cp.execFileSync(process.env.PYTHON||'python',['-B','-c',code,...args],{maxBuffer:64*1024*1024,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}});
const data=JSON.parse(py("import json;from wc_new_city_tiles import world;w=world();print(json.dumps({'tiles':[w.tile(14,x,z) for x,z in sorted(w.houses)],'meta':w.meta()}))"));
assert.equal(data.tiles.reduce((n,t)=>n+t.houses.filter(h=>h[7]).length,0),1260);
const engine=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):py("import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');raw=server.HTML;s=[x for x in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',raw,re.S) if b'class Mesh{' in x];sys.stdout.buffer.write(s[0] if s else server._IV_MAIN_MODULE)").toString();
const ast=acorn.parse(engine,{ecmaVersion:'latest'}),decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>engine.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,engine.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&engine.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'new-city world IIFE missing');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(engine.slice(n.start,n.end));
const find=(name)=>{const a=access.indexOf('function '+name+'('),b=access.indexOf('\n}',a);assert(a>=0&&b>a);return access.slice(a,b+2);};
const helper=find('wcGridCandidateMemo'),newB=find('wcSpatialBuildings'),newR=find('wcRoadLocal');for(const source of [helper,newB,newR])assert.equal(engine.split(source).length,2,'actual engine source is unique and exact');
const oldB=newB.replace('return wcGridCandidateMemo(grid,cell);',"return (x,z,r=0)=>{const a=new Set();for(let X=Math.floor((x-r)/cell);X<=Math.floor((x+r)/cell);X++)for(let Z=Math.floor((z-r)/cell);Z<=Math.floor((z+r)/cell);Z++)for(const o of grid.get(X+','+Z)||[])a.add(o);return Array.from(a);};");
const oldR=newR.replace('return wcGridCandidateMemo(cells,cell,true);',"return (x,z)=>{const a=new Set(),X=Math.floor(x/cell),Z=Math.floor(z/cell);for(let i=X-1;i<=X+1;i++)for(let j=Z-1;j<=Z+1;j++)for(const r of cells.get(i+','+j)||[])a.add(r);return [...a];};");
const instrumentation=`const stats={roads:{calls:0,scans:0,additions:0,rows:0},buildings:{calls:0,scans:0,additions:0,rows:0}};
function scan(grid,key,kind){const a=grid.get(key)||[];stats[kind].scans++;stats[kind].additions+=a.length;return a;}
function wrap(q,kind){return (...args)=>{stats[kind].calls++;const out=q(...args);stats[kind].rows+=out.length;return out;};}`;
function instrument(old){let s=old?oldB+'\n'+oldR:helper+'\n'+newB+'\n'+newR;
 if(old){s=s.replace("grid.get(X+','+Z)||[]","scan(grid,X+','+Z,'buildings')").replace("cells.get(i+','+j)||[]","scan(cells,i+','+j,'roads')");}
 else{s=s.replace("grid.get(X+','+Z)||[]","scan(grid,X+','+Z,road?'roads':'buildings')");}
 return instrumentation+'\n'+s+`\nconst beforeB=wcSpatialBuildings,beforeR=wcRoadLocal;wcSpatialBuildings=(...a)=>wrap(beforeB(...a),'buildings');wcRoadLocal=(...a)=>wrap(beforeR(...a),'roads');`;
}
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);
function build(old){
 const meshBytes=v=>{const a=new Float32Array(v);return [a.byteLength,crypto.createHash('sha256').update(Buffer.from(a.buffer)).digest('hex')];};
 const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(){},ARRAY_BUFFER:1,STATIC_DRAW:2},meshBytes});
 vm.runInContext(fn.join('\n'),c);
 vm.runInContext(engine.slice(meshDecl.start,meshDecl.end)+`\nMesh.prototype.upload=function(){return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[],vertex:meshBytes(this.v)}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
 c.meta=data.meta;vm.runInContext(local+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
 function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
 vm.runInContext(fs.readFileSync('wc_facade_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_complete_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_runtime.js','utf8')+'\n'+asset+'\nvar quality=3,fps=60,allTiles=[];'+instrument(old),c);
 const total={roads:{calls:0,scans:0,additions:0,rows:0},buildings:{calls:0,scans:0,additions:0,rows:0}};
 for(const raw of data.tiles){c.raw=raw;let done=false;for(let i=0;i<70;i++)try{
  vm.runInContext('for(const s of Object.values(stats))for(const k in s)s[k]=0;allTiles.push((()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})())',c,{timeout:60000});done=true;break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}assert(done,'tile not built');const s=JSON.parse(vm.runInContext('JSON.stringify(stats)',c));for(const k in total)for(const m in total[k])total[k][m]+=s[k][m];}
 const summary=vm.runInContext(`JSON.stringify(allTiles.map(t=>({bounds:t.bounds,meshes:t.meshes,placements:t.wcTreeOriginal,trees:t.wcTrees,lamps:t.wcLamps,hydrants:t.wcHydrants,buildings:t.buildings,grid:[...t.grid],entryGrid:[...t.wcEntries],access:t.wcAccessAudit,paving:t.wcPavingAudit})))`,c);
 return {summary,total};
}
const A=build(true),B=build(false);assert.equal(B.summary,A.summary,'real built tile geometry/entrances/colliders differ');
const rows=JSON.parse(A.summary),placements=rows.reduce((n,t)=>n+t.placements.length,0),meshes=rows.flatMap(t=>t.meshes);assert.equal(rows.length,4);assert(placements>100);assert(meshes.every(m=>m.vertex));
for(const k of ['roads','buildings']){assert.equal(A.total[k].calls,B.total[k].calls);assert.equal(A.total[k].rows,B.total[k].rows);assert(B.total[k].scans<A.total[k].scans*.15);assert(B.total[k].additions<A.total[k].additions*.15);}
console.log('PASS actual tile build exact geometry/entries/colliders',JSON.stringify({tiles:rows.length,lots:1260,placements,meshes:meshes.length,vertexBytes:meshes.reduce((n,m)=>n+m.vertex[0],0),sha:crypto.createHash('sha256').update(A.summary).digest('hex'),old:A.total,next:B.total}));
// Ordered result, including intentionally duplicate source identity, negative
// coords/cell edges, various radii; fresh arrays even when callers mutate them.
const Bbox=(x,z,w=4)=>({id:x+','+z,b:[x-w,z-w,x+w,z+w]});const buildings=[Bbox(-32,-32),Bbox(-1,0,45),Bbox(0,0),Bbox(32,32)];buildings.push(buildings[1]);
const roads=[{id:1,a:[-96,-20],dx:192,dz:40,w:9},{id:2,a:[-90,0],dx:0,dz:200,w:8},{id:3,a:[10,16],dx:20,dz:15,w:6}];roads.push(roads[0]);
function standalone(old){const c=vm.createContext({buildings,roads});vm.runInContext(instrument(old)+`;this.b=wcSpatialBuildings(buildings,f=>f.b);this.r=wcRoadLocal(roads);this.stats=stats;`,c);return c;}
const a=standalone(true),b=standalone(false);let queries=0;for(let pass=0;pass<3;pass++)for(let x=-129;x<130;x+=7)for(let z=-129;z<130;z+=11){for(const r of [0,.01,1,15,32,49]){const aa=a.b(x,z,r),bb=b.b(x,z,r);assert.deepEqual(Array.from(bb),Array.from(aa));bb.length=0;assert.deepEqual(Array.from(b.b(x,z,r)),Array.from(aa));queries+=2;}const aa=a.r(x,z),bb=b.r(x,z);assert.deepEqual(Array.from(bb),Array.from(aa));bb.reverse();assert.deepEqual(Array.from(b.r(x,z)),Array.from(aa));queries+=2;}
assert.deepEqual(Array.from(b.b(NaN,0)),[]);assert.deepEqual(Array.from(b.r(Infinity,0)),[]);
// Bounded cache: too many contained references must not be retained; last
// rectangle and LRU entries still produce exact arrays after forced eviction.
const huge=Array.from({length:4500},(_,i)=>({id:i,b:[0,0,1,1]}));const c=vm.createContext({huge});vm.runInContext(instrument(false)+`;this.q=wcSpatialBuildings(huge,f=>f.b);this.stats=stats;`,c);const x=c.q(0,0),y=c.q(0,0);assert.notEqual(x,y);assert.equal(x.length,4500);assert.equal(c.stats.buildings.scans,2);x.length=0;assert.equal(c.q(0,0).length,4500);
const refRows=Array.from({length:6000},(_,i)=>({id:i,b:i<3000?[0,0,1,1]:[64,0,65,1]}));const d=vm.createContext({refRows});vm.runInContext(instrument(false)+`;this.q=wcSpatialBuildings(refRows,f=>f.b);this.stats=stats;`,d);assert.equal(d.q(0,0).length,3000);assert.equal(d.q(0,0).length,3000);assert.equal(d.stats.buildings.scans,1);assert.equal(d.q(64,0).length,3000);assert.equal(d.q(0,0).length,3000);assert.equal(d.stats.buildings.scans,3,'reference cap must evict old 3000-entry list');
const e=vm.createContext({});vm.runInContext(instrument(false)+`;this.q=wcSpatialBuildings([],f=>f.b);this.stats=stats;`,e);for(let i=0;i<129;i++)e.q(i*32,0);assert.equal(e.stats.buildings.scans,129);e.q(128*32,0);assert.equal(e.stats.buildings.scans,129);e.q(0,0);assert.equal(e.stats.buildings.scans,130,'entry cap must evict oldest rectangle');
console.log('PASS',queries,'ordered candidate queries, caller mutation, duplicate ordering, bounded LRU revisits, reference and entry caps, oversized list fallback');
