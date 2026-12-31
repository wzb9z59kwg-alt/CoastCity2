const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),{execFileSync}=require('node:child_process');
const html=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.HTML)'],{encoding:'utf8',maxBuffer:10*1024*1024});
const source=process.argv[2]?html:[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
const range=(a,b)=>{const i=source.indexOf(a),j=source.indexOf(b,i);assert.ok(i>=0&&j>i,a);return source.slice(i,j)};
const ctx=vm.createContext({assert,console});
vm.runInContext(`
const TAU=Math.PI*2,within=(x,z)=>Math.abs(x)<100&&Math.abs(z)<100,need=(x,z)=>within(x,z)&&x<90?{}:null,
 wetAt=(x,z)=>x>10,nearRoad=(x,z)=>Math.abs(z-30)<2,collides=(x,z)=>!need(x,z)||(x>=5&&x<6&&Math.abs(z)<2),
 clampG=(v,a,b)=>Math.max(a,Math.min(v,b)),D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),boxHit=(x,z,r,o)=>D({x,z},o)<r+1,
 turn=(a,b,k)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*Math.min(1,k),
 performance={now:()=>1000},driveStep=(c,dt,raw)=>c.a,oldPhysics=()=>{legacy++},wcGeoTick=()=>{},tickFX=()=>{},tickGeoStunt=()=>{},wcPlayerImpact=()=>false,wcCanImpact=()=>false,resetInput=()=>{input.x=input.y=0;input.fire=false},closeWheel=()=>{wheelOpen=false},notice=s=>notices.push(s),damageCar=(c,v)=>{if(v>=5)c.damage=(c.damage||0)+v},cc93Land=()=>true;
let notices=[],legacy=0,activated=true,roomAt=null,outdoor=null,car=null,player={x:0,z:0,a:0},mpDead=false,geoLastSafe={x:0,z:0,a:0},geoFlight=false,flightTarget=0,flightHeight=0,jump=0,jv=0,aim=false,clock=0,keys=new Set(),input={x:0,y:0,gas:false,brake:false,fire:false},wheelOpen=false,wheelUntil=Infinity,mapOpen=false,phoneOpen=false,cars=[],wcGeoPedestrians=[],peers=new Map(),yaw=0,pitch=0,walkPhase=0,physics;
function make(x,z,v=12){return {x,z,a:Math.PI/2,w:2,d:4,v,damage:0,mode:'player'}}
`,ctx);
// The original Classic renderer calls the hoisted function before the geographic
// module evaluates. Reproduce that exact ordering, not just its post-boot state.
vm.runInContext('assert.equal(cc94Swim(player),false);\n'+range('var wcGeoRules=null;','function cc94Walkable'),ctx);
vm.runInContext(range('function geoClear(x,z)','const oldPhysics=physics,oldRender=render'),ctx);
vm.runInContext(range('physics=function(dt){if(!activated||roomAt)return oldPhysics(dt);','releaseTick=function(dt)'),ctx);
vm.runInContext(`
// Swimming must use the streamed water polygon, not the Classic island.
player.x=12;assert.equal(cc94Swim(player),true);player.z=30;assert.equal(cc94Swim(player),false);
player.z=5;player.a=yaw=Math.PI/2;input.y=1;input.fire=aim=true;jump=1;physics(.1);assert.ok(Math.abs(player.x-12.28)<1e-8);assert.equal(input.fire,false);assert.equal(jump,0);
assert.equal(geoRecover(),true);assert.equal(player.x,0);
// Saved shore must be dry, loaded, and collision-free.
player.x=12;player.z=5;geoLastSafe={x:12,z:5,a:0};assert.ok(geoRecover());assert.ok(geoDry(player.x,player.z));
// Collision should damage a moving car, missing tiles must stop without damage.
car=make(2,0);cars=[car];physics(.2);assert.equal(car.v,0);assert.ok(car.damage>0);
car=make(86,30);cars=[car];physics(.4);assert.equal(car.v,0);assert.equal(car.damage,0);
// Water disables vehicle and dismounts into swimmable water; bridge is safe.
car=make(10,5);const drowned=car;cars=[car];physics(.5);assert.equal(car,null);assert.equal(drowned.damage,100);assert.ok(cc94Swim(player));
car=make(10,30);cars=[car];physics(.5);assert.ok(car);assert.equal(car.damage,0);
car=make(0,5);const other=make(4,5,0);cars=[car,other];physics(.3);assert.ok(car.damage>0&&other.damage>0);
// The wheel owns controls and closes when swimming or entering a vehicle.
car=null;player={x:0,z:5,a:0};wheelOpen=true;input.y=1;input.fire=true;physics(.1);assert.equal(player.z,5);assert.equal(input.fire,false);assert.ok(wheelOpen);
player.x=12;physics(.1);assert.equal(wheelOpen,false);
// Independent of 30/60/120 fps and shortest-angle interpolation.
const samples=[];for(const hz of [30,60,120]){const o={x:0,z:0,tx:10,tz:-5,a:Math.PI-.1,ta:-Math.PI+.1,phase:0,v:2,car:false};for(let i=0;i<hz;i++)geoPeerInterpolation(o,1/hz);samples.push(o);assert.ok(o.a>Math.PI);assert.ok(o.x>9.99);}
for(const o of samples)assert.ok(Math.abs(o.x-samples[0].x)<1e-9);
activated=false;player.x=12;assert.equal(cc94Swim(player),false);physics(.1);assert.equal(legacy,1);
console.log('PASS: geographic swimming, bridges, validated shore, vehicle collision/water damage, weapon wheel, interpolation, Classic fallback');
`,ctx);
