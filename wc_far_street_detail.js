// Distant real source street poles and bench silhouettes. The ordinary close
// detail path remains authoritative until a complete distance batch draws.
// One world-frame budget across all resident tiles; never a per-tile quota.
const wcStreetFarCache=new Map();let wcStreetFarBytes=0;
const wcStreetFarFrame={eye:null,tier:0,selection:new Set(),uploads:0,tris:0,draws:0};
function wcStreetFarGroups(t){
 if(t.wcStreetFarGroups)return t.wcStreetFarGroups;
 const by=new Map();for(const cell of wcFurnitureCells(t))for(const kind of ['lamp','bench']){
  const objects=cell.list.filter(a=>a.kind===kind);if(!objects.length)continue;
  const x=Math.floor(cell.x/128)*128,z=Math.floor(cell.z/128)*128,key=kind+','+x+','+z;
  if(!by.has(key))by.set(key,{kind,x,z,rows:[]});by.get(key).rows.push({cell,objects});
 }
 const groups=[];for(const root of by.values()){
  root.rows.sort((a,b)=>a.cell.z-b.cell.z||a.cell.x-b.cell.x);let g=null,n=0;
  for(const row of root.rows){if(!g||n+row.objects.length>20){g={kind:root.kind,x:root.x,z:root.z,rows:[],record:null};groups.push(g);n=0;}g.rows.push(row);n+=row.objects.length;}
 }return t.wcStreetFarGroups=groups;
}
function wcStreetFarDrop(g){const r=g.record;if(!r)return;if(bound===r.mesh)bound=null;gl.deleteBuffer(r.mesh.b);g.record=null;wcStreetFarCache.delete(g);wcStreetFarBytes-=r.bytes;}
function wcStreetFarDispose(t){for(const g of t.wcStreetFarGroups||[])wcStreetFarDrop(g);t.wcStreetFarGroups=null;}
function wcStreetFarMeta(kind){return wcOriginalMeta(kind==='lamp'?'street_lamp_01_tiny':'modular_street_seating_bench_tiny');}
function wcStreetFarProfile(kind,tier){
 // The old fixed horizontal cap was 94/123/142m (and 78m for all benches).
 // Preserve near detail; choose far admission by a conservative projected
 // silhouette, not by frame rate or merely by camera altitude.
 return kind==='lamp'?{start:[0,70,94,113][tier],max:[0,250,340,440][tier],span:3.86,pixels:5}:{start:62,max:[0,100,145,185][tier],span:2.45,pixels:8};
}
function wcStreetFarAdmit(row,kind,eye,tier,height){
 const d=wcFurnitureCellDistance(row.cell,eye),p=wcStreetFarProfile(kind,tier);
 if(d<p.start||d>=p.max)return null;
 const vertical=Math.max(0,Math.abs(eye[1])-p.span),projected=height*p.span/(1.155*Math.max(1,Math.hypot(d,vertical)));
 // Retain every existing range and never claim a close source bench/cell.
 const old=kind==='lamp'?[0,94,123,142][tier]:78;
 return d<=old+5||projected>=p.pixels?{d,projected}:null;
}
function wcStreetFarMesh(g,meta){
 if(g.record){const r=g.record;wcStreetFarCache.delete(g);wcStreetFarCache.set(g,r);return r;}
 if(wcStreetFarFrame.uploads<=0)return null;
 const items=[];let first=0;for(const row of g.rows){row.first=first;row.count=row.objects.length*meta.count;first+=row.count;for(const a of row.objects)items.push([a,meta]);}
 const bytes=first*40;if(!first||bytes>2*1024*1024)return null;
 const v=wcFurnitureBake(items),b=gl.createBuffer();if(!b)return null;gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;
 wcStreetFarFrame.uploads--;const r={mesh:{b,n:first},bytes};g.record=r;wcStreetFarCache.set(g,r);wcStreetFarBytes+=bytes;
 while(wcStreetFarBytes>12*1024*1024||wcStreetFarCache.size>50){const old=wcStreetFarCache.keys().next().value;if(old===g)break;wcStreetFarDrop(old);}return r;
}
function wcStreetFarPrepare(tiles,eye,tier,p){
 const f=wcStreetFarFrame;f.eye=eye;f.tier=tier;f.selection=new Set();f.uploads=2;f.tris=[0,18000,32000,48000][tier];f.draws=[0,24,40,52][tier];
 if(!wcOriginalPack)return;const rows=[],height=gl.drawingBufferHeight||720;
 for(const t of tiles){const b=t.bounds;if(p&&(p.x<b[0]-1050||p.x>b[2]+1050||p.z<b[1]-1050||p.z>b[3]+1050))continue;
  for(const g of wcStreetFarGroups(t)){const meta=wcStreetFarMeta(g.kind);if(!meta)continue;for(const row of g.rows){const q=wcStreetFarAdmit(row,g.kind,eye,tier,height);if(q)rows.push({row,g,meta,...q});}}
 }
 // Poles define street rhythm at distance. A bench has lower vertical
 // silhouette, so reserve the nearer, readable benches before distant poles.
 rows.sort((a,b)=>(a.d+(a.g.kind==='bench'?45:0))-(b.d+(b.g.kind==='bench'?45:0)));let reserve=f.tris;const groups=new Set();
 for(const {row,g,meta} of rows){const tris=row.objects.length*meta.count/3;if(tris>reserve)continue;reserve-=tris;f.selection.add(row);groups.add(g);}
 for(const g of groups){if(f.uploads<=0)break;if(!g.record)wcStreetFarMesh(g,wcStreetFarMeta(g.kind));}
}
function wcStreetFarDrawTile(t,eye){
 const f=wcStreetFarFrame;if(f.eye!==eye||!f.selection.size)return null;
 const claimed={lamp:new Set(),bench:new Set()};
 for(const g of wcStreetFarGroups(t)){if(f.draws<=0)break;const meta=wcStreetFarMeta(g.kind);if(!meta||!g.rows.some(row=>f.selection.has(row)))continue;
  const record=wcStreetFarMesh(g,meta);if(!record)continue;const p=wcStreetFarProfile(g.kind,f.tier);cc45Range(p.max-32,p.max);
  let first=-1,count=0,rows=[];function flush(){if(!count)return;if(f.draws>0&&count/3<=f.tris){draw({b:record.mesh.b,n:count,wcFirst:first,wcStreetFarBatch:true});f.draws--;f.tris-=count/3;for(const row of rows){claimed[g.kind].add(row.cell);for(const a of row.objects)a.wcContactVisible=true;}}first=-1;count=0;rows=[];}
  for(const row of g.rows){if(!f.selection.has(row)){flush();continue;}if(first<0)first=row.first;count+=row.count;rows.push(row);}flush();
 }cc45Range();return claimed;
}
