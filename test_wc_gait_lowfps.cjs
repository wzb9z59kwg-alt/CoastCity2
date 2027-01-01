const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path'),Module=require('node:module');
const source=fs.readFileSync(0,'utf8'),start=source.indexOf('const WCHumanV3=(()=>{'),end=source.indexOf("if(typeof module!=='undefined'&&module.exports)module.exports=WCHumanV3;",start);assert(start>=0&&end>start);const M=new Module('captured');M._compile(source.slice(start,end)+'\nmodule.exports=WCHumanV3;','captured.js');const R=M.exports;
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(process.cwd(),'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let mat,pose;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,m)=>{if(n==='wcHumanBone[0]')mat=new Float32Array(m)},uniform4f:(n,...v)=>{if(n==='pose')pose=v}}, {get:(t,k)=>t[k]??(()=>{})});
const A={p:1,n:2,c:3,m:4},U={pose:'pose'},wait=()=>new Promise(r=>setTimeout(r,5));function soleMin(m,mat){let low=Infinity,p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
function dist(a,b){return Math.hypot(...a.map((v,k)=>v-b[k]));}
(async()=>{const ids=['milo','niko','claude','ref-m19','ref-f17'],metrics=[];
for(const id of ids){let m;for(let k=0;k<200&&!m;k++){m=R.model(id,gl,{},A,U);await wait()}assert(m,id);
for(const speed of [1.1,1.8,5.7,9]){const actor={seed:41},expected=R.capturedLocomotionClip({speed,normalWalk:speed<7},'');let z=0,phases=[],poses=new Set();for(const dt of [.6,.93,1.25,1.7,.51,1.9,.75,1.13,.64]){T+=dt*1000;z+=speed*dt;R.render(m,actor,{speed,time:T/1000,normalWalk:speed<7},[0,0,z,0,[1,1,1],0,0]);assert.equal(m.captureLocomotion,expected);assert(mat.every(Number.isFinite));phases.push(m.captureLocomotionPhase);poses.add(Array.from(mat).map(x=>x.toFixed(5)).join(','));}
 assert(new Set(phases.map(v=>v.toFixed(4))).size>=6,JSON.stringify({id,speed,phases}));assert(poses.size>=6);
 // Real discontinuity resets to source identity phase, and the next valid
 // low-frame interval continues moving rather than restarting again.
 T+=600;z+=100;R.render(m,actor,{speed,time:T/1000,normalWalk:speed<7},[0,0,z,0,[1,1,1],0,0]);let h=2166136261;for(const k of '41')h=Math.imul(h^k.charCodeAt(0),16777619)>>>0;const phase0=id.startsWith('ref-')?(h%997)/997:.25;assert(Math.abs(m.captureLocomotionPhase-phase0)<1e-6);
 T+=610;z+=speed*.61;R.render(m,actor,{speed,time:T/1000,normalWalk:speed<7},[0,0,z,0,[1,1,1],0,0]);assert(Math.abs(m.captureLocomotionPhase-phase0)>.001);
 T+=1000;R.render(m,actor,{speed:0,time:T/1000,normalWalk:true},[0,0,z,0,[1,1,1],0,0]);assert.equal(m.captureLocomotion,null);
 metrics.push({id,speed,phases:new Set(phases.map(v=>v.toFixed(4))).size,poses:poses.size});}}
 console.log('PASS',metrics.length,'actual low-FPS source locomotion cases, all progressive 0.51–1.9s intervals, teleport reset, stationary idle',JSON.stringify(metrics));
})().catch(e=>{console.error(e);process.exit(1)});
