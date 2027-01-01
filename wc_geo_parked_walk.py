"""Stop New City pedestrians walking through stationary vehicle footprints."""
def apply(source):
    old=b'const walkSteps=wcNewCity&&s>5.7?Math.max(1,Math.ceil(Math.hypot(dx,dz)*dt*s/.04)):1;for(let i=0;i<walkSteps;i++){const x=player.x+dx*dt*s/walkSteps,z=player.z+dz*dt*s/walkSteps;if(geoClear(x,player.z))player.x=x;if(geoClear(player.x,z))player.z=z;}'
    new=b'''const walkSteps=wcNewCity&&s>5.7?Math.max(1,Math.ceil(Math.hypot(dx,dz)*dt*s/.04)):1;
 // The stationary car is a solid exterior obstacle even though it cannot
 // trigger the existing moving-car impact physics. Reuse its real body box.
 const parked=wcNewCity&&s>2.8&&(dx||dz)?cars.filter(c=>{
  if(!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a)||!Number.isFinite(c.w)||!Number.isFinite(c.d)||c.w<=0||c.d<=0||Math.abs(c.v||0)>.7||c.airborne||(c.airY||0)>.5)return false;
  const r=Math.hypot(c.w,c.d)/2+.36+Math.hypot(dx,dz)*dt*s;
  return Math.abs(c.x-px)<=r&&Math.abs(c.z-pz)<=r;
 }).map(c=>({x:c.x,z:c.z,w:c.w/2,d:c.d/2,C:Math.cos(c.a),S:Math.sin(c.a)})):[];
 const separation=(c,x,z)=>{const X=x-c.x,Z=z-c.z,u=Math.abs(c.C*X-c.S*Z)-c.w,v=Math.abs(c.S*X+c.C*Z)-c.d;return Math.hypot(Math.max(0,u),Math.max(0,v))+Math.min(0,Math.max(u,v));};
 const canWalk=(x,z)=>geoClear(x,z)&&!parked.some(c=>{
  const next=separation(c,x,z);if(next>=.35)return false;
  // Already overlapping due to a stopped car arriving or a respawn:
  // permit movement out of the rectangle but never deeper into it.
  const before=separation(c,player.x,player.z);return before>=.35||next<before-1e-8;
 });
 for(let i=0;i<walkSteps;i++){const x=player.x+dx*dt*s/walkSteps,z=player.z+dz*dt*s/walkSteps;if(canWalk(x,player.z))player.x=x;if(canWalk(player.x,z))player.z=z;}'''
    if source.count(old)!=1:raise RuntimeError('Geo parked walking anchor mismatch: '+str(source.count(old)))
    return source.replace(old,new,1)
