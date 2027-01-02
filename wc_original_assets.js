// Asset geometry derived from Theo's uploaded GLBs. Shared GPU buffers, no duplicated vertex data per placement.
var wcOriginalPack=null,wcOriginalPromise=null,wcOriginalGPU=new Map(),wcOriginalEye=[0,0,0],wcOriginalFallback=null;
function wcAssetHash(x,z,s=0){let a=Math.sin(x*12.9898+z*78.233+s*17.731)*43758.5453;return a-Math.floor(a);}
function wcOriginalLoad(){
 if(!wcOriginalPromise)wcOriginalPromise=fetch('/assets/wc-original-v1.pack?v=source-lod3').then(r=>{if(!r.ok)throw Error('Asset HTTP '+r.status);return r.arrayBuffer();}).then(buf=>{
  const dv=new DataView(buf),len=dv.getUint32(0,true);
  if(len>100000||len+4>buf.byteLength)throw Error('Asset header');
  const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,len))),start=4+len;
  for(const a of meta)if(a.count%3||a.count<3||start+a.offset+a.count*13>buf.byteLength||a.span.some(x=>!Number.isFinite(x)||x<=0))throw Error('Asset geometry');
  wcOriginalPack={dv,meta,start};return true;
 }).catch(e=>{console.warn('Wurst City original assets:',e);return false;});
 return wcOriginalPromise;
}
// Detail budget and batched original-source tree/furniture silhouettes.
// No generated ellipsoid trees. Position, material tags, alpha UV, lights,
// colliders and registered world placement are unchanged.
var wcSourceDecoded=new Map(),wcFurnitureBatchCache=new Map(),wcFurnitureBatchBytes=0;
function wcOriginalVertices(a){
 const old=wcSourceDecoded.get(a.name);if(old)return old;
 const {dv,start}=wcOriginalPack;let vertices=new Float32Array(a.count*10),tags=[0,35.15,35.35,/^lamp(?:_|$)/.test(a.kind)?5.26:4.12,/^(lamp|bin|hydrant|bench)/.test(a.kind)?33.76:33.7,35.18,/^lamp(?:_|$)/.test(a.kind)?5.26:5];
 // RGB is stored as bytes. Calculate the identical transfer for each of the
 // 256 possible values once, in double precision before the final Float32 write.
 const srgb=wcOriginalVertices.srgb||(wcOriginalVertices.srgb=Float64Array.from({length:256},(_,byte)=>{const lin=byte/255;return lin<=.0031308?12.92*lin:1.055*Math.pow(lin,1/2.4)-.055;}));
 for(let i=0;i<a.count;i++){let p=start+a.offset+i*13,q=i*10;const tag=dv.getUint8(p+12);
  for(let k=0;k<3;k++){
   vertices[q+k]=dv.getUint16(p+k*2,true)*a.span[k]/65535-(k===1?0:a.span[k]*.5);
   vertices[q+3+k]=dv.getInt8(p+6+k)/127;
   const byte=dv.getUint8(p+9+k);vertices[q+6+k]=tag===5?byte/255:srgb[byte];
  }
  vertices[q+9]=tags[tag]||0;
 }
 vertices=wcHouseVertices(a,vertices);
 if(a.kind!=='house')wcSourceDecoded.set(a.name,vertices);
 return vertices;
}
// A source pack is immutable after validation. Index by pack identity, preserving
// the original first-match behavior and returning null while loading.
var wcOriginalMetaPack=null,wcOriginalMetaIndex=new Map();
function wcOriginalMeta(name){
 if(!wcOriginalPack)return null;
 if(wcOriginalMetaPack!==wcOriginalPack){
  wcOriginalMetaIndex=new Map();for(const m of wcOriginalPack.meta)if(!wcOriginalMetaIndex.has(m.name))wcOriginalMetaIndex.set(m.name,m);
  wcOriginalMetaPack=wcOriginalPack;
 }
 return wcOriginalMetaIndex.get(name)||null;
}
function wcFurnitureTier(q=quality){
 // A selected source model tier never changes because a frame was slow.
 // Auto uses the fixed High source tier; Performance is an explicit choice.
 return q>=3?3:q===1?1:2;
}
function wcFurniturePick(a,d,tier=3,shadow=false){
 // Actual source meshes in all distance tiers. The smallest bins fall below
 // a few pixels after 60m; tree and lamp silhouettes remain beyond that.
 let name;
 if(a.kind==='tree'){
  if(shadow)name=d<13?'tree_mid':d<29?'tree_far':'tree_tiny';
  else if(tier===3)name=d<17?'tree_near':d<31?'tree_mid':d<49?'tree_far':d<77?'tree_ultra':'tree_tiny';
  else if(tier===2)name=d<10?'tree_near':d<24?'tree_mid':d<37?'tree_far':d<57?'tree_ultra':'tree_tiny';
  else name=d<13?'tree_far':d<32?'tree_ultra':'tree_tiny';
 }else if(a.kind==='lamp'){
  if(shadow)name=d<12?'street_lamp_01_lamp_far':'street_lamp_01_tiny';
  else if(tier===3)name=d<14?'street_lamp_01_lamp':d<31?'street_lamp_01_lamp_far':d<58?'street_lamp_01_ultra':'street_lamp_01_tiny';
  else if(tier===2)name=d<10?'street_lamp_01_lamp':d<20?'street_lamp_01_lamp_far':d<40?'street_lamp_01_ultra':'street_lamp_01_tiny';
  else name=d<18?'street_lamp_01_ultra':'street_lamp_01_tiny';
 }else if(a.kind==='hydrant'||a.kind==='bench'){
  if(d>(a.kind==='hydrant'?55:78))return null;
  const prefix=a.kind==='hydrant'?'fire_hydrant_hydrant':'modular_street_seating_bench';
  name=prefix+(shadow||tier===1||d>22?'_tiny':tier===3&&d<9?'':'_far');
  return wcOriginalMeta(name);
 }else if(a.kind==='bin'){
  if(shadow)name=d<12?'metal_trash_can_far':'metal_trash_can_ultra';
  else if(tier===3)name=d<9?'metal_trash_can_bin':d<25?'metal_trash_can_far':'metal_trash_can_ultra';
  else if(tier===2)name=d<7?'metal_trash_can_bin':d<18?'metal_trash_can_far':'metal_trash_can_ultra';
  else name=d<8?'metal_trash_can_far':'metal_trash_can_ultra';
 }
 return wcOriginalMeta(name)||(a.kind==='tree'?wcOriginalMeta('tree_far'):a.kind==='lamp'?wcOriginalMeta('street_lamp_01_lamp_far'):wcOriginalMeta('metal_trash_can_bin'));
}
function wcFurnitureTiny(a){
 if(a.kind==='hydrant'||a.kind==='bench')return wcOriginalMeta(a.kind==='hydrant'?'fire_hydrant_hydrant_tiny':'modular_street_seating_bench_tiny');
 return wcOriginalMeta(a.kind==='tree'?'tree_tiny':a.kind==='lamp'?'street_lamp_01_tiny':'metal_trash_can_ultra')||wcFurniturePick(a,100,1);
}
function wcFurnitureIndividual(a,meta,ox=0,oy=0,oz=0){
 if(!meta)return;
 const d=Math.hypot(a.x+ox-wcOriginalEye[0],a.z+oz-wcOriginalEye[2]);
 let model=wcOriginalColdDemand(meta,d);
 // Only a genuinely pending source upload may temporarily show the original
 // compact silhouette. Once resident, the selected full source never changes.
 if(!model){const compact=wcFurnitureTiny(a);if(compact){model=wcOriginalColdDemand(compact,d+.5);meta=compact;}}
 if(!model)return;
 const scale=a.kind==='tree'?Array(3).fill(a.h/meta.span[1]):[a.sx||1,a.sy||1,a.sz||1];
 draw(model,a.x+ox,a.y+oy,a.z+oz,a.a||0,white,scale);
}
function wcFurnitureCells(t){
 if(t.wcFurnitureCells)return t.wcFurnitureCells;
 const cells=new Map(),size=32;
 for(const a of t.wcTreeOriginal||[]){
  if(!['tree','lamp','bin','hydrant','bench'].includes(a.kind))continue;
  const x=Math.floor(a.x/size)*size,z=Math.floor(a.z/size)*size,k=x+','+z;
  let c=cells.get(k);if(!c){c={x,z,list:[],gpu:new Map()};cells.set(k,c);}
  c.list.push(a);
 }
 return t.wcFurnitureCells=[...cells.values()];
}
function wcFurnitureCellDistance(cell,eye){
 const d=Math.hypot(Math.max(cell.x-eye[0],0,eye[0]-cell.x-32),Math.max(cell.z-eye[2],0,eye[2]-cell.z-32));
 return d;
}
function wcFurnitureDropRecord(r){
 if(bound===r.mesh)bound=null;gl.deleteBuffer(r.mesh.b);
 r.cell.gpu.delete(r.key);wcFurnitureBatchCache.delete(r);wcFurnitureBatchBytes-=r.bytes;
}
function wcFurnitureDisposeTile(t){
 wcCanopyDisposeTile(t);
 for(const cell of t.wcFurnitureCells||[])for(const r of [...cell.gpu.values()])wcFurnitureDropRecord(r);
 t.wcFurnitureCells=null;
}
function wcFurnitureBake(items){
 const n=items.reduce((s,t)=>s+t[1].count,0),v=new Float32Array(n*10);let at=0;
 for(const [a,meta] of items){
  const src=wcOriginalVertices(meta),sx=a.kind==='tree'?a.h/meta.span[1]:a.sx||1,sy=a.kind==='tree'?sx:a.sy||1,sz=a.kind==='tree'?sx:a.sz||1,c=Math.cos(a.a||0),s=Math.sin(a.a||0);
  // Same world pose as shader ry(v,a); inverse-transpose normal scaling.
  // C.rg is encoded source alpha UV for leaf triangles and is never remapped.
  for(let i=0;i<src.length;i+=10,at+=10){
   const x=src[i]*sx,z=src[i+2]*sz,nx=src[i+3]/sx,nz=src[i+5]/sz;
   v[at]=a.x+c*x+s*z;v[at+1]=(a.y||0)+src[i+1]*sy;v[at+2]=a.z-s*x+c*z;
   v[at+3]=c*nx+s*nz;v[at+4]=src[i+4]/sy;v[at+5]=-s*nx+c*nz;
   v[at+6]=src[i+6];v[at+7]=src[i+7];v[at+8]=src[i+8];v[at+9]=src[i+9];
  }
 }
 return v;
}
function wcFurnitureBatch(cell,key,items){
 let r=cell.gpu.get(key);
 if(r){wcFurnitureBatchCache.delete(r);wcFurnitureBatchCache.set(r,r);return r.mesh;}
 if(!items.length)return null;
 const v=wcFurnitureBake(items),n=v.length/10;
 const b=gl.createBuffer();if(!b)return null;gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;
 const mesh={b,n,wcOriginalBatch:true},bytes=v.byteLength;
 r={cell,key,mesh,bytes};cell.gpu.set(key,r);wcFurnitureBatchCache.set(r,r);wcFurnitureBatchBytes+=bytes;
 // Bounded shared batch memory, old tile buffers explicitly freed on stream
 // eviction and all other old batches evicted by true LRU.
 while(wcFurnitureBatchBytes>32*1024*1024||wcFurnitureBatchCache.size>180){
  const old=wcFurnitureBatchCache.keys().next().value;if(old===r)break;wcFurnitureDropRecord(old);
 }
 return mesh;
}
// Near source furniture stays unchanged. New City's distant greenery uses the
// exact existing tree_tiny mesh, baked into 128m groups with 32m ownership
// ranges. No fabricated tree placements, textures, impostors, or extra passes.
const wcCanopyCache=new Map();let wcCanopyBytes=0;
const wcCanopyFrame={eye:null,tier:0,uploads:0,tris:0,draws:0,selection:null};
function wcCanopyBegin(eye,tier){
 // The geographic renderer passes one camera.e array to every tile each frame.
 // Shadow draws do not consume the visible canopy budget.
 if(wcCanopyFrame.eye!==eye||wcCanopyFrame.tier!==tier){wcCanopyFrame.eye=eye;wcCanopyFrame.tier=tier;wcCanopyFrame.selection=null;wcCanopyFrame.uploads=2;wcCanopyFrame.tris=[0,64000,112000,180000][tier];wcCanopyFrame.draws=[0,48,72,96][tier];}
}
function wcCanopyGroups(t){
 if(t.wcCanopyGroups)return t.wcCanopyGroups;
 const by=new Map();
 for(const c of wcFurnitureCells(t)){
  const trees=c.list.filter(a=>a.kind==='tree');if(!trees.length)continue;
  const x=Math.floor(c.x/128)*128,z=Math.floor(c.z/128)*128,k=x+','+z;
  if(!by.has(k))by.set(k,{x,z,rows:[]});by.get(k).rows.push({cell:c,trees});
 }
 const groups=[];
 for(const q of by.values()){
  q.rows.sort((a,b)=>a.cell.z-b.cell.z||a.cell.x-b.cell.x);
  let group=null,n=0;
  for(const row of q.rows){
   // Bound individual upload size without splitting normal source cells.
   if(!group||n+row.trees.length>64){group={x:q.x,z:q.z,rows:[],record:null};groups.push(group);n=0;}
   group.rows.push(row);n+=row.trees.length;
  }
 }
 return t.wcCanopyGroups=groups;
}
function wcCanopyDrop(group){
 const r=group.record;if(!r)return;if(bound===r.mesh)bound=null;
 gl.deleteBuffer(r.mesh.b);group.record=null;wcCanopyCache.delete(group);wcCanopyBytes-=r.bytes;
}
function wcCanopyDisposeTile(t){for(const g of t.wcCanopyGroups||[])wcCanopyDrop(g);t.wcCanopyGroups=null;}
function wcCanopyMesh(group,meta){
 if(group.record){const r=group.record;wcCanopyCache.delete(group);wcCanopyCache.set(group,r);return r;}
 if(wcCanopyFrame.uploads<=0)return null;
 const items=[];let first=0;for(const row of group.rows){row.first=first;row.count=row.trees.length*meta.count;first+=row.count;for(const a of row.trees)items.push([a,meta]);}
 const bytes=first*40;if(!first||bytes>2*1024*1024)return null;
 const v=wcFurnitureBake(items),b=gl.createBuffer();if(!b)return null;
 gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;wcCanopyFrame.uploads--;
 const r={mesh:{b,n:first,wcOriginalBatch:true},bytes};group.record=r;wcCanopyCache.set(group,r);wcCanopyBytes+=bytes;
 while(wcCanopyBytes>32*1024*1024||wcCanopyCache.size>100){const old=wcCanopyCache.keys().next().value;if(old===group)break;wcCanopyDrop(old);}
 return r;
}
// Reserve nearest source cells across *all* currently drawn tiles before any
// tile spends the frame's draw/geometry budget (not one quota per tile).
function wcCanopyPrepare(tiles,eye,tier,p){
 wcCanopyBegin(eye,tier);if(!wcOriginalPack||!wcTreeLeafBind())return;
 const meta=wcOriginalMeta('tree_tiny');if(!meta)return;
 const radius=tier===3?520:tier===2?400:280,farRing=tier===3?73:tier===2?58:32,rows=[];
 for(const t of tiles){const b=t.bounds;if(p&&(p.x<b[0]-1050||p.x>b[2]+1050||p.z<b[1]-1050||p.z>b[3]+1050))continue;
  for(const g of wcCanopyGroups(t))for(const row of g.rows){const d=wcFurnitureCellDistance(row.cell,eye);if(d>=farRing&&d<radius)rows.push({row,g,d});}}
 rows.sort((a,b)=>a.d-b.d);const chosen=new Set(),groups=new Set();let reserve=wcCanopyFrame.tris;
 for(const {row,g} of rows){const tris=row.trees.length*meta.count/3;if(tris>reserve)continue;reserve-=tris;chosen.add(row);groups.add(g);}
 wcCanopyFrame.selection=chosen;
 // Cold geometry uploads follow the same nearest-first order. No hidden or
 // unselected cell is made solid merely because its shared VBO is resident.
 for(const g of groups){if(wcCanopyFrame.uploads<=0)break;if(!g.record)wcCanopyMesh(g,meta);}
}
function wcCanopyDrawTile(t,eye,tier,farRing){
 const claimed=new Set(),meta=wcOriginalMeta('tree_tiny');if(!meta)return claimed;
 wcCanopyBegin(eye,tier);
 const radius=tier===3?520:tier===2?400:280;
 const groups=wcCanopyGroups(t).map(g=>({g,d:Math.hypot(Math.max(g.x-eye[0],0,eye[0]-g.x-128),Math.max(g.z-eye[2],0,eye[2]-g.z-128))})).filter(q=>q.d<radius).sort((a,b)=>a.d-b.d);
 cc45Range(radius-65,radius);
 for(const {g} of groups){
  if(wcCanopyFrame.tris<meta.count/3||wcCanopyFrame.draws<=0)break;
  const selected=new Set();let reserve=wcCanopyFrame.tris;
  // Ownership is whole source cell: coarse coverage never overlays the
  // normal near tree geometry. If a batch is pending, retain old near trees.
  for(const row of g.rows){const d=wcFurnitureCellDistance(row.cell,eye),tris=row.trees.length*meta.count/3;
   if(d<farRing||d>=radius||tris>reserve||(wcCanopyFrame.selection&&!wcCanopyFrame.selection.has(row)))continue;reserve-=tris;selected.add(row);}
  if(!selected.size)continue;const r=wcCanopyMesh(g,meta);if(!r)continue;
  let first=-1,count=0,rows=[];
  function flush(){if(!count)return;if(wcCanopyFrame.draws>0){draw({b:r.mesh.b,n:count,wcFirst:first,wcCanopyBatch:true});wcCanopyFrame.draws--;wcCanopyFrame.tris-=count/3;
   // Source collision remains disabled for rows that have not actually drawn.
   for(const row of rows){claimed.add(row.cell);for(const a of row.trees)a.wcContactVisible=true;}}
   first=-1;count=0;rows=[];}
  for(const row of g.rows){if(!selected.has(row)){flush();continue;}if(first<0)first=row.first;count+=row.count;rows.push(row);}flush();
 }
 cc45Range();return claimed;
}

