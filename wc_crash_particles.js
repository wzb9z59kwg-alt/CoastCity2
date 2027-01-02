// Wurst City fictional game collision/environment VFX. One dynamic billboard batch.
function wcCrashCreate(random=Math.random){
 const p=[],free=[],last=new WeakMap(),smoke=new WeakMap(),burst=new WeakMap();let events=[],limit=280,serial=0;
 const retire=i=>{const q=p[i];p[i]=p[p.length-1];p.pop();free.push(q);};
 const r=(a,b)=>a+(b-a)*random(),cl=(x,a,b)=>Math.max(a,Math.min(b,x));
 const add=(kind,x,y,z,vx,vy,vz,g,life,size,alpha,rgb)=>{
  if(p.length>=limit){let i=p.findIndex(q=>q.kind===0||q.kind===1);if(i<0)i=0;retire(i);}
  const q=free.pop()||{rgb:[0,0,0]};q.kind=kind;q.x=x;q.y=y;q.z=z;q.vx=vx;q.vy=vy;q.vz=vz;q.g=g;q.life=life;q.age=0;q.size=size;q.alpha=alpha;q.rgb[0]=rgb[0];q.rgb[1]=rgb[1];q.rgb[2]=rgb[2];q.seed=r(0,6.283);q.id=serial++;p.push(q);
 };
 const dust=(x,y,z,count,g,wet=0,dx=0,dz=0,strength=1)=>{
  for(let i=0;i<Math.min(14,Math.max(1,count));i++){const a=r(0,6.283),v=r(.25,1.9)*strength;
   add(1,x+r(-.20,.20),y+r(0,.15),z+r(-.20,.20),Math.cos(a)*v+dx*.6,r(.18,.95),Math.sin(a)*v+dz*.6,g,r(.45,1.5)*(1-.35*wet),r(.10,.24),r(.20,.42)*(1-.45*wet),wet>.6?[.66,.72,.76]:[.42,.36,.29]);}
 };
 const impact=(c,speed,other,zone,g,wet,now,floorAt=null)=>{
  if(!c||!Number.isFinite(speed)||speed<4.2||!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a)||c.cc93Wreck||now-(last.get(c)??-1e9)<590)return false;
  last.set(c,now);const a=c.a,s=Math.sin(a),C=Math.cos(a),end=(zone===0||zone===1),sgn=zone===0||zone===3?1:-1;
  const dx=end?s*sgn:C*sgn,dz=end?C*sgn:-s*sgn,d=end?(c.d||4.3)*.47:(c.w||2.1)*.47;
  const x=c.x+dx*d,z=c.z+dz*d,y=g+(c.airY||0)+(end?.43:.37),force=cl((speed-4.2)/16,0,1.6);
  // Keep the spark emitter on the car body, but the dust/bounce floor belongs
  // to the contact point rather than the car centre (slope or a curb).
  const sampled=floorAt?.(x,z),floor=Number.isFinite(sampled)?sampled:g;
  events=events.filter(q=>now-q.t<180);if(events.some(q=>Math.hypot(x-q.x,z-q.z)<1.25))return false;
  events.push({x,z,t:now});if(events.length>16)events.shift();
  const soft=!!other?.wcTree||['tree','bush','bench','plant','hedge','street-bin'].includes(other?.kind)||['bench','tree','expanded-bench','transfer-bench','street-bin'].includes(other?.wcPark)||(other?.wcContactSource?.[0]==='tree'||other?.wcContactSource?.[0]==='bench'),n=soft?0:Math.floor((4+force*12)*(1-.35*wet));
  for(let i=0;i<n;i++){const angle=r(-1.3,1.3),v=r(2,7+force*7),tangent=r(-2.8,2.8);
   add(2,x+r(-.13,.13),y+r(-.14,.12),z+r(-.13,.13),-dx*v*Math.cos(angle)+dz*tangent,r(1.0,4.0+force*3),-dz*v*Math.cos(angle)-dx*tangent,floor,r(.20,.67),r(.012,.026),r(.72,1),[1,r(.29,.64),r(.035,.13)]);}
  // At genuine stronger hard contacts only: a few small chips, not large
  // flying boxes. They share the original billboard batch and lifetime cap.
  if(!soft&&speed>=11)for(let i=0;i<Math.min(5,Math.floor(1+force*3));i++){const v=r(.8,2.4),t=r(-1.3,1.3);add(4,x+r(-.12,.12),y+r(-.10,.10),z+r(-.12,.12),-dx*v+dz*t,r(.5,2.0),-dz*v-dx*t,floor,r(.30,.70),r(.021,.055),r(.55,.88),[.34,.32,.29]);}
  dust(x,floor+.13+(c.airY||0),z,Math.floor(4+force*7),floor,wet,-dx,-dz,.9+force*.3);
  return true;
 };
 const trail=(x,y,z,kind,wet,vx,vz,speed)=>{
  if(![x,y,z,wet,vx,vz,speed].every(Number.isFinite)||speed<1.6||p.length>=Math.floor(limit*.80))return false;
  if(kind==='grass'&&wet<.35){for(let i=0;i<2;i++)add(1,x+r(-.10,.10),y+.08,z+r(-.10,.10),-vx*.18+r(-.25,.25),r(.20,.65),-vz*.18+r(-.25,.25),y,r(.32,.68),r(.06,.13),r(.10,.24),[.43,.37,.29]);return true;}
  if(kind==='road'&&wet>.35&&speed>3.5){for(let i=0;i<2;i++)add(1,x+r(-.07,.07),y+.045,z+r(-.07,.07),-vx*.28+r(-.30,.30),r(.3,.85),-vz*.28+r(-.30,.30),y,r(.19,.42),r(.025,.075),r(.12,.25),[.63,.69,.73]);return true;}
  return false;
 };
 const plume=(c,g,wet,now)=>{
  if(!c||!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a)||(!c.cc93Wreck&&(c.damage||0)<72)||now-(smoke.get(c)??-1e9)<(c.cc93Wreck?155:260))return false;
  smoke.set(c,now);const a=c.a,x=c.x+Math.sin(a)*1.12,z=c.z+Math.cos(a)*1.12,y=g+(c.airY||0)+.73;
  const steam=c.cc93Wet||wet>.85;
  add(0,x+r(-.18,.18),y+r(0,.18),z+r(-.16,.16),r(-.30,.30),r(.55,1.25),r(-.30,.30),g,r(1.6,3.0),r(.11,.23),r(.22,.40),steam?[.65,.68,.70]:[.19,.20,.21]);
  if(!steam&&c.cc93Wreck&&c.damage>=100&&now-(burst.get(c)??-1e9)<4000){add(3,x,y+.09,z,r(-.2,.2),r(.7,1.9),r(-.2,.2),g,r(.24,.56),r(.15,.26),.8,[1,r(.18,.46),.025]);}
  return true;
 };
 const wreck=(c,g,wet,now)=>{
  if(!c||!Number.isFinite(c.x)||!Number.isFinite(c.z)||now-(burst.get(c)??-1e9)<1800)return false;burst.set(c,now);
  const x=c.x,z=c.z,y=g+.7;
  for(let i=0;i<12;i++){const a=r(0,6.283),v=r(.4,2.1),rgb=wet?[.66,.72,.76]:[.18,.19,.20];
   add(0,x+r(-.5,.5),y+r(-.2,.36),z+r(-.5,.5),Math.cos(a)*v,r(.9,2.4),Math.sin(a)*v,g,r(1.4,3.2),r(.18,.33),r(.32,.54),rgb);}
  if(!wet){for(let i=0;i<15;i++){const a=r(0,6.283),v=r(.5,4.1);add(3,x+r(-.35,.35),y+r(-.25,.25),z+r(-.35,.35),Math.cos(a)*v,r(1,3.2),Math.sin(a)*v,g,r(.18,.68),r(.14,.38),r(.62,.95),[1,r(.18,.54),.035]);}
   for(let i=0;i<14;i++){const a=r(0,6.283),v=r(2.5,8);add(2,x,y,z,Math.cos(a)*v,r(1.5,5.5),Math.sin(a)*v,g,r(.22,.65),r(.012,.024),.9,[1,.43,.075]);}}
  return true;
 };
 const step=(dt,wx,wz,cap=280,floorAt=null)=>{
  limit=cl(Math.floor(cap)||280,64,320);while(p.length>limit)retire(0);
  dt=cl(Number.isFinite(dt)?dt:0,0,.1);const steps=Math.max(1,Math.ceil(dt*60)),h=dt/steps;
  for(let k=0;k<steps;k++)for(let i=p.length-1;i>=0;i--){const q=p[i];q.age+=h;if(q.age>=q.life){retire(i);continue;}
   const spark=q.kind===2,fire=q.kind===3,sm=q.kind===0,chip=q.kind===4,ballistic=spark||chip,drag=Math.exp(-h*(ballistic?1.1:fire?1.7:sm?.75:2.5));
   q.vx=q.vx*drag+wx*h*(spark?.11:sm?.72:.45);q.vz=q.vz*drag+wz*h*(spark?.11:sm?.72:.45);
   q.vy=q.vy*drag+h*(ballistic?-9.81:fire?2.3:sm?.48:-.45);q.x+=q.vx*h;q.y+=q.vy*h;q.z+=q.vz*h;
   // A moving spark/dust particle can leave its original surface. Sample
   // once per displayed simulation step (not per 60 Hz substep), capped by
   // the existing bounded particle pool. Running on classic keeps zero overhead.
   // Preserve the last known floor when tile/road sampling is unavailable.
   if(k===steps-1&&floorAt&&(ballistic||q.kind===1)&&(q.vy<0||q.y-q.g<1.6)){
    const ground=floorAt(q.x,q.z);if(Number.isFinite(ground))q.g=ground;
   }
   if(q.y<q.g+.018){q.y=q.g+.018;if(ballistic&&q.vy<-.8){q.vy=-q.vy*(chip?.20:.31);q.vx*=.64;q.vz*=.64;}else if(ballistic){q.age=q.life;continue;}else q.vy=Math.max(.08,q.vy);}
  }
 };
 return {p,impact,plume,wreck,dust,trail,step,reset(){while(p.length)retire(p.length-1);events=[];},get limit(){return limit;}};
}
const wcCrashRuntime=wcCrashCreate();let wcCrashContext=null,wcCrashRoom=null,wcCrashClock=-1,wcCrashMesh=null;
const wcCrashArray=new Float32Array(320*6*10);
let wcCrashTrailAt=-Infinity,wcCrashTrailSamples=new WeakMap();
function wcCrashFloorAt(x,z){const q=wcGeoRules?.active()&&wcGeoRules.heightAt?.(x,z);return Number.isFinite(q)?q:null;}
function wcCrashGround(c){return wcCrashFloorAt(c.x,c.z)??0;}
function wcCrashWet(){return currentClimate().wet||0;}
function wcCrashImpact(c,speed,other,zone){
 if(!active()||roomAt)return false;const a=actor();if(a&&D(a,c)>100)return false;
 const detail=c.wcContactVfx;return wcCrashRuntime.impact(c,speed,detail?.other||other,detail?.zone??zone,wcCrashGround(c),wcCrashWet(),performance.now(),wcGeoRules?.active()?wcCrashFloorAt:null);
}
function wcCrashWreck(c,wet=false){if(!active()||roomAt||D(c,actor())>120)return;wcCrashRuntime.wreck(c,wcCrashGround(c),!!wet,performance.now());}
function wcCrashDust(x,y,z,count){if(roomAt||!active())return false;const g=wcCrashGround({x,z});wcCrashRuntime.dust(x,g+y,z,Math.min(10,count),g,wcCrashWet());return true;}
function wcCrashTick(now,dt){
 const key=regionIndex+'|'+(wcGeoRules?.active()?location.search:'classic');
 if(key!==wcCrashContext||roomAt!==wcCrashRoom||clock+.01<wcCrashClock){wcCrashRuntime.reset();wcCrashTrailSamples=new WeakMap();wcCrashTrailAt=-Infinity;wcCrashContext=key;wcCrashRoom=roomAt;}wcCrashClock=clock;
 if(!active()||roomAt){wcCrashRuntime.step(dt,0,0,quality===1?120:280);return;}
 const wx=.6+.35*Math.sin(worldClock()*.045),wz=.34+.29*Math.cos(worldClock()*.029);wcCrashRuntime.step(dt,wx,wz,quality===1?120:quality===2?220:280,wcGeoRules?.active()?wcCrashFloorAt:null);
 const a=actor(),wet=wcCrashWet();for(const c of cars){if((c.cc93Wreck||c.damage>=72)&&D(c,a)<85)wcCrashRuntime.plume(c,wcCrashGround(c),wet,now);}
 // Wind-driven screen rainfall remains the existing rain overlay; here only
 // actual ground contact emits. No effect on stationary/distant/airborne
 // actors, water, unstreamed tiles, sidewalks or inside buildings. Sample at
 // ~5Hz, reuse per-actor positions and cap the number of nearby emitters.
 const surface=wcGeoRules?.active()&&wcGeoRules.surfaceAt;
 if(surface&&a&&now-wcCrashTrailAt>=190){
  wcCrashTrailAt=now;let count=0;
  const emit=(o,vehicle)=>{
   if(!o||!Number.isFinite(o.x+o.z+(o.a||0)))return;
   let old=wcCrashTrailSamples.get(o);if(!old){old={x:o.x,z:o.z,t:now};wcCrashTrailSamples.set(o,old);return;}
   const dt=(now-old.t)/1000,dx=o.x-old.x,dz=o.z-old.z;old.x=o.x;old.z=o.z;old.t=now;
   const d=Math.hypot(dx,dz),speed=d/Math.max(.05,dt);if(dt>.65||d>8||speed<1.6||o.airborne||o.cc93Wreck||o.flying||o.loop||(o.airY||0)>.12||o===a&&wcGeoRules.airborne?.())return;
   const vx=dx/d*Math.min(36,speed),vz=dz/d*Math.min(36,speed);
   if(vehicle){if(speed<3)return;const s=Math.sin(o.a),C=Math.cos(o.a),rear=Math.min(1.40,(o.d||4.3)*.33),side=Math.min(.91,(o.w||2.1)*.43),sign=o.v<0?-1:1;
    for(const i of [-1,1]){const x=o.x-s*rear*sign+C*side*i,z=o.z-C*rear*sign-s*side*i,q=surface(x,z);if(q)wcCrashRuntime.trail(x,q.y,z,q.kind,wet,vx,vz,speed);}
   }else if(speed>2.7&&wet<.35){const q=surface(o.x,o.z);if(q?.kind==='grass')wcCrashRuntime.trail(o.x,q.y,o.z,q.kind,wet,vx,vz,speed*.62);}
  };
  // Actor is the local player or vehicle; selected nearby traffic gets the
  // same genuine surface effects, without an unbounded sort or far probes.
  const localCar=cars.includes(a);emit(a,localCar);
  for(const c of cars){if(c!==a&&D(c,a)<24&&count<3&&Math.abs(c.v||0)>2){count++;emit(c,true);}}
 }
}
const wcCrashVisible=[],wcCrashSortRows=Array.from({length:320},()=>({q:null,dist:0}));
const wcCrashCorners=[-1,-1,1,-1,1,1,-1,-1,1,1,-1,1];
function wcCrashBillboards(camera,values,out){
 let fx=camera.t[0]-camera.e[0],fy=camera.t[1]-camera.e[1],fz=camera.t[2]-camera.e[2],fL=Math.hypot(fx,fy,fz)||1;
 fx/=fL;fy/=fL;fz/=fL;
 let rx=Math.abs(fy)>.98?fy:-fz,ry=Math.abs(fy)>.98?-fx:0,rz=Math.abs(fy)>.98?0:fx,rL=Math.hypot(rx,ry,rz)||1;
 rx/=rL;ry/=rL;rz/=rL;let ux=ry*fz-rz*fy,uy=rz*fx-rx*fz,uz=rx*fy-ry*fx,uL=Math.hypot(ux,uy,uz)||1;ux/=uL;uy/=uL;uz/=uL;
 let pos=0;const visible=wcCrashVisible;visible.length=0;for(const q of values){const dx=q.x-camera.e[0],dz=q.z-camera.e[2];if(dx*dx+dz*dz>=95*95||q.age>=q.life||visible.length>=320)continue;const row=wcCrashSortRows[visible.length];row.q=q;row.dist=dx*dx+dz*dz+(q.y-camera.e[1])**2;visible.push(row);}visible.sort((a,b)=>b.dist-a.dist);
 for(const row of visible){const q=row.q,dist=row.dist;if(pos+60>out.length)break;const life=q.age/q.life,spark=q.kind===2,fire=q.kind===3;
  const alpha=q.alpha*Math.min(1,life*12+.25)*(1-life)**(spark?.7:1.55)*Math.min(1,Math.max(0,(95-Math.sqrt(dist))/22));if(alpha<.012)continue;
  const angle=q.seed+q.age*.65,vx=q.vx*rx+q.vy*ry+q.vz*rz,vy=q.vx*ux+q.vy*uy+q.vz*uz,L=Math.hypot(vx,vy)||1,co=spark?vy/L:Math.cos(angle),si=spark?-vx/L:Math.sin(angle);
  const R0=rx*co+ux*si,R1=ry*co+uy*si,R2=rz*co+uz*si,U0=-rx*si+ux*co,U1=-ry*si+uy*co,U2=-rz*si+uz*co;
  const sz=q.size*(spark||q.kind===4?1:fire?1+life:1+life*3.2),sx=sz,sy=spark?Math.min(.22,Math.max(.052,Math.hypot(q.vx,q.vy,q.vz)*.012)):sz*(fire?1.6:.84);
  for(let i=0;i<12;i+=2){const u=wcCrashCorners[i],w=wcCrashCorners[i+1];
   out[pos++]=q.x+R0*sx*u+U0*sy*w;out[pos++]=q.y+R1*sx*u+U1*sy*w;out[pos++]=q.z+R2*sx*u+U2*sy*w;
   out[pos++]=u;out[pos++]=w;out[pos++]=alpha;out[pos++]=q.rgb[0];out[pos++]=q.rgb[1];out[pos++]=q.rgb[2];out[pos++]=39.05+.10*q.kind;
  }
 }return pos;
}
function wcCrashDraw(camera){
 if(roomAt||wcCrashRuntime.p.length===0)return;const n=wcCrashBillboards(camera,wcCrashRuntime.p,wcCrashArray);if(!n)return;
 if(!wcCrashMesh)wcCrashMesh={b:gl.createBuffer(),n:0};if(!wcCrashMesh.b)return;
 const blend=gl.isEnabled(gl.BLEND),cull=gl.isEnabled(gl.CULL_FACE),depth=gl.getParameter(gl.DEPTH_WRITEMASK),src=gl.getParameter(gl.BLEND_SRC_RGB),dst=gl.getParameter(gl.BLEND_DST_RGB),sa=gl.getParameter(gl.BLEND_SRC_ALPHA),da=gl.getParameter(gl.BLEND_DST_ALPHA);
 gl.bindBuffer(gl.ARRAY_BUFFER,wcCrashMesh.b);gl.bufferData(gl.ARRAY_BUFFER,wcCrashArray.subarray(0,n),gl.DYNAMIC_DRAW);wcCrashMesh.n=n/10;bound=null;
 gl.enable(gl.BLEND);gl.disable(gl.CULL_FACE);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
 try{draw(wcCrashMesh);}finally{gl.depthMask(depth);gl.blendFuncSeparate(src,dst,sa,da);if(!blend)gl.disable(gl.BLEND);if(cull)gl.enable(gl.CULL_FACE);bound=null;}
}
