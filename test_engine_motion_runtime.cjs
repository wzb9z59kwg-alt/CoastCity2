"use strict";
const assert=require("node:assert/strict");
const {substepWalk,createFixedClock,characterBody,createCharacterMotor,createVehicleSuspension}=require("./engine_motion_runtime.js");
function clamp(v,a,b){return Math.max(a,Math.min(b,v));}
function runTests(assert){
  let count=0;const check=(v,m)=>{assert(v,m);count++;},near=(a,b,t=.00001)=>Math.abs(a-b)<t;
  let p={x:0,z:0},calls=0;const move=(a,x,z)=>{a.x+=x;a.z+=z;calls++;};
  check(substepWalk(p,1.2,0,move)===7&&near(p.x,1.2),"split displacement");
  check(substepWalk(p,0,0,move)===1,"preserve idle call");
  p={x:0,z:0};substepWalk(p,100,0,move);check(near(p.x,5.76),"cap pathological movement");
  p={x:0,z:0};substepWalk(p,1,0,(a,x,z)=>{if(a.x+x<.5)a.x+=x;});check(p.x<.5&&p.x>.2,"thin obstacle via legacy callback");
  let total=0;const clock=createFixedClock();for(let i=0;i<60;i++)clock.advance(1/60,dt=>total+=dt);check(near(total,1),"fixed clock deterministic");check(clock.advance(2,()=>{}).dropped>1.8,"clock backlog bound");
  const body=characterBody([1,2,3]);check(near(body.min[0],.68)&&near(body.max[1],3.75),"3D character envelope");
  let m=createCharacterMotor();check(m.update(.016).grounded,"floor support");
  const first=m.update(.016,{jump:true});check(!first.grounded&&first.position[1]>0,"jump");
  for(let i=0;i<180;i++)m.update(1/120);check(m.state().grounded&&near(m.state().position[1],0),"land");
  m=createCharacterMotor({position:[0,5,0]});for(let i=0;i<180;i++)m.update(1/120);check(m.state().grounded&&near(m.state().position[1],0),"fall and ground crossing");
  m=createCharacterMotor({ground:x=>x>=.5?.2:0});for(let i=0;i<20;i++)m.update(.05,{vx:1});check(m.state().position[0]>.8&&near(m.state().position[1],.2),"small stair");
  m=createCharacterMotor({ground:x=>x>=.5?.8:0});for(let i=0;i<20;i++)m.update(.05,{vx:1});check(m.state().position[0]<.5&&near(m.state().position[1],0),"reject tall step");
  m=createCharacterMotor({ground:x=>x*.3});for(let i=0;i<20;i++)m.update(.05,{vx:1});check(m.state().position[0]>.9&&near(m.state().position[1],.3),"gentle ramp");
  m=createCharacterMotor({ground:x=>x*2});for(let i=0;i<20;i++)m.update(.05,{vx:1});check(near(m.state().position[0],0),"steep ramp");
  m=createCharacterMotor({ground:x=>x<.5?0:-2});for(let i=0;i<20;i++)m.update(.05,{vx:1});check(m.state().position[1]<0,"walk off ledge");
  m=createCharacterMotor({cast:(b,d)=>d[0]>0&&b.max[0]+d[0]>1?{time:clamp((1-b.max[0])/d[0],0,1),normal:[-1,0,0]}:null});
  for(let i=0;i<20;i++)m.update(.05,{vx:2,vz:1});check(m.state().position[0]<.681&&m.state().position[2]>.5,"wall slide");
  const suspension=createVehicleSuspension();let s;for(let i=0;i<240;i++)s=suspension.step(1/120,[.15,.15,.15,.15]);check(near(s.heave,.15,.001)&&near(s.roll,0)&&near(s.pitch,0),"four wheel settlement");
  for(let i=0;i<240;i++)s=suspension.step(1/120,[.24,.05,.24,.05]);check(s.roll>.15&&near(s.pitch,0),"asymmetric compression");
  for(let i=0;i<240;i++)s=suspension.step(1/120,[1,1,1,1]);check(s.wheels.every(w=>w.compression<=.28&&w.force>=0),"travel clamp");
  suspension.reset();s=suspension.step(0,[0,0,0,0]);check(near(s.heave,0),"reset");
  return count;
}
console.log(runTests((ok,msg)=>assert.ok(ok,msg))+" motion checks passed");
