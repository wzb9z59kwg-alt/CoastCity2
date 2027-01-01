"""Use actual source obstacle polygons and a capsule-width pedestrian in New City."""
def apply(source):
    anchor=b'function geoClear(x,z){return !collides(x,z);}'
    helper=b'''
// Actual static rings (including narrow trees, street lamp posts and source
// furniture) can fall between center-point samples. A pedestrian has width.
// Collect only nearby cells once per moving frame; tile-edge cells stay exact.
function wcGeoStaticPlayerCandidates(x,z,travel){
 const r=.35+travel,rows=[],seen=new Set();
 for(let i=Math.floor((x-r)/32);i<=Math.floor((x+r)/32);i++)for(let j=Math.floor((z-r)/32);j<=Math.floor((z+r)/32);j++){
  const t=need(i*32+16,j*32+16);if(!t?.grid)continue;
  for(const f of t.grid.get(i+','+j)||[]){
   if(seen.has(f)||!f.b||!f.rings?.length||!(f.base<2||f.wcLamp||f.wcTree||f.wcPark||f.wcLuna||f.wcFacilityWall))continue;
   seen.add(f);if(f.b[0]<=x+r&&f.b[2]>=x-r&&f.b[1]<=z+r&&f.b[3]>=z-r)rows.push(f);
  }
 }
 return rows;
}
function wcGeoStaticPlayerSeparation(f,x,z){
 let best=Infinity;
 for(const ring of f.rings){for(let i=0;i<ring.length;i++){
  const A=ring[i],B=ring[(i+1)%ring.length],dx=B[0]-A[0],dz=B[1]-A[1],L=dx*dx+dz*dz;
  const u=L>0?Math.max(0,Math.min(1,((x-A[0])*dx+(z-A[1])*dz)/L)):0;
  best=Math.min(best,(x-A[0]-dx*u)**2+(z-A[1]-dz*u)**2);
 }}
 return Math.sqrt(best)*(inside(x,z,f.rings)?-1:1);
}
function wcGeoStaticPlayerPass(rows,px,pz,x,z){
 for(const f of rows){const b=f.b;if(x<b[0]-.35||x>b[2]+.35||z<b[1]-.35||z>b[3]+.35)continue;
  const next=wcGeoStaticPlayerSeparation(f,x,z);if(next>=.35)continue;
  const before=wcGeoStaticPlayerSeparation(f,px,pz);
  if(before>=.35||next<before-1e-8)return false;
 }
 return true;
}
'''
    if source.count(anchor)!=1: raise RuntimeError('geo static collision anchor')
    source=source.replace(anchor,anchor+helper,1)
    old=b'const walkSteps=wcNewCity&&s>5.7?Math.max(1,Math.ceil(Math.hypot(dx,dz)*dt*s/.04)):1;'
    new=b'const walkSteps=wcNewCity&&s>2.8?Math.max(1,Math.ceil(Math.hypot(dx,dz)*dt*s/.04)):1;'
    if source.count(old)!=1:raise RuntimeError('geo static walking step anchor')
    source=source.replace(old,new,1)
    old=b'const canWalk=(x,z)=>geoClear(x,z)&&!parked.some(c=>{'
    new=b'''const statics=wcNewCity&&s>2.8&&(dx||dz)&&typeof wcGeoStaticPlayerCandidates==='function'?wcGeoStaticPlayerCandidates(px,pz,Math.hypot(dx,dz)*dt*s):[];
 const canWalk=(x,z)=>geoClear(x,z)&&(!statics.length||wcGeoStaticPlayerPass(statics,player.x,player.z,x,z))&&!parked.some(c=>{'''
    if source.count(old)!=1:raise RuntimeError('geo static walking clearance anchor')
    return source.replace(old,new,1)
