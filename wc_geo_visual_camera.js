/* Geographic camera composition only. Never replaces camera() or any game/input logic. */
const WCGeoVisualCamera=(()=>{
 'use strict';
 const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n)),mix=(a,b,t)=>a+(b-a)*t;
 const ease=x=>x*x*(3-2*x),length=a=>Math.hypot(...a),sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const normalized=a=>{const n=length(a);return n>1e-6?a.map(v=>v/n):[0,0,1];};
 const finite3=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
 function allowed(clear,pos){return finite3(pos)&&clear(pos[0],pos[1],pos[2]);}
 function segment(p,e,clear){
  const d=sub(e,p),n=length(d),steps=Math.max(1,Math.ceil(n/.13));let last=0;
  for(let i=1;i<=steps;i++){
   const t=i/steps,x=p.map((v,j)=>v+d[j]*t);
   if(allowed(clear,x)){last=t;continue;}
   let lo=last,hi=t;for(let j=0;j<5;j++){const mid=(lo+hi)/2;if(allowed(clear,p.map((v,k)=>v+d[k]*mid)))lo=mid;else hi=mid;}
   last=Math.max(0,lo-.035/Math.max(.035,n));break;
  }
  return {e:p.map((v,i)=>v+d[i]*last),fraction:last};
 }
 function safeEye(pivot,desired,alternate,clear){
  const valid=r=>r.fraction>0&&allowed(clear,r.e)&&(Math.hypot(r.e[0]-pivot[0],r.e[2]-pivot[2])>=.74||r.e[1]-pivot[1]>=1.08);
  const a=segment(pivot,desired,clear);if(valid(a))return a;
  const b=segment(pivot,alternate,clear);if(valid(b))return b;
  // In the rare corner with neither shoulder free, use a short elevated view
  // rather than put the perspective inside the body or through a wall.
  const above=[pivot[0],pivot[1]+1.45,pivot[2]],c=segment(pivot,above,clear);if(valid(c))return c;
  return null;
 }
 function compose(base,p,heading,blend,clear){
  if(blend<=0||!p||!finite3(base?.e)||!finite3(base?.t)||!Number.isFinite(base.fov)||!Number.isFinite(heading)||!Number.isFinite(p.ground))return base;
  const k=ease(clamp(blend,0,1)),a=heading,sn=Math.sin(a),cs=Math.cos(a),ground=p.ground+(Number(p.jump)||0);
  const pivot=[p.x,ground+1.50,p.z],behind=1.75,side=.56,shoulderY=ground+1.66;
  const shoulder=[p.x-sn*behind-cs*side,shoulderY,p.z-cs*behind+sn*side],other=[p.x-sn*behind+cs*side,shoulderY,p.z-cs*behind-sn*side];
  const desired=base.e.map((v,i)=>mix(v,shoulder[i],k)),alternate=base.e.map((v,i)=>mix(v,other[i],k));
  const safe=safeEye(pivot,desired,alternate,clear);if(!safe)return base;
  // Maintain the existing camera orientation. No game aim, input, targeting,
  // hit-testing, projectile, weapon state or HUD coordinate is consulted here.
  const direction=normalized(sub(base.t,base.e)),distance=mix(length(sub(base.t,base.e)),20,k),fov=mix(base.fov,50,k);
  const oldOff=Number(base.off)||0,off=oldOff*Math.tan(base.fov*Math.PI/360)/Math.tan(fov*Math.PI/360);
  return {...base,e:safe.e,t:safe.e.map((v,i)=>v+direction[i]*distance),fov,off};
 }
 function controller(){let amount=0,last=null,actor=null,region=null,pos=null;
  return {update(base,p,heading,enabled,now,clear,scope){
   if(!p||!scope||!Number.isFinite(now)){amount=0;last=null;actor=null;region=null;pos=null;return {view:base,blend:0};}
   const changed=actor!==p.actor||region!==p.region||pos&&Math.hypot(p.x-pos[0],p.z-pos[1])>9;
   if(changed){amount=0;last=now;}const dt=last===null?0:clamp((now-last)/1000,0,.12);last=now;actor=p.actor;region=p.region;pos=[p.x,p.z];
   amount=clamp(amount+(enabled?1:-1)*dt/.34,0,1);
   return {view:compose(base,p,heading,amount,clear),blend:amount};
  }};
 }
 return {compose,controller,segment,safeEye};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCGeoVisualCamera;
