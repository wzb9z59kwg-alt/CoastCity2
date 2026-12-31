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


const zlib=require('node:zlib');
c.packBytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));
vm.runInContext(fs.readFileSync('wc_facade_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_complete_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_runtime.js','utf8')+'\n'+fs.readFileSync('wc_original_assets.js','utf8')+`
var quality=3,fps=60;
var counts=null,range=[0,0],drawGroup='world',allTiles=[];
function cc45Range(a=0,b=0){range=[a,b];}
function draw(m){if(!m||typeof m.n!=='number')return;let group=m.wcLocalFar?'shell far':m.wcLocalTreeFar?'tree far':drawGroup;counts.calls++;counts.tris+=m.n/3;if(m.wcOriginalBatch){counts.batchCalls=(counts.batchCalls||0)+1;counts.batchTris=(counts.batchTris||0)+m.n/3;}if(group==='source trees/furniture')counts.sourceCalls=(counts.sourceCalls||0)+1;counts.groups[group]=(counts.groups[group]||0)+m.n/3;}
wcOriginalLoad=()=>Promise.resolve(true);wcTreeLeafBind=()=>true;
const view=new DataView(packBytes.buffer,packBytes.byteOffset,packBytes.byteLength),L=view.getUint32(0,true);
wcOriginalPack={dv:view,meta:JSON.parse(packBytes.subarray(4,4+L).toString('utf8')),start:4+L};
const original=wcFurnitureDrawTile;wcFurnitureDrawTile=(...a)=>{const prev=drawGroup;drawGroup='source trees/furniture';original(...a);drawGroup=prev;};
const facade=wcDrawFacade;wcDrawFacade=(...a)=>{const prev=drawGroup;drawGroup='source facade';const v=facade(...a);drawGroup=prev;return v;};
const mass=wcLocalMassingDraw;wcLocalMassingDraw=(...a)=>{const prev=drawGroup;drawGroup='building mass/roof';const v=mass(...a);drawGroup=prev;return v;};
`,c);
const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
for(const raw of raws){if(!raw.houses.length)continue;c.raw=raw;for(let i=0;i<60;i++)try{
 vm.runInContext('allTiles.push((()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})())',c,{timeout:30000});break;
}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}}
for(const [quality,fps] of [[3,60],[3,20],[2,30],[2,12],[1,15]]){
 c.q=quality;c.rate=fps;
 for(let phase=0;phase<5;phase++)for(let i=0;i<70;i++)try{
 const r=vm.runInContext(`
 (()=>{quality=q;fps=rate;const eye=[-148,1.67,25.5];wcOriginalEye=eye;wcFacadeBegin();
 counts={calls:0,tris:0,groups:{}};allTiles.sort((a,b)=>{const d=t=>Math.hypot(Math.max(t.bounds[0]-eye[0],0,eye[0]-t.bounds[2]),Math.max(t.bounds[1]-eye[2],0,eye[2]-t.bounds[3]));return d(a)-d(b);});
 for(const t of allTiles)if(Math.hypot(Math.max(t.bounds[0]-eye[0],0,eye[0]-t.bounds[2]),Math.max(t.bounds[1]-eye[2],0,eye[2]-t.bounds[3]))<180)wcLocalDrawTile(t,eye,false);
 return {...counts,facadeBudgetRemaining:wcFacadeBudget,facadeCacheBytes:wcFacadeGPUBytes,furnitureCacheBytes:wcFurnitureBatchBytes};})()`,c,{timeout:30000});
 if(phase===0||phase===4)console.log('quality',quality,'synthetic fps input',fps,'phase',phase===0?'cold':'warm',r);assert(r.facadeCacheBytes<=64e6||r.facadeCacheBytes<90e6);break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
}
console.log('CPU budget audit of actual world draw selection (stubbed GL, no measured FPS)');
