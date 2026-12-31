/* Wurst City collision primitives and indexed physics foundation. */
(function(root){
"use strict";
function vec(v){if(!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))throw new TypeError("finite vec3 required");return v.slice();}

function add(a,b){return a.map((v,i)=>v+b[i]);}

function sub(a,b){return a.map((v,i)=>v-b[i]);}

function mul(a,s){return a.map(v=>v*s);}

function dot(a,b){return a.reduce((s,v,i)=>s+v*b[i],0);}

function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}

function norm(a){const n=Math.hypot(...a);return n>1e-12?mul(a,1/n):[0,0,0];}

function box(min,max){min=vec(min);max=vec(max);if(min.some((v,i)=>v>max[i]))throw new RangeError("reversed box");return {min,max};}

function overlap(a,b){return a.min.every((v,i)=>v<=b.max[i]&&a.max[i]>=b.min[i]);}

function translate(a,d){return box(add(a.min,d),add(a.max,d));}

function sweptBounds(a,d){return box(a.min.map((v,i)=>Math.min(v,v+d[i])),a.max.map((v,i)=>Math.max(v,v+d[i])));}

function sweepAABB(a,delta,b,targetDelta=[0,0,0]){
  delta=vec(delta);targetDelta=vec(targetDelta);const d=sub(delta,targetDelta);
  // Minkowski difference; exact for translating axis-aligned boxes.
  const lo=sub(b.min,a.max),hi=sub(b.max,a.min);
  if(lo.every((v,i)=>v<0&&hi[i]>0)){
    let depth=Infinity,normal=[0,0,0];
    for(let i=0;i<3;i++)for(const [v,sign] of [[-lo[i],-1],[hi[i],1]])if(v<depth){depth=v;normal=[0,0,0];normal[i]=sign;}
    return {time:0,normal,depth,overlap:true};
  }
  let enter=-Infinity,exit=Infinity,axis=-1,sign=0;
  for(let i=0;i<3;i++){
    if(Math.abs(d[i])<1e-12){if(lo[i]>0||hi[i]<0)return null;continue;}
    const t0=lo[i]/d[i],t1=hi[i]/d[i],near=Math.min(t0,t1),far=Math.max(t0,t1);
    if(near>enter){enter=near;axis=i;sign=d[i]>0?-1:1;}
    exit=Math.min(exit,far);
    if(enter>exit)return null;
  }
  if(axis<0||enter<0||enter>1||exit<0)return null;
  const normal=[0,0,0];normal[axis]=sign;
  // Touching surfaces only stop motion directed into the contact.
  if(dot(d,normal)>=0)return null;
  return {time:enter,normal,depth:0,overlap:false};
}

