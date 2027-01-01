// Actual source UV mesh frames/doors and flat UV-mapped masonry bay.
// Encoded 14 bytes: xyz millimetres, normal int8, UV int16 /8192, kind.
// New material tags -41 plaster, -42 objects, -43 brick, -44 windows.
// C.rg is glTF top-origin UV for negative tags, C.b neutral fallback parameter.
const wcFacadeDecoded=new Map(),wcFacadeGPU=new Map();
let wcFacadeBudget=0,wcFacadeBuilds=0,wcFacadePass=false,wcFacadeGPUBytes=0;
let wcFacadeView=null;
function wcFacadeBegin(camera=null){
 wcFacadeView=null;if(camera?.e&&camera?.t){const x=camera.t[0]-camera.e[0],z=camera.t[2]-camera.e[2],d=Math.hypot(x,z);if(d>.01)wcFacadeView=[x/d,z/d];}
 // Keep the entire visible street coherent instead of just one detailed house.
 // Actual frame pressure automatically selects mid detail before a large GPU stall.
 const rate=typeof fps==='number'&&fps>0?fps:60,pressure=rate<23?.38:rate<35?.64:1;
 wcFacadeBudget=Math.round((quality>=3?245000:quality===2?120000:0)*pressure);
 wcFacadeBuilds=rate<23?2:4;wcFacadePass=true;if(typeof wcMidFacadeBegin==='function')wcMidFacadeBegin();if(typeof wcArchDecorBegin==='function')wcArchDecorBegin();
}
function wcFacadeSource(key){
 if(wcFacadeDecoded.has(key))return wcFacadeDecoded.get(key);
 const raw=atob(WC_FACADE_UV[key]||WC_FACADE_ARCH[key]||(typeof WC_FACADE_COMPLETE!=='undefined'&&WC_FACADE_COMPLETE[key])),bytes=new Uint8Array(raw.length);
 for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
 const d=new DataView(bytes.buffer),out=new Float32Array(raw.length/14*10);
 for(let i=0,j=0;i<raw.length;i+=14,j+=10){
  for(let k=0;k<3;k++){out[j+k]=d.getInt16(i+k*2,true)*.001;out[j+k+3]=d.getInt8(i+6+k)/127;}
  out[j+6]=d.getInt16(i+9,true)/8192;out[j+7]=d.getInt16(i+11,true)/8192;out[j+8]=0;out[j+9]=d.getUint8(i+13);
 }
 wcFacadeDecoded.set(key,out);return out;
}
function wcRegisterFacade(m,x,z,w,d,h,col,style,body){
 if(Math.min(w,d,body)<2.7||Math.max(w,d)>45||body>42)return;
 (m.wcOriginal||(m.wcOriginal=[])).push({kind:'facade',x,y:0,z,w,d,h:body,
  source:style===2?'factory':'urban',col});
}
function wcArchAlt(arch,j,r,f,seed=0){
 if(!arch)return (r*5+f*3+j*7+Math.floor(seed*11))%3===0;
 const p=arch.pattern||0,k=p%4,q=Math.floor(p/4);
 // Horizontal belts, alternating vertical bays, staggered floor rhythm,
 // or paired bays, all from the two actual source glTF window profiles.
 if(k===0)return (r+q+f)%3===0;
 if(k===1)return (j+q+f)%2===0;
 if(k===2)return (j+r+q+f)%3!==0;
 return (Math.floor(j/2)+r+q+f)%2===0;
}
function wcArchShape(o){
 const a=o.arch;
 return [Math.max(1,Math.min(6,Math.round(o.w/a.bay))),Math.max(1,Math.min(6,Math.round(o.d/a.bay))),Math.max(1,Math.min(64,o.floors||Math.round(o.h/a.floor)))];
}
// Integer material tags preserve style ID exactly even in WebGL 1 mediump.
// Source indices 41–51 remain in the low nibble; no per-window randomness.
function wcArchTag(tag,arch){return arch&&tag<=-41&&tag>=-51?-100-(arch.code-1)*16-(-tag-41):tag;}
function wcFacadeShape(a){
 if(a.arch&&typeof wcArchShape==='function')return wcArchShape(a);
 return [Math.max(1,Math.min(6,Math.round(a.w/3))),Math.max(1,Math.min(6,Math.round(a.d/3))),Math.max(1,Math.min(10,Math.round(a.h/3)))];
}
const wcFacadeWindowColors=[[1,.48,.12],[.42,.70,1],[1,.85,.53],[.76,.49,1],[.55,1,.75],[.12,.16,.19]];
// Robust source-glazing LOD. The old *_window_mid streams were triangle
// samples: the source glass was replaced by one rectangle, while most
// opaque mullion triangles disappeared. Rebuild the front section from
// all connected pane polygons in the genuine full source mesh instead.
// Every projected frame/glass vertex samples the same source-baked bay atlas.
// Surface polygons partition the aperture, never overlay a giant glass quad.
const wcPaneProfileCache=new Map();
function wcSourcePaneProfile(source,alt){
 const key=source+(alt?'_alt':'_normal');
 if(wcPaneProfileCache.has(key))return wcPaneProfileCache.get(key);
 const a=wcFacadeSource(source+'_whole_window'+(alt?'_alt':'')),sets=[],byVert=new Map(),parents=[];
 function find(i){while(parents[i]!==i){parents[i]=parents[parents[i]];i=parents[i];}return i;}
 for(let i=0;i<a.length;i+=30)if(a[i+9]===5){
  const p=[];for(let j=i;j<i+30;j+=10)p.push([Math.round(a[j]*1000)/1000,Math.round(a[j+1]*1000)/1000,a[j+2]]);
  const n=sets.length;sets.push(p);parents.push(n);
  for(const [x,y] of p){const k=x+':'+y,old=byVert.get(k);if(old!==undefined)parents[find(n)]=find(old);byVert.set(k,n);}
 }
 const groups=new Map();
 for(let i=0;i<sets.length;i++){const k=find(i);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(...sets[i]);}
 function hull(p){
  const v=Array.from(new Map(p.map(q=>[q[0]+':'+q[1],q])).values()).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),half=v=>{const r=[];for(const p of v){while(r.length>1&&cross(r[r.length-2],r[r.length-1],p)<=1e-8)r.pop();r.push(p);}return r.slice(0,-1);};
  return half(v).concat(half(v.slice().reverse()));
 }
 const panes=Array.from(groups.values(),p=>{const h=hull(p),lo=Math.min(...h.map(q=>q[0])),hi=Math.max(...h.map(q=>q[0])),y0=Math.min(...h.map(q=>q[1])),y1=Math.max(...h.map(q=>q[1]));return {h,lo,hi,y0,y1,z:Math.min(...h.map(q=>q[2]))};});
 const aperture=source==='factory'?(alt?[-1.125,1.125,.550,2.462]:[-1.010,1.010,.655,2.235]):[-.950,.950,.460,2.150];
 const [L,R,B,T]=aperture,frameZ=source==='factory'?(alt?-.146:-.157):-.058;
 const rowMap=new Map();for(const p of panes){const k=Math.round(p.y0*1000);if(!rowMap.has(k))rowMap.set(k,[]);rowMap.get(k).push(p);}
 const rows=Array.from(rowMap.values()).sort((a,b)=>a[0].y0-b[0].y0);
 const tris=[];
 function tri(a,b,c,N=[0,0,1]){const u=b.map((x,j)=>x-a[j]),v=c.map((x,j)=>x-a[j]),cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];if(Math.hypot(...cross)<1e-8)return;if(cross.reduce((t,x,j)=>t+x*N[j],0)<0)[b,c]=[c,b];tris.push([a,b,c,N]);}
 function quad(a,b,c,d,N){tri(a,b,c,N);tri(a,c,d,N);}
 function rect(x0,y0,x1,y1){if(x1-x0>1e-6&&y1-y0>1e-6)quad([x0,y0,frameZ],[x1,y0,frameZ],[x1,y1,frameZ],[x0,y1,frameZ]);}
 let prev=B;
 for(const row of rows){
  row.sort((a,b)=>a.lo-b.lo);
  const y0=row[0].y0,y1=Math.max(...row.map(p=>p.y1));rect(L,prev,R,y0);let x=L;
  for(const p of row){
   rect(x,y0,p.lo,y1);
   // Each convex pane is an exact source boundary, not a generic grid.
   // True per-pane depth for urban double-sash; factory mullions in the
   // source are only ~11mm ahead of glass, use one coplanar depth at this
   // LOD to avoid tiny overlapping surfaces and expensive invisible reveals.
   const z=source==='factory'?frameZ:p.z,h=p.h;
   for(let i=1;i<h.length-1;i++)tri([h[0][0],h[0][1],z],[h[i][0],h[i][1],z],[h[i+1][0],h[i+1][1],z]);
   // Source panes have flat bottoms and convex, sometimes arched tops.
   // Fill above the exact top boundary, using no plane under the pane.
   const xs=Array.from(new Set(h.map(q=>q[0]))).sort((a,b)=>a-b);
   function upper(x){let y=-Infinity;for(let i=0;i<h.length;i++){const a=h[i],b=h[(i+1)%h.length];if(x<Math.min(a[0],b[0])-1e-8||x>Math.max(a[0],b[0])+1e-8)continue;y=Math.max(y,Math.abs(b[0]-a[0])<1e-8?Math.max(a[1],b[1]):a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]));}return y;}
   for(let i=0;i<xs.length-1;i++){const u=xs[i],v=xs[i+1],yu=upper(u),yv=upper(v);quad([u,yu,frameZ],[v,yv,frameZ],[v,y1,frameZ],[u,y1,frameZ]);}
   if(source!=='factory')for(let i=0;i<h.length;i++){const a=h[i],b=h[(i+1)%h.length],dx=b[0]-a[0],dy=b[1]-a[1],n=Math.hypot(dx,dy)||1;
    // Inward aperture return; no overlap with either disjoint front polygon.
    quad([a[0],a[1],frameZ],[b[0],b[1],frameZ],[b[0],b[1],z],[a[0],a[1],z],[-dy/n,dx/n,0]);}
   x=p.hi;
  }
  rect(x,y0,R,y1);prev=y1;
 }rect(L,prev,R,T);
 const C=[L,B,frameZ],D=[R,B,frameZ],E=[R,T,frameZ],F=[L,T,frameZ],normal=[0,0,1],compact=[[C,D,E,normal],[C,E,F,normal]];
 const out={tris,compact,aperture,frameZ,panes:panes.length,glassZ:Math.min(...panes.map(p=>p.z)),frameTag:source==='factory'?-44:-42,wallTag:source==='factory'?-43:-41};
 wcPaneProfileCache.set(key,out);return out;
}

