// Fictional New City callout vehicles. The existing wanted state, roads,
// source models, traffic poses and collision rules remain authoritative.
const wcPoliceVehicles=new Set();let wcPoliceNextAt=0,wcPoliceSerial=0;
function wcPoliceClear(){if(!wcPoliceVehicles.size)return;cars=cars.filter(c=>!wcPoliceVehicles.has(c)||c===car);wcPoliceVehicles.clear();wcPoliceNextAt=0;}
function wcPoliceCalloutActive(newCity){return !!newCity&&scene==='play'&&!roomAt&&!race&&wanted>0&&typeof ccPeaceTakePhoto==='undefined';}
function wcPoliceSourceKey(){
 const keys=['pursuit-saloon','police-suv','police-car','pursuit-coupe','car-073-sixties-patrol-car'];
 if(typeof window.wcAuthorRequestSpecial!=='function')return null;
 const readyKeys=keys.filter(k=>wcMoreSourceFits[k]);if(!readyKeys.length)return null;const k=readyKeys[wcPoliceSerial%readyKeys.length];
 window.wcAuthorRequestSpecial(k);return wcAuthorFamilyReady(k)?k:null;
}
function wcPoliceSnapshot(c){return {x:c.x,z:c.z,a:c.a,v:c.v,wcS:c.wcS,wcRoute:c.wcRoute,wcDir:c.wcDir,wcNaturalPlan:c.wcNaturalPlan,wcNaturalArc:c.wcNaturalArc,wcNaturalTurns:c.wcNaturalTurns,wcNaturalRetry:c.wcNaturalRetry,wcNaturalGraph:c.wcNaturalGraph,wcGround:c.wcGround,wcSteer:c.wcSteer,wcJoin:c.wcJoin,wcNaturalAccel:c.wcNaturalAccel};}
function wcPoliceShapeContact(c,from,actors){
 const poly=wcGeoPlayerHull(c,c.x,c.z,c.a),b=wcGeoHullBox(poly);let old=null;
 for(const o of actors){if(o===c||!Number.isFinite(o.x+o.z+o.a)||!(o.w>0&&o.d>0)||o.airborne||(o.airY||0)>.5)continue;
  if(Math.abs(o.x-c.x)>((o.w||2)+(o.d||4)+(c.w||2)+(c.d||4))*.5||Math.abs(o.z-c.z)>((o.w||2)+(o.d||4)+(c.w||2)+(c.d||4))*.5)continue;
  const q=wcGeoPlayerHull(o,o.x,o.z,o.a);if(!wcGeoBoxOverlap(b,wcGeoHullBox(q)))continue;
  const area=wcGeoOverlapArea(q,poly);if(area<=1e-6)continue;
  old=old||wcGeoPlayerHull(c,from.x,from.z,from.a);if(area>=wcGeoOverlapArea(q,old)-1e-7)return o;
 }
 return null;
}
function wcPoliceStaticClear(c,prev){
 const poly=wcGeoPlayerHull(c,c.x,c.z,c.a);if(poly.some(([x,z])=>!within(x,z)||!need(x,z)||wetAt(x,z)))return false;
 const next=wcGeoPlayerCarContacts(c,c.x,c.z,c.a);if(!next.size)return true;
 const old=wcGeoPlayerCarContacts(c,prev.x,prev.z,prev.a);for(const [f,a] of next)if(a>=(old.get(f)||0)-1e-7)return false;
 return true;
}
function wcPolicePedClear(c,from,ped){const a=wcGeoPlayerHull(c,c.x,c.z,c.a),b=wcGeoPlayerHull(c,from.x,from.z,from.a);return !ped.some(q=>q.hp>0&&!q.dead&&!q.wcRagdoll&&Math.abs(q.x-c.x)<c.d+1&&Math.abs(q.z-c.z)<c.d+1&&wcPedContactDepth(q,c,a)>Math.max(1e-6,wcPedContactDepth(q,from,b)+1e-6));}
function wcPoliceBumped(c){if(!c?.wcPoliceVehicle||!wcPoliceVehicles.has(c)||c.wcPoliceRecoverAt>clock)return false;c.v=0;c.wcNaturalAccel=0;c.wcPoliceRecoverAt=clock+1.15;c.wcPoliceReverse=0;return true;}
// Existing ordinary arcade vehicle contact feedback, only on an actual body
// overlap proposal. Rollback and recovery are separate from damage.
function wcPoliceBumpPair(c,other){
 if(!other||!wcPoliceBumped(c))return false;
 const relative=Math.hypot(Math.sin(c.a)*(c.wcPoliceContactV||0)-Math.sin(other.a)*(other.v||0),Math.cos(c.a)*(c.wcPoliceContactV||0)-Math.cos(other.a)*(other.v||0));
 if(relative>.8){damageCar(c,relative,other);damageCar(other,relative,c);}
 if(other.wcPoliceVehicle)wcPoliceBumped(other);return true;
}
function wcPoliceBackStep(c,dt,ped){
 const prev=wcPoliceSnapshot(c),r=c.wcRoute;if(!r)return false;
 const v=Math.min(1.7,(c.wcPoliceReverse||0)+dt*3),step=v*dt;let pose;
 if(c.wcNaturalArc!=null&&c.wcNaturalPlan){const n=Math.max(0,c.wcNaturalArc-step);if(c.wcNaturalArc-n<1e-6)return false;pose=wcNaturalCurveAt(c.wcNaturalPlan,n);c.wcNaturalArc=n;}
 else {const s=c.wcDir>0?c.wcS:r.L-c.wcS,n=Math.max(0,s-step);if(s-n<1e-6)return false;pose=wcNaturalLane(r,c.wcDir,n);c.wcS=c.wcDir>0?n:r.L-n;}
 [c.x,c.z,c.a]=pose;
 if(!wcPoliceStaticClear(c,prev)||wcPoliceShapeContact(c,prev,cars)||!wcPolicePedClear(c,prev,ped)){Object.assign(c,prev);c.v=0;c.wcPoliceReverse=0;return false;}
 c.v=-v;c.wcPoliceReverse=v;c.wcGround=wcAirportSourceTrafficGround(c);return true;
}
function wcPoliceStep(c,dt,p,graph,grid,ped){
 if(c.damage>=100||c.cc93Wreck||c.wcDriverOut)return false;
 if(c.wcPoliceRecoverAt>clock){wcPoliceBackStep(c,dt,ped);return true;}
 if(c.wcPoliceRecoverAt){c.wcPoliceRecoverAt=0;c.wcPoliceReverse=0;c.v=0;}
 // Same ordinary source road graph and safe following speed; the callout goal
 // merely chooses a connected road direction. No direct positioning or ram goal.
 c.wcPoliceGoal={x:p.x,z:p.z};const prev=wcPoliceSnapshot(c);
 wcNaturalStep(c,dt,graph,grid);
 const contact=wcPoliceShapeContact(c,prev,cars);
 if(!wcPoliceStaticClear(c,prev)||contact||!wcPolicePedClear(c,prev,ped)){
  const speed=c.v;Object.assign(c,prev);if(contact){c.wcPoliceContactV=speed;wcPoliceBumpPair(c,contact);}else wcPoliceBumped(c);return true;
 }
 if(!c.v&&prev.v>.8&&Math.hypot(c.x-prev.x,c.z-prev.z)<.001)wcPoliceBumped(c);
 return true;
}
function wcPoliceRank(opts,c){
 if(!c?.wcPoliceVehicle||!c.wcPoliceGoal||opts.length<2)return null;
 const g=c.wcPoliceGoal,score=o=>{const t=o.d>0?o.r.b:o.r.a;return Math.hypot(t[0]-g.x,t[1]-g.z)+Math.abs(o.angle)*8+o.gap*2;};
 return opts.sort((a,b)=>score(a)-score(b)||a.key.localeCompare(b.key)||a.d-b.d);
}
function wcPoliceSpawn(p,groups,ped){
 const k=wcPoliceSourceKey();if(!k)return false;let tested=0;
 for(const group of groups)for(const r of group){if(tested>=200)return false;if(r.airport||r.bridge||r.sourceTraffic||r.w<7.5||r.L<10)continue;
  for(const s of [.4,.64]){const pt=wcNaturalLane(r,1,r.L*s),d=Math.hypot(p.x-pt[0],p.z-pt[1]);if(d<42||d>86)continue;tested++;
   const v=makeCar(pt[0],pt[1],pt[2],k);if(wcMoreSourceKey(v)!==k||!wcAuthorReady(v))return false;v.wcRoute=r;v.wcS=r.L*s;v.wcDir=1;v.geoTraffic=true;v.mode='police';v.wcPoliceVehicle=true;v.wcPoliceIndex=wcPoliceSerial%50;v.wcNaturalSeed=.45;v.v=0;
   const t=need(v.x,v.z);if(!t||!geoCarClear(v,v.x,v.z,v.a)||wetAt(v.x,v.z)||wcGeoPlayerCarContacts(v,v.x,v.z,v.a).size)continue;
   if([-v.d*.48,0,v.d*.48].some(z=>[-v.w*.48,0,v.w*.48].some(x=>wcLocalRoadClearance(t,v.x+Math.sin(v.a)*z+Math.cos(v.a)*x,v.z+Math.cos(v.a)*z-Math.sin(v.a)*x)>-.12)))continue;
   if(cars.some(o=>D(o,v)<Math.max(5.5,(o.d+v.d)*.5+1))||ped.some(q=>q.hp>0&&D(q,v)<3.5))continue;
   wcPoliceSerial++;wcPoliceVehicles.add(v);cars.push(v);return true;
  }
 }
 return false;
}
function wcPoliceTick(dt,p,newCity,groups,graph,ped){
 if(!wcPoliceCalloutActive(newCity)){wcPoliceClear();return;}
 for(const c of [...wcPoliceVehicles])if(!cars.includes(c)||D(c,p)>160||c.damage>=100||c.cc93Wreck||c.wcDriverOut){wcPoliceVehicles.delete(c);cars=cars.filter(o=>o!==c);}
 if(clock<wcPoliceNextAt-3)wcPoliceNextAt=clock;
 const cap=Math.min(2,Math.max(1,Math.floor(wanted)));
 // The cap may fall with wanted level; retain nearest cars, never add extra
 // vehicles at zero wanted. No spawning outside the existing wanted event.
 if(wcPoliceVehicles.size>cap){const sorted=[...wcPoliceVehicles].sort((a,b)=>D(a,p)-D(b,p));for(const c of sorted.slice(cap)){wcPoliceVehicles.delete(c);cars=cars.filter(o=>o!==c);}}
 if(wcPoliceVehicles.size<cap&&clock>=wcPoliceNextAt){wcPoliceNextAt=clock+1.2;wcPoliceSpawn(p,groups,ped);}
 if(!wcPoliceVehicles.size||!graph)return;
 const grid=wcNaturalGrid(cars);for(const c of wcPoliceVehicles)wcPoliceStep(c,Math.min(.1,Math.max(0,dt)),p,graph,grid,ped);
}