function wcFurnitureDrawTile(t,eye,shadow=false,newCity=false){
 wcOriginalLoad();if(!wcTreeLeafBind()||!wcOriginalPack)return;
 const tier=wcFurnitureTier(),radius=shadow?62:tier===3?142:tier===2?123:94;
 const threshold=shadow?20:tier===3?34:tier===2?25:16;
 const farRing=shadow?36:tier===3?73:tier===2?58:32;
 // The geographic world mode is IIFE-private. It is passed explicitly by
 // wcLocalDrawTile; a global typeof test silently disables real browser trees.
 const canopy=!shadow&&newCity?wcCanopyDrawTile(t,eye,tier,farRing):null;
 const cells=wcFurnitureCells(t).map(c=>[c,wcFurnitureCellDistance(c,eye)]).filter(x=>x[1]<=radius+5).sort((a,b)=>a[1]-b[1]);
 const budget={tree:tier===3?2:tier===2?1:0,lamp:tier===3?3:tier===2?1:0,bin:tier===3?2:tier===2?1:0,hydrant:tier===3?2:0,bench:tier===3?2:0};
 let builds=shadow?5:tier===3?9:7;
 // Distance fade is continuous toward fog, rather than pixel-level reveal;
 // each spatial cell owns every source placement exactly once.
 cc45Range(shadow?0:radius-21,radius);
 for(const [cell,d] of cells){
  if(d<threshold){
   const near=cell.list.map(a=>[a,Math.hypot(a.x-eye[0],a.z-eye[2])]).sort((a,b)=>a[1]-b[1]);
   for(const [a,dist] of near){
    if(dist>radius+5||(a.kind==='bin'&&dist>65))continue;
    let m=wcFurniturePick(a,dist,tier,shadow);if(!m)continue;
    const full=['tree_near','street_lamp_01_lamp','metal_trash_can_bin','fire_hydrant_hydrant','modular_street_seating_bench'].includes(m.name);
    if(full&&budget[a.kind]--<=0)m=wcFurniturePick(a,Math.max(dist,a.kind==='tree'?(tier===3?17:10):a.kind==='lamp'?(tier===3?14:10):9),tier,shadow);
    wcFurnitureIndividual(a,m);
   }
   continue;
  }
  // Cells outside detailed radius are merged into one static GPU draw.
  // Source minimum distance selects one complete tier, no double-render.
  const tiny=d>=farRing,treeClaimed=canopy?.has(cell),suffix=(d>78?'-no-small':d>55?'-no-bins':'-bins')+(treeClaimed?'-no-tree':''),key=(tiny?'tiny':'ultra')+suffix;
  // A populated GPU batch already owns the exact visible source parts. Reuse
  // its mesh and touch the same LRU before allocating any per-placement list.
  if(cell.gpu.has(key)){draw(wcFurnitureBatch(cell,key,[]));continue;}
  const fallbackKey='tiny'+suffix;
  if(!tiny&&builds<=0&&cell.gpu.has(fallbackKey)){draw(wcFurnitureBatch(cell,fallbackKey,[]));continue;}
  const items=[];
  for(const a of cell.list){
   if(treeClaimed&&a.kind==='tree'||(a.kind==='bin'||a.kind==='hydrant')&&d>55||a.kind==='bench'&&d>78)continue;
   const m=tiny||a.kind==='hydrant'||a.kind==='bench'?wcFurnitureTiny(a):a.kind==='tree'?wcOriginalMeta('tree_ultra'):a.kind==='lamp'?wcOriginalMeta('street_lamp_01_ultra'):wcOriginalMeta('metal_trash_can_ultra');
   if(m)items.push([a,m]);
  }
  if(!items.length)continue;
  let mesh=null;
  // Cold entry must not issue hundreds of individual far draws. Every cell
  // has an original silhouette batch immediately; promote a bounded number
  // of those small batches to the richer ultra tier per frame.
  if(tiny||builds>0){if(!tiny)builds--;mesh=wcFurnitureBatch(cell,key,items);}
  else{
   const fallback=items.map(([a])=>[a,wcFurnitureTiny(a)]).filter(x=>x[1]);
   mesh=wcFurnitureBatch(cell,fallbackKey,fallback);
  }
  if(mesh)draw(mesh);
 }
 cc45Range();
}

