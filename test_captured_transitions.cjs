const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(__dirname,'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v},drawElements:()=>++draws}, {get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,5));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv')),clips=new Map(motion.meta.clips.map(c=>[c.name,c]));
function dist(a,b){return Math.hypot(...a.map((x,k)=>x-b[k]));}
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
const names=['startMove','stopMove','turnRight','turnLeft'];
(async()=>{
assert.equal(clips.size,52);for(const n of names){const c=clips.get(n);assert(c.mocap.transition&&c.mocap.removedRootMotion&&c.mocap.contact.every(v=>v.length===c.frames&&v.includes('1')));const frames=new Float32Array(motion.buffer,motion.base+c.offset,c.frames*288);assert(frames.every(Number.isFinite));assert.notDeepEqual(frames.slice(0,288),frames.slice(-288),'non-looping transition unexpectedly identical');}
assert(Math.abs(clips.get('turnRight').mocap.turnAngle-Math.PI/2)<.05&&Math.abs(clips.get('turnLeft').mocap.turnAngle+Math.PI/2)<.05);
const ids=[...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0'))))],roster=process.env.MOTION_QUICK?['milo','ref-f17']:['milo','niko','claude',...ids,'ref-p00','ref-p01','ref-p02'];let cnt=0,pen=0,lengthErr=0,maxJump=0,maxHoriz=0,failed=[],counts=Object.fromEntries(names.map(x=>[x,0])),frames=[];
for(const id of roster)for(const lod of id.startsWith('ref-')?[false,true]:[false]){
 let m;for(let k=0;k<200&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m);let maxPen=0,maxErr=0,maxStep=0,maxH=0,oldFeet=null,x=0,z=0;
 const actor={seed:41},dt=lod?.04:1/60,seen=new Set(),maxWeights={};
 for(let i=0;i<Math.round(4.5/dt)+1;i++){
  const t=i*dt;let speed=t<.30||t>=3.65?0:Math.min(1.6,(t-.30)*9);
  let a=t<1.10?0:t<1.50?(t-1.10)/.40*Math.PI/2:t<2.10?Math.PI/2:t<2.50?(1-(t-2.10)/.40)*Math.PI/2:0;
  T+=1000*dt;x+=Math.sin(a)*speed*dt;z+=Math.cos(a)*speed*dt;const where=[x,0,z,a,[1,1,1],0,0],state={speed,time:T/1000,gait:t*6};R.render(m,actor,state,where);assert(lastMat.every(Number.isFinite));assert(lastPose[0]===x&&lastPose[2]===z&&lastPose[3]===a,'animation changed actual actor translation/heading');
  const tr=m.captureTransition;if(tr){assert(names.includes(tr.clip)&&tr.phase>=0&&tr.phase<1&&tr.weight>=0&&tr.weight<=1);seen.add(tr.clip);counts[tr.clip]++;maxWeights[tr.clip]=Math.max(maxWeights[tr.clip]||0,tr.weight);}
  const feet=[11,17].map(j=>R.pivot(lastMat,j,rig[j])).map(p=>[x+(Math.cos(a)*p[0]+Math.sin(a)*p[2])*m.scale,p[1]*m.scale+lastPose[1],z+(-Math.sin(a)*p[0]+Math.cos(a)*p[2])*m.scale]);if(oldFeet&&i>1){let e=Math.max(...feet.map((f,k)=>dist(f,oldFeet[k])/dt)),h=Math.max(...feet.map((f,k)=>Math.hypot(f[0]-oldFeet[k][0],f[2]-oldFeet[k][2])/dt));maxStep=Math.max(maxStep,e);maxH=Math.max(maxH,h);if(process.env.MOTION_QUICK&&e>7)console.log('SPIKE',id,t,speed,a,tr,e,h);}oldFeet=feet;
  maxPen=Math.max(maxPen,-soleMin(m,lastMat)-(lastPose[1]-.19));
  if(speed>.22||tr?.clip==='stopMove'&&tr.weight>.15)for(const [a,b] of [[9,10],[10,11],[15,16],[16,17]])maxErr=Math.max(maxErr,Math.abs(dist(R.pivot(lastMat,a,rig[a]),R.pivot(lastMat,b,rig[b]))-dist(rig[a],rig[b])));
  if(['milo','ref-f17','ref-m19'].includes(id)&&!lod&&i%8===0)frames.push({id,t,x,z,a,transition:tr,mat:Array.from(lastMat),lift:lastPose[1]-.19});cnt++;
 }
 T+=100;R.render(m,actor,{seated:true,driving:true,time:0},[x,.36,z,0,[1,1,1],0,0]);assert.equal(m.captureTransition,null);
 T+=220;R.render(m,actor,{seated:true,driving:true,time:0},[x,.36,z,0,[1,1,1],0,0]);const c=clips.get('carDriver'),exp=new Float32Array(motion.buffer,motion.base+c.offset,288).slice();if(m.nativeMotion)R.applyNativeRetarget(exp,m.nativeMotion.retarget);assert(Math.max(...exp.map((v,k)=>Math.abs(v-lastMat[k])))<.00003&&Math.abs(lastPose[1]-.55)<.00001);
 console.log(id,lod?'far':'near','events',[...seen].join(','),'weights',Object.values(maxWeights).map(x=>x.toFixed(2)).join(','),'pen',maxPen.toFixed(3),'length error',maxErr.toFixed(3),'max foot speed',maxStep.toFixed(2),'horizontal',maxH.toFixed(2));pen=Math.max(pen,maxPen);lengthErr=Math.max(lengthErr,maxErr);maxJump=Math.max(maxJump,maxStep);maxHoriz=Math.max(maxHoriz,maxH);
 if(names.some(k=>!seen.has(k)||maxWeights[k]<.4)||maxPen>.03||maxErr>.045||maxStep>9||maxH>8)failed.push([id,lod,maxPen,maxErr,maxStep,maxH,[...seen]]);
}
fs.writeFileSync('../transition_samples.json',JSON.stringify(frames));console.log('RESULT',cnt,'actual transition/locomotion frames',draws,'draw calls,',ids.length,'civilian appearance types,',counts,'max penetration',pen,'max leg error',lengthErr,'max foot speed',maxJump,'max horizontal',maxHoriz,'failures',JSON.stringify(failed));assert(!failed.length,'transition geometry bounds/events');
})().catch(e=>{console.error(e);process.exit(1)});
