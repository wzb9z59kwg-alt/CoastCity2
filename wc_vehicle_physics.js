// Wurst City vehicle cabin, glass and constrained pedestrian physics.
function wcCabinDetail(b,suv,h,H,rear){
 const floor=suv?.48:.35, seat=suv?.73:.51, leather=[.15,.16,.17],trim=[.075,.08,.09],gray=[.26,.27,.28],metal=[.55,.56,.58];
 b.box(0,floor, -.15,1.58,.07,2.1,trim);
 for(const x of [-.40,.40])for(const z of [.02,-.88]){
  const y=seat+(z<-.5?.02:0);
  b.box(x,y,z,.54,.15,.57,leather);b.ell(x,y+.08,z,.27,.08,.28,gray,10,5);
  b.box(x,y+.25,z-.24,.53,.46,.13,leather);b.ell(x,y+.29,z-.18,.25,.23,.09,gray,10,6);
  b.box(x,y+.48,z-.23,.25,.20,.14,leather);
  for(const d of [-.18,.18])b.box(x+d,y+.09,z,.035,.01,.45,metal);
  b.box(x+.26,y+.08,z-.04,.04,.10,.06,[.65,.08,.06]);
 }
 b.box(0,h+.025,.66,1.5,.18,.40,trim);b.box(0,h+.08,.40, .38,.12,.08,[.12,.22,.28]);
 for(let i=0;i<5;i++)b.box(-.66+i*.28,h+.10,.76,.17,.025,.11,gray);
 b.box(0,seat+.08,.04,.21,.23,.62,trim);b.box(0,seat+.23,.13,.06,.12,.07,metal);b.ell(0,seat+.31,.13,.055,.033,.055,trim,10,5);
 for(const x of [.52,.30])b.box(x,floor+.09,.60,.095,.025,.14,metal);
 const X=.40,Y=h+.13,Z=.40,R=.17;
 for(let i=0;i<20;i++){let a=i*Math.PI/10,e=(i+1)*Math.PI/10,P=(t,r)=>[X+Math.cos(t)*r,Y+Math.sin(t)*r,Z-Math.sin(t)*.04];b.quad(P(a,R),P(e,R),P(e,R-.027),P(a,R-.027),trim);}
 b.box(X,Y,Z,.13,.055,.065,trim);b.box(X,Y,Z,.04,.25,.04,trim);
 for(const side of [-1,1]){b.box(side*.77,seat+.13,-.15,.07,.29,1.85,trim);b.box(side*.72,seat+.27,-.11,.12,.06,.55,gray);b.box(side*.70,seat+.30,.25,.025,.02,.17,metal);}
}
function wcVehicleUpload(b){
 const raw=new Float32Array(b.v),opaque=new Mesh(),glass=new Mesh();
 for(let i=0;i<b.v.length;i+=30){const m=b.v[i+9];(m>4.006&&m<4.045?glass:opaque).v.push(...b.v.slice(i,i+30));}
 const model=opaque.upload();model.cc99Vertices=raw;if(glass.v.length)model.wcGlass=glass.upload();return model;
}
let wcCrashGlassProgram=null,wcCrashGlassUniform=null;
const wcCrashGlassClear=new Float32Array(4);
function wcVehicleDrawGlass(m,x,y,z,a,t,s,tilt,character,joints,roll,face){
 const blend=gl.isEnabled(gl.BLEND),depth=gl.getParameter(gl.DEPTH_WRITEMASK);
 const src=gl.getParameter(gl.BLEND_SRC_RGB),dst=gl.getParameter(gl.BLEND_DST_RGB),sa=gl.getParameter(gl.BLEND_SRC_ALPHA),da=gl.getParameter(gl.BLEND_DST_ALPHA);
 // Source near/mid pane shells have authored outward winding. Drawing their
 // farther, back-facing surfaces before nearer fronts fixes source-over order
 // without sorting vertices or changing source geometry, pane alpha or tint.
 // Compact legacy glass stays a single draw.
 const ordered=!!m.wcSourceTexture?.texture&&m.wcMoreLevel!=='tiny',cull=ordered&&gl.isEnabled(gl.CULL_FACE),mode=ordered?gl.getParameter(gl.CULL_FACE_MODE):null;
 if(wcCrashGlassProgram!==prog){wcCrashGlassProgram=prog;wcCrashGlassUniform=gl.getUniformLocation(prog,'wcCrashGlass');}
 if(wcCrashGlassUniform!==null)gl.uniform4fv(wcCrashGlassUniform,m.wcMoreGlassDamage||wcCrashGlassClear);
 const panel=()=>wcVehicleRawDraw(m.wcGlass,x,y,z,a,[1,1,1],s,tilt,character,joints,roll,face);
 try{
  gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
  if(ordered){gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);panel();gl.cullFace(gl.BACK);}
  panel();
 }finally{
  if(wcCrashGlassUniform!==null)gl.uniform4fv(wcCrashGlassUniform,wcCrashGlassClear);
  if(ordered){gl.cullFace(mode);if(!cull)gl.disable(gl.CULL_FACE);}
  gl.depthMask(depth);gl.blendFuncSeparate(src,dst,sa,da);if(!blend)gl.disable(gl.BLEND);
 }
}
function wcDrawCarOccupant(c){
 if(c.wcDriverOut||!(c.mode==='traffic'||c===car))return;
 const p=carLightPoint(c,.40,-.03),h=c.kind?.69:.38,scale=c.kind?.72:.63;
 window.wcV3DrawDriver?.(c,p.x,h+(c.airY||0),p.z,c.a,scale);
}
const wcBodyRest=[[0,.94,0],[0,1.34,0],[0,1.69,0],[-.22,1.38,0],[.22,1.38,0],[-.34,1.12,0],[.34,1.12,0],[-.35,.90,0],[.35,.90,0],[-.13,.91,0],[.13,.91,0],[-.14,.49,0],[.14,.49,0],[-.15,.10,.07],[.15,.10,.07]];
const wcBodyLinks=[[0,1],[1,2],[1,3],[1,4],[3,4],[3,5],[5,7],[4,6],[6,8],[0,9],[0,10],[9,10],[9,11],[11,13],[10,12],[12,14],[1,9],[1,10],[3,0],[4,0]];
// Unilateral limits keep the body from folding through itself while still allowing free joint motion.
const wcBodyLimits=[[0,2,.52],[1,11,.40],[1,12,.40],[2,11,.65],[2,12,.65],[2,13,.83],[2,14,.83],[9,13,.36],[10,14,.36],[3,7,.16],[4,8,.16],[0,13,.40],[0,14,.40],[7,2,.22],[8,2,.22],[11,12,.12],[13,14,.12]];
function wcCreateRagdoll(p,c,next){
 const speed=Math.abs(c.v),sgn=c.v<0?-1:1,fx=Math.sin(next.a)*sgn,fz=Math.cos(next.a)*sgn,side=Math.sign((p.x-next.x)*Math.cos(next.a)-(p.z-next.z)*Math.sin(next.a))||1,rx=Math.cos(next.a),rz=-Math.sin(next.a);
 const pose=wcBodyRest.map(([x,y,z],i)=>{const a=p.a||0,X=p.x+Math.cos(a)*x+Math.sin(a)*z,Z=p.z-Math.sin(a)*x+Math.cos(a)*z,low=y<.7,boost=Math.min(12,speed*(low?.70:.46)),up=Math.min(5.2,Math.max(0,speed-4)*(.16+(low?.02:.10)));return {x:X,y,z:Z,vx:fx*boost+rx*side*Math.min(2,speed*.08),vy:up+(i===2?.18:0),vz:fz*boost+rz*side*Math.min(2,speed*.08)};});
 return {nodes:pose,links:wcBodyLinks.map(([a,b])=>[a,b,Math.hypot(wcBodyRest[a][0]-wcBodyRest[b][0],wcBodyRest[a][1]-wcBodyRest[b][1],wcBodyRest[a][2]-wcBodyRest[b][2])]),age:0,car:c,settle:0};
}
function wcRagdollStep(r,dt,clear=null){
 dt=Math.min(.12,Math.max(0,dt));r.age+=dt;const n=Math.max(1,Math.ceil(dt*90)),h=dt/n;if(h<=0)return;
 for(let step=0;step<n;step++){
  const prev=r.nodes.map(p=>[p.x,p.y,p.z]);
  for(const p of r.nodes){p.vy-=9.81*h;const drag=Math.exp(-.65*h);p.vx*=drag;p.vz*=drag;p.x+=p.vx*h;p.y+=p.vy*h;p.z+=p.vz*h;}
  for(let k=0;k<7;k++){
   for(const [a,b,L] of r.links){const p=r.nodes[a],q=r.nodes[b],dx=q.x-p.x,dy=q.y-p.y,dz=q.z-p.z,d=Math.hypot(dx,dy,dz)||.001,f=(d-L)/d*.5;p.x+=dx*f;p.y+=dy*f;p.z+=dz*f;q.x-=dx*f;q.y-=dy*f;q.z-=dz*f;}
   for(const [a,b,L] of wcBodyLimits){const p=r.nodes[a],q=r.nodes[b],dx=q.x-p.x,dy=q.y-p.y,dz=q.z-p.z,d=Math.hypot(dx,dy,dz)||.001;if(d<L){const f=(d-L)/d*.5;p.x+=dx*f;p.y+=dy*f;p.z+=dz*f;q.x-=dx*f;q.y-=dy*f;q.z-=dz*f;}}
   for(let i=0;i<r.nodes.length;i++){const p=r.nodes[i],radius=i===2?.13:i===0||i===1?.15:.075;let ground=radius,c=r.car;if(c&&Math.abs(c.v)>.4&&r.age<2){const dx=p.x-c.x,dz=p.z-c.z,u=Math.cos(c.a)*dx-Math.sin(c.a)*dz,v=Math.sin(c.a)*dx+Math.cos(c.a)*dz,front=c.v>=0?v:-v;if(Math.abs(u)<.92&&front>.92&&front<2.10&&prev[i][1]>(c.kind?.79:.53))ground=Math.max(ground,(c.kind?.90:.64)+radius);}
    p.y=Math.max(ground,p.y);if(clear&&!clear(p.x,p.z)){p.x=prev[i][0];p.z=prev[i][2];}
   }
  }
  for(let i=0;i<r.nodes.length;i++){const p=r.nodes[i],q=prev[i],ground=p.y<.20,drag=ground?Math.exp(-7*h):1;p.vx=(p.x-q[0])/h*drag;p.vy=Math.min(5.2,(p.y-q[1])/h);p.vz=(p.z-q[2])/h*drag;if(ground&&p.vy<0)p.vy=0;}
 }
 const speed=Math.max(...r.nodes.map(p=>Math.hypot(p.vx,p.vy,p.vz)));r.settle=speed<.42?r.settle+dt:0;
}
function wcCanImpact(p){return !p.dead&&!p.wcRagdoll&&!(p.wcImpactUntil>clock);}
function wcVehicleImpact(p,c,next){
 const speed=Math.abs(c.v);if(speed<.7||!wcCanImpact(p))return false;
 p.wcRagdoll=wcCreateRagdoll(p,c,next);p.wcImpactUntil=clock+2;
 c.v=Math.sign(c.v)*Math.max(0,speed-4/3.6);
 return true;
}
function wcTickRagdoll(p,dt,clear=null){
 const r=p.wcRagdoll;if(!r)return false;wcRagdollStep(r,dt,clear);const hip=r.nodes[0];p.x=hip.x;p.z=hip.z;
 if(r.age>1.3&&(r.settle>.35||r.age>5)){p.wcRagdoll=null;p.wcImpactUntil=clock+1.1;p.motion=null;p.stun=0;if(p.e)p.returning=true;}
 return true;
}
function wcDrawRagdoll(p){window.wcV3DrawRagdoll?.(p);}
function wcDriverRay(c,origin,dir,max){
 if(c.mode!=='traffic'||c.wcDriverOut)return null;
 const h=c.kind?1.02:.73,o=origin.slice();o[1]-=c.airY||0;const hit=cc97Ray(o,dir,c,[.19,h-.03,-.32],[.62,h+(c.kind?.72:.58),.21]);return hit&&hit.t<max?{...hit,driver:true}:null;
}
function wcDriverHit(c){c.wcDriverOut=true;release(c);c.mode='uncontrolled';c.crossing=null;c.next=null;c.wcDrift=(Math.random()-.5)*.24;}
function wcCoast(c,dt,clear){if(c.mode!=='uncontrolled')return false;let a=c.a+(c.wcDrift||0)*dt,x=c.x+Math.sin(a)*c.v*dt,z=c.z+Math.cos(a)*c.v*dt;if(clear(c,x,z,a)){c.x=x;c.z=z;c.a=a;}else c.v*=.35;c.v*=Math.exp(-1.6*dt);if(Math.abs(c.v)<.45){c.v=0;c.mode='park';}return true;}
function wcPlayerImpact(dt,remote=[],clear=clearWalk){
 if(car||roomAt||scene!=='play')return false;if(player.wcRagdoll){wcTickRagdoll(player,dt,clear);return true;}
 if(!wcCanImpact(player))return false;
 for(const c of cars){if(Math.abs(c.v||0)>.7&&D(c,player)<4&&boxHit(player.x,player.z,.35,c)){wcVehicleImpact(player,c,c);return true;}}
 for(const o of remote){if(!o.car||o.visible===false||(o.region!=null&&o.region!==regionIndex)||D(o,player)>4)continue;const v=Math.abs(o.v||0),c={x:o.x,z:o.z,a:o.a||0,v,w:2.1,d:4.3};if(v>.7&&boxHit(player.x,player.z,.35,c)){wcVehicleImpact(player,c,c);return true;}}
 return false;
}
