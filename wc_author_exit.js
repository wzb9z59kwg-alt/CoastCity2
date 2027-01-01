// Visible, source-rig exit transition. Keep the actual vehicle and its
// registered identity until the measured, prevalidated exterior point is reached.
let wcAuthorExitState=null;
function wcAuthorExitStart(c,target,finish,validate){
 if(wcAuthorExitState||c!==car||!wcAuthorReady(c)||!target||![target.x,target.z].every(Number.isFinite))return false;
 const k=wcMoreSourceKey(c),fit=wcMoreVehicleFit(k),dx=target.x-c.x,dz=target.z-c.z,ca=Math.cos(c.a),sa=Math.sin(c.a),side=dx*ca-dz*sa,front=dx*sa+dz*ca;
 if(!fit||Math.abs(side)<fit.dimensions[0]*.5+.25)return false;
 wcAuthorExitState={c,key:k,source:{x:c.x,z:c.z,a:c.a},target:{x:target.x,z:target.z},deltaY:Number.isFinite(target.deltaY)?target.deltaY:0,side,front,t:0,duration:1.75,finish,validate};
 c.v=0;player.x=c.x;player.z=c.z;resetInput();return true;
}
function wcAuthorExitTick(dt){
 const e=wcAuthorExitState;if(!e)return;
 if(car!==e.c||!active()||!cars.includes(e.c)||Math.hypot(e.c.x-e.source.x,e.c.z-e.source.z)>.15||Math.abs(e.c.a-e.source.a)>.12||e.c.airborne||(e.c.damage||0)>=100){
  wcAuthorExitState=null;return;
 }
 e.t=Math.min(e.duration,e.t+Math.max(0,Math.min(.1,dt)));e.c.v=0;resetInput();
 if(e.t>=e.duration){wcAuthorExitState=null;if(!e.validate(e.target)){notice('Kein freier Platz zum Aussteigen');return;}
  player.x=e.target.x;player.z=e.target.z;player.a=e.c.a;e.c.v=0;e.c.mode='park';car=null;e.finish();
 }
}
function wcAuthorExitEase(t){t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);}
function wcAuthorExitPose(e,m,f){
 const fit=wcMoreVehicleFit(e.key),t=e.t/e.duration,side=Math.sign(e.side)||1;
 const edge=side*(fit.dimensions[0]*.5+.33),q=wcAuthorExitEase(t/.48),r=wcAuthorExitEase((t-.48)/.52);
 // While inside the source envelope preserve the validated fitted seated rig
 // and scale. Stand only outside the measured shell beside the vehicle.
 const inside=t<.48,x=inside?f.x+(edge-f.x)*q:edge+(e.side-edge)*r,z=inside?f.z+(e.front-f.z)*q:e.front;
 const y=inside?f.y-.07*Math.sin(Math.PI*q):f.y*(1-r)+(e.deltaY||0)*r,size=inside?f.size:f.size.map(a=>a+(1-a)*r);
 return {inside,x,y,z,size,phase:.48+.52*r};
}
function wcAuthorExitSkin(m,row,c){
 const e=wcAuthorExitState;if(!e||e.c!==c)return false;
 const f=wcTrafficCabinFit(e.key,m,{i:0}),p=wcAuthorExitPose(e,m,f),fitted={...f,x:p.x,y:p.y,z:p.z,size:p.size,driver:false};
 if(p.inside){return wcCabinMotionSkin(m,row,c,fitted,{time:performance.now()/1000,seated:true,driving:true,cabinFootLift:f.footLift},e.key);}
 const w=wcCabinMotionSeat(c,fitted);w[3]=c.a;w[5]=w[6]=0;
 return window.wcV3RenderCabin?.(m,row,{time:performance.now()/1000,seated:false,driving:false,exit:p.phase},w)===true;
}
