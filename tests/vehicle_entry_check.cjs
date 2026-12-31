const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
// Run from the repository root: node tests/vehicle_entry_check.cjs
const {execFileSync}=require('node:child_process');
const html=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.HTML)'],{encoding:'utf8',maxBuffer:10*1024*1024});
const source=process.argv[2]?html:[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
assert.ok(source && source.length>500000,'generated game script missing');
const range=(a,b)=>{const i=source.indexOf(a),j=source.indexOf(b,i);assert.ok(i>=0&&j>i,a);return source.slice(i,j);};
const ctx=vm.createContext({console,assert});
vm.runInContext(range('function beginVehicleEntry(c){','function driverReact(p,dt)'),ctx);
vm.runInContext(`
const PI=Math.PI,clamp=(v,a,b)=>Math.max(a,Math.min(v,b)),mix=(a,b,t)=>a+(b-a)*t,D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),angle=(a,b)=>Math.atan2(b.x-a.x,b.z-a.z),turn=(a,b,k)=>mix(a,b,clamp(k,0,1)),rnd=(a,b)=>(a+b)/2,NPC_HP=100;
let vehicleEntry=null,car=null,roomAt=null,player={x:3,z:0,a:0},cars=[],people=[],edges=[{L:50}],clock=0,aim=false,jump=0,jv=0,blocked=false,freeCount=0,closed=0,notices=[],sounds=[];
const carLightPoint=(c,x,z)=>({x:c.x+x,z:c.z+z}),entryRoute=(c,stand)=>blocked?null:[stand],clearWalk=()=>!blocked,entryPathClear=()=>!blocked,carMesh=()=>({}),damageLevels=()=>[],release=()=>{},resetInput=()=>{},closeWheel=()=>{},notice=s=>notices.push(s),soundEvent=s=>sounds.push(s),freeEntryMeshes=()=>freeCount++,finishVehicleEntry=c=>{car=c;c.mode='player';closed++;},cancelVehicleEntry=()=>{vehicleEntry=null;freeCount++;};
function reset(){vehicleEntry=car=roomAt=null;player={x:3,z:0,a:0};cars=[];people=[];clock=0;freeCount=closed=0;blocked=false;notices=[];sounds=[];}
function test(mode,dt){reset();let c={x:0,z:0,a:0,v:0,mode};cars=[c];assert.equal(beginVehicleEntry(c),true);assert.ok(vehicleEntry);assert.equal(Boolean(vehicleEntry.driver),mode==='traffic');let poses=new Set(),ticks=0;
 while(vehicleEntry&&ticks++<2000){poses.add(vehicleEntry.pPose);tickVehicleEntry(dt);if(vehicleEntry){assert.ok([player.x,player.z,player.a,vehicleEntry.open].every(Number.isFinite));assert.ok(vehicleEntry.open>=0&&vehicleEntry.open<=1);}}
 assert.equal(car,c);assert.equal(c.mode,'player');assert.equal(freeCount,1);assert.equal(closed,1);assert.equal(sounds.filter(x=>x==='door').length,1);assert.equal(people.length,mode==='traffic'?1:0);assert.ok(poses.has('carDoor')&&poses.has('carStep')&&poses.has('carClose'));if(mode==='traffic')assert.ok(poses.has('carPull')&&people[0].formerDriver);console.log(mode,dt,'seconds',ticks*dt,'poses',[...poses].join(','));
}
for(const dt of [1/30,1/60,1/120]){test('park',dt);test('traffic',dt);}
reset();let c={x:0,z:0,a:0,v:5,mode:'park'};cars=[c];assert.equal(beginVehicleEntry(c),false);c.v=0;blocked=true;assert.equal(beginVehicleEntry(c),false);blocked=false;assert.equal(beginVehicleEntry(c),true);cars=[];tickVehicleEntry(.1);assert.equal(vehicleEntry,null);assert.equal(freeCount,1);
console.log('vehicle entry state machine and cancellation passed');
`,ctx);
// Validate the actual generated Jannick geometry and the new arm/leg pose functions.
const g=range('function makeJannick(){',' const n=pos.length,clips={}');
const rig=range('function studioArmAngles(','let jannick=null;');
vm.runInContext(g+'return {n:pos.length,rest:pos,restNormals:nor,originalJoints:joints,bones,indices,anchorStart,faceStart,faceEnd};}\n'+rig,ctx);
vm.runInContext(`
const m=makeJannick();const norm=a=>{const l=Math.hypot(...a)||1;return a.map(x=>x/l);},sub=(a,b)=>a.map((v,i)=>v-b[i]);let v=new Float32Array(m.n*10);
for(const mode of ['carDoor','carPull','carStep','carClose']){for(let i=0;i<m.n;i++){v.set(m.rest[i],i*10);v.set(m.restNormals[i],i*10+3);}const face=Array.from(v.slice(m.faceStart*10,m.faceEnd*10));applyArmPose(m,v,'idle',0,mode,.75,1);applyCarLegs(m,v,mode,.75);assert.ok(v.every(Number.isFinite));assert.equal(Array.from(v.slice(m.faceStart*10,m.faceEnd*10)).join(','),face.join(','));}
console.log('Jannick 4 pose geometry finite, face unchanged');
`,ctx);
