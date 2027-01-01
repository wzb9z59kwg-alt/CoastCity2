const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const door={x:2.8,z:0,a:Math.PI/2},special={obj:{name:'Home',door},door,label:'Home'},fixture={wcEntry:{p:door},b:[3.8,-1,6,1],h:5};
function game(opts={}){
 const cars=opts.cars||[],room={door},messages=[],calls={enter:0,car:0,old:0};const tile={wcEntries:new Map([['0,0',[fixture]]])};
 const loaded=opts.loaded||(()=>true),dry=opts.dry||(()=>true),clear=opts.clear||(()=>true),height=opts.height||(()=>0);
 const sb={window:{},module:undefined,cars,player:{x:0,z:0,a:0},car:null,activated:opts.active!==false,wcNewCity:opts.newCity!==false,roomAt:opts.room?room:null,tiles:new Map([['tile',tile]]),geoPlaces:opts.special===false?[]:[special],geoDoorCache:new WeakMap(),need:(x,z)=>loaded(x,z)?tile:null,geoClear:(x,z)=>loaded(x,z)&&clear(x,z),geoDry:(x,z)=>loaded(x,z)&&clear(x,z)&&dry(x,z),wetAt:(x,z)=>!dry(x,z),heightAt:height,D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),wcAssetHash:()=>.1,
 clearWalk:(x,z)=>loaded(x,z)&&clear(x,z),boxHit:(x,z,r,c)=>Math.hypot(x-c.x,z-c.z)<r+1,enter:()=>calls.enter++,oldActionGeo:()=>calls.old++,active:()=>true,geoSeatBusy:false,geoRide:null,geoFindCar:()=>{calls.car++;return null},notice:t=>messages.push(t),geoNearbyDriver:()=>null};
 const ctx=vm.createContext(sb);vm.runInContext('let action;\n'+d.vehicle+'\n'+d.building+'\n'+d.exit+'\n'+d.action,ctx);
 const r=()=>vm.runInContext('geoNearby()',ctx),a=()=>vm.runInContext('action()',ctx),e=()=>vm.runInContext('ccIVDoorExitPoint(roomAt)',ctx);
 return {sb,r,a,e,calls,room};
}
const wall=x=>x<1.3||x>1.5;
if(d.baseline){const g=game({clear:wall});assert.equal(g.r(),special);g.a();assert.equal(g.calls.enter,1);const blocked=game({room:true,clear:x=>x>4.5});assert.ok(blocked.e().x>4.5);console.log('BASELINE reproduced: distance-only building interaction through wall, blocked door exit teleports >1.7 m.');process.exit(0);}
const open=game();assert.equal(open.r(),special);open.a();assert.equal(open.calls.enter,1);
const footprint=game({special:false});assert.equal(footprint.r().door.x,door.x);footprint.a();assert.equal(footprint.calls.enter,1);
for(const opts of [{clear:wall},{dry:wall},{loaded:wall},{height:x=>x<1.5?0:3},{cars:[{x:1.4,z:0,w:.5,d:1,a:0}]}])for(const field of [true,false]){const g=game({...opts,special:field});assert.equal(g.r(),null);g.a();assert.equal(g.calls.enter,0);assert.equal(g.calls.car,1);}
const touching=game({clear:x=>x>-.04});assert.equal(touching.r(),special,'can move away from a wall touching the player');
const room=game({room:true});assert.equal(room.e().x,door.x);assert.equal(room.sb.roomAt,room.room);
for(const opts of [{clear:x=>x>4.5},{dry:x=>x>4.5},{loaded:x=>x>4.5},{cars:[{x:door.x,z:0,w:2,d:4,a:0}]}]){const g=game({...opts,room:true});assert.equal(g.e(),null);assert.equal(g.sb.roomAt,g.room);}
const legacy=game({newCity:false,clear:wall});assert.equal(legacy.r(),special);legacy.a();assert.equal(legacy.calls.enter,1);
for(const opts of [{newCity:false},{active:false}]){const g=game({...opts,room:true,clear:x=>x>4.5});assert.ok(g.e().x>4.5);assert.equal(g.sb.roomAt,g.room);}
console.log('New City reachable building doors/exit: actual emitted action and door lookup, dry/loaded/wall/height/vehicle guards, body clearance and unchanged Classic/Miami paths passed.');
