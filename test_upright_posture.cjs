const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict'),path=require('node:path');
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>0};const old=process.argv[2]==='before';
const dir=path.join(__dirname,'human-v3');function read(id){let p=old&&id==='motion.whv'?path.join(__dirname,'../baseline_motion.whv.gz'):path.join(dir,id+'.gz');return zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));}
global.fetch=async url=>{let b=read(url.split('/').pop().split('?')[0]);return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let lastMat,lastPose;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,mat)=>{if(n==='wcHumanBone[0]')lastMat=new Float32Array(mat)},uniform4f:(n,...v)=>{if(n==='pose')lastPose=v}}, {get:(t,k)=>t[k]??(()=>{})});
const R=require(old?'../baseline_runtime.js':'./wc_human_v3_runtime.js'),A={p:1,n:2,c:3,m:4},U={pose:'pose'};const delay=()=>new Promise(r=>setTimeout(r,5));function dec(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}const motion=dec(read('motion.whv')),clips=new Map(motion.meta.clips.map(c=>[c.name,c]));
function soleMin(m,mat){let low=Infinity;const p=m.support;for(let i=0;i<p.length;i+=11){let y=0;for(let j=0;j<4;j++){let b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}low=Math.min(low,y*m.scale);}return low;}
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
(async()=>{let out={},maxDrop=0,maxClearance=0,pen=0,count=0,failures=[];const ids=[...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0'))))],roster=old?['milo','niko','claude','ref-m19','ref-m21','ref-f17','ref-m00']:['milo','niko','claude',...ids,'ref-p00','ref-p01','ref-p02'];
for(const id of roster)for(const lod of !old&&id.startsWith('ref-')?[false,true]:[false]){
 let m;for(let k=0;k<200&&!m;k++){m=lod?R.lodModel(id,gl,{},A,U):R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m),key=id+(lod?'-far':'');out[key]={};let idleY;
 for(const speed of [0,1.45,2.2]){
  let y=[],lean=[],lift=[],poses=[],clearance=[];const actor={seed:41},dt=lod?.04:1/60,name=old&&speed>1.8?'fastWalk':'walk',c=clips.get(name),stride=speed?R.captureStride(m,c,speed):1;let h=2166136261;for(const k of '41')h=Math.imul(h^k.charCodeAt(0),16777619)>>>0;const start=id.startsWith('ref-')?(h%997)/997:.25;
  for(let i=0;i<180;i++){T+=1000*dt;const z=i*speed*dt;R.render(m,actor,{speed,time:i*dt},[0,0,z,0,[1,1,1],0,0]);if(i<20)continue;const p=R.pivot(lastMat,0,rig[0]),head=R.pivot(lastMat,2,rig[2]),d=head.map((x,k)=>x-p[k]),sole=soleMin(m,lastMat)+lastPose[1];pen=Math.max(pen,-sole);const phase=((start+z/(stride*m.scale))%1+1)%1;
   if(speed&&(R.contactWeight(c,phase,0)===1||R.contactWeight(c,phase,1)===1))clearance.push(sole);
   y.push(p[1]*m.scale+lastPose[1]);lean.push(Math.atan2(d[2],d[1])*180/Math.PI);lift.push(lastPose[1]);poses.push({i,bones:Array.from(lastMat),lift:lastPose[1],a:0,root:y.at(-1),lean:lean.at(-1)});count++;
  }
  if(speed===0)idleY=mean(y);
  const a={standing:idleY,mean:mean(y),min:Math.min(...y),max:Math.max(...y),drop:idleY-Math.min(...y),meanDrop:idleY-mean(y),lean:mean(lean),maxLean:Math.max(...lean),minLean:Math.min(...lean),maxLift:Math.max(...lift),maxSoleGap:clearance.length?Math.max(...clearance):0,meanSoleGap:clearance.length?mean(clearance):0};
  out[key][speed]={...a,lowest:poses[y.indexOf(Math.min(...y))],sample:poses[40]};console.log(key,speed,JSON.stringify(Object.fromEntries(Object.entries(a).map(([k,v])=>[k,Math.round(v*1000)/1000]))));
  if(speed){maxDrop=Math.max(maxDrop,a.drop);maxClearance=Math.max(maxClearance,a.maxSoleGap);if(!old&&(a.drop>.11||a.meanDrop>.06||a.maxSoleGap>.065||id==='ref-m19'&&a.drop>.06||id==='milo'&&a.drop>.09))failures.push([key,speed,a]);}
 }
}fs.writeFileSync('../posture_'+(old?'before':'after')+'.json',JSON.stringify(out));console.log('RESULT',count,'steady source mesh poses, max drop',maxDrop,'max flat-contact sole gap',maxClearance,'max penetration',pen,'failures',JSON.stringify(failures));assert(old||!failures.length&&pen<.03);})().catch(e=>{console.error(e);process.exit(1)});
