import {parseNativeGLB,nativeVertices} from './v12-native-mesh.mjs';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=v=>{const n=Math.hypot(...v);return n>1e-10?v.map(q=>q/n):[0,1,0];};
const arm=/^(sleeve|cuff|wrist|palm|finger|fingernail|thumb)(?:_|$)/,leg=/^(denim_leg|outer_jeans_seam|denim_crease)(?:_|$)/,shoe=/^(outsole|midsole|sneaker_upper|lace|shoe_toecap)(?:_|$)/;
// Keep original source geometry for close inspection. A deterministic vertex-cluster LOD
// retains the original silhouette and materials for moving traffic, without duplicating 23 MB per driver.
function trafficLOD(v,cell=.018){const points=[],ids=new Map(),seen=new Set(),out=[];for(let i=0;i<v.length;i+=30){const tri=[];for(let j=0;j<3;j++){const k=i+j*10,key=[0,1,2].map(a=>Math.round(v[k+a]/cell)).join(',');let id=ids.get(key);if(id===undefined){id=points.length;ids.set(key,id);points.push(Array.from(v.subarray(k,k+10)));}tri.push(id);}if(new Set(tri).size<3)continue;const key=tri.slice().sort((a,b)=>a-b).join(',');if(seen.has(key))continue;seen.add(key);for(const id of tri)out.push(...points[id]);}return new Float32Array(out);}
export function loadDriverParts(raw){
 const g=parseNativeGLB(raw),root=g.doc.nodes[g.doc.scenes[g.doc.scene??0].nodes[0]];
 if(!root?.children?.length||!g.doc.nodes.some(n=>n.name==='sculpted_head'))throw Error('Missing original human driver GLB');
 const parts=root.children.map(id=>{const name=g.doc.nodes[id].name,vertices=nativeVertices(g,[id]).vertices;return {name,vertices,traffic:trafficLOD(vertices)};});
 if(!parts.some(p=>p.name==='torso_cotton')||!parts.some(p=>p.name==='denim_leg_-1'))throw Error('Original person parts missing');return parts;
}
// Adapt the original standing human by bending its mesh around the measured seat and steering wheel.
export function seatedDriver(parts,f,{detail='full',variant=0}={}){
 if(!f||![...f.seat,...f.steering,f.roof,f.halfWidth,f.front,f.rear].every(Number.isFinite)||f.roof<=f.seat[1]+.45)throw Error('Invalid driver cabin');
 if(!['full','traffic'].includes(detail))throw Error('Invalid driver detail');
 const [sx0,sy,sz]=f.seat,[wheelX,wy,wz]=f.steering,hip=.86,hipY=sy+.035;
 const scaleY=Math.min(1,(f.roof-hipY-.025)/.94),scaleX=Math.min(.94,Math.max(.35,(f.halfWidth-Math.abs(sx0)-.025)/.215));
 const sx=sx0,wx=clamp(wheelX,-f.halfWidth+.18,f.halfWidth-.18),lean=Math.min(.16,Math.max(.035,(sz-f.rear-.18)*.4)),front=Math.min(f.front-.09,wz+.18),kneeZ=Math.min(front-.12,sz+.39),ankleZ=Math.min(front-.06,kneeZ+.12),footY=Math.max(.31,sy-.30);
 function map(p,name){const [x,y,z]=p;
  if(arm.test(name)){const side=x<0?-1:1,shoulder=[sx+side*.185*scaleX,hipY+(1.36-hip)*scaleY,sz-lean*.53],elbow=[sx+side*.18*scaleX,Math.min(hipY+.23,wy-.09),sz+(wz-sz)*.48],hand=[wx+side*.13,wy,wz-.075];let a,b,t,cx;
   if(y>=1.15){a=elbow;b=shoulder;t=clamp((y-1.15)/.21,0,1);cx=side*(.26+(.185-.26)*t);}else{a=hand;b=elbow;t=clamp((y-.89)/.26,0,1);cx=side*(.315+(.26-.315)*t);}
   const q=mix(a,b,t),axis=unit(sub(b,a)),right=unit(cross(axis,[0,0,1])),depth=unit(cross(right,axis));const u=(x-cx)*scaleX,v=z*.86;return q.map((n,i)=>n+u*right[i]+v*depth[i]);
  }
  if(leg.test(name)){const side=x<0?-1:1,cx=side*.095,upper=[sx+side*.095*scaleX,hipY-.035,sz],knee=[sx+side*.11*scaleX,Math.min(hipY-.08,wy-.12),kneeZ],ankle=[sx+side*.11*scaleX,footY+.075,ankleZ];let a,b,t;if(y>=.48){a=knee;b=upper;t=clamp((y-.48)/(.90-.48),0,1);}else{a=ankle;b=knee;t=clamp((y-.105)/(.48-.105),0,1);}const q=mix(a,b,t),axis=unit(sub(b,a)),right=[1,0,0],depth=unit(cross(right,axis));return q.map((v,i)=>v+(x-cx)*scaleX*right[i]+z*.85*depth[i]);}
  if(shoe.test(name)){return [sx+x*scaleX,footY+y*.9,ankleZ+z*.8-.055];}
  return [sx+x*scaleX,hipY+(y-hip)*scaleY,sz+z*.88-lean*clamp((y-hip)/.92,0,1)];
 }
 const selected=parts.filter(p=>detail==='full'||!/^(hair_lock_|zip_tooth_|cuff_rib_|fingernail_|lace_|pocket_topstitch_|denim_crease_|ear_helix_|ear_concha_)/.test(p.name));
 const out=new Float32Array(selected.reduce((n,p)=>n+(detail==='full'?p.vertices:p.traffic).length,0));let at=0,triangles=0,degenerate=0;const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity],tint=[[1,1,1],[.80,1.02,1.23],[1.20,.88,.71]][((variant%3)+3)%3];
 for(const part of selected){const v=detail==='full'?part.vertices:part.traffic;for(let i=0;i<v.length;i+=30){const pp=[0,10,20].map(j=>map(Array.from(v.subarray(i+j,i+j+3)),part.name));const raw=cross(sub(pp[1],pp[0]),sub(pp[2],pp[0]));if(Math.hypot(...raw)<1e-10){degenerate++;continue;}const n=unit(raw);for(let j=0;j<3;j++){const p=pp[j];for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],p[k]);hi[k]=Math.max(hi[k],p[k]);}const c=Array.from(v.subarray(i+j*10+6,i+j*10+9));if(/^jacket|^sleeve/.test(part.name))for(let k=0;k<3;k++)c[k]=clamp(c[k]*tint[k],0,1);out.set([...p,...n,...c,0],at);at+=10;}triangles++;}}
 if(!triangles||!lo.every(Number.isFinite)||!hi.every(Number.isFinite)||hi[1]>f.roof+.004||hi[0]>f.halfWidth+.025||lo[0]<-f.halfWidth-.025||hi[2]>f.front+.025||lo[2]<f.rear-.025)throw Error('Driver exceeds measured cabin: '+JSON.stringify({lo,hi,fit:f}));
 return {vertices:out.subarray(0,at),triangles,degenerate,lo,hi,sourceParts:parts.length,usedParts:selected.length};
}
