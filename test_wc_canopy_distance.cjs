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


const zlib=require('node:zlib');c.packBytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));c.rawTiles=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const first=src.indexOf('// Asset geometry derived from Theo'),end=src.indexOf('// Measured exterior wall planes',first);assert(first>=0&&end>first);
const asset=src.slice(first,end);assert(asset.includes('function wcCanopyDrawTile')&&asset.includes('a.wcContactVisible=true'));assert(src.includes('wcFurnitureDrawTile(t,eye,shadow,newCity);'));assert(asset.includes('function wcFurnitureDrawTile(t,eye,shadow=false,newCity=false)'));assert(src.includes('if(wcNewCity)wcCanopyPrepare(wcOrderedTiles,c.e,wcFurnitureTier(),p);for(const t of wcOrderedTiles)'));
vm.runInContext(asset+`
var quality=3,fps=30,allTiles=[],capture=false,active=null,counts=null,frameEye=null,bufferRows=new Map(),range=[0,0];
wcOriginalLoad=()=>Promise.resolve(!!wcOriginalPack);wcTreeLeafBind=()=>true;
const view=new DataView(packBytes.buffer,packBytes.byteOffset,packBytes.byteLength),L=view.getUint32(0,true);
wcOriginalPack={dv:view,meta:JSON.parse(packBytes.subarray(4,4+L).toString('utf8')),start:4+L};
// House-specific adjustments preserve all original tree tags/coordinates.
wcHouseVertices=(m,v)=>v;
gl.bufferData=(_,v)=>{if(capture){counts.uploads++;counts.uploadBytes+=v.byteLength;gl.current.data=v;}};
gl.bindBuffer=(_,b)=>{gl.current=b;};gl.deleteBuffer=b=>{bufferRows.delete(b);if(b.data)delete b.data;};
function cc45Range(a=0,b=0){range=[a,b];}
const oldIndividual=wcFurnitureIndividual;wcFurnitureIndividual=(a,m,...r)=>{active={a,m};oldIndividual(a,m,...r);active=null;};
const oldBatch=wcFurnitureBatch;wcFurnitureBatch=(cell,key,items)=>{const m=oldBatch(cell,key,items);if(m&&items.length&&!bufferRows.has(m.b))bufferRows.set(m.b,items);return m;};
const actualCanopy=wcCanopyDrawTile;
function record(a,m,far){if(a.kind!=='tree')return;const d=Math.hypot(a.x-frameEye[0],a.z-frameEye[2]);if(range[1]&&d>=range[1])return;
 const k=a.x+','+a.z;if(counts.trees.has(k))throw Error('same source tree submitted twice '+k);counts.trees.set(k,{d,m:m.name,far});
}
function draw(m){if(!capture||!m?.b)return;counts.draws++;counts.tris+=m.n/3;
 if(m.wcCanopyBatch){counts.farDraws++;counts.farTris+=m.n/3;let found=false;
  for(const t of allTiles)for(const g of t.wcCanopyGroups||[])if(g.record?.mesh.b===m.b){found=true;const start=m.wcFirst||0,stop=start+m.n;
   for(const row of g.rows)if(row.first>=start&&row.first+row.count<=stop)for(const a of row.trees)record(a,wcOriginalMeta('tree_tiny'),true);
  }if(!found)throw Error('orphan canopy buffer');return;}
 if(active?.m)record(active.a,active.m,false);else for(const [a,meta] of bufferRows.get(m.b)||[])record(a,meta,false);
}
function runFrame(q,pos,useCanopy){
 quality=q;frameEye=pos.slice();wcOriginalEye=frameEye;capture=true;counts={draws:0,tris:0,uploads:0,uploadBytes:0,farDraws:0,farTris:0,trees:new Map()};
 wcCanopyDrawTile=useCanopy?actualCanopy:()=>new Set();const before=wcCanopyFrame.eye;
 const dist=t=>Math.hypot(Math.max(t.bounds[0]-frameEye[0],0,frameEye[0]-t.bounds[2]),Math.max(t.bounds[1]-frameEye[2],0,frameEye[2]-t.bounds[3]));
 const tiles=allTiles.slice().sort((a,b)=>dist(a)-dist(b));if(useCanopy)wcCanopyPrepare(tiles,frameEye,wcFurnitureTier(),{x:frameEye[0],z:frameEye[2]});for(const t of tiles)wcFurnitureDrawTile(t,frameEye,false,true);
 capture=false;return counts;
}
`,c);
for(const raw of c.rawTiles){c.raw=raw;for(let i=0;i<100;i++)try{vm.runInContext('allTiles.push((()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})())',c,{timeout:60000});break;}
catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}
// Real deployed global asset renderer cannot see the geographic IIFE's mode.
// Remove the fixture's accidental global so this regression recreates that boundary.
vm.runInContext('wcLocalNewCityActive=undefined; if(typeof wcLocalNewCityActive!=="undefined")throw Error("mode leaked across scope")',c);
const count=vm.runInContext('allTiles.reduce((n,t)=>n+t.wcTreeOriginal.filter(a=>a.kind==="tree").length,0)',c);assert(count>150);console.log('actual generated source trees',count,'tiles',c.rawTiles.length);
for(const q of [1,2,3]){
 c.q=q;c.pos=[-1100,2,950];
 const result=vm.runInContext(`(()=>{
  const radius=[0,280,400,520][q],oldLimit=[0,94,123,142][q],farRing=[0,32,58,73][q];
  for(const t of allTiles)wcFurnitureDisposeTile(t);
  let baseline;for(let i=0;i<8;i++)baseline=runFrame(q,pos,false);
  for(const t of allTiles)wcFurnitureDisposeTile(t);
  let after;for(let i=0;i<38;i++){after=runFrame(q,pos,true);if(wcCanopyFrame.uploads<0||after.farDraws>[0,48,72,96][q]||after.farTris>[0,64000,112000,180000][q]||wcCanopyBytes>32*1024*1024)throw Error('global canopy budget');}
  const elevated=runFrame(q,[pos[0],220,pos[2]],true);
  if(JSON.stringify([...elevated.trees])!==JSON.stringify([...after.trees]))throw Error('elevation silently hid trees');
  let beyond=0,beyond250=0,nearChecked=0,expected=0,missing=0,verifiedRows=0;
  for(const [k,v] of after.trees){if(v.d>oldLimit&&v.far)beyond++;if(v.d>250&&v.far)beyond250++;if(v.d<farRing-4){if(baseline.trees.get(k)?.m!==v.m)throw Error('near source LOD changed '+k);nearChecked++;}}
  for(const t of allTiles)for(const a of t.wcTreeOriginal){if(a.kind!=='tree')continue;const d=Math.hypot(a.x-pos[0],a.z-pos[2]);if(d>oldLimit&&d<radius-65){expected++;if(!after.trees.has(a.x+','+a.z))missing++;}}
  const meta=wcOriginalMeta('tree_tiny'),sourceCard=wcOriginalVertices(meta).some((v,i)=>i%10===9&&Math.abs(v-35.18)<.001);if(!sourceCard)throw Error('source alpha leaf not present');
  for(const t of allTiles)for(const g of t.wcCanopyGroups||[]){if(!g.record)continue;const v=g.record.mesh.b.data;
   if(!(v instanceof Float32Array))throw Error('no real geometry upload');
   for(const row of g.rows){for(let i=0;i<row.trees.length;i++){const a=row.trees[i],from=(row.first+i*meta.count)*10,expected=wcFurnitureBake([[a,meta]]);for(let j=0;j<expected.length;j++)if(v[from+j]!==expected[j])throw Error('packed source geometry mismatch');}verifiedRows++;}}
  return {q,baseline:baseline.trees.size,after:after.trees.size,beyond,beyond250,nearChecked,expected,missing,verifiedRows,farDraws:after.farDraws,farTris:after.farTris,cacheBytes:wcCanopyBytes,warmUploads:after.uploads,elevated:elevated.trees.size};
 })()`,c,{timeout:60000});console.log(JSON.stringify(result));assert(result.beyond>0&&result.after>result.baseline&&result.verifiedRows>0);assert(result.missing===0,'loaded canopy hole');if(q>=2)assert(result.beyond250>0);}
assert.equal(vm.runInContext('for(const t of allTiles)wcFurnitureDisposeTile(t);wcCanopyCache.size+wcCanopyBytes',c),0,'tile disposal releases all canopy GPU buffers');console.log('PASS actual emitted New City original tree placements, coherent warm ground/elevated selection, no duplicate trees, exact packed geometry, bounded cache/submissions');
