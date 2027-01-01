const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
// Exact actual source-generated narrow rings, no authored synthetic shape in
// the core smoke check. Normalize world position to exercise emitted physics.
const fixture=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const narrow=fixture.flatMap(t=>t.props).map(r=>{let b=[Math.min(...r.map(p=>p[0])),Math.min(...r.map(p=>p[1])),Math.max(...r.map(p=>p[0])),Math.max(...r.map(p=>p[1]))];return {r,b};}).filter(o=>o.b[2]-o.b[0]>.12&&o.b[2]-o.b[0]<.7&&o.b[3]-o.b[1]>.12&&o.b[3]-o.b[1]<.7);
assert.ok(narrow.length>100);
function movement(r,opts={}){
 const minX=Math.min(...r.map(p=>p[0])),maxX=Math.max(...r.map(p=>p[0])),minZ=Math.min(...r.map(p=>p[1])),maxZ=Math.max(...r.map(p=>p[1]));
 const xc=(minX+maxX)/2,zc=(minZ+maxZ)/2,wide=(maxX-minX)/2;
 const ring=r.map(p=>[p[0]-xc+(opts.obstacleX??wide+.19),p[1]-zc+4]);
 const b=[Math.min(...ring.map(p=>p[0])),Math.min(...ring.map(p=>p[1])),Math.max(...ring.map(p=>p[0])),Math.max(...ring.map(p=>p[1]))];
 const f={base:opts.base??0,b,rings:[ring],wcLamp:true};const grid=new Map();for(let i=Math.floor(b[0]/32);i<=Math.floor(b[2]/32);i++)for(let j=Math.floor(b[1]/32);j<=Math.floor(b[3]/32);j++)grid.set(i+','+j,[f]);
 const player={x:opts.px??0,z:opts.pz??0,a:0,gait:0,walkSpeed:0},input={x:opts.x??0,y:opts.y??1,fire:false},pad={sprint:!!opts.sprint};let old=0;
 const sb={physics:null,activated:true,roomAt:null,clock:0,wcGeoTick(){},tickFX(){},geoRide:null,flightHeight:0,flightTarget:0,geoFlight:false,car:null,cars:[],player,input,wcPad:pad,wcNewCity:opts.newCity!==false,keys:new Set(),wheelOpen:false,jump:0,jv:0,aim:false,yaw:0,walkPhase:0,TAU:Math.PI*2,geoSwim:()=>!!opts.swim,geoDry:()=>true,geoLastSafe:null,wcPlayerImpact:()=>false,peers:new Map(),clampG:(v,a,b)=>Math.max(a,Math.min(v,b)),turn:(a,b)=>b,oldPhysics:()=>old++,need:()=>({grid}),within:()=>true};
 const ctx=vm.createContext(sb);vm.runInContext(src.helpers+'\n'+src.physics,ctx);const run=n=>{for(let i=0;i<n;i++)vm.runInContext('physics(1/30)',ctx);};return {player,input,sb,run,f,ctx};
}
let missing=0;for(const {r} of narrow.slice(0,250)){
 const m=movement(r);m.run(30);if(src.baseline){assert.ok(m.player.z>5.6);missing++;}else{assert.ok(m.player.z<4,'source narrow object should block body');m.input.x=1;m.input.y=0;m.run(12);m.input.x=0;m.input.y=1;m.run(30);assert.ok(m.player.z>7,'walk around source obstacle');}
}
if(src.baseline){console.log('BASELINE actual generated point-only walking misses',missing,'source narrow collider rings at .19m clearance');process.exit(0);}
for(const opts of [{sprint:true},{base:4}]){const m=movement(narrow[0].r,opts);m.run(30);assert.ok(m.player.z<4,'static obstacle even on sprint or elevated source lamp');}
for(const opts of [{newCity:false},{swim:true}]){const m=movement(narrow[0].r,opts);m.run(60);assert.ok(m.player.z>5,'non-geo/simmed swim behavior unchanged');}
const m=movement(narrow[0].r,{pz:3.85});m.input.y=-1;m.run(12);assert.ok(m.player.z<2,'can step away from an existing side overlap');
console.log('PASS actual emitted New City physics with',Math.min(250,narrow.length),'narrow original static source geometry rings, normal/sprint/elevated source, outward and side escape, non-NewCity unchanged');
