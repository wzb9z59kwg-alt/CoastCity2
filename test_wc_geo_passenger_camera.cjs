const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const src=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`),buttons=()=>Array.from({length:16},()=>({pressed:false,value:0}));
function game(localWorld=false){
 const player={x:0,z:0,a:0,walkSpeed:0},driver={car:true,vehicleId:'car-1',x:10,z:20,a:.4,v:4,alt:0},peers=new Map([['driver',driver]]),input={x:0,y:0,fire:false},pad={index:0,id:'V4',connected:true,mapping:'standard',axes:[0,0,0,0],buttons:buttons()};
 let resets=0,notices=[];const clamp=(v,a,b)=>Math.max(a,Math.min(v,b));
 const sb={window:{addEventListener(){}},document:{hidden:false,hasFocus:()=>true,addEventListener(){}},navigator:{getGamepads:()=>[pad]},
  player,peers,input,wcNewCity:localWorld,wcLocalWorld:localWorld,activated:true,roomAt:null,car:null,clock:0,jump:0,jv:0,aim:false,yaw:0,pitch:.28,gameLookYaw:0,gameLookPitch:.3,gameLookAt:0,dot3D:false,flightHeight:0,geoStuntHeight:0,
  camera:null,physics:null,scene:'play',phoneOpen:false,race:null,wheelOpen:false,keys:new Set(),touch:new Map(),weapon:0,blocks:[],performance:{now:()=>1000},
  active:()=>sb.scene==='play'&&!sb.phoneOpen,clamp,clampG:clamp,$:()=>({value:100}),dotCancelLook(){},heightAt:()=>0,geoSwim:()=>false,
  coord:(x,z)=>[x,z],carLightPoint:(p,x,z)=>({x:p.x+x,z:p.z+z}),geoDry:()=>true,geoShore:()=>({x:0,z:0,a:0}),
  resetInput(){resets++;input.x=input.y=0;},closeWheel(){sb.wheelOpen=false;},restoreMovement(){input.x=input.y=0},
  notice:m=>notices.push(m),oldCamera:()=>({legacy:true}),wcGeoTick(){},tickFX(){},oldPhysics(){},PI:Math.PI,TAU:Math.PI*2,walkPhase:0,
  geoClear:()=>true,geoLastSafe:null,turn:(a,b)=>b,wcPlayerImpact:()=>false
 };
 const ctx=vm.createContext(sb);vm.runInContext(src.cabin+'\n'+src.seat+'\n'+src.look+'\n'+src.camera+'\n'+src.pad+'\n'+src.physics,ctx);
 const ev=s=>vm.runInContext(s,ctx),accept=row=>{sb.row=row;ev('geoAcceptSeat(row)')},tick=()=>ev('wcPadTick(.016)'),physics=()=>ev('physics(1/30)'),cam=()=>ev('camera()');
 const direction=()=>{const c=cam();return Math.atan2(c.t[0]-c.e[0],c.t[2]-c.e[2]);};
 const seat={seat:'passenger',seatIndex:1,vehicleId:driver.vehicleId,lon:driver.x,lat:driver.z,heading:driver.a*180/Math.PI};
 return {sb,driver,peers,pad,seat,ev,accept,tick,physics,cam,direction,resets:()=>resets,notices};
}
const g=game();g.accept(g.seat);assert.equal(g.resets(),1);g.physics();near(g.direction(),g.driver.a);const firstPos={...g.sb.player};g.ev('lookMove(100,50)');g.physics();
if(src.baseline){near(g.direction(),g.driver.a);g.accept({...g.seat,lon:12});assert.equal(g.resets(),2);assert.equal(g.sb.player.x,12);console.log('BASELINE reproduced: passenger look ignored and repeated seat snapshot resets/snap-centres player.');process.exit(0);}
near(g.direction(),g.driver.a-.35);const y=g.cam().e[1];assert.ok(y>3);g.accept({...g.seat,lon:12});assert.equal(g.resets(),1);near(g.sb.player.x,firstPos.x);near(g.direction(),g.driver.a-.35);
// Actual V4 camera stick feeds lookMove; held axis keeps functioning through polling.
g.tick();g.pad.axes=[0,0,.8,-.4];g.tick();const look=g.direction();assert.ok(look<g.driver.a-.35);g.accept(g.seat);g.tick();assert.ok(g.direction()<look);assert.equal(g.resets(),1);
// Driver heading changes keep passenger offset, independent of generic car look reset.
const offset=g.direction()-g.driver.a;g.driver.a=1;g.sb.gameLookYaw=0;g.sb.gameLookPitch=.3;g.physics();near(g.direction(),g.driver.a+offset);
// Transient missing driver row uses latest server location without resetting control.
g.peers.clear();g.accept({...g.seat,lon:40,lat:80});near(g.sb.player.x,40);assert.equal(g.resets(),1);assert.ok(Number.isFinite(g.cam().e[0]));g.peers.set('driver',g.driver);
// A different seat resets view once, later duplicate packets do not.
g.accept({...g.seat,seatIndex:2});assert.equal(g.resets(),2);near(g.direction(),g.driver.a);g.accept({...g.seat,seatIndex:2});assert.equal(g.resets(),2);
g.accept({seat:'foot'});assert.equal(g.resets(),3);assert.equal(g.ev('geoRide'),null);g.sb.yaw=0;g.ev('lookMove(100,0)');near(g.sb.yaw,-.35);
// Existing driver look still uses gameLookYaw, and Classic/non-New City unchanged.
g.sb.car={x:0,z:0,a:.3};g.ev('lookMove(100,0)');near(g.sb.gameLookYaw,-.35);const disabledLocal=game(true);disabledLocal.accept(disabledLocal.seat);disabledLocal.physics();disabledLocal.ev('lookMove(100,50)');disabledLocal.physics();near(disabledLocal.direction(),disabledLocal.driver.a);disabledLocal.accept(disabledLocal.seat);assert.equal(disabledLocal.resets(),2);
console.log('Actual geographic online passenger snapshot/camera: mouse/touch entry, V4 held look across seat polls, relative turn, missing driver, seat change/reset/drop, normal driver and local-world guards preserved.');
