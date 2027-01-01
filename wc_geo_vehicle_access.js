/* New City parked-car interaction. Use loaded/dry world collision and current
   oriented vehicle footprints; never teleport a player through a solid wall. */
const WCGeoVehicleAccess=(()=>{
 const R=.36,step=.20,diagonal=R/Math.sqrt(2);
 const disk=[[0,0],[R,0],[-R,0],[0,R],[0,-R],[diagonal,diagonal],[-diagonal,diagonal],[diagonal,-diagonal],[-diagonal,-diagonal]];
 const finite=Number.isFinite;
 const dimensions=c=>({w:finite(c.w)&&c.w>0?c.w:2.1,d:finite(c.d)&&c.d>0?c.d:4.3});
 function point(c,side,front){
  const a=finite(c.a)?c.a:0;
  return {x:c.x+Math.cos(a)*side+Math.sin(a)*front,z:c.z-Math.sin(a)*side+Math.cos(a)*front};
 }
 function overlap(p,c){
  if(!finite(c?.x)||!finite(c?.z))return false;
  const {w,d}=dimensions(c),a=finite(c.a)?c.a:0,x=p.x-c.x,z=p.z-c.z;
  if(Math.abs(x)>Math.hypot(w,d)/2+R||Math.abs(z)>Math.hypot(w,d)/2+R)return false;
  const X=Math.cos(a)*x-Math.sin(a)*z,Z=Math.sin(a)*x+Math.cos(a)*z;
  return Math.hypot(Math.max(0,Math.abs(X)-w/2),Math.max(0,Math.abs(Z)-d/2))<R;
 }
 function safe(p,env,vehicles){
  if(!finite(p.x)||!finite(p.z)||vehicles.some(c=>overlap(p,c)))return false;
  const y=env.height(p.x,p.z);if(!finite(y))return false;
  return disk.every(([dx,dz])=>{
   const x=p.x+dx,z=p.z+dz;if(!env.clear(x,z))return false;
   const h=env.height(x,z);return finite(h)&&Math.abs(h-y)<=.45;
  });
 }
 function corridor(a,b,env,vehicles){
  const n=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.z-a.z)/step));
  let prev=env.height(a.x,a.z);if(!finite(prev))return false;
  for(let i=0;i<=n;i++){
   const f=i/n,p={x:a.x+(b.x-a.x)*f,z:a.z+(b.z-a.z)*f};
   if(!safe(p,env,vehicles))return false;
   const h=env.height(p.x,p.z);if(Math.abs(h-prev)>.45)return false;prev=h;
  }
  return true;
 }
 function nearby(env,c,p=c){
  const reach=Math.hypot(c.x-p.x,c.z-p.z)+8;
  return env.vehicles.filter(v=>finite(v?.x)&&finite(v?.z)&&Math.abs(v.x-c.x)<=reach+dimensions(v).d/2&&Math.abs(v.z-c.z)<=reach+dimensions(v).d/2);
 }
 function canUse(c){
  if(!finite(c?.x)||!finite(c?.z)||(c.damage||0)>=100||c.cc93Wreck||Math.abs(c.v||0)>2)return false;
  return !c.geoTraffic||(c.mode==='park'&&Math.abs(c.v||0)<.5);
 }
 function approach(c,p,env){
  if(!canUse(c)||!finite(p?.x)||!finite(p?.z)||Math.hypot(c.x-p.x,c.z-p.z)>=6)return null;
  const {w,d}=dimensions(c),vehicles=nearby(env,c,p);
  if(!vehicles.includes(c))vehicles.push(c);
  const centerY=env.height(c.x,c.z);if(!finite(centerY))return null;
  const front=Math.min(.55,d*.16),candidates=[];
  for(const side of [-1,1])for(const offset of [front,0,-front])candidates.push(point(c,side*(w/2+R+.18),offset));
  candidates.sort((a,b)=>Math.hypot(a.x-p.x,a.z-p.z)-Math.hypot(b.x-p.x,b.z-p.z));
  for(const q of candidates){
   if(Math.abs(env.height(q.x,q.z)-centerY)>.75||!safe(q,env,vehicles))continue;
   if(corridor(p,q,env,vehicles))return q;
  }
  return null;
 }
 function find(p,env){
  if(!p||!finite(p.x)||!finite(p.z))return undefined;
  const choices=env.vehicles.filter(c=>canUse(c)&&Math.hypot(c.x-p.x,c.z-p.z)<6)
   .sort((a,b)=>Math.hypot(a.x-p.x,a.z-p.z)-Math.hypot(b.x-p.x,b.z-p.z));
  return choices.find(c=>!!approach(c,p,env));
 }
 function exit(c,env){
  if(!finite(c?.x)||!finite(c?.z))return null;
  const {w,d}=dimensions(c),vehicles=nearby(env,c),centerY=env.height(c.x,c.z);
  if(!finite(centerY))return null;
  if(!vehicles.includes(c))vehicles.push(c);
  // Preserve the usual exterior side placement when clear; narrower safe
  // gaps are allowed only if the entire person fits and the door is reachable.
  const inside=w/2+R+.04,outer=Math.max(2.1,inside+.25),front=Math.min(.55,d*.16);
  for(const side of [-1,1])for(const offset of [0,front,-front]){
   const at=point(c,side*inside,offset);
   for(const away of [outer,inside+.16,inside]){
    const q=point(c,side*away,offset);
    if(Math.abs(env.height(q.x,q.z)-centerY)>.75||!safe(q,env,vehicles))continue;
    if(corridor(at,q,env,vehicles))return {x:q.x,z:q.z,a:c.a||0};
   }
  }
  return null;
 }
 return {find,approach,exit,overlap};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCGeoVehicleAccess;
function wcGeoVehicleAccessEnv(){return {vehicles:cars,clear:geoDry,height:(x,z)=>need(x,z)?heightAt(x,z):NaN};}
