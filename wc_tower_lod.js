// Authentic source-baked LOD for new-city only. Every tile is projected
// from original CC0 Poly Haven wall + window geometry and source textures.
// Not a procedural window shader: actual source frame/glass silhouette.
const wcTowerLODGPU=new Map();let wcTowerLODBytes=0;
function wcTowerShape(o){
 if(o.shapeOverride)return o.shapeOverride;
 return [Math.max(1,Math.min(64,Math.round(o.w/3))),Math.max(1,Math.min(64,Math.round(o.d/3))),Math.max(1,Math.min(64,o.floors||Math.round(o.h/3)))];
}
function wcTowerSource(o){return o.source||(o.id%3===2?'factory':'urban');}
function wcTowerSeed(o){return Number.isFinite(o.seed)?o.seed:typeof wcAssetHash==='function'?wcAssetHash(o.x||0,o.z||0,76):.37;}
function wcTowerVariant(source,row,face,bay,seed){const k=(row*5+face*3+bay*7+Math.floor(seed*11))%3===0?1:0;return -48-(source==='factory'?2:0)-k;}
function wcTowerLODEmit(out,o,coarse=false){
 const [cols,rows,floors]=wcTowerShape(o),source=wcTowerSource(o),seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,startFloor=o.floorOffset||0,c=Math.cos(o.a||0),s=Math.sin(o.a||0);
 const W=o.w,D=o.d,H=o.h,Y=o.y||0,X=o.x||0,Z=o.z||0;
 const push=(p,N,uv,tag)=>{const [x,y,z]=p,[nx,ny,nz]=N;out.push(X+c*x+s*z,Y+y,Z-s*x+c*z,c*nx+s*nz,ny,-s*nx+c*nz,...uv,tag);};
 // Per-bay triangles in visible individual towers avoid fract derivatives
 // across window seams; horizon batch is only 8 side tris per building part.
 for(let f=0;f<4;f++){
  const h=f*Math.PI/2,C=Math.cos(h),S=Math.sin(h),span=f%2?D:W,dep=f%2?W:D,nb=f%2?rows:cols,
   half=Math.max(.02,dep/2-(o.shapeOverride?0:.012)),n=[S,0,C];
  function point(t,y){return [S*half+C*t,y,C*half-S*t];}
  function face(lo,hi,y0,y1,U,V,mat,k,u0=0,v0=0){
   const a=point(lo,y0),b=point(hi,y0),d=point(hi,y1),e=point(lo,y1);
   // glTF atlas rows are top-left; V descends with increasing world height.
   const uv0=[u0+.0002,v0+V-.0002,k],uv1=[u0+U-.0002,v0+V-.0002,k],uv2=[u0+U-.0002,v0+.0002,k],uv3=[u0+.0002,v0+.0002,k];
   for(const [p,uv] of [[a,uv0],[b,uv1],[d,uv2],[a,uv0],[d,uv2],[e,uv3]])push(p,n,uv,mat);
  }
  const k=(seed+.073*f)%1;
  if(coarse){
   face(-span/2,span/2,0,H,nb,floors,wcTowerVariant(source,startFloor,f,0,seed),k,0,-startFloor-floors);
  }else{
   for(let r=0;r<floors;r++)for(let j=0;j<nb;j++){
    const lo=span*(j/nb-.5),hi=span*((j+1)/nb-.5),y0=H*r/floors,y1=H*(r+1)/floors;
    face(lo,hi,y0,y1,1,1,wcTowerVariant(source,r+startFloor,f,j,seed),k,j,-(startFloor+r+1));
   }
  }
 }
 // Solid roof remains actual building dimensions, no extra collision height.
 const a=[-W/2,H,-D/2],b=[W/2,H,-D/2],d=[W/2,H,D/2],e=[-W/2,H,D/2],roof=[.39,.38,.36],top=[0,1,0];
 for(const p of [a,e,d,a,d,b])push(p,top,roof,33.5);
}
function wcTowerLODAppend(b,o,col,coarse=true){
 wcTowerLODEmit(b.v,o,coarse);return b;
}
function wcTowerLODBuffer(o){
 const [cols,rows,floors]=wcTowerShape(o),source=wcTowerSource(o),
 seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,off=(o.floorOffset||0)%18;
 const key=[source,cols,rows,floors,Math.floor(seed*8),off].join(':');
 let mesh=wcTowerLODGPU.get(key);
 if(mesh){wcTowerLODGPU.delete(key);wcTowerLODGPU.set(key,mesh);return mesh;}
 // Build in normalized building-local coordinates; actual instance scale
 // retains exact old footprint, total height and source bay aspect.
 const v=[];wcTowerLODEmit(v,{x:0,y:0,z:0,a:0,w:1,d:1,h:1,source,seed,floors,cols,rows,floorOffset:off,shapeOverride:[cols,rows,floors]},false);
 const a=new Float32Array(v),b=gl.createBuffer();if(!b)return null;
 gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,a,gl.STATIC_DRAW);bound=null;
 mesh={b,n:a.length/10,bytes:a.byteLength};wcTowerLODGPU.set(key,mesh);wcTowerLODBytes+=mesh.bytes;
 while(wcTowerLODGPU.size>48||(wcTowerLODBytes>8000000&&wcTowerLODGPU.size>1)){
  const [k,v]=wcTowerLODGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcTowerLODBytes-=v.bytes;wcTowerLODGPU.delete(k);
 }
 return mesh;
}
function wcTowerLODDraw(o,col=white){
 const mesh=wcTowerLODBuffer(o);if(!mesh)return false;
 draw(mesh,o.x,o.y||0,o.z,o.a||0,col,[o.w,o.h,o.d]);return true;
}
