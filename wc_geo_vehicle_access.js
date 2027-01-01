/* New City parked-car interaction. Actual fitted source hull, reachable doors,
   safe short walking route, and stopped traffic raised as valid context. */
const WCGeoVehicleAccess=(()=>{
 const R=.35,step=.20,diagonal=R/Math.sqrt(2),finite=Number.isFinite;
 const disk=[[0,0],[R,0],[-R,0],[0,R],[0,-R],[diagonal,diagonal],[-diagonal,diagonal],[diagonal,-diagonal],[-diagonal,-diagonal]];
 const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),dimensions=c=>({w:finite(c.w)&&c.w>0?c.w:2.1,d:finite(c.d)&&c.d>0?c.d:4.3});
 function point(c,side,front){const a=c.a||0;return{x:c.x+Math.cos(a)*side+Math.sin(a)*front,z:c.z-Math.sin(a)*side+Math.cos(a)*front};}
 function shape(c,env){
  const {w,d}=dimensions(c),a=c.a||0,raw=env?.hull?.(c),poly=Array.isArray(raw)&&raw.length>=3&&raw.every(p=>finite(p[0])&&finite(p[1]))?raw:null;
  if(!poly)return {c,poly:null,lo:-w/2,hi:w/2,back:-d/2,front:d/2};
  let lo=Infinity,hi=-Infinity,back=Infinity,front=-Infinity;
  for(const [x,z] of poly){const u=Math.cos(a)*(x-c.x)-Math.sin(a)*(z-c.z),v=Math.sin(a)*(x-c.x)+Math.cos(a)*(z-c.z);lo=Math.min(lo,u);hi=Math.max(hi,u);back=Math.min(back,v);front=Math.max(front,v);}
  return {c,poly,lo,hi,back,front};
 }
 function depth(p,s){const c=s.c,a=c.a||0,x=p.x-c.x,z=p.z-c.z,u=Math.cos(a)*x-Math.sin(a)*z,v=Math.sin(a)*x+Math.cos(a)*z;
  if(u<s.lo-R||u>s.hi+R||v<s.back-R||v>s.front+R)return -1;
  if(!s.poly){const X=Math.max(s.lo-u,u-s.hi),Z=Math.max(s.back-v,v-s.front);return R-Math.hypot(Math.max(0,X),Math.max(0,Z))-Math.min(0,Math.max(X,Z));}
  let sign=0,inside=true,d=Infinity;for(let i=0;i<s.poly.length;i++){const a=s.poly[i],b=s.poly[(i+1)%s.poly.length],dx=b[0]-a[0],dz=b[1]-a[1],x=p.x-a[0],z=p.z-a[1],cross=dx*z-dz*x;if(Math.abs(cross)>1e-8){const k=Math.sign(cross);if(sign&&k!==sign)inside=false;sign=k;}const t=Math.max(0,Math.min(1,(x*dx+z*dz)/(dx*dx+dz*dz||1)));d=Math.min(d,Math.hypot(x-dx*t,z-dz*t));}
  return R+(inside?d:-d);
 }
 function overlap(p,c,env){return finite(c?.x)&&finite(c?.z)&&depth(p,shape(c,env))>1e-6;}
 function worldSafe(p,env){if(!finite(p.x)||!finite(p.z))return false;const y=env.height(p.x,p.z);return finite(y)&&disk.every(([dx,dz])=>{const x=p.x+dx,z=p.z+dz,h=env.height(x,z);return env.clear(x,z)&&finite(h)&&Math.abs(h-y)<=.45;});}
 function nearby(env,c,p=c){const reach=dist(c,p)+9;return env.vehicles.filter(v=>finite(v?.x)&&finite(v?.z)&&Math.abs(v.x-c.x)<=reach+dimensions(v).d/2&&Math.abs(v.z-c.z)<=reach+dimensions(v).d/2);}
 function safe(p,env,shapes){return worldSafe(p,env)&&!shapes.some(s=>depth(p,s)>1e-6);}
 function corridor(a,b,env,shapes,escape=false,partial=false){
  const n=Math.max(1,Math.ceil(dist(a,b)/step));let prev=env.height(a.x,a.z);if(!finite(prev)||!worldSafe(a,env))return false;
  let depths=shapes.map(s=>depth(a,s));if(!escape&&depths.some(x=>x>1e-6))return false;
  for(let i=1;i<=n;i++){const f=i/n,p={x:a.x+(b.x-a.x)*f,z:a.z+(b.z-a.z)*f};if(!worldSafe(p,env))return false;const h=env.height(p.x,p.z);if(Math.abs(h-prev)>.45)return false;prev=h;
   const next=shapes.map(s=>depth(p,s));if(next.some((x,k)=>x>1e-6&&x>=depths[k]-1e-6))return false;depths=next;
  }return partial||!depths.some(x=>x>1e-6);
 }
 function canUse(c){if(!finite(c?.x)||!finite(c?.z)||(c.damage||0)>=100||c.cc93Wreck||c.airborne||(c.airY||0)>.5)return false;const v=Math.abs(c.v||0);return (c.mode==='park'||!c.mode&&!c.geoTraffic)?v<.65:c.mode==='traffic'&&v<=.55;}
 function approach(c,p,env,locked=false){
  if((!locked&&!canUse(c))||!finite(p?.x)||!finite(p?.z)||dist(c,p)>=6)return null;
  const vehicles=nearby(env,c,p);if(!vehicles.includes(c))vehicles.push(c);const shapes=vehicles.map(v=>shape(v,env)),s=shapes[vehicles.indexOf(c)],centerY=env.height(c.x,c.z);if(!finite(centerY))return null;
  const sidePad=R+.19,lo=s.lo-sidePad,hi=s.hi+sidePad,back=s.back-sidePad,front=s.front+sidePad,offset=Math.min(.55,(s.front-s.back)*.16),candidates=[];
  for(const side of [lo,hi])for(const f of [offset,0,-offset]){const q=point(c,side,f);if(Math.abs(env.height(q.x,q.z)-centerY)<=.75&&safe(q,env,shapes))candidates.push(q);}
  candidates.sort((a,b)=>dist(a,p)-dist(b,p));
  for(const q of candidates)if(corridor(p,q,env,shapes,true))return {...q,path:[q],length:dist(p,q)};
  // Straight line is not the only legitimate way around the hood/trunk. Use a
  // tiny visibility graph of real exterior corners and actual valid side doors.
  const corners=[point(c,lo,back),point(c,lo,front),point(c,hi,back),point(c,hi,front)].filter(q=>safe(q,env,shapes));
  const nodes=[p,...corners,...candidates],first=1+corners.length,ds=nodes.map(()=>Infinity),parent=nodes.map(()=>-1),used=new Set();ds[0]=0;
  for(let k=0;k<nodes.length;k++){let i=-1;for(let j=0;j<nodes.length;j++)if(!used.has(j)&&(i<0||ds[j]<ds[i]))i=j;
   if(i<0||!finite(ds[i])||ds[i]>8.5)break;if(i>=first){const path=[];for(let j=i;j>0;j=parent[j])path.unshift(nodes[j]);return {...nodes[i],path,length:ds[i]};}used.add(i);
   for(let j=1;j<nodes.length;j++)if(!used.has(j)){const len=ds[i]+dist(nodes[i],nodes[j]);if(len>=ds[j]||len>8.5)continue;if(corridor(nodes[i],nodes[j],env,shapes,i===0)){ds[j]=len;parent[j]=i;}}
  }return null;
 }
 function find(p,env){if(!p||!finite(p.x)||!finite(p.z))return undefined;const choices=env.vehicles.filter(c=>canUse(c)&&dist(c,p)<6).sort((a,b)=>dist(a,p)-dist(b,p));return choices.find(c=>!!approach(c,p,env));}
 function exit(c,env){if(!finite(c?.x)||!finite(c?.z))return null;const vehicles=nearby(env,c);if(!vehicles.includes(c))vehicles.push(c);const shapes=vehicles.map(v=>shape(v,env)),s=shapes[vehicles.indexOf(c)],centerY=env.height(c.x,c.z);if(!finite(centerY))return null;
  const f=Math.min(.55,(s.front-s.back)*.16);for(const side of [-1,1]){const atSide=side<0?s.lo-R-.04:s.hi+R+.04,outer=side*Math.max(2.1,Math.abs(atSide)+.25);
   for(const z of [0,f,-f]){const at=point(c,atSide,z);for(const away of [outer,atSide+side*.16,atSide]){const q=point(c,away,z);if(Math.abs(env.height(q.x,q.z)-centerY)<=.75&&safe(q,env,shapes)&&corridor(at,q,env,shapes))return{x:q.x,z:q.z,a:c.a||0};}}
  }return null;
 }
 function move(a,b,c,env){const shapes=nearby(env,c,a).map(v=>shape(v,env));if(!shapes.some(s=>s.c===c))shapes.push(shape(c,env));return corridor(a,b,env,shapes,true,true);}
 return {find,approach,exit,overlap,canUse,move};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCGeoVehicleAccess;
function wcGeoVehicleAccessEnv(){return {vehicles:cars,clear:geoDry,height:(x,z)=>need(x,z)?heightAt(x,z):NaN,hull:typeof wcGeoPlayerHull==='function'?(c)=>wcGeoPlayerHull(c,c.x,c.z,c.a||0):null};}
let wcGeoEntry=null,wcGeoEntryCache=null;
function wcGeoEntryChoice(){const now=performance.now(),p=player,last=wcGeoEntryCache;if(last&&now-last.at<120&&Math.hypot(last.x-p.x,last.z-p.z)<.10&&(!last.car||WCGeoVehicleAccess.canUse(last.car)))return last.car;
 const c=WCGeoVehicleAccess.find(p,wcGeoVehicleAccessEnv());wcGeoEntryCache={at:now,x:p.x,z:p.z,car:c};return c;}
function wcGeoEntryCancel(){if(!wcGeoEntry)return;const e=wcGeoEntry;wcGeoEntry=null;wcGeoEntryCache=null;if(e.c.mode==='entry'){e.c.mode=e.mode;e.c.v=0;}player.walkSpeed=0;}
function wcGeoEntryFinish(c){wcGeoEntry=null;wcGeoEntryCache=null;if(typeof release==='function')release(c);c.crossing=null;c.next=null;car=c;c.mode='player';c.v=0;player.a=c.a;yaw=c.a;player.walkSpeed=0;resetInput();}
function wcGeoEntryBegin(c){const route=WCGeoVehicleAccess.approach(c,player,wcGeoVehicleAccessEnv());if(!route)return false;const mode=c.mode;c.mode='entry';c.v=0;wcGeoEntryCache=null;wcGeoEntry={c,mode,x:c.x,z:c.z,a:c.a,path:route.path.slice(),i:0};resetInput();if(route.length<.28){wcGeoEntryFinish(c);}else notice('Zur Autotür …');return true;}
function wcGeoEntryTick(dt){const e=wcGeoEntry;if(!e)return false;const c=e.c;if(!cars.includes(c)||c.mode!=='entry'||c.cc93Wreck||(c.damage||0)>=100||Math.hypot(c.x-e.x,c.z-e.z)>.10||Math.abs(c.a-e.a)>.10||!active()||Math.hypot(input.x||0,input.y||0)>.18||['w','a','s','d','arrowup','arrowdown','arrowleft','arrowright'].some(k=>keys.has(k))){wcGeoEntryCancel();return false;}
 const target=e.path[e.i],d=target&&Math.hypot(target.x-player.x,target.z-player.z);if(!target||d<.04){if(++e.i>=e.path.length)wcGeoEntryFinish(c);return true;}
 const n=Math.min(d,Math.max(0,Math.min(.1,dt))*2.8),q={x:player.x+(target.x-player.x)*n/d,z:player.z+(target.z-player.z)*n/d};if(!WCGeoVehicleAccess.move(player,q,c,wcGeoVehicleAccessEnv())){wcGeoEntryCancel();notice('Weg zur Autotür blockiert');return true;}
 player.a=Math.atan2(q.x-player.x,q.z-player.z);player.x=q.x;player.z=q.z;player.walkSpeed=2.8;player.gait=(player.gait||0)+n;return true;
}
