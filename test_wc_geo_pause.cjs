const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const code=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
function make(opts={}){
 const events={},calls={checkpoint:0,reset:0,leave:0,exit:0,nav:0,audioPause:0,audioPlay:0,pad:0,audio:0,world:0,physics:0,render:0,raf:0,stopped:0},messages=[],buttons=[];
 const element=id=>({id,style:{display:id==='hud'?'block':'none'},hidden:false,disabled:false,addEventListener:(type,fn,capture)=>{events[id+':'+type]=fn;},querySelector:()=>({})});
 const nodes=new Map(),$g=id=>{if(!nodes.has(id))nodes.set(id,element(id));return nodes.get(id)};
 const soloButton={style:{display:''},disabled:false},continueButton={style:{display:''},hidden:false,disabled:false};
 const car=opts.foot?null:{x:512,z:44,a:1.2,v:8.7,mode:'player',damage:17};
 const player={x:503,z:49,a:.5,gait:.2},roomAt=opts.room?{door:{x:500,z:50}}:null,place={obj:{door:{x:6,z:7}},original:{x:1,z:2}};
 const menu={style:{display:'none'}},audio={paused:!!opts.silent,pause(){calls.audioPause++;this.paused=true;},play(){calls.audioPlay++;this.paused=false;return Promise.resolve();}};
 const sandbox={wcNewCity:opts.newCity!==false,activated:opts.active!==false,scene:'play',net:opts.net||null,geoRide:null,geoPlaces:[place],geoFlight:false,flightHeight:0,flightTarget:0,
  roomAt,car,player,releaseStarted:true,yaw:1.4,pitch:.42,gameLookYaw:.7,gameLookPitch:.51,clock:110,way:{x:200,z:210},
  mapOpen:false,phoneOpen:false,menu,soloButton,station:opts.silent?0:1,audio,flyBtn:element('fly'),adminBtn:element('admin'),miniToggle:element('mini'),
  wcGeoSaveController:{button:continueButton,checkpoint(){assert.equal(sandbox.scene,'play');calls.checkpoint++;},refresh(){}},
  document:{hidden:false,createElement:()=>{const b=element('new'+buttons.length);buttons.push(b);return b;}},
  window:{ccBootFail:m=>{throw Error(m)}},actions:{insertBefore(){}},$g,$:$g,stat:t=>messages.push(t),
  resetInput:()=>calls.reset++,closeWheel:()=>{},unlock:()=>{},closeMap:()=>{sandbox.mapOpen=false;},closePhone:()=>{sandbox.phoneOpen=false;},
  leave:()=>calls.leave++,exit:()=>{calls.exit++;sandbox.roomAt=null;},wcGeoNavClear:()=>calls.nav++,
  requestAnimationFrame:()=>calls.raf++,cc50ContextLost:false,mouseLocked:()=>false,mouseAllowed:()=>true,vehicleEntry:null,
  last:1000,acc:.09,ht:.4,soundEnabled:true,soundRetryFrame:0,soundFailed:false,wcPadTick:()=>calls.pad++,tickSound:()=>calls.audio++,
  cc85Smooth:()=>calls.world++,cc90Tick:()=>calls.world++,cc91Tick:()=>calls.world++,cc48Sidewalks:()=>calls.world++,wcRefCarFrame:()=>calls.world++,wcCrashTick:()=>calls.world++,cc93Tick:()=>calls.world++,dotUpdate:()=>calls.world++,ivMetroTick:()=>calls.world++,gamePolishFrame:()=>calls.world++,
  active:()=>sandbox.scene==='play',mpDead:false,physics:()=>{calls.physics++;sandbox.clock+=1/30},releaseTick:()=>calls.world++,hud:()=>{},syncCrosshair:()=>{},
  frames:0,ft:0,fps:60,quality:2,scale:1,ivTrip:null,render:()=>calls.render++,ivFinishFrame:()=>{},ivLensStep:()=>{},phTick:()=>{},
 };
 const ctx=vm.createContext(sandbox);vm.runInContext(code.module+'\n'+code.returnMenu+'\n'+code.listener+'\n'+code.frame,ctx);
 const event=()=>({stopImmediatePropagation:()=>calls.stopped++});
 return {sandbox,calls,messages,buttons,events,soloButton,continueButton,car,player,roomAt,place,menu,audio,
  pause:()=>events['pause:click'](event()),resume:()=>buttons[0].onclick(),title:()=>buttons[1].onclick(),
  padResume:()=>events['start:click'](event()),frame:now=>vm.runInContext('frame('+now+')',ctx)};
}
const e=make();assert.equal(e.buttons.length,2);assert.equal(e.buttons[0].hidden,true);
const vehicle=e.car,person=e.sandbox.player,route=e.sandbox.way,pose=[e.sandbox.yaw,e.sandbox.pitch,e.sandbox.gameLookYaw,e.sandbox.gameLookPitch];
e.pause();assert.equal(e.sandbox.scene,'pause');assert.equal(e.sandbox.activated,true);assert.equal(e.calls.checkpoint,1);assert.equal(e.calls.leave,0);
assert.equal(e.sandbox.car,vehicle);assert.equal(e.sandbox.player,person);assert.equal(e.sandbox.way,route);
assert.equal(e.soloButton.disabled,true);assert.equal(e.continueButton.style.display,'none');assert.equal(e.buttons[0].hidden,false);assert.equal(e.buttons[1].hidden,false);
assert.equal(e.menu.style.display,'flex');assert.equal(e.calls.audioPause,1);
for(let i=1;i<=100;i++)e.frame(1000+i*16);
assert.equal(e.calls.world,0);assert.equal(e.calls.physics,0);assert.equal(e.calls.render,0);assert.equal(e.calls.pad,100);assert.ok(e.calls.audio>0);assert.equal(e.sandbox.last,2600);assert.equal(e.sandbox.acc,0);assert.equal(e.sandbox.ht,0);assert.equal(e.sandbox.clock,110);
assert.equal(vehicle.v,8.7);assert.equal(vehicle.damage,17);assert.deepEqual([e.sandbox.yaw,e.sandbox.pitch,e.sandbox.gameLookYaw,e.sandbox.gameLookPitch],pose);
e.resume();assert.equal(e.sandbox.scene,'play');assert.equal(e.sandbox.car,vehicle);assert.equal(e.sandbox.way,route);assert.equal(e.calls.leave,0);assert.equal(e.calls.audioPlay,1);
assert.equal(e.soloButton.disabled,false);assert.equal(e.continueButton.style.display,'');assert.equal(e.buttons[0].hidden,true);assert.equal(e.menu.style.display,'none');
e.frame(2640);assert.ok(e.calls.world>0);assert.ok(e.calls.physics>0);assert.ok(e.calls.render>0);
e.pause();e.padResume();assert.equal(e.sandbox.scene,'play');assert.equal(e.sandbox.car,vehicle);assert.deepEqual([e.sandbox.yaw,e.sandbox.pitch,e.sandbox.gameLookYaw,e.sandbox.gameLookPitch],pose);
e.pause();e.title();assert.equal(e.sandbox.scene,'pause');assert.equal(e.sandbox.car,vehicle);assert.equal(e.calls.leave,0);assert.ok(e.buttons[1].textContent.includes('BESTÄTIGEN'));
e.title();assert.equal(e.sandbox.scene,'menu');assert.equal(e.sandbox.activated,false);assert.equal(e.sandbox.car,null);assert.equal(vehicle.mode,'park');assert.equal(vehicle.v,0);assert.equal(e.calls.leave,1);assert.equal(e.calls.nav,1);assert.equal(e.sandbox.releaseStarted,false);assert.equal(e.buttons[0].hidden,true);
const room=make({foot:true,room:true,silent:true});const activeRoom=room.sandbox.roomAt;
room.pause();assert.equal(room.sandbox.roomAt,activeRoom);assert.equal(room.calls.exit,0);room.resume();assert.equal(room.sandbox.roomAt,activeRoom);assert.equal(room.calls.audioPlay,0);
room.pause();room.title();room.title();assert.equal(room.calls.exit,1);assert.equal(room.sandbox.roomAt,null);assert.equal(room.place.obj.door,room.place.original);
const classic=make({newCity:false,active:false});classic.pause();assert.equal(classic.calls.stopped,0);assert.equal(classic.calls.leave,0);assert.equal(classic.buttons.length,0);
const miami=make({newCity:false});miami.pause();assert.equal(miami.sandbox.scene,'menu');assert.equal(miami.sandbox.activated,false);assert.equal(miami.calls.leave,1);assert.equal(miami.buttons.length,0);
const online=make({net:'online'});online.pause();assert.equal(online.sandbox.scene,'menu');assert.equal(online.calls.leave,1);
console.log('Actual New City pause action + frame: session/car/camera/route/room retained; no world/physics/render ticks during pause; controller resume, explicit confirmed title exit, audio and legacy modes passed.');
