// V12 sidewalk geometry, independent of the approved V10 road centerlines.
// Input coordinates and widths are in metres, y is elevation.
// Intersect parallel offsets of consecutive segments in plan view.
// Reject folds so the caller can clip these locations as junctions.
export function sidewalkGeometry(roads,{width=4,curb=.17}={}){
 if(![width,curb].every(n=>Number.isFinite(n)&&n>0))throw new RangeError("Invalid sidewalk dimensions");
 const positions=[],indices=[];
 for(const road of roads){
  const p=road.points;
  if(!Array.isArray(p)||p.length<2||!Number.isFinite(road.width)||road.width<=0)
   throw new RangeError("Invalid road");
  const segments=p.slice(1).map(([x,y,z],i)=>{
   const [ax,ay,az]=p[i],dx=x-ax,dz=z-az,length=Math.hypot(dx,dz);
   if(![length,y,ay].every(Number.isFinite)||!length)throw new RangeError("Invalid road segment");
   return [dx/length,dz/length];
  });
  const offsets=p.map((_,i)=>{
   const [ax,az]=segments[i-1]??segments[0];
   const [bx,bz]=segments[i]??segments.at(-1);
   const scale=1+ax*bx+az*bz;
   if(scale<1e-8)throw new RangeError("Road reverses direction");
   return [-(az+bz)/scale,(ax+bx)/scale];
  });
  for(const side of [-1,1]){
   const r=road.width/2;
   for(let i=0;i<p.length;i++){
    const [x,y,z]=p[i],[nx,nz]=offsets[i],k=positions.length/3;
    // Separate curb and paving vertices for a sharp lighting edge.
    for(const [d,h] of [[r,0],[r,curb],[r,curb],[r+width,curb]])
     positions.push(x+side*nx*d,y+h,z+side*nz*d);
    if(!i)continue;
    const [dx,dz]=segments[i-1];
    for(const j of [0,3]){
     const t=3*(k+j);
     if((positions[t]-positions[t-12])*dx+(positions[t+2]-positions[t-10])*dz<=0)
      throw new RangeError("Sidewalk folds at bend");
    }
    for(const b of [k,k+2]){
     const a=b-4;
     if(side<0)indices.push(a,b,b+1,a,b+1,a+1);
     else indices.push(a,b+1,b,a,a+1,b+1);
    }
   }
  }
 }
 return {positions,indices};
}

export function buildSidewalks(THREE,roads,options){
 const {positions,indices}=sidewalkGeometry(roads,options);
 const group=new THREE.Group();
 const material=new THREE.MeshStandardMaterial({color:0x99958c,roughness:0.94,side:THREE.DoubleSide});
 const geo=new THREE.BufferGeometry();geo.setAttribute("position",new THREE.Float32BufferAttribute(positions,3));geo.setIndex(indices);geo.computeVertexNormals();group.add(new THREE.Mesh(geo,material));return group;
}
export function crosswalkStripes({x,y,z,angle,width,length=3.5,stripe=.45,gap=.45}){
 if(![x,y,z,angle,width,length,stripe,gap].every(Number.isFinite)||Math.min(width,length,stripe,gap)<=0)throw new RangeError("Invalid crosswalk");
 const out=[];for(let u=-width/2+stripe/2;u+stripe/2<=width/2;u+=stripe+gap)out.push({x:x+Math.cos(angle)*u,y:y+.012,z:z+Math.sin(angle)*u,width:stripe,length,angle});return out;
}
// Junction clipping, curb ramps, traffic signals and runtime integration pending.
