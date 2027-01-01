// Cabin presentation uses the exact shell translation and rotation. No driving or seating physics.
const wcCabinMotionFrames=new WeakMap(),wcCabinWheelMeshes=new Map(),wcCabinBadSeats=new WeakSet();
function wcCabinMotionFrame(c,lift=0,pitch=0,roll=0){const f={lift,pitch,roll};wcCabinMotionFrames.set(c,f);return f;}
function wcCabinMotionAt(c){return wcCabinMotionFrames.get(c)||{lift:c.airY||0,pitch:c.airPitch||0,roll:c.airRoll||0};}
function wcCabinMotionSeat(c,f){const a=wcCabinMotionAt(c),p=wcVehicleLampPoint(c,f.x,f.y,f.z,a.lift,a.pitch,a.roll);return [p.x,p.y,p.z,c.a,f.size,a.pitch,a.roll];}
function wcCabinSteeringState(c,key){
 const sport=key==='sport'||key==='hyper',h=sport?.76:key==='suv'||key==='van'?1.15:key==='luxury'?.97:.86;
 const fit=wcMoreVehicleFit(key),center=wcMoreBodyFitPoint(key,sport?.30:.40,h,sport?.30:.34);
 const radius=(sport?.15:.17)*Math.min(fit?.body[0]||1,fit?.body[1]||1),tilt=-.23;
 const raw=window.coastCity63?.wheel(c)?.steer??-(c.steer||0),angle=-Math.max(-.5,Math.min(.5,raw))*1.45;
 const ring=(t)=>[center[0]+radius*Math.cos(t),center[1]+radius*Math.sin(t)*Math.cos(tilt),center[2]+radius*Math.sin(t)*Math.sin(tilt)];
 return {center,radius,tilt,angle,palms:[ring(angle),ring(angle+Math.PI)]};
}
function wcCabinSteeringPose(m,f,w){
 const scale=f.size.map(v=>v*m.scale),origin=[f.x,f.y,f.z];
 return w.palms.map(p=>p.map((v,k)=>(v-origin[k])/scale[k]));
}
function wcCabinMotionSkin(m,row,c,f,state,key){
 if(!m||!m.wcHumanV3)return false;
 const sourceFloor=wcMoreTinyCabinBank[key]?.floor;
 if(Number.isFinite(sourceFloor)){
  const floor=wcMoreBodyFitPoint(key,0,sourceFloor*.001,0)[1];
  state.cabinFloor=(floor+.012-f.y)/(f.size[1]*m.scale);
 }
 if(f.driver)state.cabinSteering=wcCabinSteeringPose(m,f,wcCabinSteeringState(c,key));
 try{WCHumanV3.render(m,row,state,wcCabinMotionSeat(c,f));return true;}finally{bound=null;}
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
function wcCabinDrawSteering(c,frame){
 if(['tank','flyer'].includes(c.geoOwned)||!wcTrafficCabinView(c).visible||wcTrafficCabinView(c).d>34)return;
 const key=wcTrafficCabinKey(c),w=wcCabinSteeringState(c,key);let m=wcCabinWheelMeshes.get(key);
 if(!m){const b=new Mesh(),dark=[.075,.078,.081],r=w.radius,t=.018;
  for(let i=0;i<24;i++){const a=i*Math.PI/12,e=(i+1)*Math.PI/12,P=(x,y,z)=>[x*Math.cos(z),x*Math.sin(z),y];const A=P(r,0,a),B=P(r,0,e),C=P(r-t,0,e),D=P(r-t,0,a);b.quad(A,B,C,D,dark);b.quad(D,C,B,A,dark);}
  b.box(0,0,0,r*1.6,.035,.025,dark);b.box(0,-r*.42,0,.035,r*.84,.025,dark);b.ell(0,0,0,r*.37,r*.29,.028,[.10,.10,.11],8,5);m=b.upload();wcCabinWheelMeshes.set(key,m);bound=null;
 }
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
