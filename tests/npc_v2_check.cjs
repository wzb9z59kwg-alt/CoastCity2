const assert=require('node:assert/strict');
const path=require('node:path');
const A=require(path.join(process.cwd(),'WurstCityLivingNPC.js'));
const P=A.NPCState,actor=(x,z,seed=1)=>({x,z,a:0,hp:100,wcV2Seed:seed});
function setup(actors,player={x:100,z:100},extra={}){const director=A.createDirector(),lines=[],reports=[];let assist=0;
 const w={now:0,scope:0,actors,actorSet:new Set(actors),player,playerInCar:false,peaceful:false,social:false,busy:()=>null,visible:()=>true,injured:p=>p.stun>0,move:(p,dx,dz)=>{p.x+=dx;p.z+=dz},say:(p,text)=>lines.push([p,text]),assist:p=>{assist++;p.stun=0;return true},reportCrime:e=>{reports.push(e);return true},...extra};
 const tick=(p,t)=>{w.now=t;return director.step(p,.05,w);};
 return {director,w,tick,lines,reports,assists:()=>assist};}
{
 const bus=new A.CityEventBus({limit:4,ttl:3});for(let i=0;i<8;i++)bus.emit('FIGHT',{x:i,z:0},10,'jannick',{},i/10,0);
 assert.equal(bus.events.length,4);assert.equal(bus.inRange({x:100,z:0},1,0).length,0);
 assert.equal(bus.inRange({x:6,z:0},1,0).length,4);assert.equal(bus.inRange({x:6,z:0},4,0).length,0);
 bus.emit('CRASH',{x:0,z:0},4,null,{},5,0);assert.equal(bus.inRange({x:0,z:0},1,1).length,0);
 const b=new A.LivingHumanNPC('p',3,0);for(let i=0;i<20;i++)b.remember('p'+i,25,'FIGHT',0);
 assert.equal(b.memory.size,12);assert.equal(b.memoryOf('p19',10).grudge,19);assert.equal(b.memoryOf('p19',121),null);
}
{
 const a=actor(0,0,1),s=setup([a],{x:2,z:0});s.tick(a,0);assert.equal(s.tick(a,2),true);assert.equal(s.director.brain(a).state,P.OBSERVE_EVENT);
 assert.equal(s.lines.length,1);s.tick(a,5);s.tick(a,8);assert.equal(s.lines.length,1);
}
{
 const a=actor(0,0,3),v=actor(1,0,4);v.stun=4;const s=setup([a,v],{x:12,z:0});
 s.tick(a,0);assert.equal(s.tick(a,2),true);assert.equal(s.director.brain(a).state,P.HELP_VICTIM);
 s.tick(a,2.9);assert.equal(s.assists(),1);assert.equal(v.stun,0);
}
{
 const a=actor(0,0,1),b=actor(1.7,0,4);const s=setup([a,b],{x:20,z:0},{social:true});s.tick(a,0);s.tick(b,0);s.tick(a,2);assert.equal(s.director.brain(a).state,P.SOCIALIZE);assert.equal(s.director.brain(b).state,P.SOCIALIZE);
 s.tick(a,6.1);assert.notEqual(s.director.brain(a).state,P.SOCIALIZE);
}
{
 const a=actor(0,0,0),s=setup([a],{x:5,z:0});s.tick(a,0);
 const e=s.director.eventBus.emit('GUNSHOT',{x:5,z:0},35,'jannick',{},.3,0);
 s.tick(a,.4);assert.equal(s.director.brain(a).state,P.FLEE);assert.ok(a.x<0);const r=s.director.brain(a).memoryOf('jannick',.4).grudge;s.tick(a,.8);assert.ok(s.director.brain(a).memoryOf('jannick',.8).grudge<r);
 s.tick(a,5);assert.notEqual(s.director.brain(a).state,P.FLEE);
}
{
 const a=actor(0,0,3),b=actor(0,2,3),s=setup([a,b],{x:10,z:0});
 s.tick(a,0);s.tick(b,0);s.director.eventBus.emit('FIGHT',{x:5,z:0},18,'jannick',{},.3,0);
 s.tick(a,.4);s.tick(b,.4);assert.equal(s.director.brain(a).state,P.CALL_COPS);assert.equal(s.director.brain(b).state,P.CALL_COPS);
 s.tick(a,3);s.tick(b,3);assert.equal(s.reports.length,1);
}
{
 const a=actor(0,0,3);a.cc91Remote=true;const s=setup([a],{x:2,z:0});assert.equal(s.tick(a,2),false);assert.equal(a.x,0);
}
{
 const p={x:0,z:4,a:0,a0:[0,0],b0:[30,0],L:30,offset:15};
 let max=0;for(let i=0;i<120;i++){const m=A.routeStep(p,1/60,1.4,()=>true);max=Math.max(max,m);}
 assert.ok(max<=1.4/60+1e-8);assert.ok(p.z<4);const ox=p.x,oz=p.z;
 assert.equal(A.routeStep(p,.05,1.4,()=>false),0);assert.equal(p.x,ox);assert.equal(p.z,oz);
}
console.log("NPC V2: bounded events/memory, first contact, help, social, panic, deduplicated report, remote exclusion and route rejoin passed.");
// Exercise the generated streaming-city loop with real V2 bridge, a small road tile
// and mocked renderer/collision callbacks. This is not a full WebGL integration test.
const {execFileSync}=require('node:child_process'),vm=require('node:vm');
const html=execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.HTML)'],{encoding:'utf8',maxBuffer:10*1024*1024});
const source=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
assert.ok(source.includes('wcNpcV2.step(p,dt,wcV2Frame)')&&source.includes('wcNpcV2.step(q,dt,wcV2Frame)'));
const range=(a,b)=>{const i=source.indexOf(a),j=source.indexOf(b,i);assert.ok(i>=0&&j>i,a);return source.slice(i,j);};
const ctx=vm.createContext({console,assert,performance});
vm.runInContext(range('/* Wurst City Living NPC V2.','class Mesh{'),ctx);
vm.runInContext(range('function lifeFor(t){','function drawGeoLife('),ctx);
vm.runInContext(`
const TAU=Math.PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(v,b)),mix=(a,b,t)=>a+(b-a)*t,D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
let car=null,player={x:12,z:4.1},clock=0,regionIndex=0,roomAt=null,cars=[],race=null,scene='play',wanted=0;
const geoLife=new WeakMap(),tile={bounds:[-20,-20,60,60],roads:[{w:6,points:[[3,0],[33,0]]}]},tiles=new Map([[0,tile]]);
const geoClear=()=>true,wetAt=()=>false,cc91Sim=()=>true,document={getElementById:()=>null};
const personProfile=p=>p.identity||(p.identity={id:p.wcV2Seed,pace:1.2,walk:0,phase:0});
let saw=false,stopped=false,previous=null;
for(let i=0;i<180;i++){clock=i/30;wcGeoTick(1/30,player);const q=wcGeoPedestrians[0];assert.ok(q&&Number.isFinite(q.x)&&Number.isFinite(q.z));if(previous)assert.ok(D(q,previous)<.15);previous={x:q.x,z:q.z};if(q.reactionText?.includes('Bratwurst'))saw=true;if(saw&&wcNpcV2.brain(q,clock).state==='OBSERVE_EVENT'&&q.identity.walk<.08)stopped=true;}
assert.ok(saw,'geo NPC did not perceive Jannick');assert.ok(stopped,'geo NPC did not stop to observe');
console.log('generated streaming-world integration: real route, observation, idle gait, no teleport passed');
`,ctx);
