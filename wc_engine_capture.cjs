const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2]||'large-main.js','utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
let seed=0x9e3779b9;const seededMath=Object.create(Math);seededMath.random=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};
const c=vm.createContext({console,Math:seededMath,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(_,b){this.current=b;},bufferData(_,v){if(this.current)this.current.v=Float32Array.from(v);this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){return {b:{v:Float32Array.from(this.v)},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[]}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};vm.runInContext(fs.readFileSync('wc_local_world.js','utf8')+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
function findAst(node,predicate){if(!node||typeof node!=='object')return null;if(predicate(node))return node;for(const value of Object.values(node)){if(Array.isArray(value)){for(const item of value){const found=findAst(item,predicate);if(found)return found;}}else if(value&&typeof value==='object'){const found=findAst(value,predicate);if(found)return found;}}return null;}
const carConstructor=findAst(ast,n=>n.type==='FunctionDeclaration'&&n.id?.name==='makeCar');assert(carConstructor);vm.runInContext(src.slice(carConstructor.start,carConstructor.end),c);
for(const name of ['colors','rnd'])if(!decl.has(name)){const v=findAst(ast,n=>n.type==='VariableDeclarator'&&n.id?.name===name&&n.init);if(v)decl.set(name,src.slice(v.init.start,v.init.end));}
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
// Real generated streaming-city actor initialization, not hand-authored counts.
const geoTrafficStart=src.indexOf('function wcGeoSidewalkRoute'),geoTrafficEnd=src.indexOf('physics=function(dt){if(!activated',geoTrafficStart);assert(geoTrafficStart>=0&&geoTrafficEnd>geoTrafficStart,'generated geo traffic module missing');vm.runInContext(src.slice(geoTrafficStart,geoTrafficEnd),c);
vm.runInContext('const wcLocalWorld=true;const geoLife=new WeakMap();function heightAt(x,z){return wcLocalHeight(t,x,z)};function wetAt(x,z){return !wcLocalOnLand(t,x,z)};function geoCarClear(o,x,z,a){return [0,-.8,.8].every(side=>[0,-1.7,1.7].every(d=>{const X=x+Math.cos(a)*side+Math.sin(a)*d,Z=z-Math.sin(a)*side+Math.cos(a)*d;return wcLocalOnLand(t,X,Z)&&!(t.grid.get(Math.floor(X/32)+","+Math.floor(Z/32))||[]).some(f=>wcPointRing(X,Z,f.rings[0]));}))} function collides(x,z){return (t.grid.get(Math.floor(x/32)+","+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0]));} function geoClear(x,z){return wcLocalOnLand(t,x,z)&&!collides(x,z);} function D(a,b){return Math.hypot(a.x-b.x,a.z-b.z)}',c);


const zlib=require('node:zlib');
c.packBytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));
vm.runInContext(fs.readFileSync('wc_facade_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_complete_data.js','utf8')+'\n'+fs.readFileSync('wc_facade_runtime.js','utf8')+'\n'+fs.readFileSync('wc_original_assets.js','utf8')+'\n'+fs.readFileSync('wc_more_vehicles.js','utf8')+`
var quality=3,fps=60;
var counts=null,range=[0,0],drawGroup='world',allTiles=[],capture=null;
function cc45Range(a=0,b=0){range=[a,b];}
function draw(m,x=0,y=0,z=0,a=0,col=white,scale=unit){
 if(!m||typeof m.n!=='number')return;
 if(capture)capture.push({m,pose:[x,y,z,a],tint:Array.from(col),scale:Array.from(scale),range:range.slice(),group:drawGroup});
 const group=m.wcLocalFar?'shell far':m.wcLocalTreeFar?'tree far':drawGroup;
 counts.calls++;counts.tris+=m.n/3;counts.groups[group]=(counts.groups[group]||0)+m.n/3;
}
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
// Capture actual warmed runtime draw commands into a portable fixture for the
// game's unmodified GLES vertex/fragment shaders. This is not live gameplay.
const grassDeclarations=fs.readFileSync('wc_landscape.js','utf8').match(/^const WC_(?:SOURCE|DENSE|LAWN)_GRASS=.*;$/gm)||[];
if(grassDeclarations.length)vm.runInContext(grassDeclarations.join('\n'),c);
c.cam=process.argv[6]?JSON.parse(process.argv[6]):[-127.3,1.67,25.0];
c.aim=process.argv[7]?JSON.parse(process.argv[7]):[-98,2.4,13.4];
let result;
for(let i=0;i<70;i++)try{
 result=vm.runInContext(`
 (()=>{quality=3;fps=60;const eye=cam;wcOriginalEye=eye;
 wcFacadeBegin({e:eye,t:aim});allTiles.sort((a,b)=>wcLocalTileDetailScore(a,eye)-wcLocalTileDetailScore(b,eye));
 const ts=allTiles.filter(t=>Math.hypot(Math.max(t.bounds[0]-eye[0],0,eye[0]-t.bounds[2]),Math.max(t.bounds[1]-eye[2],0,eye[2]-t.bounds[3]))<180);
 for(let f=0;f<7;f++){wcFacadeBegin({e:eye,t:aim});counts={calls:0,tris:0,groups:{}};capture=null;for(const t of ts)wcLocalDrawTile(t,eye,false);}
 wcFacadeBegin({e:eye,t:aim});counts={calls:0,tris:0,groups:{}};capture=[];for(const t of ts)wcLocalDrawTile(t,eye,false);
 const g=new Mesh(),X=Math.floor(eye[0]/4),Z=Math.floor(eye[2]/4);
 for(let i=X-3;i<=X+3;i++)for(let j=Z-3;j<=Z+3;j++){wcGrassPatch(g,i*4,j*4,4,Math.hypot((i+.5)*4-eye[0],(j+.5)*4-eye[2])<3.6?.34:.35,(x,z)=>{if(Math.hypot(x-eye[0],z-eye[2])>10)return null;const t=ts.find(t=>x>=t.bounds[0]&&x<t.bounds[2]&&z>=t.bounds[1]&&z<t.bounds[3]);return t?t.wcGround(x,z):null;},true);}
 cc45Range();drawGroup='real source grass';if(g.v.length)draw(g.upload());const visible=capture;
 counts={calls:0,tris:0,groups:{}};capture=[];drawGroup='world';for(const t of ts)wcLocalDrawTile(t,eye,true);
 const shadow=capture;capture=null;
 const people=[],traffic=[];for(const tile of ts){globalThis.t=tile;const L=lifeFor(tile);
  for(const p of L.people)if(Math.hypot(p.x-eye[0],p.z-eye[2])<100)people.push({x:p.x,z:p.z,a:p.a,y:wcLocalHeight(tile,p.x,p.z),seed:p.wcV2Seed??p.phase});
  for(const c of L.traffic)if(Math.hypot(c.x-eye[0],c.z-eye[2])<100&&!traffic.some(v=>Math.hypot(v.x-c.x,v.z-c.z)<3.7))traffic.push({x:c.x,z:c.z,a:c.a,y:wcLocalHeight(tile,c.x,c.z),w:c.w,d:c.d,kind:c.kind,tint:c.t,sourceKey:wcMoreSourceKey(c)});
 }return {visible,shadow,eye,people,traffic,mediumRelief:wcMidFacadeUsed};
 })()`,c,{timeout:60000});break;
}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
assert(result,'capture failed');
// Reuse the game's transparent-car upload and source model chooser. Load source
// assets privately as if streamed; this does not add scenery outside the real
// populated tile positions. Ordinary intact cars only.
const cabinStart=src.indexOf('function wcCabinDetail'),cabinEnd=src.indexOf('function wcVehicleDrawGlass',cabinStart);
assert(cabinStart>=0&&cabinEnd>cabinStart);vm.runInContext(src.slice(cabinStart,cabinEnd),c);
const dl=findAst(ast,n=>n.type==='FunctionDeclaration'&&n.id?.name==='damageLevels');assert(dl);vm.runInContext(src.slice(dl.start,dl.end),c);
// Load exact compiled source-texture runtime when available. The private
// capture warms the same verified mesh/atlas assets without a browser fetch.
const texStart=src.indexOf('const wcTexCarAssetRev='),texEnd=src.indexOf('function wcMorePump(){',texStart);
if(texStart>=0&&texEnd>texStart)vm.runInContext(src.slice(texStart,texEnd),c);
else if(fs.existsSync('wc_texcar.js'))vm.runInContext(fs.readFileSync('wc_texcar.js','utf8'),c);
c.vehicleAssets={};c.vehicleTextureAssets={};
for(const key of ['black','classic','luxury','sport','hyper','van','sedan','suv'])for(const level of ['near','mid','tiny']){
 const name=['sedan','suv'].includes(key)&&level==='near'?'wc_reference_'+key:'wc_morecar_'+key+'_'+level;
 const v=zlib.gunzipSync(fs.readFileSync(name+'.bin.gz'));c.vehicleAssets[key+'-'+level]=v.buffer.slice(v.byteOffset,v.byteOffset+v.byteLength);
 const u='wc_texcar_'+key+'_'+level+'.bin.gz',atlas='wc_texcar_'+key+'.webp';
 if(fs.existsSync(u)&&fs.existsSync(atlas)){const raw=zlib.gunzipSync(fs.readFileSync(u));c.vehicleTextureAssets[key+'-'+level]=raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength);}

}
c.trafficRecords=result.traffic;
c.crashPreview=process.env.WC_CRASH_PREVIEW?JSON.parse(process.env.WC_CRASH_PREVIEW):null;
const carDraws=vm.runInContext(`
 (()=>{const out=[];wcOriginalEye=cam;quality=3;fps=60;
  for(const [id,v] of Object.entries(vehicleAssets)){const [k,l]=id.split('-'),raw=vehicleTextureAssets[id];
    let model=wcMoreVehicleDecode(v,k,l);
    if(raw&&typeof wcTexCarDecode==='function'&&l==='near')model=wcTexCarDecode({data:raw,ref:{key:k,texture:{},frame:0}},k);
    wcMoreCache.set(id,{model,frame:0});
  }
  const near=new Set(),mid=new Set(),resident=new Map();
  const ordered=trafficRecords.slice().sort((a,b)=>Math.hypot(a.x-cam[0],a.z-cam[2])-Math.hypot(b.x-cam[0],b.z-cam[2]));
  const crash=crashPreview?ordered.slice().sort((a,b)=>Math.hypot(a.x-crashPreview.x,a.z-crashPreview.z)-Math.hypot(b.x-crashPreview.x,b.z-crashPreview.z))[0]:null;
  if(crashPreview&&(!crash||Math.hypot(crash.x-crashPreview.x,crash.z-crashPreview.z)>3))throw Error('preview source car not found at real traffic coordinates');
  for(const o of ordered){
   const c={...o,t:o.tint},d=Math.hypot(o.x-cam[0],o.z-cam[2]),key=(o===crash&&crashPreview.modelKey?crashPreview.modelKey:(o.sourceKey||wcMoreSourceKey(c)));
   let level='tiny';if(d<=29&&near.size<2){level='near';near.add(c);}else if(d<=65&&mid.size<4){level='mid';mid.add(c);}
   let m=wcMoreCache.get(key+'-'+level)?.model;
   if(!m)throw Error('missing source vehicle '+key+'/'+level);
   if(level==='near'&&m.wcSourceTexture)resident.set(key,m.wcSourceTexture);
   if(level==='mid'&&resident.has(key)&&vehicleTextureAssets[key+'-mid']&&typeof wcTexCarMidCounts!=='undefined'){
    if(!m.wcSourceTexture){m=wcTexCarDecode({data:vehicleTextureAssets[key+'-mid'],ref:resident.get(key)},key,'mid');wcMoreCache.set(key+'-mid',{model:m,frame:0});}
   }
   if(o===crash&&(crashPreview.levels.some(Boolean)||crashPreview.flat||crashPreview.burn)){m=wcMoreBuildDamage(m,{levels:crashPreview.levels,flat:crashPreview.flat||0,burn:!!crashPreview.burn});}
   const v={m,pose:[o.x,o.y,o.z,o.a],tint:o.tint,scale:[1,1,1],range:[0,0],group:'actual source vehicle',vehicle:true,level,sourceTexture:m.wcSourceTexture?.key||null,crashGlass:m.wcMoreGlassDamage||[0,0,0,0]};
   out.push(v);if(m.wcGlass)out.push({...v,m:m.wcGlass,tint:[1,1,1],glass:true});
  }
  return out;
 })()`,c,{timeout:60000});
const meshMap=new Map(),parts=[],metadata=[];let offset=0;
function replay(list){return list.map(({m,...rest})=>{
 let views=meshMap.get(m.b);if(!views){views=new Map();meshMap.set(m.b,views);}
 const first=m.wcFirst||0,key=first+':'+m.n;let id=views.get(key);
 if(id===undefined){id=metadata.length;views.set(key,id);assert(m.b.v,'missing actual GPU buffer');const sub=m.b.v.subarray(first*10,(first+m.n)*10);assert.equal(sub.length,m.n*10,'invalid actual GPU draw range');const v=Buffer.from(sub.buffer,sub.byteOffset,sub.byteLength);parts.push(v);metadata.push({offset,count:m.n});offset+=v.length;}
 return {id,...rest};
});}
const vis=replay(result.visible.concat(carDraws.filter(v=>!v.glass))),shadow=replay(result.shadow.concat(carDraws.filter(v=>!v.glass))),glass=replay(carDraws.filter(v=>v.glass));const file=process.argv[5]||'actual_capture';
fs.writeFileSync(file+'.bin',Buffer.concat(parts));fs.writeFileSync(file+'.json',JSON.stringify({visible:vis,shadow,glass,meshes:metadata,eye:result.eye,target:c.aim,people:result.people,traffic:result.traffic,crashPreview:c.crashPreview}));
console.log('Textured original vehicles',carDraws.filter(v=>v.sourceTexture&&!v.glass).map(v=>v.sourceTexture));console.log('Medium source facade extra triangles',result.mediumRelief);console.log('Real draw calls captured, warm visible',vis.length,'shadow',shadow.length,'unique GPU meshes',metadata.length,'triangles in distinct buffers',metadata.reduce((n,m)=>n+m.count/3,0),'actual nearby people',result.people.length,'traffic',result.traffic.length);