function wcFacadeMaterial(type){return type===1?-42:type===2?-41:type===3?-43:type===4?-44:4.35;}
// Planar source wall UV mapping measured from the exact wall kit.
// Urban source is affine within 0.00023 UV; factory front is approximately
// affine (mean residual 0.0022). Removes brick relief overlaps/decimation
// puckering, retaining the actual diffuse, normal and roughness textures.
// A full rectangular backing is deliberately BEHIND the opaque source glass.
const wcFacadeWallRect=[[-1.5,0],[1.5,0],[1.5,3],[-1.5,0],[1.5,3],[-1.5,3]];
function wcFacadeGeometryShallow(source,cols,rows,floors){
 const w=cols*3,d=rows*3,out=[],win=wcFacadeSource(source+'_window'),walltag=source==='factory'?-43:-41;
 for(let f=0;f<4;f++){
  const angle=f*Math.PI/2,c=Math.cos(angle),s=Math.sin(angle),n=f%2?rows:cols,half=(f%2?w:d)/2;
  for(let r=0;r<floors;r++)for(let j=0;j<n;j++){
   const t=(j+.5-n/2)*3,px=s*half+c*t,pz=c*half-s*t;
   const glow=wcFacadeWindowColors[(r*3+j*7+f)%wcFacadeWindowColors.length];
   // One plane, shared exact corners, no coplanar masonry triangles.
   for(const [x,y] of wcFacadeWallRect){const z=-.038;out.push(px+c*x+s*z,3*r+y,pz-s*x+c*z,s,0,c,(x+1.5)/3,1-y/3,0,walltag);}
   for(let i=0;i<win.length;i+=30){
    const type=win[i+9];
    // Preserve original source geometry but compress the depth consistently
    // inside the collision envelope; opaque frame is always ahead of glass.
    const zAt=k=>type===5?-.031+Math.max(0,Math.min(.001,(win[k+2]+.168)*.009)):Math.max(-.026,Math.min(-.005,win[k+2]*.052-.015));
    // Drop truly degenerate post-decimation triangles only.
    const X=win[i+10]-win[i],Y=win[i+11]-win[i+1],Z=zAt(i+10)-zAt(i),u=win[i+20]-win[i],v=win[i+21]-win[i+1],q=zAt(i+20)-zAt(i);
    if(Math.hypot(Y*q-Z*v,Z*u-X*q,X*v-Y*u)<1e-8)continue;
    for(let k=i;k<i+30;k+=10){
     const x=win[k],z=zAt(k),nx=win[k+3],nz=win[k+5],rgb=type===5?glow:[win[k+6],win[k+7],0];
     out.push(px+c*x+s*z,3*r+win[k+1],pz-s*x+c*z,c*nx+s*nz,win[k+4],-s*nx+c*nz,...rgb,wcFacadeMaterial(type));
    }
   }
  }
 }
 return new Float32Array(out);
}
// The approved test-district facade uses true window cavities and visible
// stone moulding. These are geometry, not a second fake window shader.
// Depth dimensions are metres, divided by quantized instance scale so every
// wall stays ~0.18m inward even when a building's bay width differs.
function wcFacadeDepthClass(s){return Math.max(.25,Math.round(s*4)*.25);}
function wcFacadeEntryBay(a,x,z,cols,rows,sx,sz){
 if(!a.entry||!Number.isFinite(a.entry.a))return [-1,-1];
 const angle=a.a||0,e=a.entry,face=((Math.round((e.a-angle)/(Math.PI/2))%4)+4)%4,n=face%2?rows:cols,
 dx=e.x-x,dz=e.z-z,rx=(Math.cos(angle)*dx-Math.sin(angle)*dz)/sx,rz=(Math.sin(angle)*dx+Math.cos(angle)*dz)/sz,
 h=face*Math.PI/2,t=Math.cos(h)*rx-Math.sin(h)*rz;
 return [face,Math.max(0,Math.min(n-1,Math.floor(t/3+n/2)))];
}
function wcFacadeDeepGeometry(source,cols,rows,floors,opt){
 const W=cols*3,D=rows*3,out=[],walltag=source==='factory'?-43:-41,
 full=wcFacadeSource(source+'_window'),mid=wcFacadeSource(source+'_window_mid'),
 alt=source==='urban'?wcFacadeSource('urban_window_alt'):full,
 cornice=wcFacadeSource(source+'_cornice'),base=wcFacadeSource(source+'_base'),
 trim=[.34,.35,.35],stone=[.43,.44,.43],sill=[.49,.48,.45];
 const [lo,hi,bottom,top]=source==='factory'?[-1.010,1.010,.655,2.235]:[-.950,.950,.460,2.150];
 for(let f=0;f<4;f++){
  const angle=f*Math.PI/2,c=Math.cos(angle),s=Math.sin(angle),n=f%2?rows:cols,half=(f%2?W:D)/2,
  zscale=f%2?opt.depthX:opt.depthZ,depth=v=>v/zscale;
  const wall=depth(-.18),back=depth(-.42),front=depth(-.014),ledge=depth(-.045);
  function bay(j,r){
   const t=(j+.5-n/2)*3,px=s*half+c*t,pz=c*half-s*t,oy=r*3;
   const push=(p,normal,rgb,mat)=>{const [x,y,z]=p,[nx,ny,nz]=normal;out.push(px+c*x+s*z,oy+y,pz-s*x+c*z,c*nx+s*nz,ny,-s*nx+c*nz,...rgb,typeof wcArchTag==='function'?wcArchTag(mat,opt.arch):mat);};
   function quad(p0,p1,p2,p3,N,mat,rgb){
    const u=p1.map((v,k)=>v-p0[k]),v=p2.map((v,k)=>v-p0[k]),cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    const seq=cross.reduce((d,q,k)=>d+q*N[k],0)>=0?[p0,p1,p2,p0,p2,p3]:[p0,p2,p1,p0,p3,p2];
    for(const P of seq)push(P,N,typeof rgb==='function'?rgb(P):rgb,mat);
   }
   function masonry(x0,y0,x1,y1){if(x1-x0<=1e-5||y1-y0<=1e-5)return;quad([x0,y0,wall],[x1,y0,wall],[x1,y1,wall],[x0,y1,wall],[0,0,1],walltag,P=>[(P[0]+1.5)/3,1-P[1]/3,0]);}
   function jamb(x0,x1,y0,y1){
    quad([x0,y0,wall],[x0,y1,wall],[x0,y1,back],[x0,y0,back],[1,0,0],33.5,stone);
    quad([x1,y0,wall],[x1,y0,back],[x1,y1,back],[x1,y1,wall],[-1,0,0],33.5,stone);
    quad([x0,y0,wall],[x0,y0,back],[x1,y0,back],[x1,y0,wall],[0,1,0],33.5,sill);
    quad([x0,y1,wall],[x1,y1,wall],[x1,y1,back],[x0,y1,back],[0,-1,0],33.5,stone);
   }
   function band(y0,y1,z0,z1,col,x0=-1.5,x1=1.5){
    // Visible front fascia, top and lower return. Bay ends touch but don't
    // stack coplanar faces. Geometry extends only inwards from footprint.
    quad([x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],[0,0,1],33.5,col);
    quad([x0,y1,z0],[x0,y1,z1],[x1,y1,z1],[x1,y1,z0],[0,1,0],33.5,col);
    quad([x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1],[0,-1,0],33.5,col);
    if(x0> -1.5){quad([x0,y0,z0],[x0,y0,z1],[x0,y1,z1],[x0,y1,z0],[-1,0,0],33.5,col);}
    if(x1<1.5){quad([x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[x1,y0,z1],[1,0,0],33.5,col);}
   }
   function kit(v,transform,col=null,sourceExact=false){
    for(let i=0;i<v.length;i+=30){
     const type=v[i+9],p=[transform(v[i],v[i+1],v[i+2]),transform(v[i+10],v[i+11],v[i+12]),transform(v[i+20],v[i+21],v[i+22])],
     u=p[1].map((x,k)=>x-p[0][k]),w=p[2].map((x,k)=>x-p[0][k]),cross=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];
     if(Math.hypot(...cross)<1e-8)continue;
     for(let k=0;k<3;k++){
      const j=i+k*10,rgb=col||(type===5?glow:[v[j+6],v[j+7],0]),mat=col?33.5:sourceExact&&type===6?(source==='urban'?-45:-46):sourceExact&&type===5?4.375:wcFacadeMaterial(type);
      // Source normals transform inversely with the effective transverse
      // scaling; re-normalizing avoids incorrect lighting on deep profiles.
      const nn=[v[j+3],v[j+4],v[j+5]*zscale/(sourceExact?1:.85)],L=Math.hypot(...nn)||1;
      push(p[k],nn.map(x=>x/L),rgb,mat);
     }
    }
   }
   const entry=r===0&&f===opt.entryFace&&j===opt.entryBay,glow=wcFacadeWindowColors[(r*3+j*7+f)%wcFacadeWindowColors.length];
   if(entry){
    // Only the real registered entrance receives a source door, drawn
    // independently at its exact coordinate. This bay has no fake window.
    masonry(-1.5,0,1.5,3);
   }else if(opt.originalFaces&&(opt.originalFaces&(1<<f))&&typeof WC_FACADE_COMPLETE!=='undefined'){
    // Exact matching original wall and window from the approved test world's
    // Poly Haven kit. No hand-shaped aperture and no collapse decimation on
    // the closest façade; planar-only wall dissolve preserves UV boundaries.
    const altKey=(opt.arch&&typeof wcArchAlt==='function'?wcArchAlt(opt.arch,j,r,f):source==='urban'&&r>0&&(j+f+r+opt.variant)%3===1)?'_alt':'';
    const wallSrc=wcFacadeSource(source+'_whole_wall'+altKey+'_planar');
    const windowSrc=wcFacadeSource(source+'_whole_window'+altKey+(opt.tier==='source-planar'?'_planar':''));
    const direct=(x,y,z)=>[x,y,depth(-.175+z)];
    kit(wallSrc,direct,null,true);kit(windowSrc,direct,null,true);
   }else if(typeof WC_FACADE_COMPLETE!=='undefined'){
    // Full source glazing grid reconstructed from actual connected GLTF
    // panes; the old mid-decimation streams erased most of the mullions.
    // Use the same authentic source bake as towers, joined to real relief.
    const alt=opt.arch&&typeof wcArchAlt==='function'?wcArchAlt(opt.arch,j,r,f):(j+f+r+opt.variant)%3===1,pr=wcSourcePaneProfile(source,alt),[L,R,B,T]=pr.aperture;
    const tag=-48-(source==='factory'?2:0)-(alt?1:0),fd=depth(-.18+.85*pr.frameZ),seed=(opt.variant*.217+.073*f+.137)%1;
    const uv=P=>[j+Math.max(.0002,Math.min(.9998,(P[0]+1.5)/3)),-r-1+Math.max(.0002,Math.min(.9998,1-P[1]/3)),seed];
    function face(x0,y0,x1,y1){quad([x0,y0,wall],[x1,y0,wall],[x1,y1,wall],[x0,y1,wall],[0,0,1],tag,uv);}
    face(-1.5,0,L,3);face(R,0,1.5,3);face(L,0,R,B);face(L,T,R,3);
    quad([L,B,wall],[L,T,wall],[L,T,fd],[L,B,fd],[1,0,0],walltag,P=>[(P[0]+1.5+(P[2]-wall)*zscale)/3,1-P[1]/3,0]);
    quad([R,B,wall],[R,B,fd],[R,T,fd],[R,T,wall],[-1,0,0],walltag,P=>[(P[0]+1.5+(P[2]-wall)*zscale)/3,1-P[1]/3,0]);
    quad([L,B,wall],[L,B,fd],[R,B,fd],[R,B,wall],[0,1,0],walltag,P=>[(P[0]+1.5)/3,1-(P[1]+(P[2]-wall)*zscale)/3,0]);
    quad([L,T,wall],[R,T,wall],[R,T,fd],[L,T,fd],[0,-1,0],walltag,P=>[(P[0]+1.5)/3,1-(P[1]+(P[2]-wall)*zscale)/3,0]);
    for(const t of (opt.midFaces===undefined||(opt.midFaces&(1<<f))?pr.tris:pr.compact)){const N=t[3],nn=[N[0],N[1],N[2]*zscale/.85],n=Math.hypot(...nn)||1;for(let i=0;i<3;i++){const [x,y,z]=t[i];push([x,y,depth(-.18+.85*z)],nn.map(x=>x/n),uv(t[i]),tag);}}
   }else{
    // Exact rectangular aperture measured from source GLTF boundary edges.
    // Even the material behind the glass is now a structural wall, not fake panes.
    masonry(-1.5,0,lo,3);masonry(hi,0,1.5,3);masonry(lo,0,hi,bottom);masonry(lo,top,hi,3);
    jamb(lo,hi,bottom,top);
    const v=(opt.tier==='mid'||opt.originalFaces)?mid:(source==='urban'&&r>0&&(j+f+r+opt.variant)%3===1?alt:full);
    kit(v,(x,y,z)=>[x,y,depth(-.18+.85*z)]);
    // Source building window frames have visible lintels and sills; these
    // subtle strips add the shadow-catching border seen in Testviertel.
    band(bottom-.10,bottom-.045,wall,ledge,sill,lo-.12,hi+.12);
   }
   if(r===0&&!entry&&!opt.noBase){
    // The true source plinth mesh is only 8 triangles. Scale its height;
    // original width stays exact. Keep main doorway path uncovered.
    if(opt.originalFaces&&(opt.originalFaces&(1<<f))&&typeof WC_FACADE_COMPLETE!=='undefined'&&WC_FACADE_COMPLETE[source+'_whole_base']){kit(wcFacadeSource(source+'_whole_base'),(x,y,z)=>[x,y*.42,depth(-.21+z)],null,true);}else kit(base,(x,y,z)=>[x,y*.42,depth(-.18+.77*z)],trim);
   }
   // Source cornice and two-stage dimensional coping at every roof edge.
   if(r===floors-1&&!opt.noRoof){
    if(opt.originalFaces&&(opt.originalFaces&(1<<f))&&typeof WC_FACADE_COMPLETE!=='undefined'){kit(wcFacadeSource(source+'_whole_cornice'),(x,y,z)=>[x,2.78+y*.92,depth(-.060+z)],null,true);}else kit(cornice,(x,y,z)=>[x,2.78+y*.92,depth(-.065+.50*z)],trim);
    band(2.93,2.98,wall,front,trim);
    band(2.85,2.93,wall,ledge,stone);
   }else if(r>0&&(r%3===0)){
    band(2.96,2.995,wall,ledge,stone);
   }
  }
  for(let r=0;r<floors;r++)for(let j=0;j<n;j++)bay(j,r);
 }
 return new Float32Array(out);
}
function wcFacadeGeometry(source,cols,rows,floors,opt=null){
 return opt&&opt.deep?wcFacadeDeepGeometry(source,cols,rows,floors,opt):wcFacadeGeometryShallow(source,cols,rows,floors);
}

