/* Camera-only continuous swept clearance. No gameplay or input mutation. */
const WCCameraWalls=(()=>{
 const eps=1e-8,clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),finite=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
 const mix=(p,d,t)=>[p[0]+d[0]*t,p[1]+d[1]*t,p[2]+d[2]*t];
 const slab=(lo,hi,a,d,min,max)=>{if(Math.abs(d)<eps)return a>=min&&a<=max?[lo,hi]:null;let x=(min-a)/d,y=(max-a)/d;if(x>y)[x,y]=[y,x];lo=Math.max(lo,x);hi=Math.min(hi,y);return lo<=hi?[lo,hi]:null;};
 function ringInside(x,z,ring){let hit=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],b=ring[j];if((a[1]>z)!==(b[1]>z)&&x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;}
 const solid=(x,z,rings)=>ringInside(x,z,rings[0])&&!rings.slice(1).some(r=>ringInside(x,z,r));
 function circle(p,d,x,z,r,lo,hi){
  const u=p[0]-x,v=p[2]-z,A=d[0]*d[0]+d[2]*d[2],B=u*d[0]+v*d[2],C=u*u+v*v-r*r;
  if(A<eps)return C<=0?[lo,hi]:null;
  const disc=B*B-A*C;if(disc<0)return null;const q=Math.sqrt(disc);
  const a=Math.max(lo,(-B-q)/A),b=Math.min(hi,(-B+q)/A);return a<=b?[a,b]:null;
 }
 function edgeIntervals(out,p,d,a,b,r,lo,hi){
  const x=b[0]-a[0],z=b[1]-a[1],l=Math.hypot(x,z);
  if(l>eps){const ux=x/l,uz=z/l,px=p[0]-a[0],pz=p[2]-a[1];let q=slab(lo,hi,px*ux+pz*uz,d[0]*ux+d[2]*uz,0,l);
   if(q){q=slab(q[0],q[1],-px*uz+pz*ux,-d[0]*uz+d[2]*ux,-r,r);if(q)out.push(q);}
  }
  for(const v of [a,b]){const q=circle(p,d,v[0],v[1],r,lo,hi);if(q)out.push(q);}
 }
 function insideIntervals(p,d,rings,lo,hi){
  const ts=[lo,hi];
  for(const ring of rings)for(let i=0;i<ring.length;i++){const a=ring[i],b=ring[(i+1)%ring.length],ex=b[0]-a[0],ez=b[1]-a[1],x=a[0]-p[0],z=a[1]-p[2],det=d[0]*ez-d[2]*ex;
   if(Math.abs(det)<eps)continue;const t=(x*ez-z*ex)/det,u=(x*d[2]-z*d[0])/det;if(t>lo&&t<hi&&u>=-eps&&u<=1+eps)ts.push(t);
  }
  ts.sort((a,b)=>a-b);const result=[];
  for(let i=1;i<ts.length;i++){const t=(ts[i]+ts[i-1])*.5;if(solid(p[0]+d[0]*t,p[2]+d[2]*t,rings))result.push([ts[i-1],ts[i]]);}
  // Zero-length ray inside a footprint still collides.
  if(ts.length===2&&hi===lo&&solid(p[0]+d[0]*lo,p[2]+d[2]*lo,rings))result.push([lo,hi]);
  return result;
 }
 function merge(rows){rows.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);const out=[];for(const q of rows){const old=out[out.length-1];if(old&&q[0]<=old[1]+eps)old[1]=Math.max(old[1],q[1]);else out.push(q.slice());}return out;}
 // Exact horizontal swept disc against polygon interior/edge capsules plus
 // conservative vertical skin. A zero-thickness wall cannot be skipped.
 function hit(p,d,f,r,limit=1){
  if(!f?.b||!f.rings?.[0]?.length)return Infinity;
  let q=slab(0,limit,p[1],d[1],f.bottom-r,f.top+r);
  if(q)q=slab(q[0],q[1],p[0],d[0],f.b[0]-r,f.b[2]+r);
  if(q)q=slab(q[0],q[1],p[2],d[2],f.b[1]-r,f.b[3]+r);
  if(!q)return Infinity;
  const lo=q[0],hi=q[1],inside=insideIntervals(p,d,f.rings,lo,hi),rows=inside.map(a=>a.slice());
  for(const ring of f.rings)for(let i=0;i<ring.length;i++)edgeIntervals(rows,p,d,ring[i],ring[(i+1)%ring.length],r,lo,hi);
  const all=merge(rows);
  if(!all.length)return Infinity;
  // A pivot is allowed to be inside only the padding skin (not the wall).
  // Escape into free space without treating the starting margin as a wall;
  // any actual solid crossing or later entry remains a collision.
  if(all[0][0]<=eps&&all[0][1]<limit-eps&&!inside.some(v=>v[0]<=all[0][1]+eps)){all.shift();}
  return all.length?all[0][0]:Infinity;
 }
 function rect(o){if(!o||![o.x,o.z,o.w,o.d].every(Number.isFinite)||o.w<=0||o.d<=0)return null;
  const a=o.a||0,c=Math.cos(a),s=Math.sin(a),w=o.w/2,d=o.d/2,r=[[-w,-d],[w,-d],[w,d],[-w,d]].map(([x,z])=>[o.x+c*x+s*z,o.z-s*x+c*z]);
  const x=Math.abs(c)*w+Math.abs(s)*d,z=Math.abs(s)*w+Math.abs(c)*d,bottom=Number(o.base??o.y)||0,h=Number(o.h);
  if(!(h>0))return null;return {b:[o.x-x,o.z-z,o.x+x,o.z+z],rings:[r],bottom,top:bottom+h};
 }
 function geo(o){if(!o?.b||!o.rings?.length)return null;const bottom=Number(o.base)||0,h=Number(o.h);return {b:o.b,rings:o.rings,bottom,top:Number.isFinite(h)&&h>0?bottom+h:Infinity};}
 function path(p,e,rows,clear=null,r=.24){
  if(!finite(p)||!finite(e))return {fraction:1,e};
  const d=e.map((v,i)=>v-p[i]),len=Math.hypot(...d);let limit=1;
  for(const f of rows){const t=hit(p,d,f,r,limit);if(t<limit)limit=t;}
  if(limit<1)limit=Math.max(0,limit-.025/Math.max(.025,len));
  // Existing terrain/room bounds are checked in at most one probe every
  // .42m (capped to 48), not once for every building/edge.
  if(clear){const n=Math.max(1,Math.min(48,Math.ceil(len*limit/.42)));let last=0;
   for(let i=1;i<=n;i++){const t=limit*i/n,q=mix(p,d,t);if(clear(...q,r)){last=t;continue;}let a=last,b=t;for(let k=0;k<5;k++){const m=(a+b)*.5;if(clear(...mix(p,d,m),r))a=m;else b=m;}limit=Math.max(0,a-.025/Math.max(.025,len));break;}
  }
  return {fraction:limit,e:mix(p,d,limit)};
 }
 function controller(){let saved=null;
  return {reset(){saved=null;},update(base,p,rows,clear,now,key,keepDirection=false){
   if(!finite(base?.e)||!finite(base?.t)||!finite(p))return base;
   const d=base.e.map((v,i)=>v-p[i]),len=Math.hypot(...d),safe=path(p,base.e,rows,clear),allowed=len*safe.fraction;
   const changed=!saved||saved.key!==key||!Number.isFinite(now)||now-saved.now>350||Math.hypot(p[0]-saved.p[0],p[2]-saved.p[2])>12;
   const dt=changed?0:clamp((now-saved.now)/1000,0,.1);
   const distance=changed||allowed<saved.distance?allowed:Math.min(allowed,saved.distance+(allowed-saved.distance)*(1-Math.exp(-dt*8)));
   let e=len>eps?mix(p,d,distance/len):p.slice();
   // Very close corner: choose a short safe eye in the actor's current
   // physical neighbourhood if the ordinary swept eye cannot fit.
   if(allowed<.05&&(len>.05||path(p,e,rows,clear).fraction<1)){
    const variants=[[0,.38,0],[0,.72,0],[.18,.25,0],[-.18,.25,0],[0,.25,.18],[0,.25,-.18]];
    const pointSafe=q=>path(q,q,rows,clear).fraction===1;
    let found=false;
    for(const delta of variants){const q=p.map((v,i)=>v+delta[i]);if(path(p,q,rows,clear).fraction===1&&pointSafe(q)){e=q;found=true;break;}}
    // An actor can already be in invalid source geometry, e.g. after a
    // save/stream transition. Retain the last certified local eye rather
    // than position the camera inside a wall. Do not move the actor.
    if(!found&&!pointSafe(e)&&saved?.e&&Math.hypot(...saved.e.map((v,i)=>v-p[i]))<6&&pointSafe(saved.e))e=saved.e.slice();
   }
   saved={key,now,p:p.slice(),distance,e:e.slice()};
   const shift=e.map((v,i)=>v-base.e[i]);if(Math.hypot(...shift)<eps)return base;
   let t=keepDirection?base.t.map((v,i)=>v+shift[i]):base.t.slice();
   if(Math.hypot(...t.map((v,i)=>v-e[i]))<.18){const dir=base.t.map((v,i)=>v-base.e[i]),n=Math.hypot(...dir)||1;t=e.map((v,i)=>v+dir[i]/n*2);}
   return {...base,e,t};
  }};
 }
 // Forward-driving follow only after genuine intentional look inactivity.
 // First-person, orbit, passenger and Dot controls keep their own view.
 function followLook(yaw,pitch,v,now,dt,lookAt,mode,manual=false){
  if(manual||mode===3||mode===4||!Number.isFinite(v)||v<=1.5||!Number.isFinite(now)||now-lookAt<1700||!(dt>0))return [yaw,pitch];
  const k=1-Math.exp(-Math.min(.1,dt)*3.2);
  return [yaw*(1-k),pitch+(.30-pitch)*k];
 }
 return {path,hit,rect,geo,controller,followLook};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCCameraWalls;
