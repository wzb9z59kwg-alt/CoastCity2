// Map-wide natural ground and camera-local, deterministic grass. All distances in metres.
function wcGroundDecay(x,z){
 const t=.5+.24*Math.sin(x*.117+Math.sin(z*.097)*2)+.18*Math.cos(z*.173-x*.061)+.08*Math.sin((x+z)*.59);
 return Math.max(0,Math.min(1,(t-.29)/.39));
}
function wcSurfaceTriangles(v){
 const out=[];
 for(let i=0;i<v.length;i+=30){
  const y=v[i+1],m=v[i+9];if(y<-.03||y>.30||Math.abs(y-v[i+11])>.006||Math.abs(y-v[i+21])>.006||Math.abs(v[i+4])<.85||(m>6.25&&m<6.5))continue;
  const ax=v[i],az=v[i+2],bx=v[i+10],bz=v[i+12],cx=v[i+20],cz=v[i+22],area=(bx-ax)*(cz-az)-(bz-az)*(cx-ax);
  if(Math.abs(area)<.12)continue;
  const r=v[i+6],g=v[i+7],b=v[i+8],green=(m>5.5&&m<6.25)||(m<1.5||m>32.9&&m<33.2)&&g>r*1.10&&g>b*1.16;
  out.push({ax,az,bx,bz,cx,cz,y,green,area,b:[Math.min(ax,bx,cx),Math.min(az,bz,cz),Math.max(ax,bx,cx),Math.max(az,bz,cz)]});
 }
 return out;
}
function wcGroundIndex(meshes,blocked=()=>false){
 const cell=12,grid=new Map(),big=[];
 for(const m of meshes)for(const t of m?.wcSurface||[]){
  const [a,b,c,d]=t.b,X=Math.floor(a/cell),Z=Math.floor(b/cell),U=Math.floor(c/cell),V=Math.floor(d/cell);
  if((U-X+1)*(V-Z+1)>256){big.push(t);continue;}
  for(let i=X;i<=U;i++)for(let j=Z;j<=V;j++){const k=i+','+j;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(t);}
 }
 return (x,z)=>{
  if(blocked(x,z))return null;
  let best=null;
  const test=t=>{if(x<t.b[0]||x>t.b[2]||z<t.b[1]||z>t.b[3]||best&&(best.y>t.y+.001||Math.abs(best.y-t.y)<.001&&!best.green))return;
   const a=(t.bx-t.ax)*(z-t.az)-(t.bz-t.az)*(x-t.ax),b=(t.cx-t.bx)*(z-t.bz)-(t.cz-t.bz)*(x-t.bx),c=(t.ax-t.cx)*(z-t.cz)-(t.az-t.cz)*(x-t.cx);
   if(t.area>0?Math.min(a,b,c)<-.001:Math.max(a,b,c)>.001)return;best=t;
  };
  for(const t of big)test(t);for(const t of grid.get(Math.floor(x/cell)+','+Math.floor(z/cell))||[])test(t);
  return best?.green?best.y:null;
 };
}
function wcGrassHash(x,z,k=0){let a=(Math.imul(x|0,73856093)^Math.imul(z|0,19349663)^Math.imul(k+1,83492791))>>>0;a=Math.imul(a^(a>>>16),0x45d9f3b)>>>0;a=Math.imul(a^(a>>>16),0x45d9f3b)>>>0;return ((a^(a>>>16))>>>0)/4294967296;}
// Seven-vertex, five-triangle blade profile measured from Theo's original
// Wurst_City_Gras_10x10_Kompakt.glb. Each blade is independently rotated,
// positioned and bent; never a flat grass image or painted polygon.
function wcGrassBlade(b,x,y,z,h,w,a,lean,col){
 const dx=Math.cos(a)*w,dz=Math.sin(a)*w,lx=-Math.sin(a)*lean,lz=Math.cos(a)*lean;
 const profile=[[1,0,0],[-1,0,0],[.75,.45,.2025],[-.75,.45,.2025],[.4,.8,.64],[-.4,.8,.64],[0,1,1]];
 const p=profile.map(([u,v,k])=>[x+dx*u+lx*k,y+h*v,z+dz*u+lz*k]),faces=[[0,1,2],[1,3,2],[2,3,4],[3,5,4],[4,5,6]],n=[[0,1,0],[0,1,0],[0,1,0]];
 for(let i=0;i<faces.length;i++){const [u,v,k]=faces[i],shade=.79+i*.10;b.tri(p[u],p[v],p[k],col.map(c=>c*shade),6.35,n);}
}
function wcGrassPatch(b,X,Z,size,step,ground){
 const count=Math.round(size/step),pitch=size/count;let blades=0;
 for(let i=0;i<count;i++)for(let j=0;j<count;j++){
  const ix=Math.round(X/pitch)+i,iz=Math.round(Z/pitch)+j,x=X+(i+.12+.76*wcGrassHash(ix,iz,0))*pitch,z=Z+(j+.12+.76*wcGrassHash(ix,iz,1))*pitch;
  const y=ground(x,z);if(y==null)continue;
  const decay=wcGroundDecay(x,z),q=wcGrassHash(ix,iz,2),a=wcGrassHash(ix,iz,3)*Math.PI*2;
  const h=(.075+q*.14)*(1-.31*decay),w=(.008+.006*wcGrassHash(ix,iz,4))*(step>.24?1.8:1);
  // Same world-space decay as the shader: darker, shorter and brown in wet/dead patches.
  const col=[.19+.12*q,.48+.17*q,.09+.06*q],dead=[.205+.055*q,.155+.035*q,.065+.035*q];
  const c=col.map((v,k)=>v*(1-decay)+dead[k]*decay);
  wcGrassBlade(b,x,y+.006,z,h,w,a,(.035+q*.085)*(1+decay*.5),c);blades++;
 }
 return blades;
}
function wcNewGrassStream(geo=false){
 let owner=null;const chunks=new Map(),size=4;
 const dispose=o=>{if(o?.mesh){if(typeof bound!=='undefined'&&bound===o.mesh)bound=null;gl.deleteBuffer(o.mesh.b);}};
 return {clear(){for(const o of chunks.values())dispose(o);chunks.clear();owner=null;},draw(key,x,z,ground,tier=2){
  const local=geo&&typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='wurst';
  if(owner!==key){
   if(local&&typeof owner==='string'&&typeof key==='string'){const old=new Set(owner.split('|')),next=new Set(key.split('|'));for(const [k,o] of chunks){const tile='14/'+Math.floor(o.i*size/512)+'/'+Math.floor(o.j*size/512);if(old.has(tile)!==next.has(tile)){dispose(o);chunks.delete(k);}}}
   else this.clear();owner=key;
  }
  const radius=(!geo||local)?10:tier===1?20:28,near=10,need=[];
  const X=Math.floor(x/size),Z=Math.floor(z/size),R=Math.ceil(radius/size);
  const loaded=local?new Set(key.split('|')):null;
  for(let i=X-R;i<=X+R;i++)for(let j=Z-R;j<=Z+R;j++){if(loaded&&!loaded.has('14/'+Math.floor(i*size/512)+'/'+Math.floor(j*size/512)))continue;const d=Math.hypot((i+.5)*size-x,(j+.5)*size-z);if(d>radius+size*.7)continue;const k=i+','+j,old=chunks.get(k),level=d<near+(old?.level===1?2:0)?1:0;need.push({k,i,j,d,level,old});}
  need.sort((a,b)=>a.d-b.d);let budget=(!geo||local)?(tier===1?1:2):tier===1?2:4;
  for(const v of need){if(v.old?.level===v.level||budget<=0)continue;budget--;const b=new Mesh(),n=wcGrassPatch(b,v.i*size,v.j*size,size,v.level?(local?(tier===1?.125:.085):tier===1?.15:.085):.36,ground);dispose(v.old);chunks.set(v.k,{level:v.level,i:v.i,j:v.j,mesh:n?b.upload():null});}
  for(const [k,o] of chunks){const d=Math.hypot((o.i+.5)*size-x,(o.j+.5)*size-z);if(d>radius+9){dispose(o);chunks.delete(k);}else if(d<=radius+size*.7&&o.mesh)draw(o.mesh);}
 }};
}
const wcGrassClassic=wcNewGrassStream(),wcGrassGeo=wcNewGrassStream(true);
function wcClassicGround(region,ground,chunks,details,street,blocks,roads,shops,reserved,hit,roadDist){
 const near=wcSpatialBuildings(blocks.filter(o=>o.w>0&&o.d>0),wcRectBounds),doors=wcSpatialBuildings(shops.filter(o=>o.door),o=>[o.door.x-1.6,o.door.z-1.6,o.door.x+1.6,o.door.z+1.6]);
 return wcGroundIndex([ground,street,...chunks.map(o=>o.m),...details.map(o=>o.m)],(x,z)=>{
  if(region===0&&!cc34Land(x,z)||reserved(x,z)||near(x,z,.22).some(o=>hit(x,z,.15,o))||doors(x,z,.2).some(o=>Math.hypot(x-o.door.x,z-o.door.z)<1.6))return true;
  return roadDist(x,z)<2.18;
 });
}
function wcRoadDistance(x,z,r){const t=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l));return Math.hypot(x-r.a[0]-t*r.dx,z-r.a[1]-t*r.dz);}
// Street infill only in existing neighbourhoods. Preserve roads, coast and reserved facilities.
function wcRoadLotClear(o,segments,pad=2.25){
 for(const r of segments){const margin=r.w/2+pad,lo=[o.x-o.w/2-margin,o.z-o.d/2-margin],hi=[o.x+o.w/2+margin,o.z+o.d/2+margin],v=[r.dx,r.dz];let a=0,b=1;
  for(let k=0;k<2;k++){if(Math.abs(v[k])<1e-8){if(r.a[k]<lo[k]||r.a[k]>hi[k]){a=2;break;}continue;}const t=(lo[k]-r.a[k])/v[k],u=(hi[k]-r.a[k])/v[k];a=Math.max(a,Math.min(t,u));b=Math.min(b,Math.max(t,u));if(a>b)break;}
  if(a<=b)return false;
 }
 return true;
}
function wcFillStreetGaps({roads,blocks,land,reserved,roadDist,emit,ignore=()=>false}){
 const segments=wcRoadSegments(roads),local=wcRoadLocal(segments),near=wcSpatialBuildings(blocks.filter(o=>o.h>=2.6&&o.w>=4&&o.d>=4),wcRectBounds),index=ccIVBuildIndex(blocks),candidates=[],added=[];
 for(const road of roads){if((road.w||0)<5||road.w>25||road.bridge||road.water)continue;const pts=road.pts||road.points;let carry=8;
  for(let i=1;i<pts.length;i++){const A=wcRoadPoint(pts[i-1]),B=wcRoadPoint(pts[i]),dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)continue;
   for(;carry<L;carry+=10.5)for(const side of [-1,1]){
    const px=A[0]+dx/L*carry,pz=A[1]+dz/L*carry,rx=-dz/L*side,rz=dx/L*side;
    const q=wcGrassHash(Math.round(px),Math.round(pz),side+3),w=7.6+q*4.4,d=8.1+wcGrassHash(Math.round(px),Math.round(pz),6)*4.5;
    const x=px+rx*(road.w/2+3.1+(Math.abs(rx)*w+Math.abs(rz)*d)/2),z=pz+rz*(road.w/2+3.1+(Math.abs(rx)*w+Math.abs(rz)*d)/2);
    const homes=near(x,z,38).filter(o=>Math.hypot(o.x-x,o.z-z)<38&&!ignore(o));if(homes.length<2)continue;
    const h=Math.max(3.35,Math.min(18,Math.round(homes.reduce((s,o)=>s+o.h,0)/homes.length/2.9)*2.9+(q>.73?2.9:0)));
    candidates.push({x,z,w,d,h,q,score:homes.length});
   }
   carry-=L;
  }
 }
 candidates.sort((a,b)=>b.score-a.score||a.q-b.q);
 for(const o of candidates){const {x,z,w,d}=o,r=Math.hypot(w,d)/2;if(index.hit(x,z,w,d,1.25)||reserved(x,z,r+1)||!wcRoadLotClear(o,local(x,z)))continue;
  let safe=true;for(const dx of [-w/2-.16,0,w/2+.16])for(const dz of [-d/2-.16,0,d/2+.16]){const X=x+dx,Z=z+dz;if(!land(X,Z)||roadDist(X,Z)<2.30||local(X,Z).some(r=>wcRoadDistance(X,Z,r)<r.w/2+2.25)){safe=false;break;}}
  if(!safe)continue;
  o.cc33House=true;o.wcGapHouse=true;blocks.push(o);index.add(o);added.push(o);emit(o);
 }
 return added;
}
function wcClassicInfill(region,roads,blocks,chunks,roadDist,reserved){
 const batches=new Map(),palette=[[.76,.71,.64],[.68,.67,.62],[.82,.76,.66],[.63,.69,.70],[.72,.60,.48]];
 const result=wcFillStreetGaps({roads,blocks,land:(x,z)=>region===0?cc34Land(x,z):x>-368&&x<176&&Math.abs(z)<368,reserved,roadDist,emit(o){const X=Math.floor(o.x/64)*64+32,Z=Math.floor(o.z/64)*64+32,key=X+','+Z;if(!batches.has(key))batches.set(key,{x:X,z:Z,b:new Mesh()});const m=batches.get(key).b;ccIVCompactHouse(m,o.x,o.z,o.w,o.d,o.h,palette[Math.floor(o.q*5)],Math.floor(o.q*3));}});
 for(const b of batches.values())chunks.push({x:b.x,z:b.z,m:b.b.upload()});return result.length;
}
function wcGeoInfill(tile){
 if(tile.z!==14)return 0;
 const buildings=tile.buildings.filter(f=>f.base<1).map(f=>({x:(f.b[0]+f.b[2])/2,z:(f.b[1]+f.b[3])/2,w:f.b[2]-f.b[0],d:f.b[3]-f.b[1],h:f.h}));
 const b=tile.bounds,protectedAreas=wcSpatialBuildings([...tile.water,...tile.parks],f=>f.b),roadAt=wcRoadLocal(wcRoadSegments(tile.roads));
 const land=(x,z)=>x>b[0]+22&&x<b[2]-22&&z>b[1]+22&&z<b[3]-22&&!protectedAreas(x,z,.1).some(f=>wcPointRing(x,z,f.rings[0]));
 return wcFillStreetGaps({roads:tile.roads,blocks:buildings,land,reserved:(x,z,r)=>protectedAreas(x,z,r).some(f=>x+r>f.b[0]&&x-r<f.b[2]&&z+r>f.b[1]&&z-r<f.b[3]),roadDist:(x,z)=>roadAt(x,z).reduce((d,r)=>Math.min(d,wcRoadDistance(x,z,r)-r.w/2),Infinity),emit(o){const a=o.x-o.w/2,c=o.x+o.w/2,d=o.z-o.d/2,e=o.z+o.d/2;tile.buildings.push({rings:[[[a,d],[c,d],[c,e],[a,e]]],b:[a,d,c,e],h:o.h,base:0,estimated:true,wcGapHouse:true});}}).length;
}
function wcGeoGround(tile,meshes){
 const near=wcSpatialBuildings(tile.buildings.filter(f=>f.base<1),f=>f.b);
 return wcGroundIndex(meshes,(x,z)=>near(x,z,.25).some(f=>(wcPointRing(x,z,f.rings[0])&&!f.rings.slice(1).some(r=>wcPointRing(x,z,r)))||x>f.b[0]-.10&&x<f.b[2]+.10&&z>f.b[1]-.10&&z<f.b[3]+.10&&f.wcGapHouse));
}

