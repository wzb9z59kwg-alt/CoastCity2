// Phase 2: depth-backed screen-space lighting and camera-reprojected temporal AA.
// Existing material/probe lighting remains the fallback for off-screen geometry.
const wcP2VS=`precision highp float;attribute vec2 aPos;varying mediump vec2 uv;
void main(){uv=aPos*.5+.5;gl_Position=vec4(aPos,0.,1.);}`;
const wcP2FS=`precision highp float;varying mediump vec2 uv;
uniform sampler2D sceneColor,sceneDepth,historyColor,hdrExposure;
uniform float hdrMode,hdrExposureValid;
uniform vec2 pixel;
uniform vec4 projXY;
uniform vec2 projZ;
uniform vec3 cameraEye,cameraRight,cameraUp,cameraForward;
uniform mat4 previousVP;
uniform float historyWeight,wet,screenLighting;
vec3 wcP4Tone(vec3 linear,float exposure){
 vec3 x=max(linear,vec3(0.))*exposure;
 float l=dot(x,vec3(.2126,.7152,.0722));
 // Extended Reinhard luminance shoulder with white point at four times display white.
 float mapped=l*(1.+l/16.)/(1.+l);
 vec3 c=x*(mapped/max(l,.000001));
 c=max(c,vec3(0.));
 return clamp(mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c)),0.,1.);
}
vec3 sceneRGB(vec2 q){
 vec3 c=texture2D(sceneColor,q).rgb;
 if(hdrMode>.5){float e=mix(1.,.55+1.15*texture2D(hdrExposure,vec2(.5)).r,hdrExposureValid);c=wcP4Tone(c,e);}
 return c;
}
float depthAt(vec2 q){
 float z=texture2D(sceneDepth,q).r;
 return z>=.999999?10000.:projZ.y/(z*2.-1.+projZ.x);
}
vec3 viewAt(vec2 q,float d){
 return vec3((q*2.-1.+projXY.zw)*d/projXY.xy,-d);
}
vec2 projectView(vec3 p){return .5+.5*(projXY.xy*p.xy/max(.001,-p.z)-projXY.zw);}
bool inScreen(vec2 q){return all(greaterThan(q,pixel*2.))&&all(lessThan(q,1.-pixel*2.));}
float luminance(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
float encodedDepth(float d){return min(.999,log2(1.+d)/10.);}
vec3 sampleReflection(vec3 p,vec3 n,vec3 base,float d,float reflectivity){
 vec3 ray=reflect(normalize(p),n);
 // Reject rays into the surface, and fade long/grazing traces.
 if(dot(ray,n)<.025)return base;
 vec3 origin=p+n*.08;
 float last=.12;
 float seenFront=0.;
 for(int i=0;i<12;i++){
  float t=.22+float(i)*.27+float(i*i)*.055;
  vec3 r=origin+ray*t;
  if(r.z>-.08)break;
  vec2 q=projectView(r);
  if(!inScreen(q))break;
  float dz=-r.z-depthAt(q);
  if(dz<0.)seenFront=1.;
  if(seenFront>.5&&dz>=0.&&dz<max(.18,-r.z*.028)){
   float a=last,b=t;
   for(int j=0;j<3;j++){
    float m=(a+b)*.5;vec3 rr=origin+ray*m;
    if(-rr.z>depthAt(projectView(rr)))b=m;else a=m;
   }
   vec3 hit=origin+ray*b;vec2 h=projectView(hit);
   float err=abs(-hit.z-depthAt(h));
   if(err>max(.12,-hit.z*.02)||!inScreen(h))return base;
   float border=min(min(h.x,h.y),min(1.-h.x,1.-h.y));
   float fresnel=pow(1.-max(0.,dot(n,-normalize(p))),3.);
   float strength=(.16+.36*fresnel)*reflectivity*smoothstep(.02,.13,border)*(1.-smoothstep(3.,10.,t));
   return mix(base,sceneRGB(h),strength);
  }
  last=t;
 }
 return base;
}
void main(){
 vec4 sceneSample=texture2D(sceneColor,uv);vec3 raw=sceneRGB(uv);
 float d=depthAt(uv);
 if(d>500.){gl_FragColor=vec4(raw,1.);return;}
 vec3 p=viewAt(uv,d),result=raw;
 vec3 n=vec3(0.,0.,1.);
 if(screenLighting>.5&&d<45.){
  float dr=depthAt(uv+vec2(pixel.x,0.)),dl=depthAt(uv-vec2(pixel.x,0.));
  float du=depthAt(uv+vec2(0.,pixel.y)),dd=depthAt(uv-vec2(0.,pixel.y));
  vec3 dx=abs(dr-d)<abs(dl-d)?viewAt(uv+vec2(pixel.x,0.),dr)-p:p-viewAt(uv-vec2(pixel.x,0.),dl);
  vec3 dy=abs(du-d)<abs(dd-d)?viewAt(uv+vec2(0.,pixel.y),du)-p:p-viewAt(uv-vec2(0.,pixel.y),dd);
  vec3 nn=cross(dx,dy);float nl=length(nn);
  if(nl>.00000001&&max(min(abs(dr-d),abs(dl-d)),min(abs(du-d),abs(dd-d)))<max(.20,d*.045)){
   n=nn/nl;if(dot(n,-p)<0.)n=-n;
   float occ=0.;vec3 bounce=vec3(0.);
   float radius=clamp(.65*projXY.y/(2.*d),pixel.y*3.,.075);
   for(int i=0;i<4;i++){
    float a=1.5707963*float(i)+.7853982;
    vec2 q=uv+vec2(cos(a)*pixel.x/pixel.y,sin(a))*radius;
    if(inScreen(q)){
     float sd=depthAt(q);vec3 delta=viewAt(q,sd)-p;float dist=length(delta);
     float facing=max(0.,dot(n,delta/max(.001,dist))-.10);
     float influence=facing*(1.-smoothstep(.15,1.3,dist));
     occ+=influence;
     bounce+=sceneRGB(q)*influence;
    }
   }
   result=raw*(1.-min(.22,occ*.09))+bounce*.045*(1.-raw);
   vec3 worldN=vec3(dot(n,vec3(cameraRight.x,cameraUp.x,-cameraForward.x)),dot(n,vec3(cameraRight.y,cameraUp.y,-cameraForward.y)),dot(n,vec3(cameraRight.z,cameraUp.z,-cameraForward.z)));
   float spread=max(max(raw.r,raw.g),raw.b)-min(min(raw.r,raw.g),raw.b);
   // No material G-buffer yet: conservative wet, dark, nearly neutral upward-facing surfaces.
   // Exact water tag supplied by the forward material shader during scene capture.
   bool water=sceneSample.a>.18&&sceneSample.a<.32&&worldN.y>.85;
   if(water&&d<40.){
    vec3 wp=cameraEye+cameraRight*p.x+cameraUp*p.y-cameraForward*p.z;
    vec3 wn=normalize(n+vec3(sin(wp.x*1.1+wp.z*.43)*.035,cos(wp.z*.9)*.026,0.));
    result=sampleReflection(p,wn,result,d,.85);
   }else if(wet>.12&&worldN.y>.91&&spread<.14&&luminance(raw)<.48&&d<32.)result=sampleReflection(p,n,result,d,wet);
  }
 }
 if(historyWeight>0.){
  vec3 world=cameraEye+cameraRight*p.x+cameraUp*p.y-cameraForward*p.z;
  vec4 prev=previousVP*vec4(world,1.);
  if(prev.w>.08){
   vec2 q=prev.xy/prev.w*.5+.5;
   if(inScreen(q)){
    vec4 old=texture2D(historyColor,q);
    float err=abs(old.a-encodedDepth(prev.w));
    if(err<.009){
     vec3 lo=raw,hi=raw;
     for(int i=0;i<4;i++){
      float a=float(i)*1.5707963;
      vec3 v=sceneRGB(uv+vec2(cos(a),sin(a))*pixel);
      lo=min(lo,v);hi=max(hi,v);
     }
     vec3 bounded=clamp(old.rgb,min(lo,result)-.035,max(hi,result)+.035);
     float rejection=1.-smoothstep(.045,.17,abs(luminance(old.rgb)-luminance(result)));
     result=mix(result,bounded,historyWeight*rejection*(1.-smoothstep(.003,.009,err)));
    }
   }
  }
 }
 gl_FragColor=vec4(clamp(result,0.,1.),encodedDepth(d));
}`;
const wcP2CopyFS=`precision mediump float;varying mediump vec2 uv;uniform sampler2D image;uniform float rawHDR;
vec3 wcP4Tone(vec3 linear,float exposure){
 vec3 x=max(linear,vec3(0.))*exposure;
 float l=dot(x,vec3(.2126,.7152,.0722));
 // Extended Reinhard luminance shoulder with white point at four times display white.
 float mapped=l*(1.+l/16.)/(1.+l);
 vec3 c=x*(mapped/max(l,.000001));
 c=max(c,vec3(0.));
 return clamp(mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c)),0.,1.);
}
void main(){vec3 c=texture2D(image,uv).rgb;gl_FragColor=vec4(rawHDR>.5?wcP4Tone(c,1.):c,1.);}`;
function wcP2Jitter(index){
 const halton=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b);}return r;};
 const i=index%8+1;return [halton(i,2)-.5,halton(i,3)-.5];
}
function wcP2History(st,c,now,region,room,wet){
 if(!st.valid||!st.previous||now-st.at>140||region!==st.region||room!==st.room||Math.abs(wet-st.wet)>.20)return 0;
 const move=Math.hypot(...c.e.map((v,i)=>v-st.eye[i]));
 const angle=dot(norm(sub(c.t,c.e)),st.forward);
 if(move>2.5||angle<.97||Math.abs(c.fov-st.fov)>2)return 0;
 return .70*Math.max(.25,1-move*.35)*Math.max(.3,1-(1-angle)*16);
}
function wcP2Dispose(st,all=false){
 for(const f of st.fbos||[])gl.deleteFramebuffer(f);
 for(const t of st.textures||[])gl.deleteTexture(t);
 st.fbos=[];st.textures=[];st.w=st.h=0;st.valid=false;
 if(all){for(const p of st.programs||[])gl.deleteProgram(p);st.programs=[];if(st.buffer)gl.deleteBuffer(st.buffer);st.buffer=null;}
}
function wcP2Program(st,source,names){
 const shaders=[];let p;
 try{
  for(const [type,src,frag] of [[gl.VERTEX_SHADER,wcP2VS,false],[gl.FRAGMENT_SHADER,source,true]]){
   const sh=gl.createShader(type);if(!sh)throw Error('P2 shader allocation');shaders.push(sh);
   gl.shaderSource(sh,cc44ShaderSource(src,frag,cc44Backend.modern,true));gl.compileShader(sh);
   if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
  }
  p=gl.createProgram();if(!p)throw Error('P2 program allocation');st.programs.push(p);
  for(const sh of shaders)gl.attachShader(p,sh);gl.linkProgram(p);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
  const pos=gl.getAttribLocation(p,'aPos');if(pos<0)throw Error('P2 position');
  return {p,pos,u:Object.fromEntries(names.map(k=>[k,gl.getUniformLocation(p,k)]))};
 }finally{for(const sh of shaders)gl.deleteShader(sh);}
}
function wcP2Allocate(st,w,h,forceLDR=false){
 wcP2Dispose(st);
 st.hdr=!forceLDR&&!st.hdrRejected&&cc44Backend.modern&&gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)>=9&&new URLSearchParams(location.search).get('hdr')!=='off'&&!!gl.getExtension('EXT_color_buffer_float');
 gl.activeTexture(gl.TEXTURE0+5);
 const texture=(depth=false,hdr=false)=>{
  const t=gl.createTexture();if(!t)throw Error('P2 texture');st.textures.push(t);gl.bindTexture(gl.TEXTURE_2D,t);
  const format=depth?gl.DEPTH_COMPONENT:gl.RGBA;
  const internal=depth&&cc44Backend.modern?gl.DEPTH_COMPONENT24:hdr?gl.RGBA16F:format;
  gl.texImage2D(gl.TEXTURE_2D,0,internal,w,h,0,format,depth?gl.UNSIGNED_INT:hdr?gl.HALF_FLOAT:gl.UNSIGNED_BYTE,null);
  for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
  for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,depth?gl.NEAREST:gl.LINEAR);
  return t;
 };
 const fbo=(color,depth)=>{
  const f=gl.createFramebuffer();if(!f)throw Error('P2 framebuffer');st.fbos.push(f);gl.bindFramebuffer(gl.FRAMEBUFFER,f);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,color,0);
  if(depth)gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,depth,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('P2 incomplete framebuffer');
  return f;
 };
 try{st.color=texture(false,st.hdr);st.depth=texture(true);st.sceneFB=fbo(st.color,st.depth);}
 catch(e){if(!st.hdr)throw e;st.hdrRejected=true;gl.getError();console.warn('FP16 unavailable, keeping LDR',e);return wcP2Allocate(st,w,h,true);}
 st.hist=[texture(),texture()];st.histFB=st.hist.map(t=>fbo(t,null));st.read=0;st.w=w;st.h=h;st.checkDraw=true;wcP3Allocate(st);
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindTexture(gl.TEXTURE_2D,null);gl.activeTexture(gl.TEXTURE0);
}
const wcP2Scope={active:false,frame:null};
function wcP2Begin(c,w,h,inside){
 if(!wcP2Scope.active||wcP2Scope.frame)return null;
 const st=wcP2Begin.state||(wcP2Begin.state={valid:false,failed:false,programs:[],fbos:[],textures:[],index:0,paused:false,recover:0,off:new URLSearchParams(location.search).get('post')==='off'||new URLSearchParams(location.search).get('phase2')==='off'});
 const now=performance.now();
 if(st.off||st.failed||scene!=='play'||inside||quality<2||w<2||h<2||w*h>2600000||gl.isContextLost()){st.valid=false;return null;}
 if(!Number.isFinite(fps)||fps<36){st.paused=true;st.recover=0;st.valid=false;return null;}
 if(st.paused){if(fps<44){st.recover=0;return null;}if(!st.recover)st.recover=now;if(now-st.recover<2500)return null;st.paused=false;}
 try{
  if(!st.resolve){
   if(!preciseFragments||!preciseFragments.precision||gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)<8||(!cc44Backend.modern&&!gl.getExtension('WEBGL_depth_texture')))throw Error('P2 unsupported depth textures');
   st.resolve=wcP2Program(st,wcP2FS,['sceneColor','sceneDepth','historyColor','pixel','projXY','projZ','cameraEye','cameraRight','cameraUp','cameraForward','previousVP','historyWeight','wet','screenLighting','hdrMode','hdrExposure','hdrExposureValid']);
   st.copy=wcP2Program(st,wcP2CopyFS,['image','rawHDR']);wcP3Init(st);
   st.buffer=gl.createBuffer();if(!st.buffer)throw Error('P2 triangle');gl.bindBuffer(gl.ARRAY_BUFFER,st.buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);bound=null;
  }
  if(st.w!==w||st.h!==h)wcP2Allocate(st,w,h);
  const wet=Math.max(0,Math.min(1,currentClimate().wet||0)),weight=wcP2History(st,c,now,regionIndex,roomAt,wet);
  const p=projection(w/h,c.fov,c.off).slice(),j=wcP2Jitter(st.index++);
  p[8]+=j[0]*2/w;p[9]+=j[1]*2/h;
  const forward=norm(sub(c.t,c.e)),right=norm(cross(forward,[0,1,0])),up=cross(right,forward);
  const frame={st,p,vp:mul(p,look(c.e,c.t)),c,now,wet,weight,forward,right,up,region:regionIndex,room:roomAt};
  if(st.waterU===undefined)st.waterU=gl.getUniformLocation(prog,'wcP3Capture');
  if(st.hdrU===undefined)st.hdrU=gl.getUniformLocation(prog,'wcP4HDR');
  gl.uniform1f(st.hdrU,st.hdr?1:0);gl.uniform1f(st.waterU,1);gl.bindFramebuffer(gl.FRAMEBUFFER,st.sceneFB);
  wcP2Scope.frame=frame;return frame;
 }catch(e){st.failed=true;gl.uniform1f(st.waterU??null,0);gl.uniform1f(st.hdrU??null,0);wcP2Dispose(st,true);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.activeTexture(gl.TEXTURE0);bound=null;console.warn('Phase 2 legacy fallback',e);return null;}
}
function wcP2Triangle(st,pass){
 gl.useProgram(pass.p);gl.bindBuffer(gl.ARRAY_BUFFER,st.buffer);gl.enableVertexAttribArray(pass.pos);gl.vertexAttribPointer(pass.pos,2,gl.FLOAT,false,0,0);
}
function wcP2Present(st,texture,rawHDR=false){
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,st.w,st.h);wcP2Triangle(st,st.copy);
 gl.activeTexture(gl.TEXTURE0+5);gl.bindTexture(gl.TEXTURE_2D,texture);gl.uniform1i(st.copy.u.image,5);gl.uniform1f(st.copy.u.rawHDR,rawHDR?1:0);
 gl.drawArrays(gl.TRIANGLES,0,3);gl.disableVertexAttribArray(st.copy.pos);
}
function wcP2End(frame){
 if(!frame)return;
 const {st,p,vp,c,now,wet,weight,forward,right,up,region,room}=frame;
 try{
  gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.depthMask(false);
  for(const k of ['p','n','c','m'])if(A[k]>=0)gl.disableVertexAttribArray(A[k]);
  // Measure the actual FP16 scene before tone mapping; LDR retains phase-3 adaptation.
  if(st.hdr)wcP3Measure(frame,st.color,true);
  const write=1-st.read,pass=st.resolve,u=pass.u;
  gl.bindFramebuffer(gl.FRAMEBUFFER,st.histFB[write]);gl.viewport(0,0,st.w,st.h);wcP2Triangle(st,pass);
  for(const [i,t,k] of [[5,st.color,'sceneColor'],[6,st.depth,'sceneDepth'],[7,st.hist[st.read],'historyColor']]){
   gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);gl.uniform1i(u[k],i);
  }
  gl.uniform2f(u.pixel,1/st.w,1/st.h);gl.uniform4f(u.projXY,p[0],p[5],p[8],p[9]);gl.uniform2f(u.projZ,p[10],p[14]);
  gl.uniform3fv(u.cameraEye,c.e);gl.uniform3fv(u.cameraRight,right);gl.uniform3fv(u.cameraUp,up);gl.uniform3fv(u.cameraForward,forward);
  gl.uniformMatrix4fv(u.previousVP,false,st.previous||vp);gl.uniform1f(u.historyWeight,weight);gl.uniform1f(u.wet,wet);
  gl.uniform1f(u.screenLighting,fps>=43?1:0);
  const eValid=st.hdr&&!st.p3Off&&st.exposureValid;
  gl.uniform1f(u.hdrMode,st.hdr?1:0);gl.uniform1f(u.hdrExposureValid,eValid?1:0);
  if(eValid){gl.activeTexture(gl.TEXTURE0+8);gl.bindTexture(gl.TEXTURE_2D,st.exposureTex[st.exposureRead]);gl.uniform1i(u.hdrExposure,8);}
  else gl.uniform1i(u.hdrExposure,5);
  gl.drawArrays(gl.TRIANGLES,0,3);gl.disableVertexAttribArray(pass.pos);
  if(!wcP3Present(frame,st.hist[write]))wcP2Present(st,st.hist[write]);
  if(st.checkDraw){st.checkDraw=false;if(gl.getError()!==gl.NO_ERROR)throw Error('P2 draw');}
  Object.assign(st,{read:write,valid:true,previous:vp,eye:Array.from(c.e),forward,fov:c.fov,at:now,wet,region,room});
 }catch(e){
  st.failed=true;st.valid=false;console.warn('Phase 2 resolve fallback',e);
  try{gl.viewport(0,0,st.w,st.h);wcP2Present(st,st.color,st.hdr);}catch(_){}
  wcP2Dispose(st,true);
 }finally{
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  if(st.resolve)gl.disableVertexAttribArray(st.resolve.pos);
  if(st.copy)gl.disableVertexAttribArray(st.copy.pos);
  gl.useProgram(prog);gl.uniform1f(st.waterU??null,0);gl.uniform1f(st.hdrU??null,0);for(const k of ['p','n','c','m'])if(A[k]>=0)gl.enableVertexAttribArray(A[k]);
  for(let i=5;i<=(st.hdr?8:7);i++){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,null);}
  gl.activeTexture(gl.TEXTURE0);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);bound=null;
 }
}

// Install outside all geometry-producing render wrappers, including geo streaming,
// expansion props and C4. Keep their depth test against the same captured frame.
function wcP2Install(){
 const prior=render;
 render=function(){
  if(wcP2Scope.active)return prior.apply(this,arguments);
  wcP2Scope.active=true;wcP2Scope.frame=null;
  try{return prior.apply(this,arguments);}
  finally{
   const frame=wcP2Scope.frame;wcP2Scope.frame=null;wcP2Scope.active=false;
   if(frame)wcP2End(frame);else if(wcP2Begin.state)wcP2Begin.state.valid=false;
  }
 };
}
