const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const src=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,a+' != '+b);
function movement(opts={}){
 const player={x:0,z:0,a:0,gait:0,walkSpeed:0},input={x:opts.x??0,y:opts.y??1,fire:false},pad={sprint:!!opts.sprint};let old=0;
 const sandbox={
  physics:null,activated:opts.active!==false,roomAt:null,clock:0,wcGeoTick(){},tickFX(){},geoRide:null,flightHeight:0,flightTarget:0,geoFlight:false,
  car:null,cars:[],player,input,wcPad:pad,wcNewCity:opts.newCity!==false,keys:new Set(),wheelOpen:false,jump:0,jv:0,aim:false,yaw:0,walkPhase:0,TAU:Math.PI*2,
  geoSwim:()=>!!opts.swim,geoClear:opts.clear||(()=>true),geoDry:()=>!opts.swim,geoLastSafe:null,
  wcPlayerImpact:()=>false,peers:new Map(),clampG:(v,a,b)=>Math.max(a,Math.min(v,b)),turn:(a,b)=>b,oldPhysics:()=>old++,
 };
 const ctx=vm.createContext(sandbox);vm.runInContext(src.physics,ctx);
 return {player,pad,sandbox,run:()=>vm.runInContext('physics(1/30)',ctx),old:()=>old};
}
let m=movement();m.run();approx(m.player.z,5.7/30);approx(m.player.walkSpeed,5.7);
m=movement({sprint:true});m.run();approx(m.player.z,9/30);approx(m.player.walkSpeed,9);
m.pad.sprint=false;const z=m.player.z;m.run();approx(m.player.z-z,5.7/30);approx(m.player.walkSpeed,5.7);
m=movement({sprint:true,swim:true});m.run();approx(m.player.z,2.8/30);approx(m.player.walkSpeed,2.8);
m=movement({sprint:true,newCity:false});m.run();approx(m.player.z,5.7/30);approx(m.player.walkSpeed,5.7);
m=movement({sprint:true,active:false});m.run();assert.equal(m.old(),1);assert.equal(m.player.z,0);
// A 0.06 m obstacle could be skipped by an unsplit 0.30 m sprint step.
m=movement({sprint:true,clear:(x,z)=>z<.12||z>.18});m.run();assert.ok(m.player.z<.12);assert.ok(m.player.walkSpeed<9);
m=movement({sprint:true,x:-1,y:1,clear:(x,z)=>z<.12||z>.18});m.run();assert.ok(m.player.x>.12);assert.ok(m.player.z<.12,'diagonal sweep must slide rather than cross');
m=movement({sprint:true,clear:(x,z)=>z<.17});m.run();assert.ok(m.player.z<.17,'unloaded tile seam');

function climbing(newCity){
 const buttons=()=>Array.from({length:16},()=>({pressed:false,value:0}));
 const pad={index:0,id:'V4',connected:true,mapping:'standard',axes:[0,0,0,0],buttons:buttons()};
 const notices=[],looks=[],input={x:0,y:0,fire:false},keys=new Set(),touch=new Map();
 const sandbox={
  document:{hidden:false,hasFocus:()=>true,addEventListener(){}},window:{addEventListener(){},wcGeoClimbUnavailable:()=>newCity},
  navigator:{getGamepads:()=>[pad]},input,keys,touch,active:()=>true,scene:'play',phoneOpen:false,car:null,aim:false,weapon:0,
  roomAt:null,race:null,jump:0,jv:0,clock:0,wheelOpen:false,performance:{now:()=>0},resetInput(){},restoreMovement(){input.x=input.y=0},
  player:{x:2.7,z:0},blocks:[{x:0,z:0,w:4,d:4,h:3,a:0}],clearWalk:()=>true,clamp:(v,a,b)=>Math.max(a,Math.min(v,b)),
  lookMove:(x,y)=>looks.push([x,y]),notice:m=>notices.push(m),
 };
 const ctx=vm.createContext(sandbox);vm.runInContext(src.pad,ctx);
 const tick=()=>vm.runInContext('wcPadTick(.016)',ctx);tick(); // neutral re-arm
 pad.axes=[0,0,.7,0];pad.buttons[5]={pressed:true,value:1};tick();
 const wall=()=>vm.runInContext('wcPad.wall',ctx);
 if(newCity){
  assert.equal(wall(),null);assert.ok(looks.at(-1)[0]>0);assert.equal(notices.length,1);
  tick();assert.equal(notices.length,1);pad.buttons[5]={pressed:false,value:0};tick();
  pad.buttons[5]={pressed:true,value:1};tick();assert.equal(notices.length,1);assert.equal(wall(),null);assert.ok(looks.length>=4);
 }else{
  assert.ok(wall());assert.equal(looks.length,0);assert.equal(notices.length,0);
  pad.buttons[5]={pressed:false,value:0};tick();assert.equal(wall(),null);assert.ok(looks.at(-1)[0]>0);
 }
}
climbing(true);climbing(false);
console.log('Actual New City geo physics and V4 controller: normal 5.7 m/s, sprint 9 m/s, released sprint 5.7, swim 2.8, swept obstacle/diagonal/unloaded seam, no ghost wall latch or camera suppression; legacy unchanged.');
