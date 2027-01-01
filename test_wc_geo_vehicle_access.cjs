const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const A=require('./wc_geo_vehicle_access.js');
const car=(x=0,z=0,a=0,w=2.1,d=4.3)=>({x,z,a,w,d,v:0,damage:0,mode:'park'});
const target=car(),person={x:-3,z:0,a:0};
const env=(vehicles=[target],clear=()=>true,height=()=>0,hull=null)=>({vehicles,clear,height,hull});
assert.equal(A.find(person,env()),target);assert.ok(A.approach(target,person,env()));
const wall=x=>x<-2.4||x>-2.0;
assert.equal(A.find(person,env([target],wall)),undefined,'solid wall between player and doors');
assert.equal(A.find(person,env([target],()=>true,x=>x<-2.2?0:3)),undefined,'vertical discontinuity');
assert.equal(A.find(person,env([car(0,0,0,2.1,4.3)],()=>false)),undefined,'wet/unloaded');
const moving={...target,v:3};assert.equal(A.find(person,env([moving])),undefined);
const wreck={...target,damage:100};assert.equal(A.find(person,env([wreck])),undefined);
const traffic={...target,geoTraffic:true,mode:'traffic'};assert.equal(A.find(person,env([traffic])),traffic,'stopped traffic now reachable');
assert.equal(A.find(person,env([{...traffic,v:1}])),undefined,'moving traffic remains rejected');
const occupied={...target,mode:'remote',v:0};assert.equal(A.find(person,env([occupied])),undefined,'remote-owned car never stolen');
const other=car(-2.1,0);assert.equal(A.exit(target,env([target,other])).x,2.1,'adjacent parked car blocks left exit');
assert.equal(A.exit(target,env([target,other,car(2.1,0)])),null,'no valid side, remain in vehicle');
assert.equal(A.exit(target,env([target],x=>x> -1.5)).x,2.1,'body clearance near wall');
const wide=car(0,0,Math.PI/2,3,6),rotated=A.exit(wide,env([wide,car(0,2.1,Math.PI/2,3,6)]));assert.ok(rotated.z< -1.9);assert.equal(A.overlap(rotated,wide),false);
// Bumper approach requires an exterior route around the true car. No step cuts through the collider.
const bumper={x:0,z:2.8},route=A.approach(target,bumper,env());assert(route&&route.path.length>=2);let last=bumper;for(const q of route.path){assert(A.move(last,q,target,env()));last=q;}
// Actual source hull controls the available gap, not the old generic width.
const hull=c=>[[-1.45,-2.5],[1.45,-2.5],[1.45,2.5],[-1.45,2.5]].map(([x,z])=>[c.x+x,c.z+z]);const sourceEnv=env([target],()=>true,()=>0,hull);assert(A.overlap({x:1.55,z:0},target,sourceEnv));assert(A.approach(target,{x:2.7,z:0},sourceEnv).x>1.8);assert(A.exit(target,sourceEnv).x<=-1.8);
// At the old .35-m pedestrian contact boundary, a step away is allowed rather than trapped.
assert(A.move({x:1.39,z:0},{x:1.48,z:0},target,env()));assert(!A.move({x:1.39,z:0},{x:1.30,z:0},target,env()));
if(process.argv[2]){
 const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 function game(cars,player,opts={}){
  const messages=[],calls={old:0,reset:0,enter:0,board:0,leave:0};
  const sandbox={cars,player:{...player},car:opts.driver||null,wcNewCity:opts.newCity!==false,activated:opts.active!==false,roomAt:null,performance:{now:()=>1},clock:0,keys:new Set(),input:{x:0,y:0},
   geoSeatBusy:false,geoRide:null,flightHeight:0,geoFlight:false,yaw:0,oldActionGeo:()=>calls.old++,active:()=>true,
   D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),geoDry:opts.clear||(()=>true),need:(x,z)=>opts.loaded===false?null:{},
   heightAt:opts.height||(()=>0),notice:t=>messages.push(t),geoLeaveSeat:()=>calls.leave++,geoNearby:()=>opts.place||null,release:()=>{},
   enter:()=>calls.enter++,geoNearbyDriver:()=>opts.peer||null,geoBoard:()=>calls.board++,resetInput:()=>calls.reset++};
  const ctx=vm.createContext(sandbox);vm.runInContext('let action;\n'+d.module+'\n'+d.find+'\n'+d.action,ctx);
  return {sandbox,messages,calls,act:()=>vm.runInContext('action()',ctx),find:()=>vm.runInContext('geoFindCar()',ctx),tick:()=>vm.runInContext('wcGeoEntryTick(.05)',ctx),finish:()=>{for(let i=0;i<200&&!sandbox.car;i++)vm.runInContext('wcGeoEntryTick(.05)',ctx);}};
 }
 const through=game([target],person,{clear:wall});assert.equal(through.find(),undefined);through.act();assert.equal(through.sandbox.car,null);assert.equal(through.calls.reset,0);
 const normal=game([target],person,{place:{obj:{},door:{x:-3,z:0}}});assert.equal(normal.find(),target);normal.act();assert.equal(normal.calls.enter,0,'car takes priority over nearby building');assert.equal(normal.sandbox.car,null,'walk to door, no teleport');const x=normal.sandbox.player.x;normal.tick();assert(normal.sandbox.player.x>x&&normal.sandbox.player.x-x<.15);normal.finish();assert.equal(normal.sandbox.car,target);assert.equal(target.mode,'player');target.mode='park';
 const bumperGame=game([car()],bumper);bumperGame.act();bumperGame.finish();assert(bumperGame.sandbox.car,'real action routes around bumper');
 const peerGame=game([car()],person,{peer:{x:-2.8,z:0}});peerGame.act();assert.equal(peerGame.calls.board,1,'nearer remote driver retained for passenger boarding');
 const trafficGame=game([{...traffic}],person);trafficGame.act();trafficGame.finish();assert(trafficGame.sandbox.car,'stopped traffic actual entry');
 const cancelled=game([car()],person);cancelled.act();cancelled.tick();cancelled.act();assert(!cancelled.sandbox.car&&cancelled.sandbox.cars[0].mode==='park');
 const blockedExit=game([target,other],{x:0,z:0,a:0},{driver:target});blockedExit.act();assert.equal(blockedExit.sandbox.car,null);assert.equal(blockedExit.sandbox.player.x,2.1);
 const both=game([target,other,car(2.1,0)],{x:0,z:0,a:0},{driver:target});both.act();assert.equal(both.sandbox.car,target);assert.ok(both.messages.at(-1).includes('Kein freier Platz'));
 const water=game([target],{x:0,z:0,a:0},{driver:target,clear:()=>false});water.act();assert.equal(water.sandbox.car,target);
 const unloaded=game([target],person,{loaded:false});unloaded.act();assert.equal(unloaded.sandbox.car,null);
 const go=game([moving],person);go.act();assert.equal(go.sandbox.car,null);
 const legacy=game([target],person,{newCity:false,clear:wall});legacy.act();assert.equal(legacy.sandbox.car,target,'Miami legacy behavior untouched');target.mode='park';
 const classic=game([target],person,{active:false});classic.act();assert.equal(classic.calls.old,1);
 const passenger=game([target],person);passenger.sandbox.geoRide={seatIndex:1};passenger.act();assert.equal(passenger.calls.leave,1);
 console.log('PASS actual emitted New City action: building priority, bounded walk, bumper, stopped traffic, peer seat context, cancel, safe exit, legacy mode.');
}
console.log('PASS source-hull route, touching escape, stopped traffic, blocked geometry unit tests.');
