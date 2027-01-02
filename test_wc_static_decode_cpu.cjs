// Exact source CPU regression for memoized immutable lot massing and byte RGB.
// This compares all draw dispatch arguments (downstream GPU commands stubbed)
// and every decoded GPU vertex byte (real house side/normal repair included).
// Run node --expose-internals test_wc_static_decode_cpu.cjs [generated-engine]
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib'),crypto=require('node:crypto'),cp=require('node:child_process');
const acorn=require('internal/deps/acorn/acorn/dist/acorn');
const world=fs.readFileSync('wc_local_world.js','utf8'),asset=fs.readFileSync('wc_original_assets.js','utf8'),layout=JSON.parse(fs.readFileSync('wc_new_city_layout.json','utf8'));
const py=(code,args=[])=>cp.execFileSync(process.env.PYTHON||'python',['-B','-c',code,...args],{maxBuffer:64*1024*1024,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}});
const engine=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):py("import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');raw=server.HTML;s=[x for x in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',raw,re.S) if b'class Mesh{' in x];sys.stdout.buffer.write(s[0] if s else server._IV_MAIN_MODULE)").toString();
const ast=acorn.parse(engine,{ecmaVersion:'latest'}),functions=new Map();function walk(n){if(!n||typeof n!=='object')return;if(n.type==='FunctionDeclaration')functions.set(n.id.name,engine.slice(n.start,n.end));for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(walk);else if(v&&typeof v==='object')walk(v);}}walk(ast);
const pick=(s,name)=>{const a=s.indexOf('function '+name+'(');assert(a>=0,name);let b=s.indexOf('{',a),depth=1;for(b++;b<s.length&&depth;b++){if(s[b]==='{')depth++;else if(s[b]==='}')depth--;}assert(!depth,name);return s.slice(a,b);};
// Compare memoized geometry with precisely the current uncached geometry,
// including the new source-backed tier/roof design; no old appearance lock.
const actualMassing=functions.get('wcLocalMassing');assert.equal(actualMassing,pick(world,'wcLocalMassing'),'generated massing source changed');
const legacyMassing=actualMassing.replace(/ const cache=wcLocalMassing.cache[^\n]*\n if\(p&&Object.is\(old.height[^\n]*\n/,'').replace(/ if\(Object.prototype.hasOwnProperty.call\(f,'wcEntry'\)\)cache.set\(f,\{height:f.h,parts\}\);/,'');
assert(!legacyMassing.includes('cache.set')&&!legacyMassing.includes('return old.parts'));
const names=['wcArchitecturalStyle','wcLocalMassing','wcTowerShape','wcTowerSource','wcTowerSeed','wcLocalFacadeDistance','wcLocalFacadeVisible','wcLocalFacadeScore','wcLocalOrderedBuildings','wcLocalMassingDraw','wcLocalDrawTile'];
const families=world.slice(world.indexOf('const WC_ARCH_FAMILIES='),world.indexOf('function wcArchitecturalStyle('));
function wrapper(old){return Function(families+functions.get('wcArchShape')+'\n'+names.map(x=>old&&x==='wcLocalMassing'?legacyMassing:functions.get(x)).join('\n')+`
  let log=[],counts={},quality,mode,vBudget,lBudget,wcFacadeView,wcLocalNewCityDoor=null,wcMidFacadeLastDoorInset=false;
  const white=[1,1,1],unit=[1,1,1],wcLocalAssetCache=new Map(),wcLocalMetadata={assets:Array.from({length:2000},()=>[0,0,10,10,10]),detailModels:[]};
  const wcLocalNewCityActive=()=>mode,wcLocalPalette=id=>[[id%7/7,.4,.7]],wcAssetHash=(x,z,k)=>((x*x+z*z+k)%99)/99;
  const wcLocalAsset=()=>null,wcLocalNewCityShell=(id)=>'shell:'+id,wcLocalClosedShell=(id)=>'closed:'+id;
  class Mesh{constructor(){this.v=[];}upload(){return 'door';}}function wcFacadeDoor(){return {v:[1,2,3]};}
  function cc45Range(...a){log.push(['range',...a]);}function draw(...a){log.push(['draw',...a]);}
  function wcFurnitureDrawTile(t,eye,shadow){log.push(['furniture',t.id,eye,shadow]);}
  function wcPosterDrawTile(t,eye,shadow){log.push(["posters",t.id,eye,shadow]);}
  function wcDrawFacade(...a){log.push(['facade',...a]);return vBudget-->0;}
  function wcTowerLODDraw(...a){log.push(['lod',...a]);wcMidFacadeLastDoorInset=lBudget%3===0;return lBudget-->0;}
  function wcArchDecorDraw(...a){log.push(['decor',...a]);}
  for(const name of ['wcArchitecturalStyle','wcLocalMassing']){const fn=eval(name);eval(name+'=(...a)=>{counts[name]=(counts[name]||0)+1;return fn(...a);}');}
  function frame(t,eye,v,q,n,shadow){
   log=[];counts={};wcFacadeView=v;quality=q;mode=n;vBudget=8;lBudget=30;wcLocalNewCityDoor=null;wcMidFacadeLastDoorInset=false;
   wcLocalDrawTile(t,eye,shadow);return {log:JSON.stringify(log),counts};
  }
  return {frame,parts:f=>wcLocalMassing(f)};
 `)();}
const old=wrapper(true),next=wrapper(false),tiles=new Map();
for(const l of layout.lots){const key=Math.floor(l.x/512)+','+Math.floor(l.z/512);if(!tiles.has(key))tiles.set(key,{id:key,buildings:[],meshes:['terrain']});
 const c=Math.cos(l.a),s=Math.sin(l.a),rings=[[[-l.w/2,-l.d/2],[l.w/2,-l.d/2],[l.w/2,l.d/2],[-l.w/2,l.d/2]].map(([x,z])=>[l.x+c*x+s*z,l.z-s*x+c*z])];
 tiles.get(key).buildings.push({id:l.id,lotId:l.id,x:l.x,z:l.z,w:l.w,d:l.d,h:l.height,a:l.a,owned:true,base:0,added:true,rings,b:[Math.min(...rings[0].map(p=>p[0])),Math.min(...rings[0].map(p=>p[1])),Math.max(...rings[0].map(p=>p[0])),Math.max(...rings[0].map(p=>p[1]))],zone:l.zone,assetProfile:l.asset_profile,wcEntry:l.door?{x:l.door[0],z:l.door[1],a:l.a}:null});}
const tall=layout.lots.filter(l=>l.height>=26).slice(0,8),cameras=[[0,1.67,0],[-148,1.67,25.5],[-280,12,-100],[140,2,160],[-55,2,-300],[220,30,-100],[1138,2,1200],[120,2,399],[0,2,-145],[-511,2,0],[511,2,0],...tall.map(l=>[l.x,l.height*.65,l.z])];
let frames=0,commands=0,high=0,oldCalls=0,nextCalls=0,massingCalls=0;const digest=crypto.createHash('sha256');
for(const t of tiles.values())for(const eye of cameras)for(const view of [null,[1,0],[0,1],[-1,0],[0,-1]])for(const q of [1,2,3])for(const shadow of [false,true]){const A=old.frame(t,eye,view,q,true,shadow),B=next.frame(t,eye,view,q,true,shadow);assert.equal(B.log,A.log,'newcity dispatch '+t.id+' '+eye+' '+view+' '+q+' '+shadow);frames++;const log=JSON.parse(A.log);commands+=log.length;high+=log.filter(x=>x[0]==='facade'&&x[1].floors).length;oldCalls+=A.counts.wcArchitecturalStyle||0;nextCalls+=B.counts.wcArchitecturalStyle||0;massingCalls+=A.counts.wcLocalMassing||0;digest.update(A.log);}
assert(high>0);assert(nextCalls<oldCalls*.1);assert.equal(massingCalls,oldCalls);
// Before entrance assignment, after assignment, replacement entrance/shape and
// tile rebuild: no stale door or geometry. Warm rendering reuses one array.
const lot={id:77,lotId:77,x:9,z:8,w:9,d:10,h:40,a:.2,base:0,owned:true,zone:'coastal',assetProfile:'hotel'};
const equal=()=>assert.equal(JSON.stringify(next.parts(lot)),JSON.stringify(old.parts(lot)));
equal();const unready=next.parts(lot);lot.wcEntry={x:2,z:5,a:.8};equal();const ready=next.parts(lot);assert.notEqual(ready,unready);assert.equal(next.parts(lot),ready);lot.wcEntry={x:3,z:6,a:.7};equal();assert.notEqual(next.parts(lot),ready);lot.h=47;equal();lot.w=12;equal();lot.x=-17;equal();lot.assetProfile='warehouse';equal();assert.notEqual(next.parts({...lot}),next.parts(lot));
console.log('PASS exact massing dispatch',JSON.stringify({lots:layout.lots.length,frames,commands,high,oldCalls,nextCalls,sha:digest.digest('hex')}));
const actualDecode=functions.get('wcOriginalVertices');assert.equal(actualDecode,pick(asset,'wcOriginalVertices'),'generated decoder source differs');
const oldDecode=actualDecode.replace(/ \/\/ RGB is stored as bytes\.[\s\S]*? const srgb=wcOriginalVertices\.srgb[^\n]*\n/,'').replace('q=i*10;const tag=dv.getUint8(p+12);','q=i*10;').replace('const byte=dv.getUint8(p+9+k);vertices[q+6+k]=tag===5?byte/255:srgb[byte];','const lin=dv.getUint8(p+9+k)/255;vertices[q+6+k]=dv.getUint8(p+12)===5?lin:lin<=.0031308?12.92*lin:1.055*Math.pow(lin,1/2.4)-.055;').replace('tags[tag]||0','tags[dv.getUint8(p+12)]||0');
assert(!oldDecode.includes('srgb')&&!oldDecode.includes('const tag=')&&oldDecode.includes('Math.pow(lin,1/2.4)'));
const bytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));const originalDv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),L=originalDv.getUint32(0,true),meta=JSON.parse(bytes.subarray(4,4+L).toString());
const helpers=fs.readFileSync('wc_house_access.js','utf8'),mesh=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(mesh);
function decoder(old){const metrics={pow:0,getUint8:0};const math=Object.create(Math);math.pow=(...a)=>{metrics.pow++;return Math.pow(...a)};const dv=new Proxy(originalDv,{get(target,key){const v=target[key];if(key==='getUint8')return (...a)=>{metrics.getUint8++;return v.apply(target,a)};return typeof v==='function'?v.bind(target):v;}});const c=vm.createContext({Math:math,Float32Array,Float64Array,Map,meta,dv,start:4+L});
 const support=[],seen=new Set();for(const n of ast.body){if(n.type==='VariableDeclaration'&&n.declarations.some(d=>['sub','norm','cross'].includes(d.id.name))){support.push(engine.slice(n.start,n.end));for(const d of n.declarations)seen.add(d.id.name);}}
 for(const name of ['sub','norm','cross'])if(!seen.has(name)&&functions.has(name))support.push(functions.get(name));
 vm.runInContext(support.join('\n')+'\n'+engine.slice(mesh.start,mesh.end)+'\n'+helpers+'\n'+functions.get('wcAssetHash')+'\nlet wcOriginalPack={dv,meta,start};var wcSourceDecoded=new Map();\n'+(old?oldDecode:actualDecode),c);
 return {metrics,run:i=>vm.runInContext('wcOriginalVertices(meta['+i+'])',c,{timeout:30000}),reset:()=>vm.runInContext('wcSourceDecoded.clear()',c)};}
