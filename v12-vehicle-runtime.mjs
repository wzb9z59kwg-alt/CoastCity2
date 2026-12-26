import {parseNativeGLB,nativeVertices,uploadNativeMesh} from './v12-native-mesh.mjs';
// Original cars use +Z up and -X forward. Rotate, never mirror or rescale.
export function carNativeVertices(g,asset){
 if(asset.sourceUp!=='+Z'||asset.sourceForward!=='-X')throw Error('Unexpected original car axes');
 const result=nativeVertices(g,asset.sourceNodes,asset.anchor),v=result.vertices;
 for(let i=0;i<v.length;i+=10){const x=v[i],y=v[i+1],z=v[i+2],nx=v[i+3],ny=v[i+4],nz=v[i+5];v[i]=-y;v[i+1]=z;v[i+2]=-x;v[i+3]=-ny;v[i+4]=nz;v[i+5]=-nx;}
 return result;
}
export function validateCarCatalog(doc){
 if(doc?.cars!==100||doc.catalog?.length!==100||doc.packs?.length!==10)throw Error('Missing 100 original cars');
 const packs=new Set(doc.packs.map(p=>p.file));for(let i=0;i<100;i++){const a=doc.catalog[i];if(a.id!==i||!packs.has(a.pack)||a.sourceUp!=='+Z'||a.sourceForward!=='-X'||a.sourceNodes?.length!==1||!a.anchor?.every(Number.isFinite)||a.anchor.length!==3||a.contacts?.length!==4||!a.contacts.every(c=>c.length===2&&c.every(Number.isFinite))||![a.width,a.length,a.height].every(x=>Number.isFinite(x)&&x>0))throw Error('Invalid original car '+i);}return doc.catalog;
}
// Fit a plane through the four actual tire-contact locations, then create an orthonormal vehicle basis.
export function vehicleGroundPose(v,asset,ground){
 const c=Math.cos(v.heading),s=Math.sin(v.heading),contacts=asset.contacts,ys=contacts.map(([x,z])=>ground(v.x+c*x+s*z,v.z-s*x+c*z));if(!ys.every(Number.isFinite))return null;
 const mx=contacts.reduce((n,p)=>n+p[0],0)/4,mz=contacts.reduce((n,p)=>n+p[1],0)/4,my=ys.reduce((n,y)=>n+y,0)/4;let xx=0,xz=0,zz=0,xy=0,zy=0;
 for(let i=0;i<4;i++){const x=contacts[i][0]-mx,z=contacts[i][1]-mz,y=ys[i]-my;xx+=x*x;xz+=x*z;zz+=z*z;xy+=x*y;zy+=z*y;}const d=xx*zz-xz*xz;if(d<1e-8)return null;const a=(xy*zz-zy*xz)/d,b=(zy*xx-xy*xz)/d,y=my-a*mx-b*mz;if(Math.hypot(a,b)>.3)return null;
 const normalize=u=>u.map(q=>q/Math.hypot(...u)),cross=(u,w)=>[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];const forward=normalize([s,b,c]),up0=normalize([-a*c-b*s,1,a*s-b*c]),right=normalize(cross(up0,forward)),up=cross(forward,right);return {y,basis:[...right,...up,...forward]};
}
export async function createCarRenderer(gl,base,{fetcher=globalThis.fetch,maxModelBytes=32*1024*1024,maxPackBytes=8*1024*1024,loadPerUpdate=4}={}){
 const get=async(path,binary)=>{const r=await fetcher(new URL(path,base).href);if(!r.ok)throw Error('Car data HTTP '+r.status);return binary?r.arrayBuffer():r.json();};
 const catalog=validateCarCatalog(await get('catalog.json')),packs=new Map(),models=new Map();let packBytes=0,modelBytes=0,busy=false,closed=false;
 const touch=(m,k)=>{const a=m.get(k);if(a){m.delete(k);m.set(k,a);}return a;};
 const trim=(m,total,budget,dispose)=>{for(const [k,v] of m){if(total<=budget)break;m.delete(k);total-=v.bytes;dispose(v);}return total;};
 async function load(id){let old=touch(models,id);if(old)return old;const asset=catalog[id];if(!asset)throw Error('Unknown car');let p=touch(packs,asset.pack);if(!p){const b=await get(asset.pack,true);if(closed)return null;p={g:parseNativeGLB(b),bytes:b.byteLength};packs.set(asset.pack,p);packBytes+=p.bytes;packBytes=trim(packs,packBytes,maxPackBytes,()=>{});}const {vertices}=carNativeVertices(p.g,asset);if(vertices.byteLength>maxModelBytes)throw Error('Original car exceeds budget');modelBytes=trim(models,modelBytes,maxModelBytes-vertices.byteLength,v=>gl.deleteBuffer(v.mesh.b));const mesh=uploadNativeMesh(gl,vertices);old={mesh,bytes:vertices.byteLength};models.set(id,old);modelBytes+=old.bytes;return old;}
 return {catalog,async update(vehicles,x,z,radius=180){if(busy||closed)return;busy=true;try{const needs=new Map();for(const v of vehicles){const d=Math.hypot(v.x-x,v.z-z);if(d<=radius)needs.set(v.asset,Math.min(d,needs.get(v.asset)??Infinity));}const ids=[...needs].sort((a,b)=>a[1]-b[1]).map(a=>a[0]);for(const id of ids)touch(models,id);for(const id of ids.filter(id=>!models.has(id)).slice(0,loadPerUpdate)){await load(id);if(closed)return;}}finally{busy=false;}},draw(vehicles,drawMesh,ground,origin=[0,0,0],center=null,radius=180){let drawn=0;for(const v of vehicles){if(center&&Math.hypot(v.x-center[0],v.z-center[1])>radius)continue;const m=models.get(v.asset);if(!m)continue;const pose=vehicleGroundPose(v,catalog[v.asset],ground);if(!pose)continue;drawMesh(m.mesh,v.x-origin[0],pose.y-origin[1],v.z-origin[2],v.heading,pose.basis);drawn++;}return drawn;},stats(){return {models:models.size,modelBytes,packBytes,busy};},dispose(){closed=true;for(const m of models.values())gl.deleteBuffer(m.mesh.b);models.clear();packs.clear();modelBytes=packBytes=0;}};
}
