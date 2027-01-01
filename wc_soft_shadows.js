let wcNearShadowGPU=null,wcNearShadowTried=false,wcNearReady=false;
const wcNearShadowState={stamp:-1,key:null,center:null,sun:null,matrix:null};
const wcFarShadowState={stamp:-1,key:null,center:null,sun:null,matrix:null};
function wcShadowMatrix(p,r,size){
 const center=[p.x,0,p.z],eye=center.map((v,i)=>v+SUN[i]*100),n=1,f=235,ortho=[1/r,0,0,0,0,1/r,0,0,0,0,-2/(f-n),0,0,0,-(f+n)/(f-n),1];
 const matrix=mul(ortho,look(eye,center)),step=2/size;
 matrix[12]=Math.round(matrix[12]/step)*step;matrix[13]=Math.round(matrix[13]/step)*step;return matrix;
}
function wcDrawCascade(g,st,p,key,r,now,delay,range,casters){
 const movement=st.center?D(p,st.center):Infinity,changed=!st.sun||st.sun.some((v,i)=>Math.abs(v-SUN[i])>.018);
 if(!st.matrix||key!==st.key||changed||movement>Math.max(.7,r*.045)||now-st.stamp>delay){
  st.stamp=now;st.key=key;st.sun=Array.from(SUN);st.center={x:p.x,z:p.z};st.matrix=wcShadowMatrix(p,r,g.size);
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,g.dummy);gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,g.dummy);gl.activeTexture(gl.TEXTURE0);
  gl.bindFramebuffer(gl.FRAMEBUFFER,g.fb);gl.viewport(0,0,g.size,g.size);gl.clearColor(1,1,1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.uniform1f(U.shadowPass,1);gl.uniformMatrix4fv(U.vp,false,st.matrix);
  try{casters([p.x,0,p.z],range);}finally{gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.uniform1f(U.shadowPass,0);}
 }
 return st.matrix;
}
function prepareShadows(c,inside,world=null){
 wcOriginalEye=c.e;gl.uniform3fv(U.sunDirection,SUN);gl.uniform1f(U.interiorLight,inside?1:0);gl.uniform1f(U.shadowPass,0);gl.uniform1f(U.shadowOn,0);gl.uniform1f(U.wcNearShadowOn,0);
 ccIVShadowReady=ccIVShadowEnabled(ccIVShadowReady,fps,scale,quality,!!shadowGPU,inside||scene==='flight'||scene==='boarding'||scene==='airbrief');if(!ccIVShadowReady)return false;
 const p=world?world.p:sleepExterior()?home:actor(),now=performance.now(),key=world?world.key:regionIndex;
 const casters=world?world.casters:(center,range)=>{
  for(const o of chunks)if(!o.farScenery&&!o.allEntries&&!o.wcStreetMicro&&Math.hypot(o.x-center[0],o.z-center[2])<range)draw(o.m);
  for(const o of cars)if(D(o,p)<Math.min(72,range))drawCarDamage(o);
  for(const o of people)if(D(o,p)<44)human(o,o.phase,o.kind,fallTilt(o));
  if(!car&&!sleepExterior())human(player,walkPhase);
  if(D(airportFront,p)<range)drawAirportFront();drawStreetProps(p,Math.min(65,range));
 };
 // Far shadow remains available on all supported devices. Near cascade trades resolution for local detail.
 const r=quality===3?78:60,far=wcDrawCascade(shadowGPU,wcFarShadowState,p,key,r,now,fps<28?400:240,155,casters);
 wcNearReady=quality>=2&&(wcNearReady?fps>=23:fps>=31);
 if(wcNearReady&&!wcNearShadowTried){wcNearShadowTried=true;wcNearShadowGPU=initShadow(cc44Backend.modern?2048:1536);}
 let near=null;if(wcNearReady&&wcNearShadowGPU)near=wcDrawCascade(wcNearShadowGPU,wcNearShadowState,p,key,22,now,fps<32?180:90,92,casters);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,shadowGPU.tex);gl.uniform1i(U.shadowTex,0);gl.uniform1f(U.ccIVShadowTexel,1/shadowGPU.size);gl.uniformMatrix4fv(U.shadowVP,false,far);gl.uniform1f(U.wcFarShadowSpan,r*2);
 gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,near?wcNearShadowGPU.tex:shadowGPU.dummy);gl.uniform1i(U.wcNearShadowTex,5);if(near){gl.uniformMatrix4fv(U.wcNearShadowVP,false,near);gl.uniform1f(U.wcNearShadowTexel,1/wcNearShadowGPU.size);gl.uniform1f(U.wcNearShadowOn,1);}gl.activeTexture(gl.TEXTURE0);gl.uniform1f(U.shadowOn,1);return true;
}
function wcBindNearShadowTexture(){
 if(!ccIVShadowReady)return;gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,wcNearReady&&wcNearShadowGPU?wcNearShadowGPU.tex:shadowGPU.dummy);gl.activeTexture(gl.TEXTURE0);
}
