const assert=require('node:assert/strict'),cam=require('./wc_geo_visual_camera.js');
const base=Object.freeze({e:Object.freeze([0,2.4,-4.0]),t:Object.freeze([0,1.32,0]),fov:57,off:.24});
const p={x:0,z:0,ground:0,jump:0,region:0,actor:{}};const open=()=>true;
assert.equal(cam.compose(base,p,0,0,open),base);let v=cam.compose(base,p,0,1,open);assert(v.e[0]<-.5&&Math.abs(v.e[2]+1.75)<.001);assert(v.fov===50&&Math.hypot(v.e[0],v.e[2])>=.74);assert.deepEqual(base.e,[0,2.4,-4]);
const direction=v=>{let pre=v.t.map((x,i)=>x-v.e[i]),n=Math.hypot(...pre);return pre.map(x=>x/n)};assert(Math.hypot(...direction(v).map((x,i)=>x-direction(base)[i]))<1e-10);
let c=cam.controller(),q=c.update(base,p,0,false,0,open,true);assert.equal(q.view,base);let prev=0;for(let t=20;t<=400;t+=20){q=c.update(base,p,0,true,t,open,true);assert(q.blend>=prev);prev=q.blend;}assert.equal(q.blend,1);for(let t=420;t<=800;t+=20){q=c.update(base,p,0,false,t,open,true);assert(q.blend<=prev);prev=q.blend;}assert.equal(q.blend,0);assert.equal(q.view,base);
// Simulated walls use actual adapter sweep, not game collision/targeting logic.
for(let wall=.85;wall<=3;wall+=.1){let clear=(x,y,z)=>z>-wall;let o=cam.compose(base,p,0,1,clear);assert(clear(...o.e),wall);assert(Math.hypot(o.e[0],o.e[2])>=.74||o.e[1]>2.58);}
// Block both shoulder exits by a close wall; elevated fallback avoids body.
let r=cam.compose(base,p,0,1,(x,y,z)=>Math.hypot(x,z)<.55);assert(r.e[1]>=2.58&&Math.hypot(r.e[0],r.e[2])<.001);
// No modifications to input/target state; all outputs new arrays.
assert(!Object.isFrozen(v.e));console.log('PASS visual-only transition, unchanged base camera, 22 swept wall distances and elevated no-body-overlap fallback');


// The renderer supplies the same presented view to every existing weapon ray.
// Evaluate the actual injected runtime and actual projection functions, not a
// second implementation of the camera controller.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'wc_geo_visual_camera.py'),'utf8');
const hook=src.match(/hook=b'''([\s\S]*?)'''/)[1].replace(/\\n/g,'\n');
const ray=src.match(/\n    ray=b'([^']+)'/)[1].replace('cam=camera()','cam=window.wcGeoShotCamera?.()||camera()');
const index=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const math=index.split('\n').filter(l=>/^(function (look|projection|mul)\()/.test(l)).join('\n');
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),sub=(a,b)=>a.map((v,i)=>v-b[i]),norm=a=>a.map(v=>v/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
let now=0;
const ctx=vm.createContext({window:{},performance:{now:()=>now},activated:true,roomAt:null,scene:'play',car:null,vehicleEntry:null,player:{x:0,z:0},regionIndex:0,jump:0,yaw:0,aim:false,base,geoRideDriver:()=>null,geoSwim:()=>false,heightAt:()=>0,within:()=>true,need:()=>true,wcGeoStaticPlayerCandidates:()=>[],wcGeoStaticPlayerSeparation:()=>1,PI:Math.PI,dot,sub,norm,cross,camera:()=>ctx.base});
vm.runInContext(fs.readFileSync(path.join(__dirname,'wc_geo_visual_camera.js'),'utf8')+hook+'\n'+math+'\nfunction shotRay(){const '+ray+';return {cam,dir};}\nfunction projectPoint(view,point,aspect){const m=mul(projection(aspect,view.fov,view.off),look(view.e,view.t)),p=[...point,1],q=[0,0,0,0];for(let i=0;i<4;i++)for(let j=0;j<4;j++)q[i]+=m[j*4+i]*p[j];return [q[0]/q[3],q[1]/q[3]];}',ctx);
const renderView=()=>vm.runInContext('wcGeoPresentationFrame(base)',ctx);
const shotRay=()=>vm.runInContext('shotRay()',ctx);
const projectPoint=(v,p,a)=>ctx.projectPoint(v,p,a);
assert.equal(ctx.window.wcGeoShotCamera(),null);
renderView();ctx.aim=true;
let count=0,maxOldOffset=0;
for(let h=0;h<8;h++){
 ctx.yaw=h*Math.PI/4;
 for(const pitch of [-.35,0,.3,.8]){
  const a=ctx.yaw,t=[0,1.32,0];ctx.base={e:[-Math.sin(a)*Math.cos(pitch)*4.15,t[1]+Math.sin(pitch)*4.15,-Math.cos(a)*Math.cos(pitch)*4.15],t,fov:57,off:.24};
  for(let f=0;f<6;f++){
   now+=65;const v=renderView(),r=shotRay();
   assert.deepEqual(Array.from(r.cam.e),Array.from(v.e));assert.deepEqual(Array.from(r.cam.t),Array.from(v.t));
   for(const a of [.56,1,1.78,2.4])for(const d of [2,10,40]){
    const p=r.cam.e.map((x,i)=>x+r.dir[i]*d),xy=projectPoint(v,p,a);
    assert(Math.hypot(...xy)<1e-5,JSON.stringify({h,pitch,xy}));count++;
   }
   const fwd=norm(sub(ctx.base.t,ctx.base.e)),up=cross(norm(cross(fwd,[0,1,0])),fwd);
   const old=norm(fwd.map((x,i)=>x+up[i]*ctx.base.off*Math.tan(ctx.base.fov*Math.PI/360)));
   const oldP=ctx.base.e.map((x,i)=>x+old[i]*10);
   maxOldOffset=Math.max(maxOldOffset,Math.hypot(...projectPoint(v,oldP,1.78)));
  }
 }
}
assert(maxOldOffset>.05,'regression fixture must expose old mismatch');
// The shot does not advance the camera smoothing clock, nor mutate the base view.
const cached=ctx.window.wcGeoShotCamera();now+=20;assert.equal(shotRay().cam,cached);assert.equal(shotRay().cam,cached);
for(const key of ['roomAt','car','vehicleEntry']){ctx[key]={};assert.equal(ctx.window.wcGeoShotCamera(),null);assert.equal(shotRay().cam,ctx.base);ctx[key]=null;}
ctx.scene='pause';assert.equal(ctx.window.wcGeoShotCamera(),null);ctx.scene='play';
ctx.regionIndex=1;assert.equal(ctx.window.wcGeoShotCamera(),null);ctx.regionIndex=0;
ctx.player.x=20;assert.equal(ctx.window.wcGeoShotCamera(),null);ctx.player.x=0;
ctx.player={x:0,z:0};assert.equal(ctx.window.wcGeoShotCamera(),null);
now+=20;renderView();assert(ctx.window.wcGeoShotCamera());ctx.aim=false;
for(let i=0;i<6;i++){now+=65;const v=renderView(),r=shotRay();assert.deepEqual(Array.from(r.cam.e),Array.from(v.e));}
ctx.geoSwim=()=>true;assert.equal(ctx.window.wcGeoShotCamera(),null);renderView();ctx.geoSwim=()=>false;assert.equal(ctx.window.wcGeoShotCamera(),null);
console.log('PASS '+count+' actual projection center checks, reproduced old offset, camera blending and stale-context fallback');
