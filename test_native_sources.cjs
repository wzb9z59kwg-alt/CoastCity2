let mockT=1000;global.performance={now:()=>mockT};const fs=require('fs'),path=require('path'),zlib=require('zlib'),assert=require('node:assert/strict');
global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};const root=path.join(__dirname,'human-v3');const fetches=[];
function read(n){return zlib.gunzipSync(fs.readFileSync(path.join(root,n+'.gz')))}
global.fetch=async url=>{let n=url.split('/').pop().split('?')[0];fetches.push(n);let b=read(n);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v},drawElements:()=>++draws},{get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js');const A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,25));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv'));
function getClip(name){return motion.meta.clips.find(x=>x.name===name)}
function lerpClip(c,mat,phase){const f=phase*(c.frames-1),i=Math.floor(f),j=Math.min(c.frames-1,i+1),t=f-i;return Float32Array.from({length:288},(_,k)=>mat[i*288+k]*(1-t)+mat[j*288+k]*t)}
function oldClip(name,phase){let c=getClip(name);return lerpClip(c,new Float32Array(motion.buffer,motion.base+c.offset,c.frames*288),phase)}
function eq(a,b){let max=0;for(let i=0;i<a.length;i++)max=Math.max(max,Math.abs(a[i]-b[i]));assert(max<.00002,`matrix error ${max}`)}
(async()=>{
 for(const id of ['ref-f17','ref-f18','ref-f19','ref-m19','ref-m21','ref-m22','ref-m23'])for(const lod of [false,true]){
  let m;for(let k=0;k<40&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m&&m.nativeMotion&&m.lod===lod);
  // Raw native source files are still intact and their original locomotion can
  // be decoded; current locomotion is captured actor motion retargeted to each rig.
  const rig=R.modelPivots(m);for(const name of ['walk','run']){const c=m.nativeMotion.clips.get(name);eq(c.mat.slice(0,288),c.mat.slice(-288));
   const actor={seed:41},speed=name==='run'?5.7:1.6;
   for(let f=0;f<151;f++){mockT+=40;const z=f*speed*.04;R.render(m,actor,{speed,time:mockT/1000},[2,0,z,0,[1,1,1],0,0]);assert(lastMat.every(Number.isFinite)&&lastPose[1]>=.19&&lastPose[1]<=.37);
    for(const [a,b] of [[9,10],[10,11],[15,16],[16,17]]){const p=R.pivot(lastMat,a,rig[a]),q=R.pivot(lastMat,b,rig[b]),length=Math.hypot(...rig[a].map((x,k)=>x-rig[b][k]));assert(Math.abs(Math.hypot(...p.map((x,k)=>x-q[k]))-length)<.005);}
   }
  }
  const idle=oldClip('idle',0);R.nativeMocap(idle,m);R.render(m,{}, {time:0},[2,0,3,0,[1,1,1],0,0]);eq(lastMat,idle);
  for(const [name,state]of [['carDriver',{time:0,seated:true,driving:true}],['seat',{time:0,seated:true}],['chat',{time:0,other:'chat',otherLoop:true}]]){const phase=name==='seat'?1:0,record=oldClip(name,phase);R.applyNativeRetarget(record,m.nativeMotion.retarget);R.render(m,{},state,[2,name==='carDriver'?.36:0,3,0,[1,1,1],0,0]);eq(lastMat,record);if(name==='carDriver')assert(Math.abs(lastPose[1]-.55)<1e-6);}
  console.log('PASS',id,lod?'far':'near','original native clip integrity, measured-capture walk/run, calibrated idle/seat/driver/chat, ground offset, 302 displacement-driven native phases');
 }
 assert.equal(R.referenceModelId('npc-000'),'ref-f17');assert.equal(R.referenceModelId('npc-001'),'ref-f18');assert.equal(R.referenceModelId('npc-051'),'ref-m19');assert.equal(R.referenceModelId('npc-052'),'ref-m21');console.log('PASS',draws,'actual loader and renderer draws with GPU mock.');
})().catch(e=>{console.error(e);process.exit(1)});
