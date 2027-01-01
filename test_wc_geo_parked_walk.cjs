const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const src=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`),car=(x,z,a=0,w=2.1,d=4.3,v=0)=>({x,z,a,w,d,v});
function movement(opts={}){
 const player={x:opts.px??0,z:opts.pz??0,a:0,gait:0,walkSpeed:0},input={x:opts.x??0,y:opts.y??1,fire:false},pad={sprint:!!opts.sprint};let old=0;
 const sb={physics:null,activated:opts.active!==false,roomAt:null,clock:0,wcGeoTick(){},tickFX(){},geoRide:null,flightHeight:0,flightTarget:0,geoFlight:false,
 car:null,cars:opts.cars||[],player,input,wcPad:pad,wcNewCity:opts.newCity!==false,keys:new Set(),wheelOpen:false,jump:0,jv:0,aim:false,yaw:0,walkPhase:0,TAU:Math.PI*2,
 geoSwim:()=>!!opts.swim,geoClear:opts.clear||(()=>true),geoDry:()=>!opts.swim,geoLastSafe:null,
 wcPlayerImpact:opts.impact||(()=>false),peers:new Map(),clampG:(v,a,b)=>Math.max(a,Math.min(v,b)),turn:(a,b)=>b,oldPhysics:()=>old++};
 const ctx=vm.createContext(sb);vm.runInContext(src.physics,ctx);const run=(n=1)=>{for(let i=0;i<n;i++)vm.runInContext('physics(1/30)',ctx);};return {player,input,sb,run,old:()=>old};
}
const target=car(0,4);let m=movement({cars:[target]});m.run(30);
if(src.baseline){near(m.player.z,5.7);console.log('BASELINE reproduced: actual 5.7 m walk through solid parked car.');process.exit(0);}
assert.ok(m.player.z<=4-2.15-.35);assert.ok(m.player.z>1.3);m.input.x=-1;m.input.y=0;m.run(20);assert.ok(m.player.x>3);m.input.x=0;m.input.y=1;m.run(20);assert.ok(m.player.z>4.5,'can walk around side of parked car');
m=movement({cars:[target],sprint:true});m.run(30);assert.ok(m.player.z<=1.5&&m.player.z>1.4,'sprint substeps stop at car');
m=movement({cars:[car(0,4,Math.PI/2,2.4,6)],sprint:true});m.run(30);assert.ok(m.player.z<=4-1.2-.35&&m.player.z>2.35,'rotated SUV width rather than length');
m=movement({cars:[target],x:-1,y:1});m.run(30);assert.ok(m.player.x>3.9&&m.player.z>3.7,'diagonal moves alongside, not trapped');
// A car parked around the avatar must not trap it forever.
m=movement({cars:[target],px:0,pz:4,x:-1,y:0});m.run(10);assert.ok(m.player.x>1.5);
m=movement({cars:[target],px:0,pz:4,x:0,y:1});m.run(20);assert.ok(m.player.z>6.5);
m=movement({cars:[target],pz:2.1});m.run(4);near(m.player.z,2.1);m.input.y=-1;m.run(10);assert.ok(m.player.z<1.5,'outward escape rather than penetration');
for(const opts of [{newCity:false},{cars:[car(0,4,0,2.1,4.3,1)]},{cars:[{...target,airborne:true}]},{cars:[{...target,w:undefined}]},{swim:true}]){m=movement({cars:[target],...opts});m.run(30);near(m.player.z,opts.swim?2.8:5.7);}
let impactCalls=0;m=movement({cars:[car(0,1,0,2.1,4.3,3)],impact:()=>{impactCalls++;return true;}});m.run(30);assert.equal(impactCalls,30);near(m.player.z,0,'existing moving impact takes precedence');
m=movement({cars:[target],clear:(x,z)=>z<.3});m.run(30);assert.ok(m.player.z<.3);
console.log('Actual New City on-foot collision: stationary/slow oriented body, sprint/side sliding, outward escape, dry-only and original moving-car/terrain/legacy branches passed.');
