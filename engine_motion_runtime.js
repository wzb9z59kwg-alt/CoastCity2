/* Character motor, fixed-step timing and suspension primitives. */
(function(root){
"use strict";
function clamp(v,a,b){return Math.max(a,Math.min(b,v));}

function finite(v,name){if(!Number.isFinite(v))throw new TypeError(name);return v;}

function substepWalk(actor,dx,dz,move,{maxStep=.18,maxSteps=32}={}){
  if(typeof move!=="function"||!Number.isInteger(maxSteps)||maxSteps<1||!(maxStep>0)||!Number.isFinite(maxStep))throw new TypeError("walk options");
  finite(dx,"dx");finite(dz,"dz");
  const distance=Math.hypot(dx,dz),limit=maxStep*maxSteps,ratio=distance>limit?limit/distance:1;
  const n=Math.max(1,Math.ceil(distance*ratio/maxStep));
  for(let i=0;i<n;i++)move(actor,dx*ratio/n,dz*ratio/n);
  return n;
}

function createFixedClock({step=1/120,maxSteps=12}={}){
  if(!(step>0)||!Number.isFinite(step)||!Number.isInteger(maxSteps)||maxSteps<1)throw new RangeError("clock");
  let remainder=0,dropped=0;
  return {advance(dt,update){finite(dt,"dt");if(dt<0)throw new RangeError("dt");
    const cap=step*maxSteps,available=remainder+dt;
    dropped+=Math.max(0,available-cap);remainder=Math.min(cap,available);
    let count=0;while(remainder+1e-12>=step&&count<maxSteps){update(step);remainder=Math.max(0,remainder-step);count++;}
    return {count,alpha:remainder/step,dropped};
  },reset(){remainder=dropped=0;}};
}

function characterBody(position,{radius=.32,height=1.75,skin=.001}={}){
  if(!Array.isArray(position)||position.length!==3||!position.every(Number.isFinite)||![radius,height,skin].every(Number.isFinite)||radius<=0||height<=skin||skin<0)throw new RangeError("character body");
  const [x,y,z]=position;
  return {min:[x-radius,y+skin,z-radius],max:[x+radius,y+height,z+radius]};
}

function createCharacterMotor({position=[0,0,0],radius=.32,height=1.75,stepHeight=.3,maxSlopeDegrees=42,gravity=9.81,jumpSpeed=4.5,ground=()=>0,cast=()=>null}={}){
  if(![stepHeight,maxSlopeDegrees,gravity,jumpSpeed].every(Number.isFinite)||stepHeight<0||maxSlopeDegrees<0||maxSlopeDegrees>=90||gravity<=0||jumpSpeed<0)throw new RangeError("motor options");
  const bodyOpts={radius,height};characterBody(position,bodyOpts);
  let p=position.slice(),vy=0,grounded=false;
  const slope=Math.tan(maxSlopeDegrees*Math.PI/180);
  function groundAt(x,z){const h=ground(x,z);return Number.isFinite(h)?h:null;}
  function swept(pos,delta){
    const hit=cast(characterBody(pos,bodyOpts),delta);
    if(!hit)return {position:pos.map((v,i)=>v+delta[i]),hit:null};
    if(!Number.isFinite(hit.time)||hit.time<0||hit.time>1||!Array.isArray(hit.normal)||hit.normal.length!==3||!hit.normal.every(Number.isFinite))throw new TypeError("invalid contact");
    const t=Math.max(0,hit.time-1e-5);
    return {position:pos.map((v,i)=>v+delta[i]*t),hit};
  }
  function update(dt,{vx=0,vz=0,jump=false}={}){
    if(![dt,vx,vz].every(Number.isFinite)||dt<0||dt>.1)throw new RangeError("motor step");
    const support=groundAt(p[0],p[2]);
    if(vy<=0&&support!==null&&p[1]>=support-.001&&p[1]-support<=.015){p[1]=support;vy=0;grounded=true;}
    if(jump&&grounded){vy=jumpSpeed;grounded=false;}
    const dx=vx*dt,dz=vz*dt,d=Math.hypot(dx,dz),target=groundAt(p[0]+dx,p[2]+dz);
    let rise=0,allowed=true;
    if(grounded&&target!==null&&support!==null){
      rise=target-support;
      // Small discontinuities are stairs; continuous uphill surfaces obey slope limit.
      if(rise>stepHeight)allowed=false;
      const mid=groundAt(p[0]+dx*.5,p[2]+dz*.5);
      if(mid!==null&&Math.abs(mid-(support+target)/2)<.01&&rise>.01&&rise>Math.max(.02,d*slope))allowed=false;
    }
    if(allowed&&d>0){
      const start=p.slice();
      let result=swept(start,[dx,0,dz]);
      if(grounded&&(result.hit||rise>0)&&stepHeight>0){
        const lift=Math.min(stepHeight,Math.max(rise, result.hit?stepHeight:0));
        const up=swept(start,[0,lift,0]);
        if(!up.hit){
          const across=swept(up.position,[dx,0,dz]);
          const floor=groundAt(across.position[0],across.position[2]);
          if(!across.hit&&floor!==null&&floor-start[1]<=stepHeight&&floor>=start[1]-.015){
            const down=swept(across.position,[0,floor-across.position[1],0]);
            result=down;
          }
        }
      }
      p=result.position;
      if(result.hit&&!result.hit.overlap){
        const rest=[dx*(1-result.hit.time),0,dz*(1-result.hit.time)],n=result.hit.normal;
        const inward=rest.reduce((s,v,i)=>s+v*n[i],0);
        if(inward<0){const slide=rest.map((v,i)=>i===1?0:v-inward*n[i]);p=swept(p,slide).position;}
      }
    }
    const floor=groundAt(p[0],p[2]);
    if(grounded&&floor!==null&&p[1]>=floor&&p[1]-floor<=stepHeight){p[1]=floor;vy=0;}
    else {
      grounded=false;vy-=gravity*dt;
      const next=swept(p,[0,vy*dt,0]);p=next.position;
      if(next.hit){if(vy<0&&next.hit.normal[1]>.5)grounded=true;vy=0;}
      if(floor!==null&&vy<=0&&p[1]<=floor&&p[1]>=floor-stepHeight-Math.abs(gravity*dt*dt)-.001){p[1]=floor;vy=0;grounded=true;}
      // For a large fall, detect crossing the sampled terrain, not just proximity.
      else if(floor!==null&&vy<0&&p[1]<floor&&p[1]-vy*dt>=floor){p[1]=floor;vy=0;grounded=true;}
    }
    return {position:p.slice(),verticalVelocity:vy,grounded};
  }
  return {update,state(){return {position:p.slice(),verticalVelocity:vy,grounded};},teleport(next){characterBody(next,bodyOpts);p=next.slice();vy=0;grounded=false;}};
}

function createSuspension({mass=350,stiffness=26000,damping=4400,travel=.28}={}){
  if(![mass,stiffness,damping,travel].every(Number.isFinite)||mass<=0||stiffness<=0||damping<0||travel<=0)throw new RangeError("suspension");
  let compression=0,velocity=0;
  return {step(dt,target){finite(dt,"dt");finite(target,"target");if(dt<0||dt>.1)throw new RangeError("dt");
    target=clamp(target,0,travel);
    const n=Math.max(1,Math.ceil(dt/(1/240))),h=dt/n;
    for(let i=0;i<n;i++){velocity+=((target-compression)*stiffness-damping*velocity)/mass*h;compression+=velocity*h;
      if(compression<0||compression>travel){compression=clamp(compression,0,travel);velocity=0;}}
    return {compression,velocity,force:Math.max(0,stiffness*compression+damping*velocity)};
  },reset(){compression=velocity=0;}};
}

function createVehicleSuspension(options={}){
  const wheels=Array.from({length:4},()=>createSuspension(options));
  return {step(dt,targets){if(!Array.isArray(targets)||targets.length!==4||!targets.every(Number.isFinite))throw new TypeError("four targets");
    const result=wheels.map((wheel,i)=>wheel.step(dt,targets[i]));
    const [fl,fr,rl,rr]=result.map(w=>w.compression);
    return {wheels:result,heave:(fl+fr+rl+rr)/4,pitch:(fl+fr-rl-rr)/2,roll:(fl+rl-fr-rr)/2};
  },reset(){wheels.forEach(w=>w.reset());}};
}
const api={substepWalk,createFixedClock,characterBody,createCharacterMotor,createSuspension,createVehicleSuspension};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCMotion=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
