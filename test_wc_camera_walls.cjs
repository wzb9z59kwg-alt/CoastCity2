const assert=require('node:assert/strict'),W=require('./wc_camera_walls.js');
const near=(a,b,e=.0001)=>assert(Math.abs(a-b)<e,[a,b]);
const wall=(x,z,a=0,w=4,d=.02,h=3)=>W.rect({x,z,a,w,d,h});
const p=[0,1.4,0],e=[0,1.4,-5],f=wall(0,-2);
let r=W.path(p,e,[f]);near(r.e[2],-1.725);assert(W.path(r.e,r.e,[f]).fraction===1);
assert(W.path([0,5,0],[0,5,-5],[f]).fraction===1,'roof already below');
const rotated=wall(0,-2,Math.PI/4);r=W.path(p,e,[rotated]);assert(r.fraction>0&&r.fraction<.40);assert(W.path(r.e,r.e,[rotated]).fraction===1);
const hole={b:[-5,-5,5,5],rings:[[[-5,-5],[5,-5],[5,5],[-5,5]],[[-2,-2],[-2,2],[2,2],[2,-2]]],bottom:0,top:4};
assert(W.path(p,[1,1.4,1],[hole]).fraction===1,'safe courtyard');
r=W.path(p,[0,1.4,4],[hole]);near(r.e[2],1.735);
r=W.path([0,1.4,-1.80],[0,1.4,0],[f]);assert.equal(r.fraction,1,'escape starting in padding');
assert(W.path([0,1.4,-1.80],[0,1.4,-4],[f]).fraction<.01,'cannot cross actual wall from margin');
let samples=0;const hit=(point,row)=>W.path(point,point,[row]).fraction<1;
for(let i=0;i<2000;i++){
 const a=i*1.173,b=i*.732,x=2*Math.sin(i*.735),z=-2+Math.cos(i*.631)*1.5,row=wall(x,z,a,.5+Math.abs(Math.sin(i))*4,.012+Math.abs(Math.cos(i))*.5,2.4);
 const start=[Math.sin(b)*6,1.2,Math.cos(b)*6],end=[-start[0]*.85,1.4,-start[2]*.85];
 if(hit(start,row))continue;
 const res=W.path(start,end,[row]);assert(!hit(res.e,row),'returned eye inside wall '+i);
 // An independent dense path oracle catches missed thin/rotated walls.
 const len=Math.hypot(...end.map((v,k)=>v-start[k]));let first=1;
 for(let j=1;j<=Math.ceil(len/.025);j++){const u=Math.min(1,j*.025/len),v=start.map((x,k)=>x+(end[k]-x)*u);if(hit(v,row)){first=u;break;}}
 assert(res.fraction<=first+.026/len,'sweep tunneled wall '+i);samples++;
}
const C=W.controller(),base={e:[0,1.4,-5],t:[0,1.4,0],fov:57,off:.24},key={};
let view=C.update(base,p,[],null,1000,key);assert.deepEqual(view,base);
view=C.update(base,p,[f],null,1016,key);assert(view.e[2]>-2&&view.e[2]<-1.6);const close=view.e[2];
view=C.update(base,p,[],null,1032,key);assert(view.e[2]<close&&view.e[2]>-3,'must recover smoothly');
for(let i=0;i<180;i++)view=C.update(base,p,[],null,1048+i*16,key);
near(view.e[2],-5,.005);assert.equal(view.fov,57);assert.equal(view.off,.24);
const eye={e:[0,1.4,-4],t:[2,1.7,12],fov:72,off:0},first=W.controller().update(eye,p,[f],null,1000,key,true);assert(first.e[2]>-2);for(let i=0;i<3;i++)near(first.t[i]-first.e[i],eye.t[i]-eye.e[i]);
let q=[1.3,.55];for(const [v,age,mode,manual] of [[0,5000,0,false],[-10,5000,0,false],[.4,5000,1,false],[15,1699,0,false],[15,5000,3,false],[15,5000,4,false],[15,5000,0,true]])assert.deepEqual(W.followLook(q[0],q[1],v,age,.016,0,mode,manual),q);
let a=W.followLook(q[0],q[1],12,1800,.016,0,0);assert(a[0]<q[0]&&a[0]>1.20);for(let i=0;i<180;i++)a=W.followLook(a[0],a[1],12,2000+i*16,.016,0,1);near(a[0],0,.001);near(a[1],.30,.001);
console.log('PASS',samples,'continuous rotated wall sweeps vs dense oracle, roofs, courtyard, padding escape, first-person orientation, immediate shorten/smooth recover, deliberate-look/stop/reverse/passenger follow');