const A=decoder(true),B=decoder(false),hash=crypto.createHash('sha256');let vertices=0,totalBytes=0;
for(let i=0;i<meta.length;i++){const a=A.run(i),b=B.run(i),ab=Buffer.from(a.buffer,a.byteOffset,a.byteLength),bb=Buffer.from(b.buffer,b.byteOffset,b.byteLength);assert.equal(Buffer.compare(ab,bb),0,'asset '+meta[i].name);hash.update(ab);vertices+=meta[i].count;totalBytes+=ab.length;}
assert(vertices===538419);assert(B.metrics.pow<=255);assert(B.metrics.getUint8===vertices*4);assert(A.metrics.getUint8===vertices*7);
const cold={old:{...A.metrics},next:{...B.metrics}};
// Warm non-house assets return cached original identity. Houses deliberately
// remain uncached (current behavior); all repeated house bytes must still match.
for(let i=0;i<meta.length;i++){const a=A.run(i),b=B.run(i);assert.equal(Buffer.compare(Buffer.from(a.buffer,a.byteOffset,a.byteLength),Buffer.from(b.buffer,b.byteOffset,b.byteLength)),0);}
assert.equal(B.metrics.pow,cold.next.pow);assert(A.metrics.pow>cold.old.pow);
console.log('PASS exact original asset decode',JSON.stringify({models:meta.length,vertices,totalBytes,sha:hash.digest('hex'),cold,warm:{old:A.metrics,next:B.metrics}}));
