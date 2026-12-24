// V12 sidewalk geometry, independent of the approved V10 road centerlines.
// Input coordinates and widths are in metres, y is elevation.
export function buildSidewalks(THREE, roads, {width=4,curb=0.17}={}){
 if(!(width>0&&curb>0))throw new RangeError("Invalid sidewalk dimensions");
 const group=new THREE.Group(), positions=[],indices=[];
 const material=new THREE.MeshStandardMaterial({color:0x99958c,roughness:0.94,side:THREE.DoubleSide});
 for(const road of roads){
 const p=road.points;if(!Array.isArray(p)||p.length<2||!(road.width>0))continue;
 for(const side of [-1,1]){
 const base=positions.length/3;
 for(let i=0;i<p.length;i++){
 const a=p[Math.max(0,i-1)],b=p[Math.min(p.length-1,i+1)],v=p[i];
 const dx=b[0]-a[0],dz=b[2]-a[2],len=Math.hypot(dx,dz)||1;
 const nx=-dz/len*side,nz=dx/len*side,r=road.width/2;
 for(const [offset,h] of [[r,0],[r,curb],[r+width,curb]])positions.push(v[0]+nx*offset,v[1]+h,v[2]+nz*offset);
 if(i){const k=base+i*3;for(let j=0;j<2;j++)indices.push(k-3+j,k+j,k+j+1,k-3+j,k+j+1,k-2+j);}
 }
 }
 }
 const geo=new THREE.BufferGeometry();geo.setAttribute("position",new THREE.Float32BufferAttribute(positions,3));geo.setIndex(indices);geo.computeVertexNormals();group.add(new THREE.Mesh(geo,material));return group;
}
export function crosswalkStripes({x,y,z,angle,width,length=3.5,stripe=.45,gap=.45}){
 if(![x,y,z,angle,width,length,stripe,gap].every(Number.isFinite)||Math.min(width,length,stripe,gap)<=0)throw new RangeError("Invalid crosswalk");
 const out=[];for(let u=-width/2+stripe/2;u+stripe/2<=width/2;u+=stripe+gap)out.push({x:x+Math.cos(angle)*u,y:y+.012,z:z+Math.sin(angle)*u,width:stripe,length,angle});return out;
}
// Junction clipping, curb ramps, traffic signals and runtime integration pending.
