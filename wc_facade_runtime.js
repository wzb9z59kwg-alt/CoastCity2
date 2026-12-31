// Source facade models are overlays only: compact complete far mesh remains in
// the chunk, collision footprint and entrance coordinates remain authoritative.
const wcFacadeDecoded=new Map(),wcFacadeGPU=new Map();
let wcFacadeBudget=0,wcFacadeBuilds=0,wcFacadePass=false;
function wcFacadeBegin(){wcFacadeBudget=quality>=3?28000:quality===2?18000:0;wcFacadeBuilds=2;wcFacadePass=true;}
function wcFacadeSource(key){
 if(wcFacadeDecoded.has(key))return wcFacadeDecoded.get(key);
 const raw=atob(WC_FACADE_SOURCE[key]),bytes=new Uint8Array(raw.length);
 for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
 const d=new DataView(bytes.buffer),out=new Float32Array(raw.length/13*10);
 for(let i=0,j=0;i<raw.length;i+=13,j+=10){
  for(let k=0;k<3;k++){out[j+k]=d.getInt16(i+k*2,true)*.001;out[j+k+3]=d.getInt8(i+6+k)/127;out[j+k+6]=d.getUint8(i+9+k)/255;}
  out[j+9]=d.getUint8(i+12);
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
const wcFacadeWindowColors=[[1,.48,.12],[.42,.70,1],[1,.85,.53],[.76,.49,1],[.55,1,.75]];
function wcFacadeGeometry(source,cols,rows,floors){
 const w=cols*3,d=rows*3,out=[],wall=wcFacadeSource(source+'_wall'),win=wcFacadeSource(source+'_window');
 for(let f=0;f<4;f++){
  const angle=f*Math.PI/2,c=Math.cos(angle),s=Math.sin(angle),n=f%2?rows:cols,half=(f%2?w:d)/2;
  for(let r=0;r<floors;r++)for(let j=0;j<n;j++){
   const t=(j+.5-n/2)*3,px=s*half+c*t,pz=c*half-s*t;
   const glow=wcFacadeWindowColors[(r*3+j*7+f)%wcFacadeWindowColors.length];
   for(const v of [wall,win])for(let i=0;i<v.length;i+=10){
    const x=v[i],z=Math.max(-.037,Math.min(-.005,v[i+2]*.08-.018)),nx=v[i+3],nz=v[i+5];
    const type=v[i+9],mat=type===4?4.35:type===1?33.3:type===2?33.5:33.7;
    const rgb=type===4?glow:[v[i+6],v[i+7],v[i+8]];
    out.push(px+c*x+s*z,3*r+v[i+1],pz-s*x+c*z,c*nx+s*nz,v[i+4],-s*nx+c*nz,...rgb,mat);
   }
  }
 }
 return new Float32Array(out);
}
function wcDrawFacade(a,x,y,z,dist){
 if(!wcFacadePass||!wcFacadeBudget||dist>(quality>=3?40:26))return;
 const [cols,rows,floors]=wcFacadeShape(a),key=[a.source,cols,rows,floors].join(':');
 const count=(wcFacadeSource(a.source+'_wall').length+wcFacadeSource(a.source+'_window').length)/30*(cols+rows)*2*floors;
 if(count>wcFacadeBudget)return;
 let model=wcFacadeGPU.get(key);
 if(!model){
  if(wcFacadeBuilds<=0)return;wcFacadeBuilds--;
  const v=wcFacadeGeometry(a.source,cols,rows,floors),b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);bound=null;
  model={b,n:v.length/10};wcFacadeGPU.set(key,model);
 }else{wcFacadeGPU.delete(key);wcFacadeGPU.set(key,model);}
 while(wcFacadeGPU.size>14){const [k,v]=wcFacadeGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcFacadeGPU.delete(k);}
 wcFacadeBudget-=model.n/3;
 // Keep scale close to 1, all detailed geometry inside existing AABB.
 draw(model,x,y,z,a.a||0,white,[a.w/(cols*3),a.h/(floors*3),a.d/(rows*3)]);
}
function wcFacadeDoor(width){
 const src=wcFacadeSource('urban_door'),w=Math.max(.85,Math.min(1.85,width)),v=[];
 // Existing door coordinate is at registered wall surface; source relief in
 // front of backing is deliberately shallow and does not change hitboxes.
 for(let i=0;i<src.length;i+=10){
  const rgb=src[i+9]===4?[.32,.45,.51]:[src[i+6],src[i+7],src[i+8]];
  v.push(src[i]*w/2.08,src[i+1]*2.38/2.81,.12+src[i+2]*.27,src[i+3],src[i+4],src[i+5],...rgb,src[i+9]===4?4.12:33.7);
 }
 return {v};
}
