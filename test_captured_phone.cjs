const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(__dirname,'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v},drawElements:()=>++draws}, {get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,5));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv')),clips=new Map(motion.meta.clips.map(c=>[c.name,c]));
function dist(a,b){return Math.hypot(...a.map((x,k)=>x-b[k]));}
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}

assert.equal(clips.size,60);const c=clips.get('phoneCapture'),D=c.duration;assert(c.mocap.phone&&D===5.125&&D===clips.get('phone').duration&&c.frames===206&&c.mocap.contact.every(v=>v==='1'.repeat(206)));
const digest=require('node:crypto').createHash('sha256');for(const c of motion.meta.clips.slice(0,52)){digest.update(c.name);for(const [off,n] of [[c.offset,c.frames*288*4],[c.hand,c.frames*3*4]])digest.update(Buffer.from(motion.buffer,motion.base+off,n));}assert.equal(digest.digest('hex'),'2e609daadde9bca382a644fca67ef0e829a26d1b7996cd30419358d6b42210fc','52 prior tracks exact');
const raw=new Float32Array(motion.buffer,motion.base+c.offset,c.frames*288);assert.deepEqual(raw.slice(0,288),raw.slice(-288));
const ro=[...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0'))))],roster=process.env.MOTION_QUICK?['milo','ref-f17','ref-m19','ref-p00']:['milo','niko','claude',...ro,'ref-p00','ref-p01','ref-p02'];
(async()=>{let failures=[],sampleFrames=[],count=0;
for(const id of roster)for(const lod of id.startsWith('ref-')?[false,true]:[false]){
 let m;for(let k=0;k<200&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m),dt=lod?1/30:1/60,x=2,z=3;
 const actor={seed:41},pose=[x,0,z,0,[1,1,1],0,0];let maxGap=0,maxPen=0,maxDrop=0,maxErr=0,maxDrift=0,maxFootStep=0,maxHandStep=0,activity=0,oldFeet=null,oldHands=null,stand=null,plants=0,minSeparation=Infinity,maxSeparation=0,minHandZ=Infinity,maxHandZ=0,oldTorso=null,transitionMax=0;
 for(let i=0;i<Math.round((D*2+1.2)/dt)+1;i++){T+=1000*dt;const t=i*dt,d=t-.6,ph=d>=0&&d<D*2,state={speed:0,time:t};if(ph){state.other='phone';state.otherLoop=true;state.otherPhase=d;}R.render(m,actor,state,pose);assert.equal(m.capturePhone,ph);assert(lastMat.every(Number.isFinite));
 const f=[11,17].map(j=>R.pivot(lastMat,j,rig[j]).map((v,k)=>v*m.scale+(k===1?lastPose[1]:k===0?x:z))),h=[8,14].map(j=>R.pivot(lastMat,j,rig[j]).map((v,k)=>v*m.scale+(k===1?lastPose[1]:k===0?x:z))),gap=soleMin(m,lastMat)+(lastPose[1]-.19),pelvis=R.pivot(lastMat,0,rig[0])[1]*m.scale+lastPose[1]-.19,torso=R.pivot(lastMat,1,rig[1]).map((v,k)=>v*m.scale+(k===1?lastPose[1]:k===0?x:z));
 if(!ph&&stand===null&&t>.3)stand=pelvis;
 assert(lastPose[0]===x&&lastPose[2]===z&&lastPose[3]===0);
 if(ph){maxGap=Math.max(maxGap,gap);maxPen=Math.max(maxPen,-gap);if(stand!==null)maxDrop=Math.max(maxDrop,stand-pelvis);for(const [a,b] of [[6,7],[7,8],[12,13],[13,14],[9,10],[10,11],[15,16],[16,17]])maxErr=Math.max(maxErr,Math.abs(dist(R.pivot(lastMat,a,rig[a]),R.pivot(lastMat,b,rig[b]))-dist(rig[a],rig[b])));
 if(d>.3){const sep=dist(h[0],h[1]);minSeparation=Math.min(minSeparation,sep);maxSeparation=Math.max(maxSeparation,sep);for(const hand of h){minHandZ=Math.min(minHandZ,hand[2]-torso[2]);maxHandZ=Math.max(maxHandZ,hand[2]-torso[2]);}if(oldHands)activity+=dist(h[0],oldHands[0])+dist(h[1],oldHands[1]);}
 if(oldFeet&&d>.35){for(let j=0;j<2;j++){maxDrift=Math.max(maxDrift,Math.hypot(f[j][0]-oldFeet[j][0],f[j][2]-oldFeet[j][2]));maxFootStep=Math.max(maxFootStep,dist(f[j],oldFeet[j]));maxHandStep=Math.max(maxHandStep,dist(h[j],oldHands[j]));plants++;}}
 }
 if(oldHands&&(d<.3||d>D*2)){const step=Math.max(...h.map((p,j)=>dist(p,oldHands[j])));transitionMax=Math.max(transitionMax,step);if(step>.12)console.log('STEP',id,lod,d.toFixed(5),step.toFixed(4));}
 if(['milo','ref-f17','ref-m19'].includes(id)&&!lod&&i%2===0&&d<2)sampleFrames.push({id,t,d,mat:Array.from(lastMat),lift:lastPose[1]-.19});
 oldFeet=f;oldHands=h;oldTorso=torso;count++;
 }
 // Old non-looping phone fallback remains unchanged and moving/cabin states never select new capture.
 for(const st of [{speed:1,time:0,other:'phone',otherPhase:0,otherLoop:true},{speed:0,time:0,other:'phone',otherPhase:0,otherLoop:false},{speed:0,time:0,seated:true,carPose:'carSeat',action:0,cabinFootLift:0}]){T+=300;R.render(m,actor,st,pose);assert(!m.capturePhone);}
 console.log(id,lod?'far':'near','gap',maxGap.toFixed(3),'pen',maxPen.toFixed(3),'drop',maxDrop.toFixed(3),'limb err',maxErr.toFixed(3),'stance drift',maxDrift.toFixed(3),'foot step',maxFootStep.toFixed(3),'hand step',maxHandStep.toFixed(3),'transition step',transitionMax.toFixed(3),'hand separation',minSeparation.toFixed(3),maxSeparation.toFixed(3),'hand forward',minHandZ.toFixed(3),maxHandZ.toFixed(3),'motion',activity.toFixed(3),'contacts',plants);
 if(maxGap>.025||maxPen>.025||maxDrop>.065||maxErr>.04||maxDrift>.015||maxFootStep>.03||maxHandStep>.045||transitionMax>.12||minSeparation<.055||maxSeparation>.37||minHandZ<.09||maxHandZ>.65||activity<.05)failures.push([id,lod,maxGap,maxPen,maxDrop,maxErr,maxDrift,maxFootStep,maxHandStep,transitionMax,minSeparation,maxSeparation,minHandZ,maxHandZ,activity]);
}
if(process.env.WC_SAMPLE_OUT)fs.writeFileSync(process.env.WC_SAMPLE_OUT,JSON.stringify(sampleFrames));console.log('RESULT',count,'actual poses',draws,'draws failures',JSON.stringify(failures));assert(!failures.length);})().catch(e=>{console.error(e);process.exit(1)});
