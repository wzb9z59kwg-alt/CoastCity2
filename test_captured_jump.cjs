const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(__dirname,'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v},drawElements:()=>++draws}, {get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,5));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv')),clips=new Map(motion.meta.clips.map(c=>[c.name,c]));
function dist(a,b){return Math.hypot(...a.map((x,k)=>x-b[k]));}
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
// Actual runtime skeletal/shoe samples through the production renderer. The fixture
// integrates the same jump and landing physics as the game, no network/physics changes.
assert.equal(clips.size,60);
const digest=require('node:crypto').createHash('sha256');for(const c of motion.meta.clips.slice(0,43)){digest.update(c.name);for(const [off,n] of [[c.offset,c.frames*288*4],[c.hand,c.frames*3*4]])digest.update(Buffer.from(motion.buffer,motion.base+off,n));}assert.equal(digest.digest('hex'),'a22c5ece3f77418c21a081fd0219a8651a05c27b9fdb4883a78abf66efd6f83d','all 43 published motion and hand tracks must be preserved');
for(const n of ['jumpCapture','landCapture'])assert(clips.get(n).mocap.action);
const ro=[...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0'))))],roster=process.env.MOTION_QUICK?['milo','niko','claude','ref-f17','ref-m19']:['milo','niko','claude',...ro,'ref-p00','ref-p01','ref-p02'];
(async()=>{let failures=[],sampleFrames=[],count=0,kn=Infinity,bad=0;
for(const id of roster)for(const lod of id.startsWith('ref-')?[false,true]:[false]){
 let m;for(let k=0;k<200&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m);let maxPen=0,maxGap=0,maxErr=0,maxStep=0,maxPelvis=0,oldFeet=null,landMin=Infinity,stand=null;
 const actor={seed:41},dt=lod?1/30:1/60;let x=0,z=0,jump=0,jv=0,landing=0,ws=0;const moving=!!process.env.MOTION_MOVING,landingDuration=process.env.MOTION_PEACEFUL?.24:.32;
 for(let i=0;i<Math.round(2.4/dt)+1;i++){
  const t=i*dt;let state={speed:0,time:T/1000};if(t>=.50&&t<.50+dt){jv=4.5;}
  if(jump||jv){jump+=jv*dt;jv-=10*dt;if(jump<=0){jump=jv=0;landing=landingDuration;}}
  if(jump>0||jv>0)state.jump=Math.max(0,Math.min(1,(4.5-jv)/9));else if(landing>0){state.land=1-Math.max(0,Math.min(1,landing/landingDuration));landing=Math.max(0,landing-dt);}
  if(moving&&t>.25&&t<1.90){state.speed=1.6;z+=state.speed*dt;}
  T+=1000*dt;state.time=T/1000;
  R.render(m,actor,state,[x,jump,z,0,[1,1,1],0,0]);assert(lastMat.every(Number.isFinite));if(state.jump!=null||state.land!=null)assert.equal(m.captureSourceClip,['milo','niko','claude'].includes(id)?state.jump!=null?'heroJumpCapture':'heroLandCapture':null);assert(lastPose[0]===x&&lastPose[2]===z&&(state.jump==null&&state.land==null||Math.abs(lastPose[1]-.19-jump)<.00001),'actor world offset/height unexpectedly changed');
  const f=[11,17].map(j=>R.pivot(lastMat,j,rig[j]).map((v,k)=>v*m.scale+(k===1?lastPose[1]:k===2?z:0))),gap=soleMin(m,lastMat)+(lastPose[1]-.19-jump),pelvis=R.pivot(lastMat,0,rig[0])[1]*m.scale;
  if(!stand&&t>.15&&t<.25)stand=pelvis;
  if(state.jump!=null||state.land!=null){if(['milo','niko','claude'].includes(id))for(const [h,k,f] of [[9,10,11],[15,16,17]]){const [H,K,F]=[h,k,f].map(q=>R.pivot(lastMat,q,rig[q]));const U=F.map((q,i)=>q-H[i]),L=Math.hypot(...U);for(let n=0;n<3;n++)U[n]/=L;const D=K.map((q,i)=>q-H[i]),Q=D.reduce((s,q,i)=>s+q*U[i],0),N=D.map((q,i)=>q-Q*U[i]),Z=Math.sqrt(Math.max(1e-8,1-U[2]*U[2]));const k0=N[2]/Z;kn=Math.min(kn,k0);if(k0<-.008)bad++;}maxGap=Math.max(maxGap,gap);maxPen=Math.max(maxPen,-gap);if(state.land!=null)landMin=Math.min(landMin,pelvis);if(stand)maxPelvis=Math.max(maxPelvis,Math.abs(pelvis-stand));for(const [a,b] of [[9,10],[10,11],[15,16],[16,17]])maxErr=Math.max(maxErr,Math.abs(dist(R.pivot(lastMat,a,rig[a]),R.pivot(lastMat,b,rig[b]))-dist(rig[a],rig[b])));}
  if(oldFeet&&t>.4&&t<1.9)maxStep=Math.max(maxStep,...f.map((p,k)=>dist(p,oldFeet[k])/dt));oldFeet=f;
  if(['milo','ref-f17','ref-m19'].includes(id)&&!lod&&i%2===0)sampleFrames.push({id,t,jump,phase:state.jump??state.land??null,land:state.land!=null,mat:Array.from(lastMat),lift:lastPose[1]-.19});count++;
 }
 T+=220;R.render(m,actor,{seated:true,driving:true,time:0},[0,.36,0,0,[1,1,1],0,0]);T+=220;R.render(m,actor,{seated:true,driving:true,time:0},[0,.36,0,0,[1,1,1],0,0]);const c=clips.get('carDriver'),exp=new Float32Array(motion.buffer,motion.base+c.offset,288).slice();if(m.nativeMotion)R.applyNativeRetarget(exp,m.nativeMotion.retarget);assert(Math.max(...exp.map((v,k)=>Math.abs(v-lastMat[k])))<.00003&&Math.abs(lastPose[1]-.55)<.00001);
 console.log(id,lod?'far':'near','gap',maxGap.toFixed(3),'penetration',maxPen.toFixed(3),'length error',maxErr.toFixed(3),'foot speed',maxStep.toFixed(2),'landing compression',(stand-landMin).toFixed(3),'pelvis range',maxPelvis.toFixed(3));if(maxGap>.025||maxPen>.025||maxErr>.045||maxStep>12||stand-landMin<.01||stand-landMin>.30)failures.push([id,lod,maxGap,maxPen,maxErr,maxStep,stand-landMin]);
}
if(process.env.WC_SAMPLE_OUT)fs.writeFileSync(process.env.WC_SAMPLE_OUT,JSON.stringify(sampleFrames));assert.equal(bad,0);console.log('SIGNED KNEE',kn,bad);console.log('RESULT',count,'actual poses',draws,'draws','failures',JSON.stringify(failures));assert(!failures.length);})().catch(e=>{console.error(e);process.exit(1)});
