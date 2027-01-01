/* Reach the actual doorway from the same exterior side. Never jump across
   a solid/wet/unloaded strip or exit through an adjacent building or vehicle. */
const WCGeoBuildingAccess=(()=>{
 const R=.24,diag=R/Math.sqrt(2),disk=[[0,0],[R,0],[-R,0],[0,R],[0,-R],[diag,diag],[-diag,diag],[diag,-diag],[-diag,-diag]];
 const finite=Number.isFinite;
 function point(p,env,body=true){
  if(!finite(p?.x)||!finite(p?.z)||!env.clear(p.x,p.z)||env.cars.some(c=>env.overlap(p,c)))return false;
  const y=env.height(p.x,p.z);if(!finite(y))return false;
  return !body||disk.every(([dx,dz])=>{const x=p.x+dx,z=p.z+dz,h=env.height(x,z);return env.clear(x,z)&&finite(h)&&Math.abs(h-y)<=.45;});
 }
 function approach(p,door,env){
  if(!point(p,env,false)||!point(door,env))return false;
  const length=Math.hypot(door.x-p.x,door.z-p.z);if(length>=3.5)return false;
  if(Math.abs(env.height(p.x,p.z)-env.height(door.x,door.z))>.75)return false;
  const n=Math.max(1,Math.ceil(length/.08));let last=env.height(p.x,p.z);
  for(let i=1;i<=n;i++){
   const q={x:p.x+(door.x-p.x)*i/n,z:p.z+(door.z-p.z)*i/n};
   // If the player started touching a wall, allow walking away from it;
   // the whole doorway and the later path still have to fit a person.
   if(!point(q,env,i/n*length>=R))return false;
   const h=env.height(q.x,q.z);if(Math.abs(h-last)>.45)return false;last=h;
  }
  return true;
 }
 function exit(door,env){return point(door,env)?{x:door.x,z:door.z}:null;}
 return {approach,exit};
})();
function wcGeoDoorEnv(p){return {clear:geoDry,height:(x,z)=>need(x,z)?heightAt(x,z):NaN,cars:cars.filter(c=>{const r=10+Math.hypot(c.w||2.1,c.d||4.3)/2;return Math.abs(c.x-p.x)<r&&Math.abs(c.z-p.z)<r;}),overlap:WCGeoVehicleAccess.overlap};}
function wcGeoDoorApproach(door){return WCGeoBuildingAccess.approach(player,door,wcGeoDoorEnv(player));}
window.wcGeoBuildingExit=s=>wcNewCity&&activated?WCGeoBuildingAccess.exit(s?.door,wcGeoDoorEnv(s?.door||player)):undefined;
