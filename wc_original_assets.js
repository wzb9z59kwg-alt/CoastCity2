// Asset geometry derived from Theo's uploaded GLBs. Shared GPU buffers, no duplicated vertex data per placement.
var wcOriginalPack=null,wcOriginalPromise=null,wcOriginalGPU=new Map(),wcOriginalEye=[0,0,0],wcOriginalFallback=null;
function wcAssetHash(x,z,s=0){let a=Math.sin(x*12.9898+z*78.233+s*17.731)*43758.5453;return a-Math.floor(a);}
function wcOriginalLoad(){
 if(!wcOriginalPromise)wcOriginalPromise=fetch('/assets/wc-original-v1.pack').then(r=>{if(!r.ok)throw Error('Asset HTTP '+r.status);return r.arrayBuffer();}).then(buf=>{
  const dv=new DataView(buf),len=dv.getUint32(0,true);
  if(len>100000||len+4>buf.byteLength)throw Error('Asset header');
  const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,len))),start=4+len;
  for(const a of meta)if(a.count%3||a.count<3||start+a.offset+a.count*13>buf.byteLength||a.span.some(x=>!Number.isFinite(x)||x<=0))throw Error('Asset geometry');
  wcOriginalPack={dv,meta,start};return true;
 }).catch(e=>{console.warn('Wurst City original assets:',e);return false;});
 return wcOriginalPromise;
}
function wcOriginalMesh(a){
 if(wcOriginalGPU.has(a.name))return wcOriginalGPU.get(a.name);
 const {dv,start}=wcOriginalPack;let vertices=new Float32Array(a.count*10),tags=[0,35.15,35.35,4.12,33.7,35.18,5];
 for(let i=0;i<a.count;i++){let p=start+a.offset+i*13,q=i*10;
  for(let k=0;k<3;k++){vertices[q+k]=dv.getUint16(p+k*2,true)*a.span[k]/65535-(k===1?0:a.span[k]*.5);vertices[q+3+k]=dv.getInt8(p+6+k)/127;const lin=dv.getUint8(p+9+k)/255;vertices[q+6+k]=dv.getUint8(p+12)===5?lin:lin<=.0031308?12.92*lin:1.055*Math.pow(lin,1/2.4)-.055;}
  vertices[q+9]=tags[dv.getUint8(p+12)]||0;
 }
 vertices=wcHouseVertices(a,vertices);
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);bound=null;
 const model={b:buf,n:vertices.length/10};wcOriginalGPU.set(a.name,model);return model;
}
function wcRegisterStreetFurniture(b,kind,x,y,z,a=0,sy=1){
 (b.wcOriginal||(b.wcOriginal=[])).push({kind,x,y,z,a,sy});
}
function wcRegisterTree(b,x,y,z,seed,height=0){
 const h=height||6.4+wcAssetHash(x,z,seed)*2.1;
 (b.wcOriginal||(b.wcOriginal=[])).push({kind:'tree',x,y,z,h,a:wcAssetHash(x,z,8)*Math.PI*2});
}
// The inspected original GLBs have their entrance/window facade along local +Z.
function wcRegisterHouse(b,x,y,z,w,h,d,a=0,local=false){
 if(Math.min(w,d,h)<4||Math.max(w,d)>35||h>29||w/d>2.1||d/w>2.1)return false;
 const placement={kind:'house',x,y,z,w,h,d,a,local};
 (b.wcOriginal||(b.wcOriginal=[])).push(placement);
 return placement;
}
function wcRoadPoint(p){return Array.isArray(p)?p:[p.x,p.z];}
function wcRoadSegments(roads){
 const out=[];
 for(const road of roads||[]){if(road.water||road.bridge)continue;const pts=road.points||road.pts||[];
  for(let i=1;i<pts.length;i++){const a=wcRoadPoint(pts[i-1]),b=wcRoadPoint(pts[i]);if(![...a,...b].every(Number.isFinite))continue;const dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;if(l>.001)out.push({a,dx,dz,l,w:Math.max(0,Number(road.w)||0)});}
 }
 return out;
}
function wcFacadeRoadScore(x,z,nx,nz,segments){
 let best=Infinity;
 for(const r of segments){const t=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l)),vx=r.a[0]+t*r.dx-x,vz=r.a[1]+t*r.dz-z,dist=Math.hypot(vx,vz);
  if(!dist)continue;const facing=(vx*nx+vz*nz)/dist;
  // Roads behind the facade must not win merely because their centreline is close.
  if(facing<=.12)continue;
  const score=Math.max(0,dist-r.w/2)+12*(1-facing);
  if(score<best)best=score;
 }
 return best;
}
function wcHouseStreetAngle(x,z,roads,w=0,d=0){
 const segs=wcRoadSegments(roads);let best=Infinity,angle=0;
 for(const a of [0,Math.PI/2,Math.PI,-Math.PI/2]){
  const nx=Math.sin(a),nz=Math.cos(a),r=Math.abs(nx)>.5?w/2:d/2,score=wcFacadeRoadScore(x+nx*r,z+nz*r,nx,nz,segs);
  if(score<best){best=score;angle=a;}
 }
 return angle;
}
function wcHouseLot(f,segments,neighbors=[],entry=null){
 if(f.rings.length!==1||f.rings[0].length!==4||f.base>.1)return null;
 const r=f.rings[0],x=r.reduce((v,p)=>v+p[0],0)/4,z=r.reduce((v,p)=>v+p[1],0)/4;
 const edges=r.map((p,i)=>{const q=r[(i+1)%4],dx=q[0]-p[0],dz=q[1]-p[1],w=Math.hypot(dx,dz);return {p,q,dx,dz,w};});
 // Fit only genuine rectangles, including rotated lots. No bounding-box overhang.
 if(edges.some((e,i)=>e.w<4||Math.abs(e.dx*edges[(i+1)%4].dx+e.dz*edges[(i+1)%4].dz)>e.w*edges[(i+1)%4].w*.015||Math.abs(e.w-edges[(i+2)%4].w)>.10))return null;
 let best=null,scoreBest=Infinity;
 const inside=(X,Z,ring)=>{let hit=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],q=ring[j];if((a[1]>Z)!==(q[1]>Z)&&X<(q[0]-a[0])*(Z-a[1])/(q[1]-a[1])+a[0])hit=!hit;}return hit;};
 for(let i=0;i<4;i++){const e=edges[i],fx=(e.p[0]+e.q[0])/2,fz=(e.p[1]+e.q[1])/2,d=edges[(i+1)%4].w,nx=(fx-x)/(d/2),nz=(fz-z)/(d/2),a=Math.atan2(nx,nz);
  const blocked=[1,2].some(k=>neighbors.some(o=>o!==f&&o.base<2&&fx+nx*k>=o.b[0]&&fx+nx*k<=o.b[2]&&fz+nz*k>=o.b[1]&&fz+nz*k<=o.b[3]&&inside(fx+nx*k,fz+nz*k,o.rings[0])));
  if(blocked&&!entry)continue;if(entry&&i!==entry.edge)continue;
  const score=entry?entry.score:wcFacadeRoadScore(fx,fz,nx,nz,segments);
  if(score<scoreBest){scoreBest=score;best={x,z,w:e.w,d,a,fx,fz};}
 }
 return best;
}
function wcOriginalRect(f){ // compatibility: use same perpendicularity test without requiring a road
 if(f.rings.length!==1||f.rings[0].length!==4||f.base>.1)return false;
 const r=f.rings[0],e=r.map((p,i)=>[r[(i+1)%4][0]-p[0],r[(i+1)%4][1]-p[1]]);
 return e.every((v,i)=>{const t=e[(i+1)%4],o=e[(i+2)%4],n=Math.hypot(...v);return n>=4&&Math.abs(v[0]*t[0]+v[1]*t[1])<=n*Math.hypot(...t)*.015&&Math.abs(n-Math.hypot(...o))<=.10;});
}
function wcOriginalFallbackMesh(kind){
 if(!wcOriginalFallback)wcOriginalFallback={};
 if(wcOriginalFallback[kind])return wcOriginalFallback[kind];
 const b=new Mesh();
 if(kind==='tree'){b.box(0,0,0,.24,.68,.24,[.35,.25,.16]);b.ell(0,.68,0,.42,.33,.40,[.24,.39,.17],7,4);}
 else if(kind==='lamp'){b.box(0,0,0,.24,.18,.24,[.23,.25,.25],33.7);b.box(0,.18,0,.10,2.95,.10,[.12,.14,.15],33.7);b.box(0,3.13,0,.31,.40,.31,[.12,.15,.17],4.12);b.box(0,3.52,0,.34,.10,.34,[.12,.14,.15],33.7);}
 else if(kind==='bin'){b.ell(0,.43,0,.27,.43,.27,[.24,.26,.26],12,4,33.7);}
 else{b.box(0,0,0,1,1,1,[.71,.69,.65],33.5);for(let y of [.24,.49,.74])for(let x of [-.30,0,.30]){b.box(x,y,.502,.16,.13,.008,[.20,.31,.36],4.12);b.box(x,y,-.502,.16,.13,.008,[.20,.31,.36],4.12);b.box(.502,y,x,.008,.13,.16,[.20,.31,.36],4.12);b.box(-.502,y,x,.008,.13,.16,[.20,.31,.36],4.12);}}
 const m=b.upload();bound=null;return wcOriginalFallback[kind]=m;
}
// Source leaf UV is encoded directly in C.rg, tag 35.18. Other models retain original RGB convention.
var wcTreeLeafReady=false,wcTreeLeafAsked=false,wcTreeLeafTexture=null,wcTreeLeafProgram=null,wcTreeLeafOnLoc=null,wcTreeLeafTexLoc=null;
function wcTreeLeafBind(){
 if(typeof Image==='undefined'||!gl.getParameter)return false;
 const prog=gl.getParameter(gl.CURRENT_PROGRAM);
 if(!prog)return false;
 if(prog!==wcTreeLeafProgram){wcTreeLeafProgram=prog;wcTreeLeafOnLoc=gl.getUniformLocation(prog,'wcTreeLeafOn');wcTreeLeafTexLoc=gl.getUniformLocation(prog,'wcTreeLeafTex');}
 if(wcTreeLeafOnLoc===null||wcTreeLeafTexLoc===null)return false;
 if(!wcTreeLeafAsked){wcTreeLeafAsked=true;const im=new Image();
  im.onload=()=>{const oldUnit=gl.getParameter(gl.ACTIVE_TEXTURE),oldFlip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL);gl.activeTexture(gl.TEXTURE0+7);
   wcTreeLeafTexture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,wcTreeLeafTexture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,oldFlip);gl.activeTexture(oldUnit);wcTreeLeafReady=true;
  };im.onerror=()=>console.warn('Wurst City leaf source texture unavailable');im.src='/assets/wc-tree-leaf-v1.png';
 }
 gl.uniform1i(wcTreeLeafTexLoc,7);gl.uniform1f(wcTreeLeafOnLoc,wcTreeLeafReady?1:0);
 if(wcTreeLeafReady){const old=gl.getParameter(gl.ACTIVE_TEXTURE);gl.activeTexture(gl.TEXTURE0+7);gl.bindTexture(gl.TEXTURE_2D,wcTreeLeafTexture);gl.activeTexture(old);}
 return wcTreeLeafReady;
}
function wcDrawOriginal(list,ox,oy,oz){
 wcOriginalLoad();const leafReady=wcTreeLeafBind();
 for(const a of list){
  const x=a.x+ox,y=a.y+oy,z=a.z+oz,dist=Math.hypot(x-wcOriginalEye[0],z-wcOriginalEye[2]);
  if(a.kind==='tree'){
   if(dist>480){draw(wcOriginalFallbackMesh('tree'),x,y,z,a.a,white,[a.h*.63,a.h,a.h*.63]);continue;}
   const rate=typeof fps==='number'&&fps>0?fps:60,near=dist<(quality>=3&&rate>=28?20:11)&&quality>=2,mid=dist<(quality===1?12:rate<25?28:43),idx=near?0:mid?1:2,meta=leafReady?wcOriginalPack?.meta[idx]:null;
   if(meta){const k=a.h/meta.span[1];draw(wcOriginalMesh(meta),x,y,z,a.a,white,[k,k,k]);}
   else draw(wcOriginalFallbackMesh('tree'),x,y,z,a.a,white,[a.h*.63,a.h,a.h*.63]);
  }else if(a.kind==='lamp'||a.kind==='bin'){
   const k=a.kind==='lamp'&&dist>24?'lamp_far':a.kind,meta=wcOriginalPack?.meta.find(m=>m.kind===k);
   if(meta)draw(wcOriginalMesh(meta),x,y,z,a.a,white,[1,a.sy||1,1]);
   else draw(wcOriginalFallbackMesh(a.kind),x,y,z,a.a,white,[1,a.sy||1,1]);
  }else{
   
   let selected=null;const swap=!a.local&&Math.abs(Math.sin(a.a))>.5,w=swap?a.d:a.w,d=swap?a.w:a.d;
   if(wcOriginalPack&&dist<125){
    const choices=wcOriginalPack.meta.filter(m=>m.kind==='house'&&m.span[1]/a.h>.55&&m.span[1]/a.h<1.6&&m.span[0]/w>.40&&m.span[0]/w<2.8&&m.span[2]/d>.40&&m.span[2]/d<2.8);
    if(choices.length)selected=choices[Math.floor(wcAssetHash(a.x,a.z,7)*choices.length)];
   }
   if(selected)draw(wcOriginalMesh(selected),x,y,z,a.a,white,[w*.98/selected.span[0],a.h/selected.span[1],d*.98/selected.span[2]]);
   else draw(wcOriginalFallbackMesh('house'),x,y,z,a.a,white,[w,a.h,d]);
   if(dist<145)wcDrawOriginalEntrance(a,selected,x,y,z,w,d);
  }
 }
}
