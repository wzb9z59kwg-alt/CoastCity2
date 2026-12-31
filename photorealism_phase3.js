// Depth-aware photographic finish: GPU luminance adaptation, aerial scattering,
// sun visibility shafts and bounded camera-motion blur. No CPU readback.
const wcP3ExposureFS=`precision highp float;varying mediump vec2 uv;
uniform sampler2D image,priorExposure;uniform float adaptation,valid,hdrMeter;
void main(){
 float logLum=0.,total=0.;
 for(int y=0;y<4;y++)for(int x=0;x<4;x++){
  vec2 q=(vec2(float(x),float(y))+.5)/4.;
  vec3 c=texture2D(image,q).rgb;
  float l=dot(c,vec3(.2126,.7152,.0722));
  float w=1.-.45*length(q-.5);
  logLum+=log(max(.025,l))*w;total+=w;
 }
 float target=hdrMeter>.5?clamp(.18/exp(logLum/total),.65,1.60):clamp(.37/exp(logLum/total),.84,1.16);
 float old=mix(1.,.55+1.15*texture2D(priorExposure,vec2(.5)).r,valid);
 float e=mix(old,target,adaptation);
 gl_FragColor=vec4((e-.55)/1.15,0.,0.,1.);
}`;
const wcP3FinishFS=`precision highp float;varying mediump vec2 uv;
uniform sampler2D image,sceneDepth,exposureMap;
uniform vec2 pixel,projZ;
uniform vec4 projXY;
uniform vec3 cameraEye,cameraRight,cameraUp,cameraForward,sunView,hazeColor;
uniform mat4 previousVP;
uniform float motionWeight,wet,daylight,dofEnabled,focusDepth,atmosphereFX,alreadyExposed;
float depthAt(vec2 q){
 float z=texture2D(sceneDepth,clamp(q,0.,1.)).r;
 return z>=.999999?10000.:projZ.y/(z*2.-1.+projZ.x);
}
vec3 viewAt(vec2 q,float d){return vec3((q*2.-1.+projXY.zw)*d/projXY.xy,-d);}
float depthMatch(float a,float b){return 1.-smoothstep(max(.15,a*.025),max(.4,a*.065),abs(a-b));}
void main(){
 vec3 c=texture2D(image,uv).rgb;float d=depthAt(uv);
 vec3 ray=normalize(viewAt(uv,1.));
 if(d<500.&&motionWeight>.01){
  vec3 p=viewAt(uv,d),world=cameraEye+cameraRight*p.x+cameraUp*p.y-cameraForward*p.z;
  vec4 prev=previousVP*vec4(world,1.);
  if(prev.w>.08){
   vec2 delta=(uv-(prev.xy/prev.w*.5+.5))*motionWeight;
   float len=length(delta/pixel);delta*=min(1.,7./max(.001,len));
   if(len>.8){
    vec3 sum=c;float count=1.;
    for(int i=1;i<=3;i++){
     vec2 q=clamp(uv-delta*float(i)/3.,pixel,1.-pixel);
     float w=depthMatch(d,depthAt(q));sum+=texture2D(image,q).rgb*w;count+=w;
    }
    c=sum/count;
   }
  }
 }
 if(dofEnabled>.5&&d<500.){
  float coc=min(4.,abs(d-focusDepth)/max(d,1.)*1.7);
  if(coc>1.){
   vec3 sum=c;float weight=1.;
   for(int i=0;i<4;i++){float a=float(i)*1.5707963+.7853982;vec2 q=clamp(uv+vec2(cos(a),sin(a))*pixel*coc,pixel,1.-pixel);float w=depthMatch(d,depthAt(q));sum+=texture2D(image,q).rgb*w;weight+=w;}
   c=sum/weight;
  }
 }
 if(atmosphereFX>.5){
  // Height-dependent aerial perspective, restrained because the world already has fog.
  float worldY=cameraEye.y+dot(ray,vec3(cameraRight.y,cameraUp.y,-cameraForward.y))*min(d,150.);
  float density=(.00065+.0022*wet)*exp(-max(worldY,0.)*.025);
  float fog=(1.-exp(-min(d,150.)*density))*smoothstep(8.,40.,d);
  if(d<500.)c=mix(c,hazeColor,fog*.48);
  // Screen-space scattering: trace toward visible sky around the projected sun.
  // Occluded samples attenuate the shaft; analytic forward scattering limits it to sunlit directions.
  if(daylight>.25&&sunView.z<-.12){
   vec2 su=.5+.5*(projXY.xy*sunView.xy/-sunView.z-projXY.zw);
   if(all(greaterThan(su,vec2(-.18)))&&all(lessThan(su,vec2(1.18)))){
    float alignment=max(0.,dot(ray,normalize(sunView)));
    float vis=0.;
    for(int i=1;i<=6;i++){
     vec2 q=mix(uv,su,float(i)/6.);
     if(all(greaterThan(q,vec2(0.)))&&all(lessThan(q,vec2(1.))))vis+=step(500.,depthAt(q));
    }
    float shaft=pow(alignment,14.)*vis/6.*daylight*(1.-wet*.75)*.065;
    c+=mix(vec3(1.,.69,.40),vec3(1.,.93,.79),daylight)*shaft;
   }
  }
 }
 float exposure=mix(.55+1.15*texture2D(exposureMap,vec2(.5)).r,1.,alreadyExposed);
 c*=exposure;
 c=c/(1.+max(c-vec3(.86),vec3(0.))*.65);
 gl_FragColor=vec4(clamp(c,0.,1.),1.);
}`;
function wcP3Init(st){
 st.p3Off=new URLSearchParams(location.search).get('phase3')==='off';
 if(st.p3Off)return;
 try{
  st.p3Exposure=wcP2Program(st,wcP3ExposureFS,['image','priorExposure','adaptation','valid','hdrMeter']);
  st.p3Finish=wcP2Program(st,wcP3FinishFS,['image','sceneDepth','exposureMap','pixel','projZ','projXY','cameraEye','cameraRight','cameraUp','cameraForward','sunView','hazeColor','previousVP','motionWeight','wet','daylight','dofEnabled','focusDepth','atmosphereFX','alreadyExposed']);
 }catch(e){st.p3Off=true;console.warn('Phase 3 shader fallback',e);}
}
function wcP3Allocate(st){
 st.exposureValid=false;st.exposureRead=0;
 if(st.p3Off||!st.p3Finish)return;
 try{
  st.exposureTex=[];st.exposureFB=[];
  for(let i=0;i<2;i++){
   const t=gl.createTexture(),f=gl.createFramebuffer();
   if(t)st.textures.push(t);if(f)st.fbos.push(f);if(!t||!f)throw Error('exposure allocation');
   st.exposureTex.push(t);st.exposureFB.push(f);
   gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
   for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
   for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);
   gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('exposure framebuffer');
  }
 }catch(e){st.p3Off=true;console.warn('Phase 3 exposure fallback',e);}
}
function wcP3Measure(frame,texture,hdr=false){
 const {st,now}=frame;
 if(st.p3Off||!st.p3Exposure||!st.exposureTex)return false;
 try{
  const wr=1-st.exposureRead,e=st.p3Exposure;
  gl.bindFramebuffer(gl.FRAMEBUFFER,st.exposureFB[wr]);gl.viewport(0,0,1,1);wcP2Triangle(st,e);
  gl.activeTexture(gl.TEXTURE0+5);gl.bindTexture(gl.TEXTURE_2D,texture);gl.uniform1i(e.u.image,5);
  gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,st.exposureTex[st.exposureRead]);gl.uniform1i(e.u.priorExposure,6);
  gl.uniform1f(e.u.valid,st.exposureValid?1:0);gl.uniform1f(e.u.hdrMeter,hdr?1:0);
  gl.uniform1f(e.u.adaptation,1-Math.exp(-Math.min(.10,Math.max(.001,(now-(st.exposureAt||now-16))/1000))*1.6));
  gl.drawArrays(gl.TRIANGLES,0,3);gl.disableVertexAttribArray(e.pos);
  st.exposureValid=true;st.exposureRead=wr;st.exposureAt=now;return true;
 }catch(e){st.p3Off=true;console.warn('Phase 3 exposure fallback',e);return false;}
}
function wcP3Present(frame,texture){
 const {st,p,vp,c,now,wet,weight,forward,right,up}=frame;
 if(st.p3Off||!st.p3Finish||!st.exposureTex)return false;
 if(!st.hdr&&!wcP3Measure(frame,texture))return false;
 const bind=(unit,tex,uniform)=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,tex);gl.uniform1i(uniform,unit);};
 try{
  const pass=st.p3Finish,u=pass.u,light=realDay(worldClock(),rainMode),sun=light.sun;
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,st.w,st.h);wcP2Triangle(st,pass);
  bind(5,texture,u.image);bind(6,st.depth,u.sceneDepth);bind(7,st.exposureTex[st.exposureRead],u.exposureMap);
  gl.uniform2f(u.pixel,1/st.w,1/st.h);gl.uniform2f(u.projZ,p[10],p[14]);gl.uniform4f(u.projXY,p[0],p[5],p[8],p[9]);
  gl.uniform3fv(u.cameraEye,c.e);gl.uniform3fv(u.cameraRight,right);gl.uniform3fv(u.cameraUp,up);gl.uniform3fv(u.cameraForward,forward);
  gl.uniform3fv(u.sunView,[dot(sun,right),dot(sun,up),-dot(sun,forward)]);gl.uniform3fv(u.hazeColor,light.horizon);
  gl.uniformMatrix4fv(u.previousVP,false,st.previous||vp);
  // Camera blur only; default subtle, off when the camera cuts or performance falls.
  gl.uniform1f(u.motionWeight,weight>0&&fps>=48?.35:0);gl.uniform1f(u.wet,wet);gl.uniform1f(u.daylight,light.level);
  gl.uniform1f(u.dofEnabled,fps>=48&&new URLSearchParams(location.search).get('dof')==='1'?1:0);
  gl.uniform1f(u.focusDepth,Math.max(3,Math.hypot(...sub(c.t,c.e))));
  gl.uniform1f(u.atmosphereFX,fps>=43?1:0);gl.uniform1f(u.alreadyExposed,st.hdr?1:0);
  gl.drawArrays(gl.TRIANGLES,0,3);gl.disableVertexAttribArray(pass.pos);
  return true;
 }catch(e){st.p3Off=true;gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,st.w,st.h);console.warn('Phase 3 finish fallback',e);return false;}
}
