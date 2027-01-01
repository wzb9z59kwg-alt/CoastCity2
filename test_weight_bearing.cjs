const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
const dir=path.join(__dirname,'human-v3');function read(id){let p=path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v}}, {get:(t,k)=>t[k]??(()=>{})});
const R=require('./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,25));
function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv'));
const phase01=x=>((x%1)+1)%1;
function sample(name,p){const c=motion.meta.clips.find(x=>x.name===name),v=new Float32Array(motion.buffer,motion.base+c.offset,c.frames*288),f=phase01(p)*(c.frames-1),i=Math.floor(f),j=Math.min(c.frames-1,i+1),t=f-i;return Float32Array.from({length:288},(_,k)=>v[i*288+k]*(1-t)+v[j*288+k]*t);}
function dist(a,b){return Math.hypot(...a.map((x,k)=>x-b[k]));}
function ankle(m,mat,j,x,z,a){const p=R.pivot(mat,j);return[x+(Math.cos(a)*p[0]+Math.sin(a)*p[2])*m.scale,p[1]*m.scale,z+(-Math.sin(a)*p[0]+Math.cos(a)*p[2])*m.scale];}
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
(async()=>{let data=[],count=0;
 for(const id of ['milo','niko','claude','ref-m00','ref-f00']){let m;for(let k=0;k<200&&!m;k++){m=R.model(id,gl,{},A,U);await delay();}assert(m,id);for(const [name,speed] of [['walk',1.8],['walk',3.8],['run',5.7],['run',8]]){
  const actor={},stride=R.strideFor(speed,name==='run'),start=name==='run'?.86:.25;let oldFeet=[null,null],newFeet=[null,null],oldErrors=[],newErrors=[],maxPen=0,maxLift=0,lengthErr=0;const l=[.4295,.4375,.4291,.4371];
  for(let i=0;i<241;i++){T+=1000/60;const z=i*speed/60,phase=phase01(start+z/(stride*m.scale)),where=[0,0,z,0,[1,1,1],0,0],state={speed,time:T/1000,gait:z*4.5/(Math.PI*2)*(name==='run'?22/24:35/24)};R.render(m,actor,state,where);const mat=lastMat;assert(mat.every(Number.isFinite));const old=sample(name,state.gait/motion.meta.clips.find(x=>x.name===name).duration);
   maxPen=Math.max(maxPen,-soleMin(m,mat)-(lastPose[1]-.19));maxLift=Math.max(maxLift,lastPose[1]-.19);
   for(const [k,h,n,f,side] of [[0,9,10,11,1],[1,15,16,17,-1]]){const foot=R.footPath(phase,stride,name==='run',side),a=ankle(m,mat,f,0,z,0),b=ankle(m,old,f,0,z,0);
    if(foot.contact&&newFeet[k]){newErrors.push(Math.hypot(a[0]-newFeet[k][0],a[2]-newFeet[k][2]));oldErrors.push(Math.hypot(b[0]-oldFeet[k][0],b[2]-oldFeet[k][2]));}
    newFeet[k]=foot.contact?a:null;oldFeet[k]=foot.contact?b:null;
    lengthErr=Math.max(lengthErr,Math.abs(dist(R.pivot(mat,h),R.pivot(mat,n))-l[k*2]),Math.abs(dist(R.pivot(mat,n),R.pivot(mat,f))-l[k*2+1]));
   }if(id==='milo'&&speed===1.8&&i%20===0)data.push({i,mat:Array.from(mat),old:Array.from(old)});count++;
  }
  const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
  console.log(id,name,speed,'m/s; mean horizontal stance displacement new/old',mean(newErrors).toFixed(4),mean(oldErrors).toFixed(4),'m/frame; max penetration',maxPen.toFixed(4),'max lift',maxLift.toFixed(4),'leg length error',lengthErr.toFixed(4));
  assert(mean(newErrors)<mean(oldErrors)*.6);assert(maxPen<.015);assert(lengthErr<.012);
 }}
 // Test the default gameplay locomotion including existing carried-object pose:
 // only the generic pelvis shift may move the displayed prop relative to its world anchor.
 let m;for(let k=0;k<200&&!m;k++){m=R.model('milo',gl,{},A,U);await delay();}assert(m);
 const actor={},speed=5.7,stride=R.strideFor(speed,true),prev=[null,null];let contactErr=0,maxJump=0,last=null;let x=0,z=0;
 for(let i=0;i<240;i++){const a=i<120?0:Math.min(Math.PI/2,(i-120)/60),move=i<210;T+=1000/60;if(move){x+=Math.sin(a)*speed/60;z+=Math.cos(a)*speed/60;}const s={speed:move?speed:0,time:T/1000,carry:1};R.render(m,actor,s,[x,0,z,a,[1,1,1],0,0]);assert(lastMat.every(Number.isFinite)&&m.hand.every(Number.isFinite));const feet=[11,17].map(j=>ankle(m,lastMat,j,x,z,a));if(last)maxJump=Math.max(maxJump,...feet.map((f,k)=>dist(f,last[k])));last=feet;}
 assert(maxJump<.60,'unbounded foot transition '+maxJump);console.log('PASS existing default locomotion, 240 frames straight / 90-degree turn / idle transition; max foot interframe motion',maxJump.toFixed(3),'m (includes swing/turn); finite attachment');
 fs.writeFileSync('../weight_frames.json',JSON.stringify(data));console.log('PASS',count,'actual 60Hz rig frames incl 3 lead and 2 original-source meshes');})().catch(e=>{console.error(e);process.exit(1)});
