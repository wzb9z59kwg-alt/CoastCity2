const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path'),Module=require('node:module');
const source=fs.readFileSync(0,'utf8'),start=source.indexOf('const WCHumanV3=(()=>{'),end=source.indexOf("if(typeof module!=='undefined'&&module.exports)module.exports=WCHumanV3;",start);assert(start>=0&&end>start);const M=new Module('captured');M._compile(source.slice(start,end)+'\nmodule.exports=WCHumanV3;','captured.js');const R=M.exports;
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(process.cwd(),'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let mat,pose;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,m)=>{if(n==='wcHumanBone[0]')mat=new Float32Array(m)},uniform4f:(n,...v)=>{if(n==='pose')pose=v}}, {get:(t,k)=>t[k]??(()=>{})});
const A={p:1,n:2,c:3,m:4},U={pose:'pose'},wait=()=>new Promise(r=>setTimeout(r,5));function soleMin(m,mat){let low=Infinity,p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
function dist(a,b){return Math.hypot(...a.map((v,k)=>v-b[k]));}

const base=process.argv.includes('baseline'),results=[],knees=[];
(async()=>{for(const id of ['milo','niko','claude','ref-m19','ref-f17']){let m;for(let i=0;i<200&&!m;i++){m=R.model(id,gl,{},A,U);await wait()}assert(m);const rig=R.modelPivots(m);for(const speed of [0,.5,1.25,1.8,2.4,3.2,5.7,9]){
const actor={seed:41},dt=1/60,name=speed===0?'idle':R.capturedLocomotionClip({speed,carry:1},''),c=R.modelMotion(name,m,true);let lo=10,hi=-10,drift=0,steps=0,prev=null,contactPrev=[false,false],phases=new Set(),legs=new Set(),upper=null,upperDelta=0,maxHip=0;
for(let i=0;i<241;i++){T+=1000*dt;const z=i*speed*dt;R.render(m,actor,{speed,time:T/1000,aim:true,carry:1,normalWalk:false},[0,0,z,0,[1,1,1],0,0]);assert(mat.every(Number.isFinite)&&m.hand.every(Number.isFinite));if(i<50)continue;const phase=m.captureLegPhase??0,contact=speed>0&&c?.mocap?[0,1].map(k=>R.contactWeight(c,phase,k)===1):[false,false],feet=[11,17].map(j=>R.pivot(mat,j,rig[j])).map(p=>[p[0]*m.scale,p[2]*m.scale+z]);
let floor=soleMin(m,mat)+(pose[1]-.19);lo=Math.min(lo,floor);hi=Math.max(hi,floor);legs.add(Array.from(mat.slice(9*16,12*16)).map(x=>x.toFixed(5)).join(','));phases.add(phase.toFixed(4));
const upperNow=[...Array.from(mat.slice(0,9*16)),...Array.from(mat.slice(12*16,15*16))].filter((_,j)=>j%16!==13);if(!upper)upper=upperNow;upperDelta=Math.max(upperDelta,...upperNow.map((x,j)=>Math.abs(x-upper[j])));
if(speed>0){for(const [h,k,f] of [[9,10,11],[15,16,17]]){const [H,K,F]=[h,k,f].map(q=>R.pivot(mat,q,rig[q]));const U=F.map((q,i)=>q-H[i]),L=Math.hypot(...U);for(let n=0;n<3;n++)U[n]/=L;const D=K.map((q,i)=>q-H[i]),Q=D.reduce((s,q,i)=>s+q*U[i],0),N=D.map((q,i)=>q-Q*U[i]),Z=Math.sqrt(Math.max(1e-8,1-U[2]*U[2]));knees.push({id,speed,signed:N[2]/Z});}
if(prev)for(let k=0;k<2;k++)if(contact[k]&&contactPrev[k]){drift=Math.max(drift,dist(feet[k],prev[k]));steps++}if(!base)assert.equal(m.captureLegLocomotion,name);}
prev=feet;contactPrev=contact;
}
results.push({id,speed,name,lo,hi,drift,steps,phases:phases.size,legs:legs.size,upperDelta});
}}
console.log('cases',results.length,'moving unique leg poses min',Math.min(...results.filter(v=>v.speed>0).map(v=>v.legs)),'standing unique max',Math.max(...results.filter(v=>v.speed===0).map(v=>v.legs)));console.log('min knee',Math.min(...knees.filter(v=>!v.id.startsWith('ref-')).map(v=>v.signed)),'max planted drift',Math.max(...results.map(x=>x.drift)));
if(!base)for(const v of results){assert(v.upperDelta<1e-6,JSON.stringify(v));if(v.speed>0){assert(v.legs>60&&v.phases>60,JSON.stringify(v));assert(v.lo>=-.01,JSON.stringify(v));if(!v.id.startsWith('ref-'))assert(v.steps>10&&v.drift<.003,JSON.stringify(v));}else assert(v.legs===1,JSON.stringify(v));}
if(!base){
 for(const id of ['milo','niko','claude']){let m;for(let i=0;i<200&&!m;i++){m=R.model(id,gl,{},A,U);await wait()}assert(m);const actor={seed:41},rig=R.modelPivots(m);let z=0,stand=null,prev=null,largest=0,upRef=null,lowerDiff=0;
 for(let i=0;i<220;i++){const speed=i<35||i>=155?0:1.25;T+=1000/60;z+=speed/60;R.render(m,actor,{speed,time:T/1000,aim:true,carry:1},[0,0,z,0,[1,1,1],0,0]);
  const upper=[...Array.from(mat.slice(0,9*16)),...Array.from(mat.slice(12*16,15*16))].filter((_,j)=>j%16!==13);
  if(i===30){stand=Array.from(mat);upRef=upper;}if(i>30)assert(upper.every((x,j)=>Math.abs(x-upRef[j])<1e-6),'upper-body action orientation/position changes');
  const foot=[11,17].map(j=>R.pivot(mat,j,rig[j]));if(prev&&i>30)for(let k=0;k<2;k++)largest=Math.max(largest,dist(foot[k],prev[k]));
  if(i===35)assert(m.captureLegMix===0);if(i===50)assert(m.captureLegMix===1);if(i===170)assert(m.captureLegMix===0);
  if(i===200)assert(Array.from(mat).every((x,j)=>Math.abs(x-stand[j])<1e-7),'stationary pose must return byte-exact');
  if(i>50&&i<155)lowerDiff=Math.max(lowerDiff,...foot.flatMap((f,k)=>f.map((x,j)=>Math.abs(x-R.pivot(stand,[11,17][k],rig[[11,17][k]])[j]))));prev=foot;}
 assert(lowerDiff>.1,'actual moving stride absent');assert(largest<.25,'frame discontinuity '+largest);console.log(id,'smooth start/stop largest local ankle step',largest,'standing exact; upper unchanged except common display height');
 }
}
if(!base){let m;for(let i=0;i<200&&!m;i++){m=R.model('milo',gl,{},A,U);await wait()}assert(m);for(const dt of [.51,.9,1.3,1.9]){const actor={seed:42},phases=new Set(),poses=new Set();for(let i=0;i<10;i++){T+=1000*dt;R.render(m,actor,{speed:1.25,time:T/1000,aim:true,carry:1},[0,0,i*1.25*dt,0,[1,1,1],0,0]);if(i>0){assert.equal(m.captureLegMix,1);phases.add(m.captureLegPhase.toFixed(5));poses.add(Array.from(mat.slice(9*16,12*16)).map(x=>x.toFixed(5)).join(','));}}assert(phases.size===9&&poses.size===9,'low-refresh phase froze');}console.log('PASS 4 delayed-frame moving visual leg cases (0.51-1.9s)');}
if(!base)assert(knees.filter(v=>!v.id.startsWith('ref-')).every(v=>v.signed>=-.008));console.log(base?'BASELINE':'PASS','actual lower-body gait cases',results.length);
})().catch(e=>{console.error(e);process.exit(1)});