function wcDrawFacade(a,x,y,z,dist){
 if(!wcFacadePass||!wcFacadeBudget||dist>(quality>=3?72:quality===2?52:32))return false;
 const [cols,rows,floors]=wcFacadeShape(a),sx=a.w/(cols*3),sy=a.h/(floors*3),sz=a.d/(rows*3);
 // Root new-city podium backing begins .45m inward. Protect shallow
 // footprints and pathological scales rather than introducing clipping.
 const deep=!!a.deep&&Math.min(a.w,a.d)>2.7;
 const [entryFace,entryBay]=deep?wcFacadeEntryBay(a,x,z,cols,rows,sx,sz):[-1,-1],
 opt={deep,depthX:wcFacadeDepthClass(sx),depthZ:wcFacadeDepthClass(sz),entryFace,entryBay,variant:(a.variant||0)%3,arch:a.arch,tier:'full',originalFaces:0,noBase:!!a.noBase,noRoof:!!a.noRoof,midFaces:15};
 let faces=(cols+rows)*2*floors,count=(2+wcFacadeSource(a.source+'_window').length/30)*faces;
 if(deep){
  let facing=15,originalMask=0;
  if(a.eye){const dx=a.eye[0]-x,dz=a.eye[2]-z,c=Math.cos(a.a||0),s=Math.sin(a.a||0),lx=c*dx-s*dz,lz=s*dx+c*dz,
   fx=lx>=0?2:8,fz=lz>=0?1:4,wx=Math.abs(lx)/Math.max(1,a.w/2),wz=Math.abs(lz)/Math.max(1,a.d/2);
   originalMask=fx|fz;facing=Math.min(wx,wz)>Math.max(wx,wz)*.34?originalMask:wx>wz?fx:fz;}
  const faceCount=mask=>{let n=0;for(let i=0;i<4;i++)if(mask&(1<<i))n+=(i%2?rows:cols)*floors;return n;},
   overhead=(cols+rows)*2*54,hasProfile=typeof WC_FACADE_COMPLETE!=='undefined',
   prMax=hasProfile?Math.max(wcSourcePaneProfile(a.source,false).tris.length,wcSourcePaneProfile(a.source,true).tris.length):wcFacadeSource(a.source+'_window_mid').length/30,
   compactCount=mask=>hasProfile?(26+2)*faces+(prMax-2)*faceCount(mask)+overhead:(26+prMax)*faces+overhead;
  count=(26+Math.max(wcFacadeSource(a.source+'_window').length/30,wcFacadeSource(a.source+'_window_alt').length/30))*faces+overhead;
  if(hasProfile){opt.midFaces=facing;count=compactCount(facing);}
  if(count>wcFacadeBudget||dist>27){opt.tier='mid';opt.midFaces=facing;count=compactCount(facing);}
  // Preserve the full original source faces on the closest visible streets.
  // Non-visible sides use the source's exact baked grid in a real aperture,
  // instead of spending their triangle budget on hidden pane subdivisions.
  if(a.eye&&dist<40&&quality>=2&&typeof WC_FACADE_COMPLETE!=='undefined'){
   const n=faceCount(originalMask);
   const wallCost=Math.max(wcFacadeSource(a.source+'_whole_wall_planar').length,wcFacadeSource(a.source+'_whole_wall_alt_planar').length)/30;
   for(const tier of (dist<21?['source-full','source-planar']:['source-planar'])){
    const suffix=tier==='source-planar'?'_planar':'',winCost=Math.max(wcFacadeSource(a.source+'_whole_window'+suffix).length,wcFacadeSource(a.source+'_whole_window_alt'+suffix).length)/30;
    const estimate=(wallCost+winCost+26)*n+(26+2)*(faces-n)+overhead;
    if(estimate<=wcFacadeBudget*.76){opt.tier=tier;opt.originalFaces=originalMask;opt.midFaces=0;count=estimate;break;}
   }
  }
  if(count>wcFacadeBudget){opt.tier='mid';opt.originalFaces=0;opt.midFaces=0;count=compactCount(0);}
 }
 if(count>wcFacadeBudget)return false;
 const key=[a.source,cols,rows,floors,deep?opt.depthX:'s',deep?opt.depthZ:0,entryFace,entryBay,opt.tier,opt.variant,opt.originalFaces,opt.midFaces,opt.noBase?1:0,opt.noRoof?1:0,opt.arch?.code||0,opt.arch?.pattern||0].join(':');
 let model=wcFacadeGPU.get(key);
 if(!model){
  if(wcFacadeBuilds<=0)return false;wcFacadeBuilds--;
  const v=wcFacadeGeometry(a.source,cols,rows,floors,opt);if(v.length/30>wcFacadeBudget)return false;
  const b=gl.createBuffer();if(!b)return false;
  gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;
  model={b,n:v.length/10,bytes:v.byteLength};wcFacadeGPU.set(key,model);wcFacadeGPUBytes+=model.bytes;
 }else{wcFacadeGPU.delete(key);wcFacadeGPU.set(key,model);}
 if(model.n/3>wcFacadeBudget)return false;
 while(wcFacadeGPU.size>24||(wcFacadeGPUBytes>64000000&&wcFacadeGPU.size>1)){const [k,v]=wcFacadeGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcFacadeGPUBytes-=v.bytes||0;wcFacadeGPU.delete(k);}
 wcFacadeBudget-=model.n/3;
 draw(model,x,y,z,a.a||0,a.col||white,[sx,sy,sz]);return true;
}
function wcFacadeDoor(width){
 const src=wcFacadeSource('urban_door'),w=Math.max(.85,Math.min(1.85,width)),v=[];
 // True source door model and exact UV at registered accessible wall coordinate.
 for(let i=0;i<src.length;i+=10){
  const type=src[i+9],rgb=type===5?[.12,.16,.19]:[src[i+6],src[i+7],0];
  v.push(src[i]*w/2.08,src[i+1]*2.38/2.81,.12+src[i+2]*.27,src[i+3],src[i+4],src[i+5],...rgb,type===5?4.35:wcFacadeMaterial(type));
 }
 return {v};
}
