const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const A=require('./wc_geo_vehicle_access.js');
const car=(x=0,z=0,a=0,w=2.1,d=4.3)=>({x,z,a,w,d,v:0,damage:0,mode:'park'});
const target=car(),person={x:-3,z:0,a:0};
const env=(vehicles=[target],clear=()=>true,height=()=>0)=>({vehicles,clear,height});
assert.equal(A.find(person,env()),target);assert.ok(A.approach(target,person,env()));
const wall=x=>x<-2.4||x>-2.0;
assert.equal(A.find(person,env([target],wall)),undefined,'solid wall between player and doors');
assert.equal(A.find(person,env([target],x=>x<-2.4||x>-2.0,x=>0)),undefined,'missing dry strip blocks the entire path');
assert.equal(A.find(person,env([target],()=>true,x=>x<-2.2?0:3)),undefined,'vertical discontinuity');
const moving={...target,v:3};assert.equal(A.find(person,env([moving])),undefined);
const wreck={...target,damage:100};assert.equal(A.find(person,env([wreck])),undefined);
const traffic={...target,geoTraffic:true,mode:'traffic'};assert.equal(A.find(person,env([traffic])),undefined);
const parked={...target,geoTraffic:true,mode:'park',v:0};assert.equal(A.find(person,env([parked])),parked);
const other=car(-2.1,0);assert.equal(A.exit(target,env([target,other])).x,2.1,'adjacent parked car blocks left exit');
assert.equal(A.exit(target,env([target,other,car(2.1,0)])),null,'no valid side, remain in vehicle');
assert.equal(A.exit(target,env([target],x=>x> -1.5)).x,2.1,'body clearance near wall');
assert.equal(A.exit(target,env([target],()=>false)),null,'unloaded or wet');
const wide=car(0,0,Math.PI/2,3,6),rotated=A.exit(wide,env([wide,car(0,2.1,Math.PI/2,3,6)]));
assert.ok(rotated.z< -1.9);assert.equal(A.overlap(rotated,wide),false);
const nearBlocked=car(0,0),farReachable=car(-5,3);
assert.equal(A.find(person,env([nearBlocked,farReachable],wall)),farReachable,'use next reachable car');

if(process.argv[2]){
 const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 function game(cars,player,opts={}){
  const messages=[],calls={old:0,reset:0,enter:0,board:0,leave:0};
  const sandbox={cars,player:{...player},car:opts.driver||null,wcNewCity:opts.newCity!==false,activated:opts.active!==false,roomAt:null,
   geoSeatBusy:false,geoRide:null,flightHeight:0,geoFlight:false,yaw:0,oldActionGeo:()=>calls.old++,active:()=>true,
   D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),geoDry:opts.clear||(()=>true),need:(x,z)=>opts.loaded===false?null:{},
   heightAt:opts.height||(()=>0),notice:t=>messages.push(t),geoLeaveSeat:()=>calls.leave++,geoNearby:()=>null,
   enter:()=>calls.enter++,geoNearbyDriver:()=>null,geoBoard:()=>calls.board++,resetInput:()=>calls.reset++};
  const ctx=vm.createContext(sandbox);vm.runInContext('let action;\n'+d.module+'\n'+d.find+'\n'+d.action,ctx);
  return {sandbox,messages,calls,act:()=>vm.runInContext('action()',ctx),find:()=>vm.runInContext('geoFindCar()',ctx)};
 }
 const through=game([target],person,{clear:wall});assert.equal(through.find(),undefined);through.act();assert.equal(through.sandbox.car,null);assert.equal(through.calls.reset,0);
 const normal=game([target],person);assert.equal(normal.find(),target);normal.act();assert.equal(normal.sandbox.car,target);assert.equal(normal.calls.reset,1);assert.equal(target.mode,'player');target.mode='park';
 const blockedExit=game([target,other],{x:0,z:0,a:0},{driver:target});blockedExit.act();
 assert.equal(blockedExit.sandbox.car,null);assert.equal(blockedExit.sandbox.player.x,2.1);assert.equal(A.overlap(blockedExit.sandbox.player,other),false);
 const both=game([target,other,car(2.1,0)],{x:0,z:0,a:0},{driver:target});both.act();assert.equal(both.sandbox.car,target);assert.equal(both.calls.reset,0);assert.ok(both.messages.at(-1).includes('Kein freier Platz'));
 const water=game([target],{x:0,z:0,a:0},{driver:target,clear:()=>false});water.act();assert.equal(water.sandbox.car,target);
 const unloaded=game([target],person,{loaded:false});unloaded.act();assert.equal(unloaded.sandbox.car,null);
 const go=game([moving],person);go.act();assert.equal(go.sandbox.car,null);
 const legacy=game([target],person,{newCity:false,clear:wall});legacy.act();assert.equal(legacy.sandbox.car,target,'Miami legacy behavior untouched');
 const classic=game([target],person,{active:false});classic.act();assert.equal(classic.calls.old,1);assert.equal(classic.sandbox.car,null);
 const passenger=game([target],person);passenger.sandbox.geoRide={seatIndex:1};passenger.act();assert.equal(passenger.calls.leave,1);
 console.log('Actual emitted New City action/door finder passed blocked approach, safe opposite-side exit, both sides blocked, wet/unloaded, moving vehicle, mode isolation, legacy passenger branch.');
}
console.log('New City vehicle clearance unit tests passed.');