function rayTriangle(origin,delta,a,b,c){
  origin=vec(origin);delta=vec(delta);a=vec(a);b=vec(b);c=vec(c);
  const e1=sub(b,a),e2=sub(c,a),p=cross(delta,e2),det=dot(e1,p);
  if(Math.abs(det)<1e-12)return null;
  const tvec=sub(origin,a),u=dot(tvec,p)/det;if(u<0||u>1)return null;
  const q=cross(tvec,e1),v=dot(delta,q)/det;if(v<0||u+v>1)return null;
  const time=dot(e2,q)/det;if(time<0||time>1)return null;
  let normal=norm(cross(e1,e2));if(dot(normal,delta)>0)normal=mul(normal,-1);
  return {time,point:add(origin,mul(delta,time)),normal,barycentric:[1-u-v,u,v]};
}
const MATERIALS=Object.freeze(Object.fromEntries(Object.entries({"concrete":{"friction":0.75,"restitution":0.12},"asphalt":{"friction":0.85,"restitution":0.08},"wood":{"friction":0.55,"restitution":0.25},"metal":{"friction":0.35,"restitution":0.4},"glass":{"friction":0.3,"restitution":0.15},"rubber":{"friction":0.95,"restitution":0.7},"ice":{"friction":0.04,"restitution":0.05}}).map(([k,v])=>[k,Object.freeze(v)])));
function contactVelocity(velocity,normal,material="concrete",surfaceVelocity=[0,0,0]){
  velocity=vec(velocity);normal=norm(vec(normal));surfaceVelocity=vec(surfaceVelocity);
  if(!Math.hypot(...normal))throw new RangeError("zero normal");
  const m=MATERIALS[material];if(!m)throw new RangeError("unknown material");
  const relative=sub(velocity,surfaceVelocity),vn=dot(relative,normal);if(vn>=0)return velocity;
  const tangent=sub(relative,mul(normal,vn)),speed=Math.hypot(...tangent),friction=Math.min(speed,m.friction*(1+m.restitution)*(-vn));
  const result=add(mul(tangent,speed?1-friction/speed:0),mul(normal,-vn*m.restitution));
  return add(result,surfaceVelocity);
}
class CollisionWorld{
  constructor(Grid,cell=32){this.grid=new Grid([],cell);this.bodies=new Map();this.lastCandidates=0;}
  set(id,bounds,{material="concrete",velocity=[0,0,0]}={}){
    const boundsCopy=box(bounds.min,bounds.max),v=vec(velocity);
    if(!MATERIALS[material])throw new RangeError("unknown material");
    const center=mul(add(boundsCopy.min,boundsCopy.max),.5),size=sub(boundsCopy.max,boundsCopy.min);
    const body={id,bounds:boundsCopy,material,velocity:v};
    this.grid.set(id,{key:id,x:center[0],z:center[2],radius:Math.hypot(size[0],size[2])*.5});
    this.bodies.set(id,body);return body;
  }
  remove(id){this.grid.delete(id);return this.bodies.delete(id);}
  query(bounds){
    const center=mul(add(bounds.min,bounds.max),.5),size=sub(bounds.max,bounds.min);
    const rows=this.grid.query(center[0],center[2],Math.hypot(size[0],size[2])*.5);
    this.lastCandidates=rows.length;
    return rows.map(r=>this.bodies.get(r.key)).filter(b=>overlap(bounds,b.bounds));
  }
  cast(bounds,delta,{ignore=null,dt=0}={}){
    delta=vec(delta);if(!Number.isFinite(dt)||dt<0)throw new RangeError("dt");
    // Moving targets need their swept volumes in the broad phase. Static
    // queries remain indexed; dynamic sweeps are conservatively checked.
    const envelope=sweptBounds(bounds,delta),candidates=new Map(this.query(envelope).map(b=>[b.id,b]));
    if(dt)for(const b of this.bodies.values())if(b.velocity.some(v=>v!==0)&&overlap(envelope,sweptBounds(b.bounds,mul(b.velocity,dt))))candidates.set(b.id,b);
    let best=null;
    for(const b of candidates.values()){
      if(b.id===ignore)continue;
      const hit=sweepAABB(bounds,delta,b.bounds,mul(b.velocity,dt));
      if(hit&&(!best||hit.time<best.time||hit.time===best.time&&hit.depth<best.depth))best={...hit,id:b.id,material:b.material,surfaceVelocity:b.velocity.slice()};
    }
    return best;
  }
  move(bounds,velocity,dt,{ignore=null,maxContacts=4}={}){
    bounds=box(bounds.min,bounds.max);velocity=vec(velocity);
    if(!Number.isFinite(dt)||dt<0||!Number.isInteger(maxContacts)||maxContacts<1||maxContacts>16)throw new RangeError("step");
    let remaining=dt,elapsed=0,contacts=[];
    // Static-scene resolver: moving targets can be queried with cast; their
    // time-dependent transforms must be advanced by the owning simulation.
    for(let i=0;i<maxContacts&&remaining>1e-9;i++){
      const delta=mul(velocity,remaining),hit=this.cast(bounds,delta,{ignore});
      if(!hit){bounds=translate(bounds,delta);elapsed+=remaining;remaining=0;break;}
      const used=remaining*hit.time;bounds=translate(bounds,mul(delta,hit.time));
      bounds=translate(bounds,mul(hit.normal,hit.depth+1e-6));
      contacts.push(hit);velocity=contactVelocity(velocity,hit.normal,hit.material);
      elapsed+=used;remaining-=used;
    }
    return {bounds,velocity,contacts,remaining,elapsed};
  }
}
const api={box,overlap,translate,sweptBounds,sweepAABB,rayTriangle,contactVelocity,CollisionWorld,MATERIALS};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCPhysics=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