function wcOriginalMesh(a){
 if(wcOriginalGPU.has(a.name))return wcOriginalGPU.get(a.name);
 const vertices=wcOriginalVertices(a),buf=gl.createBuffer();if(!buf)return null;gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);bound=null;
 const model={b:buf,n:vertices.length/10};wcOriginalGPU.set(a.name,model);return model;
}
// Actual source models are immutable. Materialize at most one previously
// unseen model per game render interval (the authored pack's largest model
// fits inside a 2 MB decoded vertex buffer). Keep ready source models stable.
var wcOriginalColdActive=false,wcOriginalColdQueue=new Map(),wcOriginalColdSerial=0,wcOriginalColdWorld=null,wcOriginalColdPack=null,wcOriginalColdDoor=null;
const wcOriginalHouseCache=new WeakMap();
function wcOriginalHouseChoice(a,w,d){
 if(!wcOriginalPack)return null;
 const old=wcOriginalHouseCache.get(a);
 if(old&&old.pack===wcOriginalPack&&old.w===w&&old.d===d&&old.h===a.h&&old.x===a.x&&old.z===a.z)return old.model;
 const choices=wcOriginalPack.meta.filter(m=>m.kind==='house'&&m.span[1]/a.h>.55&&m.span[1]/a.h<1.6&&m.span[0]/w>.40&&m.span[0]/w<2.8&&m.span[2]/d>.40&&m.span[2]/d<2.8);
 const model=choices.length?choices[Math.floor(wcAssetHash(a.x,a.z,7)*choices.length)]:null;
 wcOriginalHouseCache.set(a,{pack:wcOriginalPack,w,d,h:a.h,x:a.x,z:a.z,model});return model;
}
function wcOriginalColdDemand(meta,dist=1000){
 if(!meta)return null;
 if(wcOriginalGPU.has(meta.name))return wcOriginalGPU.get(meta.name);
 // Standalone tools can still render the original source synchronously.
 if(!wcOriginalColdActive)return wcOriginalMesh(meta);
 const old=wcOriginalColdQueue.get(meta.name);
 const priority=Number.isFinite(dist)?dist:1000;
 wcOriginalColdQueue.set(meta.name,{meta,dist:Math.min(priority,old?.dist??Infinity),serial:wcOriginalColdSerial});
 return null;
}
function wcOriginalColdFrame(world,door=null,allowUpload=true){
 wcOriginalColdActive=true;wcOriginalColdSerial++;
 if(!wcOriginalPack){wcOriginalLoad();return;}
 if(wcOriginalColdWorld!==world||wcOriginalColdPack!==wcOriginalPack){
  wcOriginalColdWorld=world;wcOriginalColdPack=wcOriginalPack;wcOriginalColdDoor=null;wcOriginalColdQueue.clear();
  // Small source silhouettes are cheap insurance during first outdoor entry.
  for(const name of ['tree_tiny','street_lamp_01_tiny','metal_trash_can_ultra','tree_ultra','street_lamp_01_ultra','fire_hydrant_hydrant_tiny','modular_street_seating_bench_tiny'])wcOriginalColdDemand(wcOriginalMeta(name),180);
 }
 // While standing inside the real house, queue the exact exterior models
 // already registered near its doorway. No invented placement or collision.
 if(door&&world&&Number.isFinite(door.x)&&Number.isFinite(door.z)&&(!wcOriginalColdDoor||wcOriginalColdDoor.x!==door.x||wcOriginalColdDoor.z!==door.z)){
  wcOriginalColdDoor={x:door.x,z:door.z};
  for(const c of [...(world.chunks||[]),...(world.detailChunks||[])]){
   if(Number.isFinite(c.x)&&Math.abs(c.x-door.x)>250||Number.isFinite(c.z)&&Math.abs(c.z-door.z)>250)continue;
   for(const a of c.m?.wcOriginal||[]){
    const d=Math.hypot(a.x-door.x,a.z-door.z);if(d>145)continue;
    if(a.kind==='house'&&d<125){const swap=!a.local&&Math.abs(Math.sin(a.a))>.5,w=swap?a.d:a.w,z=swap?a.w:a.d;wcOriginalColdDemand(wcOriginalHouseChoice(a,w,z),d);}
    else if(['tree','lamp','bin','hydrant','bench'].includes(a.kind))wcOriginalColdDemand(wcFurniturePick(a,d,wcFurnitureTier(),false),d);
   }
  }
 }
 // Prioritize the closest requested source. This work runs once before the
 // frame, not inside a per-object draw; an old cached model never reuploads.
 let next=null;
 for(const [key,row] of wcOriginalColdQueue){
  if(wcOriginalGPU.has(key)){wcOriginalColdQueue.delete(key);continue;}
  if(!next||row.dist<next[1].dist||row.dist===next[1].dist&&row.serial>next[1].serial)next=[key,row];
 }
 if(next&&allowUpload){wcOriginalColdQueue.delete(next[0]);try{wcOriginalMesh(next[1].meta);}catch(e){console.warn('Wurst City source upload deferred:',next[0],e);}return true;}return false;
}
function wcRegisterStreetFurniture(b,kind,x,y,z,a=0,sy=1,sx=1,sz=1){
 (b.wcOriginal||(b.wcOriginal=[])).push({kind,x,y,z,a,sy,sx,sz});
}
function wcRegisterTree(b,x,y,z,seed,height=0){
 const h=height||6.4+wcAssetHash(x,z,seed)*2.1;
 (b.wcOriginal||(b.wcOriginal=[])).push({kind:'tree',x,y,z,h,a:wcAssetHash(x,z,8)*Math.PI*2});
}
// The inspected original GLBs have their entrance/window facade along local +Z.
function wcRegisterHouse(b,x,y,z,w,h,d,a=0,local=false){
 if(Math.min(w,d,h)<4||Math.max(w,d)>35||h>29||w/d>2.1||d/w>2.1)return false;
 const placement={kind:'house',x,y,z,w,h,d,a,local};
 (b.wcOriginal||(b.wcOriginal=[])).push(placement);
 return placement;
}
function wcRoadPoint(p){return Array.isArray(p)?p:[p.x,p.z];}
function wcRoadSegments(roads){
 const out=[];
 for(const road of roads||[]){if(road.water||road.bridge)continue;const pts=road.points||road.pts||[];
  for(let i=1;i<pts.length;i++){const a=wcRoadPoint(pts[i-1]),b=wcRoadPoint(pts[i]);if(![...a,...b].every(Number.isFinite))continue;const dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;if(l>.001)out.push({a,dx,dz,l,w:Math.max(0,Number(road.w)||0)});}
 }
 return out;
}
function wcFacadeRoadScore(x,z,nx,nz,segments){
 let best=Infinity;
 for(const r of segments){const t=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l)),vx=r.a[0]+t*r.dx-x,vz=r.a[1]+t*r.dz-z,dist=Math.hypot(vx,vz);
  if(!dist)continue;const facing=(vx*nx+vz*nz)/dist;
  // Roads behind the facade must not win merely because their centreline is close.
  if(facing<=.12)continue;
  const score=Math.max(0,dist-r.w/2)+12*(1-facing);
  if(score<best)best=score;
 }
 return best;
}
function wcHouseStreetAngle(x,z,roads,w=0,d=0){
 const segs=wcRoadSegments(roads);let best=Infinity,angle=0;
 for(const a of [0,Math.PI/2,Math.PI,-Math.PI/2]){
  const nx=Math.sin(a),nz=Math.cos(a),r=Math.abs(nx)>.5?w/2:d/2,score=wcFacadeRoadScore(x+nx*r,z+nz*r,nx,nz,segs);
  if(score<best){best=score;angle=a;}
 }
 return angle;
}
function wcHouseLot(f,segments,neighbors=[],entry=null){
 if(f.rings.length!==1||f.rings[0].length!==4||f.base>.1)return null;
 const r=f.rings[0],x=r.reduce((v,p)=>v+p[0],0)/4,z=r.reduce((v,p)=>v+p[1],0)/4;
 const edges=r.map((p,i)=>{const q=r[(i+1)%4],dx=q[0]-p[0],dz=q[1]-p[1],w=Math.hypot(dx,dz);return {p,q,dx,dz,w};});
 // Fit only genuine rectangles, including rotated lots. No bounding-box overhang.
 if(edges.some((e,i)=>e.w<4||Math.abs(e.dx*edges[(i+1)%4].dx+e.dz*edges[(i+1)%4].dz)>e.w*edges[(i+1)%4].w*.015||Math.abs(e.w-edges[(i+2)%4].w)>.10))return null;
 let best=null,scoreBest=Infinity;
 const inside=(X,Z,ring)=>{let hit=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],q=ring[j];if((a[1]>Z)!==(q[1]>Z)&&X<(q[0]-a[0])*(Z-a[1])/(q[1]-a[1])+a[0])hit=!hit;}return hit;};
 for(let i=0;i<4;i++){const e=edges[i],fx=(e.p[0]+e.q[0])/2,fz=(e.p[1]+e.q[1])/2,d=edges[(i+1)%4].w,nx=(fx-x)/(d/2),nz=(fz-z)/(d/2),a=Math.atan2(nx,nz);
  const blocked=[1,2].some(k=>neighbors.some(o=>o!==f&&o.base<2&&fx+nx*k>=o.b[0]&&fx+nx*k<=o.b[2]&&fz+nz*k>=o.b[1]&&fz+nz*k<=o.b[3]&&inside(fx+nx*k,fz+nz*k,o.rings[0])));
  if(blocked&&!entry)continue;if(entry&&i!==entry.edge)continue;
  const score=entry?entry.score:wcFacadeRoadScore(fx,fz,nx,nz,segments);
  if(score<scoreBest){scoreBest=score;best={x,z,w:e.w,d,a,fx,fz};}
 }
 return best;
}
function wcOriginalRect(f){ // compatibility: use same perpendicularity test without requiring a road
 if(f.rings.length!==1||f.rings[0].length!==4||f.base>.1)return false;
 const r=f.rings[0],e=r.map((p,i)=>[r[(i+1)%4][0]-p[0],r[(i+1)%4][1]-p[1]]);
 return e.every((v,i)=>{const t=e[(i+1)%4],o=e[(i+2)%4],n=Math.hypot(...v);return n>=4&&Math.abs(v[0]*t[0]+v[1]*t[1])<=n*Math.hypot(...t)*.015&&Math.abs(n-Math.hypot(...o))<=.10;});
}
function wcOriginalFallbackMesh(kind){
 if(!wcOriginalFallback)wcOriginalFallback={};
 if(wcOriginalFallback[kind])return wcOriginalFallback[kind];
 const b=new Mesh();
 if(kind==='tree'){b.box(0,0,0,.24,.68,.24,[.35,.25,.16]);b.ell(0,.68,0,.42,.33,.40,[.24,.39,.17],7,4);}
 else if(kind==='lamp'){b.box(0,0,0,.24,.18,.24,[.23,.25,.25],33.7);b.box(0,.18,0,.10,2.95,.10,[.12,.14,.15],33.7);b.box(0,3.13,0,.31,.40,.31,[.94,.83,.57],5.26);b.box(0,3.52,0,.34,.10,.34,[.12,.14,.15],33.7);}
 else if(kind==='bin'){b.ell(0,.43,0,.27,.43,.27,[.24,.26,.26],12,4,33.7);}
 else{b.box(0,0,0,1,1,1,[.71,.69,.65],33.5);for(let y of [.24,.49,.74])for(let x of [-.30,0,.30]){b.box(x,y,.502,.16,.13,.008,[.20,.31,.36],4.12);b.box(x,y,-.502,.16,.13,.008,[.20,.31,.36],4.12);b.box(.502,y,x,.008,.13,.16,[.20,.31,.36],4.12);b.box(-.502,y,x,.008,.13,.16,[.20,.31,.36],4.12);}}
 const m=b.upload();bound=null;return wcOriginalFallback[kind]=m;
}
// Source leaf UV is encoded directly in C.rg, tag 35.18. Other models retain original RGB convention.
var wcTreeLeafReady=false,wcTreeLeafAsked=false,wcTreeLeafRetryAt=0,wcTreeLeafAttempts=0,wcTreeLeafTexture=null,wcTreeLeafProgram=null,wcTreeLeafOnLoc=null,wcTreeLeafTexLoc=null;
function wcTreeLeafBind(){
 if(typeof Image==='undefined'||!gl.getParameter)return false;
 const prog=gl.getParameter(gl.CURRENT_PROGRAM);
 if(!prog)return false;
 if(prog!==wcTreeLeafProgram){wcTreeLeafProgram=prog;wcTreeLeafOnLoc=gl.getUniformLocation(prog,'wcTreeLeafOn');wcTreeLeafTexLoc=gl.getUniformLocation(prog,'wcTreeLeafTex');}
 if(wcTreeLeafOnLoc===null||wcTreeLeafTexLoc===null)return false;
 if(!wcTreeLeafAsked&&wcTreeLeafAttempts<4&&Date.now()>=wcTreeLeafRetryAt){wcTreeLeafAsked=true;wcTreeLeafAttempts++;const im=new Image();
  im.onload=()=>{const oldUnit=gl.getParameter(gl.ACTIVE_TEXTURE),oldFlip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL);gl.activeTexture(gl.TEXTURE0+7);
   wcTreeLeafTexture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,wcTreeLeafTexture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,oldFlip);gl.activeTexture(oldUnit);wcTreeLeafReady=true;
  };im.onerror=()=>{wcTreeLeafAsked=false;wcTreeLeafRetryAt=Date.now()+1500*(2**Math.max(0,wcTreeLeafAttempts-1));console.warn('Wurst City leaf source texture unavailable');};im.src='/assets/wc-foliage-v4.png';
 }
 gl.uniform1i(wcTreeLeafTexLoc,7);gl.uniform1f(wcTreeLeafOnLoc,wcTreeLeafReady?1:0);
 if(wcTreeLeafReady){if(typeof wcBindSourceTexture==='function')wcBindSourceTexture(gl,7,wcTreeLeafTexture);else{const old=gl.getParameter(gl.ACTIVE_TEXTURE);gl.activeTexture(gl.TEXTURE0+7);gl.bindTexture(gl.TEXTURE_2D,wcTreeLeafTexture);gl.activeTexture(old);}}
 return wcTreeLeafReady;
}
function wcDrawOriginal(list,ox,oy,oz){
 wcOriginalLoad();const leafReady=wcTreeLeafBind();
 for(const a of list){
  const x=a.x+ox,y=a.y+oy,z=a.z+oz,dist=Math.hypot(x-wcOriginalEye[0],z-wcOriginalEye[2]);
  if(a.kind==='tree'){
   // No box placeholder while original alpha atlas/source pack is loading.
   if(wcOriginalPack&&leafReady&&dist<=500)wcFurnitureIndividual(a,wcFurniturePick(a,dist,wcFurnitureTier(),false),ox,oy,oz);
  }else if(a.kind==='lamp'||a.kind==='bin'){
   const max=a.kind==='bin'?65:180;if(wcOriginalPack&&dist<=max)wcFurnitureIndividual(a,wcFurniturePick(a,dist,wcFurnitureTier(),false),ox,oy,oz);
  }else{
   
   let selected=null;const swap=!a.local&&Math.abs(Math.sin(a.a))>.5,w=swap?a.d:a.w,d=swap?a.w:a.d;
   if(wcOriginalPack&&dist<125)selected=wcOriginalHouseChoice(a,w,d);
   const model=wcOriginalColdDemand(selected,dist);
   if(model)draw(model,x,y,z,a.a,white,[w*.98/selected.span[0],a.h/selected.span[1],d*.98/selected.span[2]]);
   else{selected=null;draw(wcOriginalFallbackMesh('house'),x,y,z,a.a,white,[w,a.h,d]);}
   if(dist<145)wcDrawOriginalEntrance(a,selected,x,y,z,w,d);
  }
 }
}
