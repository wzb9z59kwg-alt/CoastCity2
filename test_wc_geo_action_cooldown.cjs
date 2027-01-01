'use strict';
/* Existing virtual action timer recovery; no simulated hits or world-side action. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(0,'utf8');
const anchor='physics=function(dt){if(!activated||roomAt)';
const i=source.indexOf(anchor),j=source.indexOf('if(wcNewCity&&wcGeoEntryTick(dt))return;',i);
assert(i>=0&&j>i,'actual geographic physics path');
const prefix=source.slice(i,j)+'}'; // actual executed frame prefix, before world simulation
const base=source.indexOf('function ivBase_physics(dt){');assert(base>=0);
const k=source.indexOf('shot=Math.max(0,shot-dt);',base);assert(k>=0&&k<i,'existing Classic timer statement');
const timer=source.slice(k,k+'shot=Math.max(0,shot-dt);'.length);
assert(prefix.includes(timer),'outside geographic timer is advanced before early return');
assert.equal(prefix.split(timer).length-1,1,'outside tick decrements once only');
const c=vm.createContext({Math,activated:true,roomAt:null,clock:0,shot:0,car:null,player:{},oldCount:0,geoCount:0,fxCount:0,policeCount:0,wcPoliceClear(){c.policeCount++},wcGeoTick(){c.geoCount++},tickFX(){c.fxCount++}});
vm.runInContext('function oldPhysics(dt){oldCount++;'+timer+'}\n'+prefix+'\nthis.tick=physics;',c);
function compare(dt,cycles,active,indoor){
 c.activated=active;c.roomAt=indoor?{}:null;c.clock=0;c.shot=.65;c.oldCount=c.geoCount=c.fxCount=c.policeCount=0;
 let remaining=.65;for(let i=0;i<cycles;i++){c.tick(dt);remaining=Math.max(0,remaining-dt);assert.equal(c.shot,remaining);}
 assert.equal(c.oldCount,active&&!indoor?0:cycles);assert.equal(c.geoCount,active&&!indoor?cycles:0);assert.equal(c.fxCount,c.geoCount);
}
for(const dt of [1/60,1/30,.05,.1])for(const [active,indoor] of [[true,false],[false,false],[true,true]])compare(dt,90,active,indoor);
// The pre-existing action guard must still reject while a timer is active;
// use an opaque virtual UI callback, not the actual gameplay action.
function press(){if(c.shot>0)return false;c.shot=.65;return true;}
for(const [active,indoor] of [[true,false],[false,false],[true,true]]){
 c.activated=active;c.roomAt=indoor?{}:null;c.shot=0;let accepted=0,blocked=0;
 for(let n=0;n<40;n++){assert(press());accepted++;for(let k=0;k<8;k++){assert(!press());blocked++;c.tick(.05);}while(c.shot>0){assert(!press());blocked++;c.tick(.05);}assert.equal(c.shot,0);}
 assert.equal(accepted,40);assert(blocked>=320);console.log(active&&!indoor?'Geographic outdoor':indoor?'Geographic delegated indoor':'Classic delegated','40 repeated virtual presses accepted only after original timer re-arm; blocked during delay',blocked);
}
// Leaving and returning across modes never doubles or freezes the timer.
c.shot=.65;for(let i=0;i<20;i++){c.activated=i%3!==0;c.roomAt=i%3===2?{}:null;const old=c.shot;c.tick(1/60);assert.equal(c.shot,Math.max(0,old-1/60));}
console.log('PASS actual geographic prefix and unchanged delegated Classic cooldown semantics; no gameplay action invoked');
