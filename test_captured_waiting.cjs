const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(__dirname,'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v},drawElements:()=>++draws}, {get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,5));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv')),clips=new Map(motion.meta.clips.map(c=>[c.name,c]));
function dist(a,b){return Math.hypot(...a.map((x,k)=>x-b[k]));}
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}

assert.equal(clips.size,60);const c=clips.get('waitingCapture');assert(c.mocap.idleVariant&&c.duration===2&&c.frames===81&&c.mocap.contact.every(v=>v==='1'.repeat(81)));
const digest=require('node:crypto').createHash('sha256');for(const c of motion.meta.clips.slice(0,51)){digest.update(c.name);for(const [off,n] of [[c.offset,c.frames*288*4],[c.hand,c.frames*3*4]])digest.update(Buffer.from(motion.buffer,motion.base+off,n));}assert.equal(digest.digest('hex'),'56f8db2bb97b44353ae7cc08287946f89612852168e5c352ee47df25eb5b5a6f','51 prior source tracks byte-identical');
const raw=new Float32Array(motion.buffer,motion.base+c.offset,c.frames*288);assert.deepEqual(raw.slice(0,288),raw.slice(-288));
function diversity(id){let seed=2166136261;for(const k of String(id))seed=Math.imul(seed^k.charCodeAt(0),16777619)>>>0;return (seed%997)/997;}
const ids=Array.from({length:102},(_,i)=>i),selected=ids.filter(i=>diversity(i)<.55);assert(selected.length>35&&selected.length<75);let two=selected.slice(0,2);while(Math.abs(diversity(two[0])-diversity(two[1]))<.18)two[1]=selected[selected.indexOf(two[1])+1];
const ro=[...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0'))))],roster=process.env.MOTION_QUICK?['milo','ref-f17','ref-m19','ref-p00']:['milo','niko','claude',...ro,'ref-p00','ref-p01','ref-p02'];
(async()=>{let failures=[],sampleFrames=[],count=0;
for(const id of roster)for(const lod of id.startsWith('ref-')?[false,true]:[false]){
 let m;for(let k=0;k<200&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m),civil=/^ref-[fm]/.test(id),dt=lod?1/30:1/60,x=2,z=3;
 const actors=two.map(seed=>({seed}));const neutral={seed:ids.find(i=>diversity(i)>=.55)},state={speed:0,time:0},pose=[x,0,z,0,[1,1,1],0,0];let maxGap=0,maxPen=0,maxDrop=0,maxErr=0,maxDrift=0,maxFootStep=0,maxHandStep=0,maxDifference=0,activity=0,oldFeet=null,oldHands=null,stand=null,plants=0;
 R.render(m,neutral,state,pose);assert(!m.captureIdle);stand=R.pivot(lastMat,0,rig[0])[1]*m.scale+lastPose[1]-.19;
 for(let i=0;i<Math.round(4/dt)+1;i++){T+=1000*dt;state.time=i*dt;R.render(m,actors[0],state,pose);assert.equal(m.captureIdle,civil);let a=lastMat.slice();let pp=lastPose.slice();R.render(m,actors[1],state,pose);assert.equal(m.captureIdle,civil);let b=lastMat.slice();maxDifference=Math.max(maxDifference,...a.map((v,k)=>Math.abs(v-b[k])));count+=2;if(!civil)continue;
 const f=[11,17].map(j=>R.pivot(a,j,rig[j]).map((v,k)=>v*m.scale+(k===1?pp[1]:k===0?x:z))),h=[8,14].map(j=>R.pivot(a,j,rig[j]).map((v,k)=>v*m.scale+(k===1?pp[1]:k===0?x:z))),gap=soleMin(m,a)+(pp[1]-.19),pelvis=R.pivot(a,0,rig[0])[1]*m.scale+pp[1]-.19;
 assert(pp[0]===x&&pp[2]===z&&pp[3]===0);maxGap=Math.max(maxGap,gap);maxPen=Math.max(maxPen,-gap);maxDrop=Math.max(maxDrop,stand-pelvis);for(const [a0,b0] of [[6,7],[7,8],[12,13],[13,14],[9,10],[10,11],[15,16],[16,17]])maxErr=Math.max(maxErr,Math.abs(dist(R.pivot(a,a0,rig[a0]),R.pivot(a,b0,rig[b0]))-dist(rig[a0],rig[b0])));if(oldFeet){for(let j=0;j<2;j++){maxDrift=Math.max(maxDrift,Math.hypot(f[j][0]-oldFeet[j][0],f[j][2]-oldFeet[j][2]));maxFootStep=Math.max(maxFootStep,dist(f[j],oldFeet[j]));maxHandStep=Math.max(maxHandStep,dist(h[j],oldHands[j]));activity+=dist(h[j],oldHands[j]);plants++;}}oldFeet=f;oldHands=h;
 if(['ref-f17','ref-m19'].includes(id)&&!lod&&i%2===0)sampleFrames.push({id,t:i*dt,mat:Array.from(a),lift:pp[1]-.19});
 }
 // Same identity, same timestamp, initial phase independent of insertion order.
 T+=300;state.time=0;R.render(m,{seed:two[0]},state,pose);const rep=lastMat.slice();R.render(m,{seed:two[0]},state,pose);assert.deepEqual(rep,lastMat);
 if(!civil){assert.equal(maxDifference,0);continue;}
 // Verify walk takes precedence; then original stop survives before variant resumes.
 let actor=actors[0];for(let i=0;i<60;i++){T+=1000*dt;state.time+=dt;state.speed=1.6;R.render(m,actor,state,[x,0,z+i*dt*1.6,0,[1,1,1],0,0]);assert(!m.captureIdle);}
 let entered=0,stop=false;for(let i=0;i<Math.round(1.6/dt);i++){T+=1000*dt;state.time+=dt;state.speed=0;R.render(m,actor,state,[x,0,z+59*dt*1.6,0,[1,1,1],0,0]);if(m.captureTransition?.clip==='stopMove')stop=true;if(m.captureIdle&&!entered)entered=i*dt;}
 assert(stop);assert(entered>=.95&&entered<=1.2);
 for(const st of [{speed:0,time:0,seated:true,carPose:'carSeat',action:0,cabinFootLift:0},{speed:0,time:0,other:'wave',otherPhase:.5,otherLoop:false},{speed:0,time:0,other:'phone',otherPhase:.5,otherLoop:true}]){T+=300;R.render(m,actor,st,pose);assert(!m.captureIdle);}
 console.log(id,lod?'far':'near','gap',maxGap.toFixed(3),'pen',maxPen.toFixed(3),'drop',maxDrop.toFixed(3),'limb err',maxErr.toFixed(3),'stance drift',maxDrift.toFixed(3),'foot step',maxFootStep.toFixed(3),'hand step',maxHandStep.toFixed(3),'phase difference',maxDifference.toFixed(3),'motion',activity.toFixed(3),'contacts',plants,'stop then idle',entered.toFixed(3));
 if(maxGap>.025||maxPen>.025||maxDrop>.065||maxErr>.04||maxDrift>.015||maxFootStep>.03||maxHandStep>.045||maxDifference<.008||activity<.05)failures.push([id,lod,maxGap,maxPen,maxDrop,maxErr,maxDrift,maxFootStep,maxHandStep,maxDifference,activity]);
}
if(process.env.WC_SAMPLE_OUT)fs.writeFileSync(process.env.WC_SAMPLE_OUT,JSON.stringify(sampleFrames));console.log('RESULT',count,'actual poses',draws,'draws failures',JSON.stringify(failures),'selected',selected.length,'of 102');assert(!failures.length);})().catch(e=>{console.error(e);process.exit(1)});
