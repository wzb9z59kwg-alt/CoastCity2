const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert'),path=require('path'),Module=require('module');
const s=fs.readFileSync(0,'utf8');const part=(a,b)=>{let x=s.indexOf(a),y=s.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return s.slice(x,y);};
const rt=part('const WCHumanV3=(()=>{',"if(typeof module!=='undefined'&&module.exports)module.exports=WCHumanV3;")+"\nmodule.exports=WCHumanV3;";
let T=1000;global.performance={now:()=>T};global.location={search:'?world=newcity'};global.window={wcV3GeoOffset:()=>.19};
global.fetch=async url=>{let p=path.join('human-v3',url.split('/').pop().split('?')[0]+'.gz'),b=zlib.gunzipSync(fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+'.part'+String(i).padStart(2,'0')))));return{ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};};global.Image=class{set src(s){queueMicrotask(()=>this.onload())}};
let mat,pose,bend,scale,grip=0,drawGrip=0,draws=0;const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),uniformMatrix4fv:(n,_t,v)=>{if(n==='wcHumanBone[0]')mat=new Float32Array(v)},uniform4f:(n,...v)=>{if(n==='pose')pose=v},uniform2f:(n,...v)=>{if(n==='bend')bend=v},uniform3fv:(n,v)=>{if(n==='scale')scale=v},uniform1f:(n,v)=>{if(n==='wcHumanGrip')grip=v},drawElements:()=>{drawGrip=grip;++draws}}, {get:(t,k)=>t[k]??(()=>{})});
const mod=new Module('cab-runtime');mod._compile(rt,'cab-runtime.js');const R=mod.exports,A={p:1,n:2,c:3,m:4},U={pose:'pose',bend:'bend',scale:'scale'},delay=()=>new Promise(r=>setTimeout(r,5));
const cx=vm.createContext({console,Math,performance:global.performance,window:{coastCity63:{wheel:o=>({steer:o.s})}},car:null,white:[1,1,1],unit:[1,1,1],R,bound:null});
// Actual narrow bridge must capture the private runtime inside its closure.
const cabinBridge=part('window.wcV3RenderCabin=function','window.wcV3DrawDriver=function');
vm.runInContext('(()=>{const WCHumanV3=R;'+cabinBridge+'})();',cx);delete cx.R;
assert.equal(vm.runInContext('typeof WCHumanV3',cx),'undefined','runtime must not be global');
assert.equal(typeof cx.window.wcV3RenderCabin,'function');
let code=part('const wcMoreSourceFits=','function wcMoreWheelFitRow(')+part('const wcCabinHumanBounds=','const wcTrafficOccupantsCache=')+part('const wcGeoLeadCabinBounds=','function wcTrafficCabinView(')+part('function carLightPoint(','function signalSides(')+part('function wcVehicleLampPoint(','function extraDrawCar(')+part('const wcCabinMotionFrames=','function wcDrawCarOccupant(');
vm.runInContext(code+'\nthis.fit=wcTrafficCabinFit;this.frame=wcCabinMotionFrame;this.seat=wcCabinMotionSeat;this.state=wcCabinSteeringState;this.targets=wcCabinSteeringPose;this.orientation=wcCabinWheelOrientation;this.rx=wcCabinRx;this.ry=wcCabinRy;this.rz=wcCabinRz;this.keys=Object.keys(wcTrafficCabins);this.bodyfit=wcMoreBodyFitPoint;this.sourcefit=wcMoreVehicleFit;this.skin=wcCabinMotionSkin;',cx);
const tiny=JSON.parse(part('const wcMoreTinyCabinBank=',';\n// WC_TINY_SOURCE_CABINS_END').slice('const wcMoreTinyCabinBank='.length));cx.wcMoreTinyCabinBank=tiny;
function dist(a,b){return Math.hypot(...a.map((v,k)=>v-b[k]));}
function actualPalm(m,w){const o=w*16,src=m.handRest?.[w],p=src&&src[3]>0?src.slice(0,3).map(v=>v/src[3]):[w===8?.5115:-.5115,.99985,.27425];return [0,1,2].map(k=>mat[o+k]*p[0]+mat[o+4+k]*p[1]+mat[o+8+k]*p[2]+mat[o+12+k]);}
(async()=>{let maxErr=0,maxLen=0,maxRot=0,maxWorld=0,maxById={},shoeMin=Infinity,feetBad=[],poses=0,examples=[];
 for(const id of ['milo','niko','claude','ref-f17','ref-m19']){let m;for(let i=0;i<200&&!m;i++){m=R.model(id,gl,{},A,U);await delay();}assert(m,id);const rig=R.modelPivots(m);
 for(const key of cx.keys)for(let i=0;i<(['sport','hyper'].includes(key)?2:4);i++){
 const f=cx.fit(key,m,{i}),row={seed:42},c={x:22,z:31,a:.7,s:0},driver=i===0;
 for(const steer of [-.5,0,.5])for(const [pitch,roll] of [[0,0],[.4,.8],[-1.2,2.4],[.2,Math.PI]]){
 c.s=steer;const originalFloor=cx.bodyfit(key,0,(cx.sourcefit(key)?.sourceFloor??tiny[key].floor)*.001,0)[1];const w=cx.state(c,key),frame=cx.frame(c,3,pitch,roll),where=cx.seat(c,f),state={time:T/1000,seated:true,driving:driver,cabinFootLift:f.footLift};
 if(!driver){state.carPose='carSeat';state.action=0;}
 T+=200;assert(cx.skin(m,row,c,f,state,key));assert.equal(drawGrip,driver?2:0);poses++;const floor=driver?f.y+state.cabinFloor*f.size[1]*m.scale-.012:originalFloor;
 assert(mat.every(Number.isFinite)&&pose.every(Number.isFinite));assert(dist(bend,[pitch,roll])<1e-8);
 assert(dist([pose[0],pose[1]-.19,pose[2]],[where[0],where[1],where[2]])<1e-7);
 const tr=v=>cx.ry(cx.rz(cx.rx(v,pitch),roll),c.a),p=tr([f.x,f.y,f.z]);maxWorld=Math.max(maxWorld,dist([p[0]+c.x,p[1]+3,p[2]+c.z],[where[0],where[1],where[2]]));
 const o=cx.orientation(c.a,pitch,roll,w.tilt,w.angle),a=v=>cx.ry(cx.rz(cx.rx(v,o[1]),o[2]),o[0]),b=v=>cx.ry(cx.rz(cx.rx(cx.rx(cx.rz(v,w.angle),w.tilt),pitch),roll),c.a);
 for(const e of [[1,0,0],[0,1,0],[0,0,1]])maxRot=Math.max(maxRot,dist(a(e),b(e)));
 {let lo=Infinity,maxZ=-Infinity,minZ=Infinity,maxX=0;for(let n=0;n<m.support.length;n+=11){const q=m.support;let pt=[0,0,0];for(let j=0;j<4;j++){const b=q[n+3+j],w=q[n+7+j];for(let k=0;k<3;k++)pt[k]+=w*(mat[b+k]*q[n]+mat[b+4+k]*q[n+1]+mat[b+8+k]*q[n+2]+mat[b+12+k]);}const y=f.y+pt[1]*scale[1],x=f.x+pt[0]*scale[0],z=f.z+pt[2]*scale[2];lo=Math.min(lo,y);maxZ=Math.max(maxZ,z);minZ=Math.min(minZ,z);maxX=Math.max(maxX,Math.abs(x));}shoeMin=Math.min(shoeMin,lo);if(lo<floor-.003)feetBad.push([id,key,i,lo,floor,minZ,maxZ,maxX]);if(lo<floor-.003){}for(const [a,b] of [[9,10],[10,11],[15,16],[16,17]])maxLen=Math.max(maxLen,Math.abs(dist(R.pivot(mat,a,rig[a]),R.pivot(mat,b,rig[b]))-dist(rig[a],rig[b])));}if(driver){const e=Math.max(dist(actualPalm(m,8),state.cabinSteering[0]),dist(actualPalm(m,14),state.cabinSteering[1]));maxErr=Math.max(maxErr,e);maxById[id]=Math.max(maxById[id]||0,e);if(e>.015&&pitch===0&&roll===0)examples.push([id,key,steer,e]);for(const [u,v] of [[6,7],[7,8],[12,13],[13,14]])maxLen=Math.max(maxLen,Math.abs(dist(R.pivot(mat,u,rig[u]),R.pivot(mat,v,rig[v]))-dist(rig[u],rig[v])));}
 }
 }}
 console.log(JSON.stringify({poses,draws,maxErr,maxLen,maxRot,maxWorld,maxById,shoeMin,feetBad,examples:examples.slice(0,30)}));assert(maxRot<1e-6&&maxWorld<1e-6&&maxLen<1e-5&&maxErr<.015&&feetBad.length===0);
})().catch(err=>{console.error(err);process.exit(1)});
