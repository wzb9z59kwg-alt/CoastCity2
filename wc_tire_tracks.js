/* WC surface-only wheel rut and mud decals. Distances are world metres. */
function wcMakeTireTracks(opts={}){
 const life=60000,cap=opts.cap||4096,step=.24;
 let samples=new WeakMap(),segments=[],region=null,lastTick=-Infinity,version=0;
 const chunks=new Map(),chunkSize=opts.chunkSize||8;
 function key(x,z){return Math.floor(x/chunkSize)+','+Math.floor(z/chunkSize)}
 function alter(s,add){
  if(s.kind!=='grass')return;
  const r=s.width;
  for(let i=Math.floor((Math.min(s.x0,s.x1)-r)/chunkSize);i<=Math.floor((Math.max(s.x0,s.x1)+r)/chunkSize);i++)
  for(let j=Math.floor((Math.min(s.z0,s.z1)-r)/chunkSize);j<=Math.floor((Math.max(s.z0,s.z1)+r)/chunkSize);j++){
   const k=i+','+j;let c=chunks.get(k);
   if(add){if(!c){c={set:new Set(),rev:0};chunks.set(k,c)}c.set.add(s)}
   if(c){if(!add)c.set.delete(s);c.rev=++version;if(!c.set.size)chunks.delete(k)}
  }
 }
 function reset(){samples=new WeakMap();segments=[];chunks.clear();version++;lastTick=-Infinity}
 function expire(now){let n=0;while(n<segments.length&&now-segments[n].time>=life){alter(segments[n],false);n++}if(n){segments.splice(0,n);version++}}
 function append(s){segments.push(s);alter(s,true);version++}
 function alpha(s,now){return s.alpha*Math.max(0,Math.min(1,(life-(now-s.time))/15000))}
 function clearCar(c){samples.delete(c)}
 function tick(now,world,vehicles,groundAt){
  if(world!==region){region=world;reset()}
  expire(now);
  if(now-lastTick<65)return;
  lastTick=now;
  for(const c of vehicles){
   if(!c||!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a))continue;
   if(c.airborne||c.loop||(c.airY||0)>.12||c.cc93Wreck||c.cc93Wet||c.flying){clearCar(c);continue}
   const sport=c.kind==='coast-lambo'||c.kind==='coast-bolide'||c.model==='coast-lambo'||c.model==='coast-bolide';
   const side=sport?.95:.92,front=sport?1.43:1.34,width=sport?.14:.18;
   let old=samples.get(c),wheels=[];
   const fit=typeof wcMoreVehicleFit==='function'&&typeof wcMoreSourceKey==='function'&&c.geoOwned!=='tank'&&c.geoOwned!=='flyer'?wcMoreVehicleFit(wcMoreSourceKey(c)):null;
   if(c.geoOwned==='tank'||c.geoOwned==='flyer'){clearCar(c);continue}
   const contact=fit?fit.wheels.map((w,i)=>{const box=fit.wheelBounds?.[i];return [w[0],w[2],box?Math.max(.025,(box[1][0]-box[0][0])*.5):w[3]*.15]}):[[-side,-front,width],[side,-front,width],[-side,front,width],[side,front,width]];
   for(const [s,f,tread] of contact)wheels.push({x:c.x+Math.sin(c.a)*f+Math.cos(c.a)*s,z:c.z+Math.cos(c.a)*f-Math.sin(c.a)*s,width:tread,mud:0,lastGrass:-Infinity});
   if(!old||now-old.t>2000||Math.hypot(c.x-old.x,c.z-old.z)>7){samples.set(c,{t:now,x:c.x,z:c.z,wheels});continue}
   for(let i=0;i<4;i++){
    const a=old.wheels[i],b=wheels[i],dx=b.x-a.x,dz=b.z-a.z,d=Math.hypot(dx,dz),width=b.width||.18;
    b.mud=a.mud;b.lastGrass=a.lastGrass;
    if(now-a.lastGrass>life)b.mud=0;
    if(d<.045){b.x=a.x;b.z=a.z;continue}
    const n=Math.ceil(d/step),nx=-dz/d,nz=dx/d;let lastGrassSegment=null;
    for(let k=0;k<n;k++){
     const x0=a.x+dx*k/n,z0=a.z+dz*k/n,x1=a.x+dx*(k+1)/n,z1=a.z+dz*(k+1)/n;
     const mx=(x0+x1)/2,mz=(z0+z1)/2,mid=groundAt(mx,mz,b.mud>0);
     if(!mid)continue;
     // Keep the entire tread footprint on the actual same surface, including edges.
     const edgeA=groundAt(mx+nx*width,mz+nz*width,b.mud>0),edgeB=groundAt(mx-nx*width,mz-nz*width,b.mud>0);
     if(!edgeA||!edgeB||edgeA.kind!==mid.kind||edgeB.kind!==mid.kind)continue;
     const p0=groundAt(x0,z0,b.mud>0),p1=groundAt(x1,z1,b.mud>0);
     if(!p0||!p1||p0.kind!==mid.kind||p1.kind!==mid.kind)continue;
     // A decal spans four corners, not just its centre line. Reject a corner
     // crossing a curb, waterline or protected building even on angled turns.
     if(![[x0+nx*width,z0+nz*width],[x0-nx*width,z0-nz*width],[x1+nx*width,z1+nz*width],[x1-nx*width,z1-nz*width]].every(([x,z])=>groundAt(x,z,b.mud>0)?.kind===mid.kind))continue;
     if(mid.kind==='grass'){
      b.mud=2;b.lastGrass=now;
      if(lastGrassSegment&&Math.abs(lastGrassSegment.x1-x0)+Math.abs(lastGrassSegment.z1-z0)<.00001&&Math.abs(lastGrassSegment.y1-p1.y)<.003){lastGrassSegment.x1=x1;lastGrassSegment.z1=z1;lastGrassSegment.y1=p1.y;}else{if(lastGrassSegment)append(lastGrassSegment);lastGrassSegment={kind:'grass',time:now,x0,z0,x1,z1,y0:p0.y,y1:p1.y,width,alpha:.60};}
     }else if(mid.kind==='road'&&b.mud>0){
      const len=d/n,used=Math.min(len,b.mud),q=used/len;
      append({kind:'road',time:now,x0,z0,x1:x0+(x1-x0)*q,z1:z0+(z1-z0)*q,y0:p0.y,y1:p0.y+(p1.y-p0.y)*q,width:width*.86,alpha:.52*(.18+.82*b.mud/2)});
      b.mud=b.mud-used<1e-5?0:b.mud-used;
     }
    }
    if(lastGrassSegment)append(lastGrassSegment);
   }
   samples.set(c,{t:now,x:c.x,z:c.z,wheels});
  }
  if(segments.length>cap){for(const s of segments.splice(0,segments.length-cap))alter(s,false);version++}
 }
 function crushed(x,z,now){
  const c=chunks.get(key(x,z));if(!c)return false;
  for(const s of c.set){
   if(alpha(s,now)<.13)continue;
   const dx=s.x1-s.x0,dz=s.z1-s.z0,t=Math.max(0,Math.min(1,((x-s.x0)*dx+(z-s.z0)*dz)/(dx*dx+dz*dz||1)));
   if((x-s.x0-t*dx)**2+(z-s.z0-t*dz)**2<(s.width*.80)**2)return true;
  }
  return false
 }
 return {tick,expire,alpha,reset,crushed,get version(){return version},get segments(){return segments},chunkRevision:(i,j)=>chunks.get(i+','+j)?.rev||0,clearCar};
}
if(typeof window==='undefined'&&typeof module!=='undefined'&&module.exports)module.exports={wcMakeTireTracks};
function wcTireRoadIndex(world){
 const grid=new Map(),big=[],cell=12;
 for(const t of world.ground?.wcSurface||[]){
  if(!t.road)continue;
  const [a,b,c,d]=t.b,X=Math.floor(a/cell),Z=Math.floor(b/cell),U=Math.floor(c/cell),V=Math.floor(d/cell);
  if((U-X+1)*(V-Z+1)>256){big.push(t);continue}
  for(let i=X;i<=U;i++)for(let j=Z;j<=V;j++){const k=i+','+j;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(t)}
 }
 return (x,z)=>{
  let best=null;
  const test=t=>{if(x<t.b[0]||x>t.b[2]||z<t.b[1]||z>t.b[3]||best!==null&&t.y<=best)return;
   const a=(t.bx-t.ax)*(z-t.az)-(t.bz-t.az)*(x-t.ax),b=(t.cx-t.bx)*(z-t.bz)-(t.cz-t.bz)*(x-t.bx),c=(t.ax-t.cx)*(z-t.cz)-(t.az-t.cz)*(x-t.cx);
   if(t.area>0?Math.min(a,b,c)<-.001:Math.max(a,b,c)>.001)return;best=t.y;
  };
  for(const t of big)test(t);for(const t of grid.get(Math.floor(x/cell)+','+Math.floor(z/cell))||[])test(t);
  return best;
 };
}
function wcTireGeoSurface(tileAt,land,reserved,contains,x,z,wantsRoad){
 // Only detailed, published tiles with the same grass mask used by the renderer.
 const t=tileAt(x,z);if(!t?.wcGround||!t.meshes?.length)return null;
 const g=t.wcGround(x,z);if(g!=null)return {kind:'grass',y:g};
 if(!wantsRoad||!t.wcRoadMaskAt||!land(t,x,z))return null;
 // Same indexed road segment and elevation used to generate the actual asphalt.
 // Source airport/harbor facility pavement has no general road certificate here.
 if(reserved(x,z))return null;
 const buildings=t.grid?.get(Math.floor(x/32)+','+Math.floor(z/32))||[];
 if(buildings.some(f=>f.rings?.[0]&&contains(x,z,f.rings[0])))return null;
 let best=Infinity,y=null;
 for(const r of t.wcRoadMaskAt(x,z)){if(r.src?.airport||r.src?.water||r.l<.01)continue;const q=((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l;if(q<0||q>1)continue;const edge=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz)-r.w/2;
 if(edge<=-.015&&edge<best){best=edge;y=r.src.heights[0]*(1-q)+r.src.heights[1]*q;}}
 return Number.isFinite(y)?{kind:'road',y}:null;
}
function wcMakeTireRuntime(){
 let world=null,roadAt=null,geom=null,lastBuild=-Infinity,lastRev=-1,lastX=Infinity,lastZ=Infinity,lastTiles=null;
 const tracks=wcMakeTireTracks({chunkSize:4});
 function surface(x,z,wantsRoad){
  const d=world.roadDist(x,z);
  if(d<2.18){
   if(!wantsRoad||d>=-.16)return null;
   if(!roadAt)roadAt=wcTireRoadIndex(world);
   const y=roadAt(x,z);return y===null?null:{kind:'road',y};
  }
  const y=world.wcGround(x,z);return y===null||y===undefined?null:{kind:'grass',y};
 }
 function tick(now,w,playerCar,nearCars,p,groundOverride=null,airborneCar=null){
  if(w!==world){world=w;roadAt=null}
  if(!groundOverride&&(!w?.wcGround||!w?.roadDist))return;
  if(airborneCar)tracks.clearCar(airborneCar);
  const vehicles=nearCars.filter(o=>o!==playerCar&&o!==airborneCar&&Math.hypot(o.x-p.x,o.z-p.z)<24).sort((a,b)=>Math.hypot(a.x-p.x,a.z-p.z)-Math.hypot(b.x-p.x,b.z-p.z)).slice(0,7);
  if(playerCar&&playerCar!==airborneCar)vehicles.unshift(playerCar);
  tracks.tick(now,w,vehicles,groundOverride||surface);
 }
 function drawMarks(now,p,tileAt=null,tileKey=null){
  tracks.expire(now);
  if(!tracks.segments.length){if(geom)geom.n=0;lastRev=-1;return}
  if((now-lastBuild>100||lastTiles!==tileKey)&&(lastTiles!==tileKey||tracks.version!==lastRev||Math.hypot(lastX-p.x,lastZ-p.z)>3||now-tracks.segments[0].time>45000)){
   lastBuild=now;lastRev=tracks.version;lastX=p.x;lastZ=p.z;lastTiles=tileKey;
   const v=[],visible=tracks.segments.filter(s=>Math.hypot(s.x0-p.x,s.z0-p.z)<55&&(!tileAt||[tileAt(s.x0,s.z0),tileAt(s.x1,s.z1)].every(t=>t?.wcGround&&t.meshes?.length))).slice(-1800);
   for(const s of visible){
    let dx=s.x1-s.x0,dz=s.z1-s.z0,d=Math.hypot(dx,dz);if(d<.001)continue;
    const nx=-dz/d*s.width,nz=dx/d*s.width,a=tracks.alpha(s,now);
    if(a<=.01)continue;
    const color=s.kind==='grass'?[.205,.151,.09]:[.185,.132,.078];
    function point(end,t,alpha){
     return [ (end?s.x1:s.x0)+nx*t,(end?s.y1:s.y0)+.012,(end?s.z1:s.z0)+nz*t,0,1,0,...color,-8-alpha ];
    }
    const l=[-1,-.70,.70,1],op=[0,a,a,0];
    for(let i=0;i<3;i++){const A=point(0,l[i],op[i]),B=point(1,l[i],op[i]),C=point(1,l[i+1],op[i+1]),D=point(0,l[i+1],op[i+1]);v.push(...A,...C,...B,...A,...D,...C)}
   }
   if(!geom)geom={b:gl.createBuffer(),n:0};
   gl.bindBuffer(gl.ARRAY_BUFFER,geom.b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.DYNAMIC_DRAW);geom.n=v.length/10;bound=null;
  }
  if(!geom?.n)return;
  const blend=gl.isEnabled(gl.BLEND),depth=gl.getParameter(gl.DEPTH_WRITEMASK),src=gl.getParameter(gl.BLEND_SRC_RGB),dst=gl.getParameter(gl.BLEND_DST_RGB),sa=gl.getParameter(gl.BLEND_SRC_ALPHA),da=gl.getParameter(gl.BLEND_DST_ALPHA);
  gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);try{draw(geom);}finally{gl.depthMask(depth);gl.blendFuncSeparate(src,dst,sa,da);if(!blend)gl.disable(gl.BLEND);}
 }
 return {tick,draw:drawMarks,chunkRevision:(i,j)=>tracks.chunkRevision(i,j),crushed:(x,z)=>tracks.crushed(x,z,performance.now())};
}
const wcTireRuntime=wcMakeTireRuntime(),wcTireGeoRuntime=wcMakeTireRuntime();
