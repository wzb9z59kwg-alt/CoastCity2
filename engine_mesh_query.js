/* Exact local-space triangle queries for imported model geometry. */
(function(root){
"use strict";
function createTriangleIndex(positions,{leafSize=8,maxTriangles=333334}={}){
  if(!positions||positions.length%9||positions.length/9>maxTriangles||!Number.isInteger(leafSize)||leafSize<1||leafSize>64)throw Error("triangle index budget");
  const vertices=Float32Array.from(positions);
  if(!vertices.every(Number.isFinite))throw Error("nonfinite triangle");
  const count=vertices.length/9,ids=Array.from({length:count},(_,i)=>i),centers=new Float64Array(count*3);
  for(let i=0;i<count;i++)for(let axis=0;axis<3;axis++)centers[i*3+axis]=(vertices[i*9+axis]+vertices[i*9+3+axis]+vertices[i*9+6+axis])/3;
  function build(lo,hi){
    const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
    for(let i=lo;i<hi;i++){const k=ids[i]*9;for(let j=0;j<9;j++){const axis=j%3,v=vertices[k+j];min[axis]=Math.min(min[axis],v);max[axis]=Math.max(max[axis],v);}}
    const node={min,max,lo,hi};
    if(hi-lo<=leafSize)return node;
    let axis=0;for(let j=1;j<3;j++)if(max[j]-min[j]>max[axis]-min[axis])axis=j;
    const sorted=ids.slice(lo,hi).sort((a,b)=>centers[a*3+axis]-centers[b*3+axis]||a-b);
    for(let i=0;i<sorted.length;i++)ids[lo+i]=sorted[i];
    const mid=(lo+hi)>>1;node.left=build(lo,mid);node.right=build(mid,hi);return node;
  }
  const root=count?build(0,count):null;
  function intersectBox(o,d,node,limit){
    let near=0,far=limit;
    for(let i=0;i<3;i++){
      if(d[i]===0){if(o[i]<node.min[i]||o[i]>node.max[i])return Infinity;continue;}
      let a=(node.min[i]-o[i])/d[i],b=(node.max[i]-o[i])/d[i];if(a>b)[a,b]=[b,a];
      near=Math.max(near,a);far=Math.min(far,b);if(near>far)return Infinity;
    }
    return near;
  }
  function triangle(i,o,d,limit){
    const k=i*9,a=vertices.subarray(k,k+3),b=vertices.subarray(k+3,k+6),c=vertices.subarray(k+6,k+9);
    const e=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],f=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
    const p=[d[1]*f[2]-d[2]*f[1],d[2]*f[0]-d[0]*f[2],d[0]*f[1]-d[1]*f[0]],det=e[0]*p[0]+e[1]*p[1]+e[2]*p[2];
    if(Math.abs(det)<1e-12)return null;
    const t=[o[0]-a[0],o[1]-a[1],o[2]-a[2]],u=(t[0]*p[0]+t[1]*p[1]+t[2]*p[2])/det;if(u<0||u>1)return null;
    const q=[t[1]*e[2]-t[2]*e[1],t[2]*e[0]-t[0]*e[2],t[0]*e[1]-t[1]*e[0]],v=(d[0]*q[0]+d[1]*q[1]+d[2]*q[2])/det;if(v<0||u+v>1)return null;
    const time=(f[0]*q[0]+f[1]*q[1]+f[2]*q[2])/det;if(time<0||time>limit)return null;
    const n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]],len=Math.hypot(...n);
    if(!len)return null;
    const sign=n.reduce((s,v,j)=>s+v*d[j],0)>0?-1:1;
    return {triangle:i,time,point:o.map((v,j)=>v+d[j]*time),normal:n.map(v=>sign*v/len),barycentric:[1-u-v,u,v]};
  }
  function cast(origin,delta,{maxTime=1}={}){
    if(![origin,delta].every(a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite))||!Number.isFinite(maxTime)||maxTime<0)throw Error("invalid ray");
    let best=null,visited=0,tested=0;
    function visit(node){
      if(!node||intersectBox(origin,delta,node,best?.time??maxTime)===Infinity)return;
      visited++;
      if(node.left){
        const l=intersectBox(origin,delta,node.left,best?.time??maxTime),r=intersectBox(origin,delta,node.right,best?.time??maxTime);
        if(l<=r){visit(node.left);visit(node.right);}else{visit(node.right);visit(node.left);}
      }else for(let k=node.lo;k<node.hi;k++){
        tested++;const h=triangle(ids[k],origin,delta,best?.time??maxTime);
        if(h&&(!best||h.time<best.time||h.time===best.time&&h.triangle<best.triangle))best=h;
      }
    }
    visit(root);return {hit:best,visited,tested};
  }
  return {count,bounds:root?{min:root.min.slice(),max:root.max.slice()}:null,cast};
}
function createScenePicker(parts){
  const indices=parts.map(part=>({name:part.name,index:createTriangleIndex(part.positions)}));
  return {cast(origin,delta){
    let best=null,tested=0;
    for(const part of indices){const r=part.index.cast(origin,delta,{maxTime:best?.time??1});tested+=r.tested;
      if(r.hit&&(!best||r.hit.time<best.time))best={...r.hit,name:part.name};}
    return {hit:best,tested};
  },triangles:indices.reduce((s,p)=>s+p.index.count,0)};
}
const api={createTriangleIndex,createScenePicker};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCMeshQuery=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
