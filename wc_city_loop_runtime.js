// Match the exact source roads, registered colliders, and land that were used
// for offline polygon certification. Changed geometry falls back to original
// verified patrols instead of teleporting through a new building or road.
function wcCityLoopSignature(t){
 let h=2166136261;
 const put=v=>{h=Math.imul(h^Math.round(v*1000),16777619)>>>0;};
 const pts=r=>{put(r.length);for(const p of r){put(p[0]);put(p[1]);}};
 const props=[...new Set([...t.grid.values()].flat())];
 put(t.roadMask.length);for(const r of t.roadMask){put(r.w);pts(r.points);}
 put(props.length);for(const f of props)pts(f.rings[0]);
 put(t.land.length);for(const r of t.land)pts(r);
 return h;
}
function wcCityLoopDecode(t,records){
 const roster=[],ox=t.tx*512,oz=t.ty*512;let k=0;
 for(const row of records){
  const [count,packed,cap]=row,bytes=atob(packed),xy=new Float64Array(bytes.length/3);
  for(let i=0;i<xy.length;i++){const j=i*3;xy[i]=(bytes.charCodeAt(j)+256*bytes.charCodeAt(j+1)+65536*bytes.charCodeAt(j+2))/1000+(i%2?oz:ox);}
  const cumulative=new Float64Array(xy.length/2);for(let i=1;i<cumulative.length;i++)cumulative[i]=cumulative[i-1]+Math.hypot(xy[i*2]-xy[i*2-2],xy[i*2+1]-xy[i*2-1]);
  const length=cumulative[cumulative.length-1];if(!(length>=24)||xy[0]!==xy[xy.length-2]||xy[1]!==xy[xy.length-1])return null;
  const route={xy,cumulative,length,cap,pace:1.04+.26*wcAssetHash(t.tx*71+k,t.ty,914),actors:[]};
  for(let i=0;i<count;i++){
   const seed=100000000+(t.tx+1)*2000000+(t.ty+1)*1000000+k*64+i;
   const s=((i+.31+.25*wcAssetHash(k,t.tx*71+t.ty,915))*length/count)%length,q={a0:[xy[0],xy[1]],b0:[xy[2],xy[3]],x:xy[0],z:xy[1],a:0,L:length,offset:s,phase:0,kind:seed%5,civilian:true,hp:100,wcV2Seed:seed,wcCityLoop:route,wcCityS:s,wcCityLast:clock,wcCityLive:false};
   wcCityLoopPlace(q,s,true);route.actors.push(q);roster.push(q);
  }
  k++;
 }
 return roster;
}
function wcCityLoopPose(r,s){
 s=((s%r.length)+r.length)%r.length;const C=r.cumulative,X=r.xy;let lo=0,hi=C.length-1;
 while(hi-lo>1){const m=(lo+hi)>>1;if(C[m]<=s)lo=m;else hi=m;}
 const f=(s-C[lo])/(C[hi]-C[lo]||1),x=X[lo*2],z=X[lo*2+1],dx=X[hi*2]-x,dz=X[hi*2+1]-z;
 return {x:x+dx*f,z:z+dz*f,a:Math.atan2(dx,dz),s};
}
function wcCityLoopPlace(q,s,angle){const p=wcCityLoopPose(q.wcCityLoop,s);q.x=p.x;q.z=p.z;q.wcCityS=p.s;q.offset=p.s;if(angle)q.a=p.a;}
function wcCityLoopRefresh(t,v,p,range){
 if(v.wcCityRoster===false)return;
 if(v.wcCityView&&clock<v.wcCityView.time){v.wcCityRoster=null;v.wcCityView=null;}
 if(!v.wcCityRoster){
  const spec=WC_CITY_LOOP_DATA[t.tx+','+t.ty];
  if(!spec||t.z!==14||wcCityLoopSignature(t)!==spec[0]){v.wcCityRoster=false;return;}
  v.wcCityRoster=wcCityLoopDecode(t,spec[1])||false;if(!v.wcCityRoster)return;
 }
 // Once per .25s, or after strong camera movement. Only the active roster is
 // passed to existing expensive NPC simulation and drawing. Offscreen virtual
 // residents advance analytically around the circuit, preserving identity.
 const old=v.wcCityView;if(old&&clock>=old.time&&clock-old.time<.25&&Math.hypot(p.x-old.x,p.z-old.z)<4&&old.range===range)return;
 v.wcCityView={x:p.x,z:p.z,time:clock,range};
 const special=v.people.filter(q=>q.wcSourceGround!=null),cap=Math.max(0,140-special.length-wcPendingSourcePedSlots(t)),near=[];
 for(const q of v.wcCityRoster){
  if(!q.wcCityLive&&!q.dead&&q.hp>0&&!q.wcRagdoll){const dt=Math.max(0,clock-q.wcCityLast);wcCityLoopPlace(q,q.wcCityS+dt*q.wcCityLoop.pace,true);}
  q.wcCityLast=clock;const d=Math.hypot(q.x-p.x,q.z-p.z);
  if(d<=range+(q.wcCityLive?10:0))near.push({q,d});
 }
 // Retain already visible walkers first (render horizon is 100m), then choose
 // nearest ones. A narrow or folded circuit allows one live resident at a time.
 // No invisible resident blocks a physical walker or creates an extra draw.
 near.sort((a,b)=>(a.q.wcCityLive&&a.d<112?-200:0)+a.d-(b.q.wcCityLive&&b.d<112?-200:0)-b.d||a.q.wcV2Seed-b.q.wcV2Seed);
 const live=[],selected=new Set(),counts=new Map();
 for(const {q} of near){
  if(live.length>=cap)break;const r=q.wcCityLoop,n=counts.get(r)||0;if(n>=r.cap)continue;
  if(live.some(o=>o.wcCityLoop===r&&Math.hypot(o.x-q.x,o.z-q.z)<1.02))continue;
  counts.set(r,n+1);selected.add(q);live.push(q);
 }
 for(const q of v.wcCityRoster)q.wcCityLive=selected.has(q);
 v.people=special.concat(live);
}
function wcCityLoopStep(q,dt,clear){
 const r=q.wcCityLoop;if(!r)return false;
 const step=Math.max(0,Math.min(.1,dt))*r.pace,cur=wcCityLoopPose(r,q.wcCityS),d=Math.hypot(cur.x-q.x,cur.z-q.z);let next;
 if(d>Math.max(.05,step*1.5)){// Rejoin continuously after a social/emergency displacement.
  const f=Math.min(1,step/d);next={x:q.x+(cur.x-q.x)*f,z:q.z+(cur.z-q.z)*f,s:q.wcCityS,a:Math.atan2(cur.x-q.x,cur.z-q.z)};
 }else next=wcCityLoopPose(r,q.wcCityS+step);
 if(clear(next.x,next.z)&&!r.actors.some(o=>o!==q&&o.wcCityLive&&Math.hypot(o.x-next.x,o.z-next.z)<.94&&Math.hypot(o.x-next.x,o.z-next.z)<Math.hypot(o.x-q.x,o.z-q.z)-1e-6)){
  const da=Math.atan2(Math.sin(next.a-q.a),Math.cos(next.a-q.a));q.a+=Math.max(-dt*5,Math.min(dt*5,da));q.x=next.x;q.z=next.z;q.wcCityS=next.s;q.offset=next.s;
 }
 q.wcCityLast=clock;return true;
}
