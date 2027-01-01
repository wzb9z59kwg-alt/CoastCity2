// Real vehicle/pedestrian contact at candidate movement poses. Static props,
// damage, traffic lane planning and the normal pedestrian routes remain intact.
function wcPedContactDepth(p,o,poly=null){
 if(poly){let inside=true,orientation=0,dist=Infinity;for(let i=0;i<poly.length;i++){
  const a=poly[i],b=poly[(i+1)%poly.length],dx=b[0]-a[0],dz=b[1]-a[1],x=p.x-a[0],z=p.z-a[1],cross=dx*z-dz*x;
  if(Math.abs(cross)>1e-8){const sign=Math.sign(cross);if(orientation&&sign!==orientation)inside=false;orientation=sign;}
  const t=Math.max(0,Math.min(1,(x*dx+z*dz)/(dx*dx+dz*dz||1)));dist=Math.min(dist,Math.hypot(x-dx*t,z-dz*t));
 }return .35+(inside?dist:-dist);}
 const dx=p.x-o.x,dz=p.z-o.z,a=o.a||0,u=Math.abs(Math.cos(a)*dx-Math.sin(a)*dz)-(o.w||2)*.5,v=Math.abs(Math.sin(a)*dx+Math.cos(a)*dz)-(o.d||4.3)*.5;
 return .35-Math.hypot(Math.max(0,u),Math.max(0,v))-Math.min(0,Math.max(u,v));
}
function wcPedContact(c,next,actors,prior=c,hull=null){
 if(c.airborne||(c.airY||0)>.5||!Number.isFinite(c.x+c.z+next.x+next.z))return false;
 const old={x:prior.x,z:prior.z,a:prior.a,w:c.w,d:c.d},goal={...next,w:c.w,d:c.d};
 const dx=goal.x-old.x,dz=goal.z-old.z,da=Math.atan2(Math.sin(goal.a-old.a),Math.cos(goal.a-old.a)),d=Math.hypot(dx,dz);
 if(d<1e-6&&Math.abs(da)<1e-6)return false;
 // Check all small swept steps. Existing movement increments are normally <.4m;
 // this also covers catch-up frames and larger body rotation at low speed.
 const radius=Math.max(3,Math.hypot(c.w||2,c.d||4.3)/2+.35),n=Math.max(1,Math.ceil((d+Math.abs(da)*radius)/.12));
 const near=[];for(const p of actors){if(!p||!Number.isFinite(p.x+p.z)||p.dead||(p.wcRagdoll&&(p.wcRagdoll.wcSettled||p.wcRagdoll.age>1))||p.hp<=0||Math.abs(p.x-old.x)>radius+d||Math.abs(p.z-old.z)>radius+d)continue;near.push(p);}
 if(typeof player!=='undefined'&&!car&&c!==car&&!near.includes(player)&&!player.dead&&!player.wcRagdoll&&(!Number.isFinite(player.hp)||player.hp>0)&&(typeof hp==='undefined'||hp>0)&&Math.abs(player.x-old.x)<=radius+d&&Math.abs(player.z-old.z)<=radius+d)near.push(player);
 if(!near.length)return false;
 const initial=hull?hull(c,old.x,old.z,old.a):null,depths=near.map(p=>wcPedContactDepth(p,old,initial));
 for(let k=1;k<=n;k++){const f=k/n,pose={x:old.x+dx*f,z:old.z+dz*f,a:old.a+da*f,w:c.w,d:c.d},poly=hull?hull(c,pose.x,pose.z,pose.a):null;
  for(let i=0;i<near.length;i++){const p=near[i],dep=wcPedContactDepth(p,pose,poly);if(dep<=1e-6||dep<=depths[i]+1e-6)continue;
   // A saved/spawned overlap may be escaped, but never deepened. A slow
   // vehicle comes to rest without forcing a fall or losing control.
   const v=Number.isFinite(next.v)?next.v:c.v;if(Math.abs(v)>=.7&&wcCanImpact(p)){c.v=v;wcVehicleImpact(p,c,pose);}c.v=0;return true;
  }
 }
 return false;
}
