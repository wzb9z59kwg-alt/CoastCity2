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
 const {dv,start}=wcOriginalPack,vertices=new Float32Array(a.count*10),tags=[0,35.15,35.35,4.12,33.7];
 for(let i=0;i<a.count;i++){let p=start+a.offset+i*13,q=i*10;
  for(let k=0;k<3;k++){vertices[q+k]=dv.getUint16(p+k*2,true)*a.span[k]/65535-(k===1?0:a.span[k]*.5);vertices[q+3+k]=dv.getInt8(p+6+k)/127;const lin=dv.getUint8(p+9+k)/255;vertices[q+6+k]=lin<=.0031308?12.92*lin:1.055*Math.pow(lin,1/2.4)-.055;}
  vertices[q+9]=tags[dv.getUint8(p+12)]||0;
 }
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);bound=null;
 const model={b:buf,n:a.count};wcOriginalGPU.set(a.name,model);return model;
}
function wcRegisterTree(b,x,y,z,seed,height=0){
 const h=height||6.4+wcAssetHash(x,z,seed)*2.1;
 (b.wcOriginal||(b.wcOriginal=[])).push({kind:'tree',x,y,z,h,a:wcAssetHash(x,z,8)*Math.PI*2});
}
function wcRegisterHouse(b,x,y,z,w,h,d,a=0){
 if(Math.min(w,d,h)<4||Math.max(w,d)>35||h>29||w/d>2.1||d/w>2.1)return false;
 (b.wcOriginal||(b.wcOriginal=[])).push({kind:'house',x,y,z,w,h,d,a});
 return true;
}
function wcHouseStreetAngle(x,z,roads){
 let best=Infinity,angle=0;
 for(const road of roads){if(road.water||road.bridge)continue;for(let i=1;i<road.points.length;i++){const a=road.points[i-1],b=road.points[i],dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;if(l<.001)continue;const t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/l)),vx=a[0]+t*dx-x,vz=a[1]+t*dz-z,d=vx*vx+vz*vz;if(d<best){best=d;angle=Math.abs(vx)>Math.abs(vz)?(vx>0?Math.PI/2:-Math.PI/2):(vz>0?0:Math.PI);}}}
 return angle;
}
function wcOriginalRect(f){
 if(f.rings.length!==1||f.rings[0].length!==4||f.base>.1)return false;
 const [x0,z0,x1,z1]=f.b,eps=.12;
 return f.rings[0].every(p=>Math.min(Math.abs(p[0]-x0),Math.abs(p[0]-x1))<eps&&Math.min(Math.abs(p[1]-z0),Math.abs(p[1]-z1))<eps);
}
function wcOriginalFallbackMesh(kind){
 if(!wcOriginalFallback)wcOriginalFallback={};
 if(wcOriginalFallback[kind])return wcOriginalFallback[kind];
 const b=new Mesh();
 if(kind==='tree'){b.box(0,0,0,.24,.68,.24,[.35,.25,.16]);b.ell(0,.68,0,.42,.33,.40,[.24,.39,.17],7,4);}
 else{b.box(0,0,0,1,1,1,[.71,.69,.65],33.5);for(let y of [.24,.49,.74])for(let x of [-.30,0,.30]){b.box(x,y,.502,.16,.13,.008,[.20,.31,.36],4.12);b.box(x,y,-.502,.16,.13,.008,[.20,.31,.36],4.12);}}
 const m=b.upload();bound=null;return wcOriginalFallback[kind]=m;
}
function wcDrawOriginal(list,ox,oy,oz){
 wcOriginalLoad();
 for(const a of list){
  const x=a.x+ox,y=a.y+oy,z=a.z+oz,dist=Math.hypot(x-wcOriginalEye[0],z-wcOriginalEye[2]);
  if(a.kind==='tree'){
   if(dist>480){draw(wcOriginalFallbackMesh('tree'),x,y,z,a.a,white,[a.h*.63,a.h,a.h*.63]);continue;}
   const near=dist<15&&quality>=2,mid=dist<48,idx=near?0:mid?1:2,meta=wcOriginalPack?.meta[idx];
   if(meta){const k=a.h/meta.span[1];draw(wcOriginalMesh(meta),x,y,z,a.a,white,[k,k,k]);}
   else draw(wcOriginalFallbackMesh('tree'),x,y,z,a.a,white,[a.h*.63,a.h,a.h*.63]);
  }else{
   
   let selected=null;const swap=Math.abs(Math.sin(a.a))>.5,w=swap?a.d:a.w,d=swap?a.w:a.d;
   if(wcOriginalPack&&dist<125){
    const choices=wcOriginalPack.meta.filter(m=>m.kind==='house'&&m.span[1]/a.h>.55&&m.span[1]/a.h<1.6&&m.span[0]/w>.40&&m.span[0]/w<2.8&&m.span[2]/d>.40&&m.span[2]/d<2.8);
    if(choices.length)selected=choices[Math.floor(wcAssetHash(a.x,a.z,7)*choices.length)];
   }
   if(selected)draw(wcOriginalMesh(selected),x,y,z,a.a,white,[w*.98/selected.span[0],a.h/selected.span[1],d*.98/selected.span[2]]);
   else draw(wcOriginalFallbackMesh('house'),x,y,z,a.a,white,[w,a.h,d]);
  }
 }
}
