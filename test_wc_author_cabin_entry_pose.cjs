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

function highSkin(m,f){
 const p0=path.join('human-v3',m.name+'.whv.gz'),b=zlib.gunzipSync(fs.existsSync(p0)?fs.readFileSync(p0):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p0+'.part'+String(i).padStart(2,'0'))))),o=R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)),d=new DataView(o.buffer);
 let max=-Infinity;for(const p of o.meta.parts)for(let k=0;k<p.vertices;k++){const a=o.base+p.offset+k*32,X=d.getFloat32(a,true),Y=d.getFloat32(a+4,true),Z=d.getFloat32(a+8,true);let v=0,total=0;for(let j=0;j<4;j++){const w=d.getUint8(a+26+j),n=d.getUint8(a+22+j)*16;v+=w*(mat[n+1]*X+mat[n+5]*Y+mat[n+9]*Z+mat[n+13]);total+=w;}if(total)max=Math.max(max,f.y+v/total*scale[1]);}return max;
}
(async()=>{let poses=0,maxInitial=-Infinity,maxSettled=-Infinity,bad=[];
 for(const id of ['milo','niko','claude','ref-f17','ref-m19']){let m;for(let i=0;i<200&&!m;i++){m=R.model(id,gl,{},A,U);await delay();}assert(m,id);
  for(const key of cx.keys)for(let i=0;i<cx.sourcefit(key).seatCount;i++){
   const f=cx.fit(key,m,{i}),row={seed:42},c={x:22,z:31,a:0,s:0},driver=i===0,roof=cx.sourcefit(key).sourceSeat[i>=2?6:5],bodyTop=cx.sourcefit(key).dimensions[1];
   // Actual actor stands, then the authoritative entry/board finishes and the
   // source-fitted local cabin supplies a different transform on the first frame.
   T+=500;R.render(m,row,{time:T/1000,speed:0},[c.x,0,c.z,c.a,[1,1,1],0,0]);T+=1;
   cx.frame(c,0,0,0);
   const state={time:T/1000,seated:true,driving:driver,cabinFootLift:f.footLift};
   if(!driver){state.carPose='carSeat';state.action=0;}
   assert(cx.skin(m,row,c,f,state,key));const initial=highSkin(m,f);
   T+=300;assert(cx.skin(m,row,c,f,state,key));const settled=highSkin(m,f);
   const excess=initial-roof,over=settled-roof;maxInitial=Math.max(maxInitial,excess);maxSettled=Math.max(maxSettled,over);poses++;
   if(excess>.005||initial-settled>.015||over>.005)bad.push({id:m.name,key,i,initial,settled,roof,bodyTop,excess,over});
  }
 }
 console.log(JSON.stringify({poses,maxInitial,maxSettled,bad:bad.slice(0,20),badCount:bad.length},null,2));
 assert.equal(bad.length,0,'Actual first seated actor must not protrude through measured source cabin roof; no standing-pose interpolation');
})().catch(err=>{console.error(err);process.exit(1)});
