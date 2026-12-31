// Actual source UV mesh frames/doors and flat UV-mapped masonry bay.
// Encoded 14 bytes: xyz millimetres, normal int8, UV int16 /8192, kind.
// New material tags -41 plaster, -42 objects, -43 brick, -44 windows.
// C.rg is glTF top-origin UV for negative tags, C.b neutral fallback parameter.
const wcFacadeDecoded=new Map(),wcFacadeGPU=new Map();
let wcFacadeBudget=0,wcFacadeBuilds=0,wcFacadePass=false;
function wcFacadeBegin(){wcFacadeBudget=quality>=3?32000:quality===2?20000:0;wcFacadeBuilds=3;wcFacadePass=true;}
function wcFacadeSource(key){
 if(wcFacadeDecoded.has(key))return wcFacadeDecoded.get(key);
 const raw=atob(WC_FACADE_UV[key]),bytes=new Uint8Array(raw.length);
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
function wcFacadeShape(a){
 return [Math.max(1,Math.min(6,Math.round(a.w/3))),Math.max(1,Math.min(6,Math.round(a.d/3))),Math.max(1,Math.min(10,Math.round(a.h/3)))];
}
const wcFacadeWindowColors=[[1,.48,.12],[.42,.70,1],[1,.85,.53],[.76,.49,1],[.55,1,.75],[.12,.16,.19]];
function wcFacadeMaterial(type){return type===1?-42:type===2?-41:type===3?-43:type===4?-44:4.35;}
// Planar source wall UV mapping measured from the exact wall kit.
// Urban source is affine within 0.00023 UV; factory front is approximately
// affine (mean residual 0.0022). Removes brick relief overlaps/decimation
// puckering, retaining the actual diffuse, normal and roughness textures.
// A full rectangular backing is deliberately BEHIND the opaque source glass.
const wcFacadeWallRect=[[-1.5,0],[1.5,0],[1.5,3],[-1.5,0],[1.5,3],[-1.5,3]];
function wcFacadeGeometry(source,cols,rows,floors){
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
function wcDrawFacade(a,x,y,z,dist){
 if(!wcFacadePass||!wcFacadeBudget||dist>(quality>=3?46:32))return false;
 const [cols,rows,floors]=wcFacadeShape(a),key=[a.source,cols,rows,floors].join(':');
 const count=(2+wcFacadeSource(a.source+'_window').length/30)*(cols+rows)*2*floors;
 if(count>wcFacadeBudget)return false;
 let model=wcFacadeGPU.get(key);
 if(!model){
  if(wcFacadeBuilds<=0)return false;wcFacadeBuilds--;
  const v=wcFacadeGeometry(a.source,cols,rows,floors),b=gl.createBuffer();if(!b)return false;
  gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;
  model={b,n:v.length/10};wcFacadeGPU.set(key,model);
 }else{wcFacadeGPU.delete(key);wcFacadeGPU.set(key,model);}
 while(wcFacadeGPU.size>14){const [k,v]=wcFacadeGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcFacadeGPU.delete(k);}
 wcFacadeBudget-=model.n/3;
 draw(model,x,y,z,a.a||0,a.col||white,[a.w/(cols*3),a.h/(floors*3),a.d/(rows*3)]);return true;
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
