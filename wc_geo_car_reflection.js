// New City car reflection: one small real-source scene cube face on stable High/Ultra only.
// The normal authored sky map is always the fallback. No SSR, tile loads, or new mesh builds.
const wcGeoCarReflectConfig=Object.freeze({size:64,stableMs:3000,interval:250,maxLots:12,maxVertices:12000,radius:55});
function wcGeoCarReflectLots(tileRows,x,z){
 const cfg=wcGeoCarReflectConfig,ranked=[];
 for(const t of tileRows){
  const b=t.bounds;if(!b||x<b[0]-cfg.radius||x>b[2]+cfg.radius||z<b[1]-cfg.radius||z>b[3]+cfg.radius)continue;
  for(const m of t.meshes||[])if(m.wcLocalFar&&m.wcFarLots)for(const r of m.wcFarLots){
   const f=r.f,d2=(f.x-x)**2+(f.z-z)**2;
   if(d2<cfg.radius**2&&r.count>0&&r.count<=cfg.maxVertices&&r.first>=0&&r.first+r.count<=m.n)ranked.push({m,r,d2});
  }
 }
 ranked.sort((a,b)=>a.d2-b.d2);let n=0;const out=[];
 for(const a of ranked){if(n+a.r.count>cfg.maxVertices)continue;out.push(a);n+=a.r.count;if(out.length>=cfg.maxLots)break;}
 return out;
}
function wcGeoCarReflectEligible(state,now,qualityLevel,frameRate,unsettled){
 if(qualityLevel<2||!Number.isFinite(frameRate)||frameRate<48||unsettled){state.stable=null;return false;}
 if(state.stable===null)state.stable=now;
 return now-state.stable>=wcGeoCarReflectConfig.stableMs;
}
const wcGeoCarReflectState={stable:null,face:0,next:0,valid:false,failed:false,front:null,back:null,fb:null,depth:null,loc:null,enabled:false,center:null,target:null,rows:null,since:0};
function wcGeoCarProbeSuspend(){
 const st=wcGeoCarReflectState;st.stable=null;st.valid=false;st.face=0;st.rows=null;
 if(st.loc&&st.enabled){gl.uniform1f(st.loc[1],0);st.enabled=false;}
}
function wcGeoCarProbe(c,p,lighting){
 const cfg=wcGeoCarReflectConfig,st=wcGeoCarReflectState,now=performance.now();
 if(!st.loc){st.loc=[gl.getUniformLocation(prog,'ivProbeMap'),gl.getUniformLocation(prog,'ivProbeOn'),gl.getUniformLocation(prog,'ivProbeCenter')];gl.uniform1i(st.loc[0],4);gl.uniform1f(st.loc[1],0);}
 gl.uniform1f(st.loc[1],0);st.enabled=false;
 const unsettled=scene!=='play'||!readyGeo||busy.size>0||requests.length>0||wcTileFlights.size>0||roomAt||mapOpen||phoneOpen||!p||!Number.isFinite(p.x)||!Number.isFinite(p.z)||(!car&&!cars.some(a=>Math.abs(a.x-p.x)<25&&Math.abs(a.z-p.z)<25));
 if(st.failed||!st.loc[0]||!wcGeoCarReflectEligible(st,now,quality,fps,unsettled)){st.face=0;st.valid=false;st.rows=null;return;}
 const x=p.x,z=p.z;
 if(st.valid&&Math.hypot(x-st.center[0],z-st.center[2])>30)st.valid=false;
 if(st.face&&Math.hypot(x-st.target[0],z-st.target[2])>10){st.face=0;st.rows=null;}
 const refresh=!st.valid||Math.hypot(x-st.center[0],z-st.center[2])>7||now-st.since>4000;
 if(now>=st.next&&(st.face||refresh)){
  const prevFbo=gl.getParameter(gl.FRAMEBUFFER_BINDING),prevRbo=gl.getParameter(gl.RENDERBUFFER_BINDING),prevViewport=gl.getParameter(gl.VIEWPORT);
  const size=cfg.size;
  st.next=now+cfg.interval;
  try{
   gl.activeTexture(gl.TEXTURE0+4);
   if(!st.front){
    if(gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)<5||gl.getParameter(gl.MAX_CUBE_MAP_TEXTURE_SIZE)<size)throw Error('reflection probe limits');
    for(const key of ['front','back']){
     const tex=gl.createTexture();if(!tex)throw Error('reflection probe allocation');st[key]=tex;gl.bindTexture(gl.TEXTURE_CUBE_MAP,tex);
     for(let i=0;i<6;i++)gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X+i,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
     for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_CUBE_MAP,k,gl.CLAMP_TO_EDGE);
     for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_CUBE_MAP,k,gl.LINEAR);
    }
    st.fb=gl.createFramebuffer();st.depth=gl.createRenderbuffer();if(!st.fb||!st.depth)throw Error('reflection probe framebuffer');
    gl.bindRenderbuffer(gl.RENDERBUFFER,st.depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,size,size);
    gl.bindFramebuffer(gl.FRAMEBUFFER,st.fb);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,st.depth);
   }
   if(st.face===0)st.target=[x,heightAt(x,z)+1.15,z];
   // Re-select on each face so an evicted tile can never leave a stale GPU buffer.
   const rows=wcGeoCarReflectLots(tiles.values(),st.target[0],st.target[2]);if(!rows.length){st.valid=false;st.face=0;return;}
   const [f,up]=ivProbeFaces[st.face],e=st.target,v=ivProbeView(e,f,up);
   gl.bindTexture(gl.TEXTURE_CUBE_MAP,st.front);gl.activeTexture(gl.TEXTURE0);
   gl.bindFramebuffer(gl.FRAMEBUFFER,st.fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_CUBE_MAP_POSITIVE_X+st.face,st.back,0);
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('reflection probe incomplete');
   gl.viewport(0,0,size,size);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);
   gl.clearColor(...lighting.horizon,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform1f(U.shadowOn,0);gl.uniform1f(U.shadowPass,0);gl.uniform1f(U.interiorLight,0);
   gl.uniform3fv(U.eye,e);gl.uniform3fv(U.sky,lighting.horizon);gl.uniform3fv(U.sunDirection,lighting.sun);
   gl.uniform3fv(U.horizon,lighting.horizon);gl.uniform3fv(U.zenith,lighting.zenith);gl.uniform1f(U.light,lighting.level);
   gl.uniform1f(U.wet,currentClimate().wet);gl.uniform1f(U.weatherTime,worldClock()%1000);gl.uniform1f(U.fogFar,110);
   gl.uniform3fv(U.skyF,f);gl.uniform3fv(U.skyR,v.r);gl.uniform3fv(U.skyU,v.u);gl.uniform1f(U.skyAspect,1);gl.uniform1f(U.skyTan,1);
   gl.uniformMatrix4fv(U.vp,false,mul(projection(1,90,0),v.m));cc45Range();
   gl.disable(gl.DEPTH_TEST);gl.depthMask(false);draw(skyMesh);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);
   // Submitted ranges are actual resident far-lot mesh coordinates, never a fake city.
   for(const a of rows)draw({b:a.m.b,n:a.r.count,wcFirst:a.r.first});
   if(++st.face===6){st.face=0;const tmp=st.front;st.front=st.back;st.back=tmp;st.center=st.target.slice();st.valid=true;st.since=now;st.rows=null;}
  }catch(error){st.failed=true;st.valid=false;st.face=0;st.rows=null;for(const t of [st.front,st.back])if(t)gl.deleteTexture(t);if(st.fb)gl.deleteFramebuffer(st.fb);if(st.depth)gl.deleteRenderbuffer(st.depth);console.warn('Wurst City reflective paint: sky fallback',error);}
  finally{gl.bindFramebuffer(gl.FRAMEBUFFER,prevFbo);gl.bindRenderbuffer(gl.RENDERBUFFER,prevRbo);gl.viewport(...prevViewport);gl.activeTexture(gl.TEXTURE0);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);}
 }
 if(st.valid){
  gl.activeTexture(gl.TEXTURE0+4);gl.bindTexture(gl.TEXTURE_CUBE_MAP,st.front);gl.activeTexture(gl.TEXTURE0);
  gl.uniform3fv(st.loc[2],st.center);gl.uniform1f(st.loc[1],2);st.enabled=true;
 }
}
