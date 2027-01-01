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
