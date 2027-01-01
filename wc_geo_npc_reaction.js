// Streamed city consumes the same accepted fictional game events on the actual
// visible civilian roster. Existing certified sidewalks are kept unchanged.
let wcGeoNpcSenseAt=-Infinity;
function wcGeoNpcShotEvent(){if(!activated||roomAt||scene!=='play'||!cc91Sim())return;
 for(const p of wcGeoPedestrians){const d=D(p,player);if(d<35&&wcNpcReactionLive(p)&&!(p.stun>0))ccPanic(p,player,'shot',Math.min(.6,d*.012));}}
window.wcGeoNpcShotEvent=wcGeoNpcShotEvent;
function wcGeoNpcSense(actors,world){if(roomAt||scene!=='play'||!cc91Sim())return;
 if(clock<wcGeoNpcSenseAt-.15)wcGeoNpcSenseAt=-Infinity;
 if(clock<wcGeoNpcSenseAt)return;wcGeoNpcSenseAt=clock+.15;
 // Reuse the game's existing NPC-only awareness predicate; never a hit test.
 if(!car&&aim&&weapon&&!wheelOpen)for(const p of actors)if(wcNpcReactionLive(p)&&!(p.stun>0)&&D(p,player)<18&&ccThreatCone(player.x,player.z,yaw,p.x,p.z)&&world.visible(player,p))ccPanic(p,player,'aim',.18);
}
function wcGeoNpcHitPose(p,dt){
 if(!wcNpcReactionCivilian(p)||!(p.wcNpcDeliveredHit||p.motion||p.stun>0||p.dead||p.hp<=0))return false;
 if(!p.wcNpcDeliveredHit&&!p.motion&&!(p.stun>0)&&!p.dead&&p.hp>0)return false;
 const down=p.dead||p.hp<=0,m=p.motion;if(m)m.age=(Number(m.age)||0)+Math.max(0,dt);
 if(!down)p.stun=Math.max(0,(Number(p.stun)||0)-Math.max(0,dt));
 if(down||p.stun>0||m){p.wcNpcReactionSpeed=0;p.wcV3GeoSpeed=0;personProfile(p).walk=0;
  if(!down&&!p.stun)p.motion=null;return true;}
 return false;
}
function wcGeoNpcEscape(q,dt,world){
 if(!wcNpcReactionActive(q)||!wcNpcReactionLive(q))return false;
 q.wcNpcReactionSpeed=0;if(q.stun>0||clock<(q.ccStartRun||0)||clock<q.wcNpcStartleUntil)return true;
 const r=q.wcCityLoop,h=q.wcHarborWalk,route=r||h,a=q.a0,b=q.b0,L=r?.length||h?.L||q.L;
 if(!(L>0)||(!route&&(!a||!b)))return true;
 const pose=s=>{if(r)return wcCityLoopPose(r,s);if(h){const v=wcHarborWalkPose(h,s,1);return {x:v[0],z:v[1],a:v[2],s};}const f=s/L;return {x:a[0]+(b[0]-a[0])*f,z:a[1]+(b[1]-a[1])*f,a:Math.atan2(b[0]-a[0],b[1]-a[1]),s};},limit=s=>r?((s%L)+L)%L:Math.max(0,Math.min(L,s));
 let at=r?q.wcCityS:h?q.wcHarborS:Math.max(0,Math.min(L,((q.x-a[0])*(b[0]-a[0])+(q.z-a[1])*(b[1]-a[1]))/L));if(!Number.isFinite(at))return true;
 if(!q.wcNpcEscapeDir)q.wcNpcEscapeDir=wcNpcReactionDirection(q,pose(limit(at-2)),pose(limit(at+2)));
 const start={x:q.x,z:q.z},n=Math.max(1,Math.ceil(Math.min(.1,dt)*5.8/.075)),step=Math.min(.1,dt)*5.8/n;
 // Every small step follows a certified source route and existing solid map.
 for(let i=0;i<n;i++){
  const current=pose(at),d=D(q,current),next=d>Math.max(.15,step*2)?at:limit(at+q.wcNpcEscapeDir*step),p=pose(next),dist=D(q,p);
  if(dist<1e-6)break;const k=Math.min(1,step/dist),x=q.x+(p.x-q.x)*k,z=q.z+(p.z-q.z)*k;
  if(!geoClear(x,z)||wetAt(x,z)||world.actors.some(o=>o!==q&&o.hp>0&&!o.dead&&!o.wcRagdoll&&Math.hypot(o.x-x,o.z-z)<.80&&Math.hypot(o.x-x,o.z-z)<D(o,q)-1e-6))break;
  const heading=Math.atan2(x-q.x,z-q.z);q.x=x;q.z=z;q.a=turn(q.a,heading,dt*8/n);if(k>.999)at=next;
 }
 if(r){q.wcCityS=at;q.offset=at;q.wcCityLast=clock;}else if(h){q.wcHarborS=at;q.wcHarborDir=q.wcNpcEscapeDir;}else{q.offset=q.wcNpcEscapeDir>0?at:2*L-at;if(q.wcSourceDir)q.wcSourceDir=q.wcNpcEscapeDir;}
 q.wcNpcReactionSpeed=D(q,start)/Math.max(.001,dt);return true;
}
