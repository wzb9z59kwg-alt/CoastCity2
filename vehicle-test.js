const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
let src=fs.readFileSync('wc_vehicle_physics.js','utf8');
let ctx={console,Math,clock:0};vm.createContext(ctx);vm.runInContext(src+'\nthis.test={wcCreateRagdoll,wcRagdollStep,wcVehicleImpact,wcCoast};',ctx);
let {wcCreateRagdoll,wcRagdollStep,wcVehicleImpact,wcCoast}=ctx.test;
for(const speed of [2,8,18,30]){let c={x:0,z:0,a:0,v:speed,kind:0},p={x:.4,z:2.1,a:1},r=wcCreateRagdoll(p,c,c);for(let i=0;i<180;i++)wcRagdollStep(r,1/90);assert(r.nodes.every(q=>Number.isFinite(q.x+q.y+q.z)&&q.y>=.074));let err=Math.max(...r.links.map(([a,b,L])=>{let p=r.nodes[a],q=r.nodes[b];return Math.abs(Math.hypot(p.x-q.x,p.y-q.y,p.z-q.z)-L)}));assert(err<.13,err);console.log('speed',speed,'max link error',err.toFixed(3),'pelvis',r.nodes[0]);}
let c={v:19,a:0,x:0,z:0},p={x:0,z:2};assert(wcVehicleImpact(p,c,c));assert(Math.abs(c.v-(19-4/3.6))<1e-8);assert(!wcVehicleImpact(p,c,c));c.mode='uncontrolled';for(let i=0;i<400;i++)wcCoast(c,1/60,()=>true);assert.equal(c.mode,'park');assert.equal(c.v,0);console.log('PASS: impact cooldown, 4 km/h speed loss, uncontrolled coasting and stop');
