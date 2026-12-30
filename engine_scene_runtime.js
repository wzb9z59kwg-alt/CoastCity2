/* Validate and transform GLB scenes before allocating GPU buffers. */
(function(root){
"use strict";
function sceneParts(doc,geometry,{maxCoordinate=1e7,maxVertices=1000000}={}){
  if(!Number.isFinite(maxCoordinate)||maxCoordinate<=0||!Number.isSafeInteger(maxVertices)||maxVertices<1)throw Error("scene budget");
  const I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const multiply=(a,b)=>Array.from({length:16},(_,i)=>[0,1,2,3].reduce((s,k)=>s+a[k*4+(i%4)]*b[(i>>2)*4+k],0));
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
  function local(node){
    if(node.matrix){
      const m=node.matrix;
      if(m.length!==16||!m.every(Number.isFinite)||m[3]!==0||m[7]!==0||m[11]!==0||m[15]!==1)throw Error("non-affine matrix");
      return m;
    }
    const r=node.rotation||[0,0,0,1],len=Math.hypot(...r);
    if(!Number.isFinite(len)||len<1e-12)throw Error("invalid quaternion");
    const [x,y,z,w]=r.map(v=>v/len),[a,b,c]=node.scale||[1,1,1],t=node.translation||[0,0,0];
    return [(1-2*y*y-2*z*z)*a,2*(x*y+z*w)*a,2*(x*z-y*w)*a,0,2*(x*y-z*w)*b,(1-2*x*x-2*z*z)*b,2*(y*z+x*w)*b,0,2*(x*z+y*w)*c,2*(y*z-x*w)*c,(1-2*x*x-2*y*y)*c,0,...t,1];
  }
  const parts=[],seen=new Set();let vertices=0;
  function walk(id,parent,depth){
    if(depth>128||seen.has(id)||!doc.nodes?.[id])throw Error("invalid scene hierarchy");
    seen.add(id);
    const node=doc.nodes[id],m=multiply(parent,local(node));
    if(!m.every(Number.isFinite))throw Error("transform overflow");
    if(node.mesh!=null){
      const g=geometry[node.mesh];
      if(!g||g.positions.length%9||g.normals.length!==g.positions.length||g.colors.length!==g.positions.length)throw Error("invalid mesh arrays");
      vertices+=g.positions.length/3;
      if(vertices>maxVertices)throw Error("scene vertex budget");
      if(g.positions.length){
        const a=m.slice(0,3),b=m.slice(4,7),c=m.slice(8,11),A=cross(b,c),B=cross(c,a),C=cross(a,b),det=dot(a,A);
        if(!Number.isFinite(det)||Math.abs(det)<1e-12)throw Error("singular transform");
        const p=[],n=[],colors=[],min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
        for(let k=0;k<g.positions.length;k+=9){
          for(const j of det<0?[0,2,1]:[0,1,2]){
            const i=k+j*3,[x,y,z]=g.positions.slice(i,i+3),[u,v,w]=g.normals.slice(i,i+3);
            const q=[0,1,2].map(j=>a[j]*x+b[j]*y+c[j]*z+m[12+j]);
            if(!q.every(v=>Number.isFinite(v)&&Math.abs(v)<=maxCoordinate))throw Error("scene coordinate budget");
            const N=[0,1,2].map(j=>(A[j]*u+B[j]*v+C[j]*w)/det),length=Math.hypot(...N);
            if(!Number.isFinite(length)||length<1e-12)throw Error("invalid transformed normal");
            for(let axis=0;axis<3;axis++){min[axis]=Math.min(min[axis],q[axis]);max[axis]=Math.max(max[axis],q[axis]);}
            p.push(...q);n.push(...N.map(v=>v/length));
            const rgb=g.colors.slice(i,i+3);if(!rgb.every(Number.isFinite))throw Error("invalid transformed color");colors.push(...rgb);
          }
        }
        parts.push({name:node.name||String(id),positions:p,normals:n,colors,bounds:{min,max}});
      }
    }
    for(const child of node.children||[])walk(child,m,depth+1);
  }
  const roots=doc.scenes?.[doc.scene??0]?.nodes;
  if(!Array.isArray(roots))throw Error("missing scene roots");
  for(const id of roots)walk(id,I,0);
  return parts;
}
function uploadScene(buffer,decode,transaction,options){
  const {doc,geometry}=decode(buffer),parts=sceneParts(doc,geometry,options);
  return transaction(upload=>parts.map(p=>({name:p.name,bounds:p.bounds,mesh:upload(p.positions,p.normals,p.colors)})));
}
const api={sceneParts,uploadScene};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCScene=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
