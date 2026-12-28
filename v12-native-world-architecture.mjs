import {mountTheo,mountTheoContains,outsideMountTheoBuildings} from './mount-theo-layout.mjs';
import {createPlazaRuntime} from './v12-plaza-runtime.mjs';
import {architecturalDetails} from './v12-architecture.mjs';
import {parseNativeGLB,nativeVertices,uploadNativeMesh} from './v12-native-mesh.mjs';
import {surfaceIndex,createPavingStreamer} from './v12-paving-runtime.mjs';
const finite=Number.isFinite;
export function footprintDistance(row,asset,x,z){
 const dx=x-row[3],dz=z-row[5],c=Math.cos(row[6]),s=Math.sin(row[6]);
 return Math.hypot(Math.max(0,Math.abs(c*dx-s*dz)-asset.width/2),Math.max(0,Math.abs(s*dx+c*dz)-asset.depth/2));
}
export function footprintIndex(rows,catalog,cell=32){
 const grid=new Map();for(const r of rows){const a=catalog[r[0]];if(!a)throw Error('Missing original asset');const radius=Math.hypot(a.width,a.depth)/2;for(let x=Math.floor((r[3]-radius)/cell);x<=Math.floor((r[3]+radius)/cell);x++)for(let z=Math.floor((r[5]-radius)/cell);z<=Math.floor((r[5]+radius)/cell);z++){const k=x+','+z;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(r);}}
 return {blocked(x,z,radius=.35){for(let i=Math.floor((x-radius)/cell);i<=Math.floor((x+radius)/cell);i++)for(let j=Math.floor((z-radius)/cell);j<=Math.floor((z+radius)/cell);j++)for(const r of grid.get(i+','+j)??[])if(footprintDistance(r,catalog[r[0]],x,z)<radius)return true;return false;}};
}
export function stepWalk(position,dx,dz,{ground,blocked,radius=.35,maxStep=.28,maxSlope=.35}={}){
 if(!position.every(finite)||![dx,dz,radius,maxStep,maxSlope].every(finite)||radius<=0||maxStep<0||maxSlope<0||Math.hypot(dx,dz)>20)throw Error('Invalid walk step');
 let [x,y,z]=position;const n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/Math.min(radius*.5,.15)));const sx=dx/n,sz=dz/n;
 const attempt=(a,b)=>{if(blocked(x+a,z+b,radius))return false;const h=ground(x+a,z+b);if(h===null||!finite(h)||Math.abs(h-y)>Math.min(maxStep,Math.max(.18,.04+Math.hypot(a,b)*maxSlope)))return false;x+=a;z+=b;y=h;return true;};
 for(let i=0;i<n;i++)if(!attempt(sx,sz)){if(sx)attempt(sx,0);if(sz)attempt(0,sz);}return [x,y,z];
}
const get=async(fetcher,url,binary=false,signal)=>{const r=await fetcher(url,{signal});if(!r.ok)throw Error('HTTP '+r.status+' '+url);return binary?r.arrayBuffer():r.json();};
const tileDistance=(o,size,x,z)=>Math.hypot(Math.max(o[0]-x,0,x-o[0]-size),Math.max(o[2]-z,0,z-o[2]-size));
export function foundationNative(row,asset,origin=[0,0,0]){
 const [,,,x,y,z,yaw]=row,c=Math.cos(yaw),s=Math.sin(yaw),w=asset.width/2,d=asset.depth/2,uv=[[-w,-d],[w,-d],[w,d],[-w,d]],v=[];
 for(let k=0;k<2;k++)for(let i=0;i<4;i++){const [u,t]=uv[i];v.push([x+c*u+s*t-origin[0],(k?y:row[8+i]-.025)-origin[1],z-s*u+c*t-origin[2]]);}
 const ids=[4,6,5,4,7,6];for(let i=0;i<4;i++){const j=(i+1)%4;ids.push(i,j,i+4,j,j+4,i+4);}const out=[];for(let i=0;i<ids.length;i+=3){const [a,b,d]=ids.slice(i,i+3).map(j=>v[j]),u=b.map((q,j)=>q-a[j]),t=d.map((q,j)=>q-a[j]),n=[u[1]*t[2]-u[2]*t[1],u[2]*t[0]-u[0]*t[2],u[0]*t[1]-u[1]*t[0]],l=Math.hypot(...n);if(l<1e-10)continue;for(const p of [a,b,d])out.push(...p,...n.map(q=>q/l),.39,.38,.35,0);}return new Float32Array(out);
}
// All asset packs retain original GLB bytes. At most the configured number of decoded
// GPU bytes and source pack bytes are retained. Missing tiles are treated as solid.
export async function createNativeWorld(gl,base,{fetcher=globalThis.fetch,drawRadius=130,collisionRadius=220,maxModelBytes=80*1024*1024,maxPackBytes=24*1024*1024,loadPerUpdate=4,markingManifest=null,plazaManifest=null}={}){
 const url=p=>new URL(p,base).href;
 const [catalog,manifest,paving,terrainData,forestData]=await Promise.all([get(fetcher,url('frontage/catalog.json')),get(fetcher,url('frontage/manifest.json')),get(fetcher,url('paving/manifest.json')),get(fetcher,url(mountTheo.terrainPath),true),get(fetcher,url(mountTheo.forestPath),true)]);
 if(manifest.tileSize!==512||catalog.length!==500||!finite(manifest.maxAssetRadius)||manifest.maxAssetRadius<=0||manifest.files.reduce((n,f)=>n+f.count,0)!==manifest.placements)throw Error('Invalid world manifest');
 const g=parseNativeGLB(terrainData),origin=[0,0,0],terrain=nativeVertices(g,undefined,origin),terrainSurface=surfaceIndex(terrain.vertices,128),terrainMesh=uploadNativeMesh(gl,terrain.vertices),forestMesh=uploadNativeMesh(gl,nativeVertices(parseNativeGLB(forestData)).vertices),roads=createPavingStreamer(gl,paving,url('paving/'),{radius:collisionRadius,maxTiles:16,concurrency:2,fetcher});
 const marking=markingManifest?createPavingStreamer(gl,markingManifest,url("markings/"),{radius:collisionRadius,maxTiles:16,concurrency:2,fetcher,layer:"marking"}):null;
 const plazas=plazaManifest?createPlazaRuntime(gl,plazaManifest,url("plazas/"),{fetcher,radius:collisionRadius}):null;
 const entries=new Map(manifest.files.map(f=>[f.key,f])),chunks=new Map(),packs=new Map(),models=new Map();let packBytes=0,modelBytes=0,busy=false,closed=false,visible=[],errors=[],desired=new Set();
 const evict=(map,limit,total,remove)=>{for(const [k,v] of map){if(total<=limit)break;map.delete(k);total-=v.bytes;remove(v);}return total;};
 function touch(map,key){const x=map.get(key);if(x){map.delete(key);map.set(key,x);}return x;}
 function disposeModel(m){gl.deleteBuffer(m.mesh.b);if(m.detail)gl.deleteBuffer(m.detail.b);}
 async function model(id){let old=touch(models,id);if(old)return old;const a=catalog[id];let p=touch(packs,a.pack);if(!p){const b=await get(fetcher,url('packs/'+a.pack),true);if(closed)return null;p={g:parseNativeGLB(b),bytes:b.byteLength};packs.set(a.pack,p);packBytes+=p.bytes;packBytes=evict(packs,maxPackBytes,packBytes,()=>{});}const v=nativeVertices(p.g,a.sourceNodes,a.anchor).vertices,extra=architecturalDetails(v,a).vertices,bytes=v.byteLength+extra.byteLength;if(bytes>maxModelBytes)throw Error('Model exceeds GPU budget: '+a.id);modelBytes=evict(models,maxModelBytes-bytes,modelBytes,disposeModel);const mesh=uploadNativeMesh(gl,v);let detail=null;try{if(extra.length)detail=uploadNativeMesh(gl,extra);}catch(e){gl.deleteBuffer(mesh.b);throw e;}old={mesh,detail,bytes};models.set(id,old);modelBytes+=old.bytes;return old;}
 async function update(x,z){if(closed||busy)return;busy=true;errors=[];try{
  const r=collisionRadius+manifest.maxAssetRadius,next=[];for(let i=Math.floor((x-r)/512);i<=Math.floor((x+r)/512);i++)for(let j=Math.floor((z-r)/512);j<=Math.floor((z+r)/512);j++){const f=entries.get(i+','+j);if(f&&tileDistance(f.origin,512,x,z)<=r)next.push(f);}
  next.sort((a,b)=>tileDistance(a.origin,512,x,z)-tileDistance(b.origin,512,x,z));desired=new Set(next.map(f=>f.key));for(const [k,c] of chunks)if(!desired.has(k)){if(c.foundation)gl.deleteBuffer(c.foundation.b);chunks.delete(k);}
  const [roadState,markState]=await Promise.all([roads.update(x,z),marking?.update(x,z),plazas?.update(x,z),...next.filter(f=>!chunks.has(f.key)).slice(0,2).map(async f=>{let rows=await get(fetcher,url('frontage/'+f.file));if(closed)return;if(!Array.isArray(rows)||rows.length!==f.count||rows.some(p=>p.length!==12||!p.every(finite)||!catalog[p[0]]||Math.floor(p[3]/512)+','+Math.floor(p[5]/512)!==f.key))throw Error('Invalid frontage tile '+f.key);rows=outsideMountTheoBuildings(rows,catalog);const index=footprintIndex(rows,catalog),parts=rows.map(p=>foundationNative(p,catalog[p[0]],f.origin)),v=new Float32Array(parts.reduce((n,a)=>n+a.length,0));let cursor=0;for(const a of parts){v.set(a,cursor);cursor+=a.length;}const foundation=v.length?uploadNativeMesh(gl,v):null;chunks.set(f.key,{rows,index,origin:f.origin,foundation});})]);
  if(closed)return;
  for(const [name,state] of [["paving",roadState],["marking",markState]])for(const [file,message] of state?.errors??[])errors.push(name+" "+file+": "+message);
  for(const error of plazas?.stats().errors??[])errors.push(error);
  visible=[];const need=new Map();for(const c of chunks.values())for(const p of c.rows){const d=Math.hypot(p[3]-x,p[5]-z);if(d>drawRadius)continue;visible.push(p);need.set(p[0],Math.min(d,need.get(p[0])??Infinity));}
  for(const [id] of [...need].sort((a,b)=>a[1]-b[1]).filter(([id])=>!models.has(id)).slice(0,loadPerUpdate)){await model(id);if(closed)return;}
 }catch(e){if(!closed)errors.push(String(e));}finally{busy=false;}}
 function blocked(x,z,radius=.35){if(mountTheoContains(x,z))return false;if(plazas?.blocked(x,z,radius))return true;const pad=manifest.maxAssetRadius+radius;for(let i=Math.floor((x-pad)/512);i<=Math.floor((x+pad)/512);i++)for(let j=Math.floor((z-pad)/512);j<=Math.floor((z+pad)/512);j++){const k=i+','+j;if(entries.has(k)&&!chunks.has(k))return true;if(chunks.get(k)?.index.blocked(x,z,radius))return true;}return false;}
 function ground(x,z,ceiling=Infinity){if(mountTheoContains(x,z))return terrainSurface.height(x,z,ceiling);const a=terrainSurface.height(x,z,ceiling),b=roads.height(x,z,ceiling);const q=plazas?.height(x,z,ceiling)??null;const valid=[a,b,q].filter(Number.isFinite);return valid.length?Math.max(...valid):null;}
 function draw(drawMesh,offset=[0,0,0]){drawMesh(terrainMesh,-offset[0],-offset[1],-offset[2],0,null,null,1);drawMesh(forestMesh,-offset[0],-offset[1],-offset[2],0,null,null,0);roads.draw((m,x,y,z)=>drawMesh(m,x,y,z,0,null,null,2),offset);marking?.draw(drawMesh,offset);plazas?.draw(drawMesh,offset);for(const c of chunks.values())if(c.foundation)drawMesh(c.foundation,c.origin[0]-offset[0],-offset[1],c.origin[2]-offset[2],0,null,null,4);for(const p of visible){const m=models.get(p[0]);if(m){drawMesh(m.mesh,p[3]-offset[0],p[4]-offset[1],p[5]-offset[2],p[6],null,null,3);if(m.detail)drawMesh(m.detail,p[3]-offset[0],p[4]-offset[1],p[5]-offset[2],p[6],null,null,0);}}}
 function stats(){return {chunks:chunks.size,requested:desired.size,visible:visible.length,renderable:visible.filter(p=>models.has(p[0])).length,models:models.size,enhanced:visible.filter(p=>models.get(p[0])?.detail).length,modelBytes,packBytes,plazas:plazas?.stats()??null,errors:[...errors],busy};}
 return {update,blocked,ground,draw,stats,walk:(p,dx,dz)=>stepWalk(p,dx,dz,{ground,blocked}),dispose(){closed=true;roads.dispose();marking?.dispose();plazas?.dispose();for(const m of models.values())disposeModel(m);models.clear();for(const c of chunks.values())if(c.foundation)gl.deleteBuffer(c.foundation.b);chunks.clear();packs.clear();gl.deleteBuffer(terrainMesh.b);gl.deleteBuffer(forestMesh.b);visible=[];}};
}

