// Cabin presentation uses the exact shell translation and rotation. No driving or seating physics.
const wcCabinMotionFrames=new WeakMap(),wcCabinWheelMeshes=new Map(),wcCabinBadSeats=new WeakSet();
function wcCabinMotionFrame(c,lift=0,pitch=0,roll=0){const f={lift,pitch,roll};wcCabinMotionFrames.set(c,f);return f;}
function wcCabinMotionAt(c){return wcCabinMotionFrames.get(c)||{lift:c.airY||0,pitch:c.airPitch||0,roll:c.airRoll||0};}
function wcCabinMotionSeat(c,f){const a=wcCabinMotionAt(c),p=wcVehicleLampPoint(c,f.x,f.y,f.z,a.lift,a.pitch,a.roll);return [p.x,p.y,p.z,c.a,f.size,a.pitch,a.roll];}
function wcCabinSteeringState(c,key){
 const sport=key==='sport'||key==='hyper',h=sport?.76:key==='suv'||key==='van'?1.15:key==='luxury'?.97:.86;
 const fit=wcMoreVehicleFit(key),center=fit?.steeringCenter?wcMoreBodyFitPoint(key,...fit.steeringCenter):key==='hyper'&&fit?.sourceFloor?wcMoreBodyFitPoint(key,.372,.70,.40):wcMoreBodyFitPoint(key,sport?.30:.40,h,sport?.30:.34);
 const radius=(sport?.15:.17)*Math.min(fit?.body[0]||1,fit?.body[1]||1);
 // The fitted original dashboard has a measured surface at z=.60. Place
 // the shaft endpoint inside it, not in the air above it. Chiron has its
 // own genuine interior column mounting near the original steering centre.
 const dashY={sedan:.647,black:.615,classic:.607,luxury:.660,sport:.533,hyper:.489,van:.917,suv:.923};
 const dash=fit?.steeringDash|| (key==='hyper'&&fit?.sourceFloor?[.60,.635]:[.60,wcMoreBodyFitPoint(key,0,dashY[key]??.647,0)[1]]);
 const dz=dash[0]-center[2],dy=center[1]-dash[1],tilt=Math.atan2(dy,dz),columnLength=Math.hypot(dy,dz);
 const raw=window.coastCity63?.wheel(c)?.steer??-(c.steer||0),angle=-Math.max(-.5,Math.min(.5,raw))*1.45;
 const ring=(t)=>[center[0]+radius*Math.cos(t),center[1]+radius*Math.sin(t)*Math.cos(tilt),center[2]+radius*Math.sin(t)*Math.sin(tilt)];
 return {center,radius,tilt,angle,columnLength,dash,palms:[ring(angle),ring(angle+Math.PI)]};
}
function wcCabinSteeringPose(m,f,w){
 const scale=f.size.map(v=>v*m.scale),origin=[f.x,f.y,f.z];
 // Source NPC drivers with different arm lengths use a lower two-hand hold
 // on the same rotating rim. Their hand positions rotate with the exact input.
 const low=m.name?.startsWith('ref-')?.34:0;
 const ring=t=>[w.center[0]+w.radius*Math.cos(t),w.center[1]+w.radius*Math.sin(t)*Math.cos(w.tilt),w.center[2]+w.radius*Math.sin(t)*Math.sin(w.tilt)];
 const palms=low?[ring(w.angle-low),ring(w.angle+Math.PI+low)]:w.palms;
 return palms.map(p=>p.map((v,k)=>(v-origin[k])/scale[k]));
}
function wcCabinMotionSkin(m,row,c,f,state,key){
 if(!m||!m.wcHumanV3)return false;
 const fit=wcMoreVehicleFit(key),sourceFloor=fit?.sourceFloor??wcMoreTinyCabinBank[key]?.floor;
 if(Number.isFinite(sourceFloor)){
  // Ordinary driver feet rest on the real source underfoot region rather
  // than the minimum seat mesh vertex (which was up to .2m too high).
  // Fitted measurements include a 20mm shell thickness/cabin reserve.
  const driverFloor={suv:.365,van:.211};
  const footZ={suv:.67,van:.64,sport:.67,hyper:.69,black:fit?.sourceFloor?.40:undefined}[key];
  // Retain original seated source pose for five source-specific tight fits;
  // the measured footwell envelope is not safe for those model/vehicle pairs.
  const excluded=(key==='suv'&&['ref-f06','ref-f14'].includes(m.name))||(key==='sport'&&['ref-f13','ref-m06'].includes(m.name))||(key==='hyper'&&m.name==='ref-f13');
  const relaxed=f.driver&&Number.isFinite(footZ)&&!excluded;
  const floor=relaxed&&!fit?.sourceFloor&&Number.isFinite(driverFloor[key])?driverFloor[key]:wcMoreBodyFitPoint(key,0,sourceFloor*.001,0)[1];
  state.cabinFloor=(floor+.012-f.y)/(f.size[1]*m.scale);
  if(relaxed){
   state.cabinFootForward=(footZ-(m.name==='ref-f03'&&key!=='black'?.075:0)-f.z)/(f.size[2]*m.scale);
   state.cabinFootLateral=(key==='sport'||key==='hyper'?.073:.090)/(f.size[0]*m.scale);
   state.cabinFootExact=key==='black';
  }
 }
 if(f.driver){const w=wcCabinSteeringState(c,key),tube=Math.min(.014,w.radius*.095);state.cabinSteering=wcCabinSteeringPose(m,f,w);state.cabinWheel={center:[w.center[0]-f.x,w.center[1]-f.y,w.center[2]-f.z],major:w.radius-tube,tube,tilt:w.tilt};}
 return window.wcV3RenderCabin?.(m,row,state,wcCabinMotionSeat(c,f))===true;
}
function wcCabinRx(v,a){const c=Math.cos(a),s=Math.sin(a);return [v[0],c*v[1]-s*v[2],s*v[1]+c*v[2]];}
function wcCabinRz(v,a){const c=Math.cos(a),s=Math.sin(a);return [c*v[0]-s*v[1],s*v[0]+c*v[1],v[2]];}
function wcCabinRy(v,a){const c=Math.cos(a),s=Math.sin(a);return [c*v[0]+s*v[2],v[1],-s*v[0]+c*v[2]];}
function wcCabinWheelOrientation(yaw,pitch,roll,tilt,angle){
 // Matrix composition for the same Y-Z-X Euler convention as the existing vertex shader.
 const map=v=>wcCabinRy(wcCabinRz(wcCabinRx(wcCabinRx(wcCabinRz(v,angle),tilt),pitch),roll),yaw),u=map([1,0,0]),v=map([0,1,0]),w=map([0,0,1]);
 const r=Math.asin(Math.max(-1,Math.min(1,u[1])));
 if(Math.cos(r)<1e-7){const s=Math.sign(r)||1;return [Math.atan2(s*v[2],-s*v[0]),0,r];}
 return [Math.atan2(-u[2],u[0]),Math.atan2(-w[1],v[1]),r];
}
// Solid, smooth-shaded steering wheel and axial shaft, one cached mesh per
// source cabin and view distance. No decorative steering animation of its own.
function wcCabinBuildSteeringMesh(key,w,near){
 const b=new Mesh(),rubber=[.058,.061,.065],trim=[.10,.105,.112],metal=[.22,.23,.25],r=w.radius,t=Math.min(.014,r*.095),major=near?28:16,minor=near?8:5,R=r-t;
 const vertex=(a,v)=>{const ca=Math.cos(a),sa=Math.sin(a),cv=Math.cos(v),sv=Math.sin(v),rad=R+t*cv;return {p:[rad*ca,rad*sa,t*sv],n:[ca*cv,sa*cv,sv]};};
 for(let i=0;i<major;i++)for(let j=0;j<minor;j++){
  const a=i*Math.PI*2/major,A=(i+1)*Math.PI*2/major,v=j*Math.PI*2/minor,V=(j+1)*Math.PI*2/minor;
  const p=vertex(a,v),q=vertex(A,v),u=vertex(A,V),s=vertex(a,V);
  b.tri(p.p,q.p,u.p,rubber,0,[p.n,q.n,u.n]);b.tri(p.p,u.p,s.p,rubber,0,[p.n,u.n,s.n]);
 }
 const rimEnd=b.v.length/30;
 // Three tapered, solid spoke arms bridge the round rim to the raised hub.
 const spoke=(a)=>{const ux=Math.cos(a),uy=Math.sin(a),P=(d,q,z)=>[d*ux-q*uy,d*uy+q*ux,z],inner=r*.26,outer=R+t*.2;
  const v=[P(inner,-r*.13,-.014),P(outer,-r*.06,-.008),P(outer,r*.06,-.008),P(inner,r*.13,-.014),
           P(inner,-r*.13,.012),P(outer,-r*.06,.010),P(outer,r*.06,.010),P(inner,r*.13,.012)];
  for(const [a,b0,c,d] of [[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])b.quad(v[a],v[b0],v[c],v[d],trim);
 };
 for(const a of [0,Math.PI,Math.PI*1.5])spoke(a);
 // Driver-facing padded hub and small inset circular centre.
 b.ell(0,0,-.014,r*.36,r*.29,.029,trim,near?12:8,near?5:3);
 const cylinder=(z0,z1,r0,r1,col,n=near?12:8,caps=true)=>{
  for(let i=0;i<n;i++){const a=i*Math.PI*2/n,A=(i+1)*Math.PI*2/n,sl=(r0-r1)/(z1-z0),L=Math.hypot(1,sl),n1=[Math.cos(a)/L,Math.sin(a)/L,sl/L],n2=[Math.cos(A)/L,Math.sin(A)/L,sl/L];
   const p=[r0*Math.cos(a),r0*Math.sin(a),z0],q=[r0*Math.cos(A),r0*Math.sin(A),z0],u=[r1*Math.cos(A),r1*Math.sin(A),z1],s=[r1*Math.cos(a),r1*Math.sin(a),z1];
   b.tri(p,q,u,col,0,[n1,n2,n2]);b.tri(p,u,s,col,0,[n1,n2,n1]);
   if(caps){b.tri([0,0,z0],q,p,col,0,[[0,0,-1],[0,0,-1],[0,0,-1]]);b.tri([0,0,z1],s,u,col,0,[[0,0,1],[0,0,1],[0,0,1]]);}
  }
 };
 cylinder(-.045,-.039,r*.105,r*.115,metal,near?10:6);
 const shaftStart=b.v.length/30,L=w.columnLength;
 // Coaxial shaft and tapered dash coupling: +Z points into the dashboard.
 // Rotation around local Z leaves the cylindrical mounting axis in place.
 cylinder(.012,L,.019,.019,metal,near?12:8);
 cylinder(L*.44,L+.022,.028,.041,trim,near?12:8);
 const m=b.upload();m.wcCabinSolid={r,t,rimEnd,shaftStart,columnEnd:L+.022,near,triangles:b.v.length/30};return m;
}
function wcCabinDrawSteering(c,frame){
 const view=wcTrafficCabinView(c);if(['tank','flyer'].includes(c.geoOwned)||!view.visible||view.d>34)return;
 const key=wcTrafficCabinKey(c),w=wcCabinSteeringState(c,key),near=c===car||view.d<12,cacheKey=key+(near?':near':':far');let m=wcCabinWheelMeshes.get(cacheKey);
 if(!m){m=wcCabinBuildSteeringMesh(key,w,near);wcCabinWheelMeshes.set(cacheKey,m);bound=null;}
 const p=wcVehicleLampPoint(c,...w.center,frame.lift,frame.pitch,frame.roll),o=wcCabinWheelOrientation(c.a,frame.pitch,frame.roll,w.tilt,w.angle);
 draw(m,p.x,p.y,p.z,o[0],white,unit,o[1],[0,0,0,0],[0,0,0,0],o[2]);
}
function wcCabinRenderBody(c,lift,pitch,roll){
 const frame=wcCabinMotionFrame(c,lift,pitch,roll);
 wcDrawCarOccupant(c);if(c===car&&window.wcV3GeoActive?.())geoDrawRiders(c,geoOwnVehicle);
 wcCabinDrawSteering(c,frame);
}
function wcCabinRenderRemote(c){
 const frame=wcCabinMotionFrame(c,0,0,0);geoDrawOccupant(c,c,0);geoDrawRiders(c,c.vehicleId);wcCabinDrawSteering(c,frame);
}
