// V14 roads are stored in short, roughly 10–18 m pieces. The old 18 m
// cut-off rejected every segment of the tested residential and downtown tiles.
function wcGeoSidewalkRoute(t,q,n,forceSide=0){
 if(!wcLocalWorld)return null;
 const {a,b,L,dir,w}=q;if(L<6||q.bridge||q.airport)return null;
 const ux=(b[0]-a[0])/L,uz=(b[1]-a[1])/L;
 let best=null,bestLen=0;
 const clear=(x,z)=>{const edge=wcLocalRoadClearance(t,x,z);if(edge<.40||edge>1.82||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,.3))return false;
  return !(t.grid.get(Math.floor(x/32)+','+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0]));};
 const inset=Math.min(1.6,L*.20),end=L-inset;
 for(const side of (forceSide?[forceSide]:[n%2?1:-1,n%2?-1:1]))for(const offset of [1.12,.85,1.43]){
  const nx=-uz*side*(w/2+offset),nz=ux*side*(w/2+offset);let run=null,prev=null;
  for(let at=inset;at<=end+.001;at+=.75){
   const x=a[0]+ux*at+nx,z=a[1]+uz*at+nz;
   if(!clear(x,z)){run=null;prev=null;continue;}
   if(run===null)run=[x,z,at];prev=[x,z,at];
   if(at-run[2]>bestLen){bestLen=at-run[2];best={a:[run[0],run[1]],b:[prev[0],prev[1]],L:bestLen,dir,side};}
  }
 }
 return bestLen>=3?best:null;
}
// Exterior Airport V4 walking strips, certified against the original source
// mesh by test_wc_airport_exterior_walk.py. No crossing or interior spawning.
// Each record is [center x, start z, end z], exact source paving height .27m.
const WC_AIRPORT_EXTERIOR_WALKS=[[1127.75,1327,1497],[1127.75,1508,1705],[1127.75,1716,1844],[1148.25,1327,1488],[1148.25,1500,1706],[1148.25,1717,1844]];
function wcAirportExteriorPeople(t,people){
 // Actual source geometry must be present: the same readiness flag that gates
 // real source grass. Cached empty tiles are checked again after mesh upload.
 if(!wcLocalWorld||!wcLocalNewCityActive()||!t.wcFacilityGrassReady||t.z!==14||t.wcAirportWalksReady)return;
 t.wcAirportWalksReady=true;
 for(const [x,z0,z1] of WC_AIRPORT_EXTERIOR_WALKS){
  if(x<t.bounds[0]+.5||x>t.bounds[2]-.5)continue;
  const lo=Math.max(z0,t.bounds[1]+.5),hi=Math.min(z1,t.bounds[3]-.5),length=hi-lo;
  if(length<12)continue;
  // One pedestrian per bounded patrol. Adjacent patrols keep 2m apart;
  // all remain on source pavement, never cross the certified obstacle gaps.
  const count=Math.max(1,Math.floor(length/36));
  for(let i=0;i<count&&people.length<140;i++){
   const a=lo+length*i/count+1,b=lo+length*(i+1)/count-1,L=b-a;
   if(L<10)continue;
   const seed=wcAssetHash(x,a,721),reverse=seed<.45,f=.2+.6*seed,z=a+L*f;
   if(!wcLocalOnLand(t,x,z)||collides(x,z)||people.some(p=>Math.hypot(p.x-x,p.z-z)<2.1))continue;
   people.push({a0:[x,a],b0:[x,b],x,z,a:reverse?Math.PI:0,L,offset:L*(reverse?2-f:f),phase:0,kind:Math.floor(seed*1009)%5,civilian:true,hp:100,wcV2Seed:Math.abs(Math.floor(x*8191+z*131071)),wcSourceGround:.27,wcSourceDir:reverse?-1:1});
  }
 }
}
// Source-certified walks must not run the generic social/avoidance wander,
// which may step into an adjacent real carriageway. Existing motion/rig and
// animation phase are still updated by the normal geographic human loop.
function wcAirportExteriorStep(q,dt,pace){
 if(q.wcSourceGround!==.27||!q.wcSourceDir)return false;
 const target=q.wcSourceDir>0?q.b0[1]:q.a0[1],goal=q.wcSourceDir>0?0:Math.PI;
 const turn=Math.atan2(Math.sin(goal-q.a),Math.cos(goal-q.a));
 if(Math.abs(turn)>.035){q.a+=Math.sign(turn)*Math.min(Math.abs(turn),dt*4);return true;}
 q.a=goal;
 const distance=Math.abs(target-q.z),step=Math.min(distance,dt*Math.max(.65,Math.min(1.65,Number(pace)||1.25)));
 if(distance<.015){q.z=target;q.wcSourceDir*=-1;return true;}
 const z=q.z+q.wcSourceDir*step;
 if(geoClear(q.x,z)&&!wetAt(q.x,z))q.z=z;
 return true;
}
// Authored Airport V4 access asphalt, certified exterior one-way circuit.
// This is traffic-only metadata: source road meshes, world.segments and the
// original (unsafe straight) kind-2 airport mask are not changed or drawn twice.
const WC_AIRPORT_TRAFFIC_POINTS=[[1139.55,525.0],[1139.55,542.5],[1139.55,560.0],[1139.55,577.5],[1139.55,595.0],[1139.55,612.5],[1139.55,630.0],[1139.55,647.5],[1139.55,665.0],[1139.55,682.5],[1139.55,700.0],[1139.55,717.5],[1139.55,735.0],[1139.55,752.5],[1139.55,770.0],[1139.55,787.5],[1139.55,805.0],[1139.55,822.5],[1139.55,840.0],[1139.55,857.5],[1139.55,875.0],[1139.55,892.5],[1139.55,910.0],[1139.55,927.5],[1139.55,945.0],[1139.55,962.5],[1139.55,980.0],[1139.55,997.5],[1139.55,1015.0],[1139.55,1024],[1139.55,1032.5],[1139.55,1050.0],[1139.55,1067.5],[1139.55,1085.0],[1139.55,1102.5],[1139.55,1120.0],[1139.55,1137.5],[1139.55,1155.0],[1139.55,1172.5],[1139.55,1190.0],[1139.55,1207.5],[1139.55,1225.0],[1139.55,1242.5],[1139.55,1260.0],[1141.34052,1265.38786],[1145.52891,1267.20589],[1150.34045,1268.53581],[1158.42106,1274.12849],[1164.18868,1282.08517],[1166.99004,1291.50465],[1166.50784,1301.32004],[1162.7967,1310.41958],[1156.27697,1317.77263],[1147.68709,1322.54633],[1138.0,1324.2],[1128.31291,1322.54633],[1119.72303,1317.77263],[1113.2033,1310.41958],[1109.49216,1301.32004],[1109.00996,1291.50465],[1111.81132,1282.08517],[1117.57894,1274.12849],[1125.65955,1268.53581],[1130.47109,1267.20589],[1134.65948,1265.38786],[1136.45,1260.0],[1136.45,1242.5],[1136.45,1225.0],[1136.45,1207.5],[1136.45,1190.0],[1136.45,1172.5],[1136.45,1155.0],[1136.45,1137.5],[1136.45,1120.0],[1136.45,1102.5],[1136.45,1085.0],[1136.45,1067.5],[1136.45,1050.0],[1136.45,1032.5],[1136.45,1024],[1136.45,1015.0],[1136.45,997.5],[1136.45,980.0],[1136.45,962.5],[1136.45,945.0],[1136.45,927.5],[1136.45,910.0],[1136.45,892.5],[1136.45,875.0],[1136.45,857.5],[1136.45,840.0],[1136.45,822.5],[1136.45,805.0],[1136.45,787.5],[1136.45,770.0],[1136.45,752.5],[1136.45,735.0],[1136.45,717.5],[1136.45,700.0],[1136.45,682.5],[1136.45,665.0],[1136.45,647.5],[1136.45,630.0],[1136.45,612.5],[1136.45,595.0],[1136.45,577.5],[1136.45,560.0],[1136.45,542.5],[1136.45,525.0]];
const WC_AIRPORT_TRAFFIC_ROUTES=WC_AIRPORT_TRAFFIC_POINTS.slice(1).map((b,i)=>{
 const a=WC_AIRPORT_TRAFFIC_POINTS[i],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);
 return {a,b,L,dir:Math.atan2(dx,dz),w:5.2,airport:true,bridge:false,sourceTraffic:true,sourceId:i};
});
function wcAirportSourceTrafficGround(c){
 // The generated access deck is .13m; the actual source paved strips .28m
 // and outer circle .29m. Blend the 15cm join over the first metres.
 if(!c.wcRoute?.sourceTraffic&&!c.wcNaturalPlan?.r?.sourceTraffic)return heightAt(c.x,c.z);
 return .13+.15*Math.max(0,Math.min(1,(c.z-523)/3))+.01*Math.max(0,Math.min(1,(c.z-1261)/3));
}
function wcAirportSourceTraffic(t,v){
 if(!wcLocalWorld||!wcLocalNewCityActive()||!t.wcFacilityGrassReady||t.z!==14||t.wcAirportTrafficReady||!v.routeSegments)return;
 t.wcAirportTrafficReady=true;
 const rows=WC_AIRPORT_TRAFFIC_ROUTES.filter(q=>{const x=(q.a[0]+q.b[0])*.5,z=(q.a[1]+q.b[1])*.5;return x>=t.bounds[0]&&x<t.bounds[2]&&z>=t.bounds[1]&&z<t.bounds[3];});
 // Replace array identity, not mutate it: natural graph caches group identities.
 v.routeSegments=v.routeSegments.concat(rows);
 for(const q of rows){
  // Sparse normal traffic only on clear straight approach lanes. No spawn
  // inside the roundabout or at its turns; vehicles enter it from the route.
  if(q.sourceId%2||q.L<12||Math.max(q.a[1],q.b[1])>1234||v.traffic.length>=78)continue;
  const seed=wcAssetHash(q.a[0],q.a[1],722),c=makeCar(q.a[0],q.a[1],q.dir);
  c.geoTraffic=true;c.mode='traffic';c.v=4+seed*3;c.wcRoute=q;c.wcS=q.L*.5;c.wcDir=1;c.wcNaturalSeed=seed;c.wcAirportSourceId=q.sourceId;c.w=2.30;c.d=4.36;
  c.kind=seed<.30?1:0;c.t=colors[Math.floor(seed*colors.length)%colors.length];wcGeoPose(c);
  if(wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||v.traffic.some(o=>D(o,c)<5.5))continue;
  v.traffic.push(c);
 }
}
function lifeFor(t){
 if(geoLife.has(t)){const v=geoLife.get(t);wcAirportExteriorPeople(t,v.people);wcAirportSourceTraffic(t,v);return v;}const people=[],traffic=[],segments=[];let n=0;
 for(const r of t.roads){if(r.water||r.w<5)continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]);if(L<8)continue;const dir=Math.atan2(b[0]-a[0],b[1]-a[1]);segments.push({a,b,L,dir,w:r.w,bridge:!!r.bridge,airport:!!r.airport});}}
 // The new city owns its populations by spatial road cell, not input-array order.
 // A first pass represents every walkable street block before filling second rows
 // of pedestrians and cars. No random teleport or spawning onto carriageways.
 if(wcLocalWorld&&wcLocalNewCityActive()){
  const groups=new Map(),cell=32;
  for(const q of segments){
   const mx=(q.a[0]+q.b[0])*.5,mz=(q.a[1]+q.b[1])*.5;
   if(mx<t.bounds[0]||mx>=t.bounds[2]||mz<t.bounds[1]||mz>=t.bounds[3])continue;
   const key=Math.floor(mx/cell)+','+Math.floor(mz/cell);
   if(!groups.has(key))groups.set(key,{key,mx,mz,items:[]});
   groups.get(key).items.push({q,seed:wcAssetHash(mx,mz,312)});
  }
  const cells=[...groups.values()].sort((a,b)=>wcAssetHash(a.mx,a.mz,314)-wcAssetHash(b.mx,b.mz,314)||a.key.localeCompare(b.key));
  for(const c of cells)c.items.sort((a,b)=>(b.q.L-a.q.L)*.15+a.seed-b.seed);
  const candidates=[];for(let i=0;i<Math.max(0,...cells.map(c=>c.items.length));i++)for(const c of cells)if(c.items[i])candidates.push(c.items[i]);
  const addPed=(q,seed,side=0)=>{
   const r=wcGeoSidewalkRoute(t,q,seed>.5?1:0,side);if(!r||r.L<3.75||people.length>=140)return false;
   const f=.24+.52*seed,x=r.a[0]+(r.b[0]-r.a[0])*f,z=r.a[1]+(r.b[1]-r.a[1])*f;
   if(people.some(p=>Math.hypot(p.x-x,p.z-z)<2.1))return false;
   const reverse=seed<.45,offset=r.L*(reverse?2-f:f),kind=Math.floor(seed*1009)%5;
   people.push({a0:r.a,b0:r.b,x,z,a:r.dir+(reverse?Math.PI:0),L:r.L,offset,phase:0,kind,civilian:true,hp:100,wcV2Seed:Math.abs(Math.floor(x*8191+z*131071))});
   return r.side;
  };
  const addCar=(q,seed)=>{
   if(q.airport||traffic.length>=78)return false;
   const c=makeCar(q.a[0],q.a[1],q.dir);
   c.geoTraffic=true;c.mode='traffic';c.v=4+seed*3;c.wcRoute=q;
   for(const direction of (seed<.5?[1,-1]:[-1,1]))for(const f of [.33+.34*seed,.5,.75,.25]){
    c.wcS=q.L*f;c.wcDir=direction;wcGeoPose(c);
    // Entire body on the actual carriageway, away from junction conflict zones.
    if(!q.bridge&&[-c.d*.48,0,c.d*.48].some(d=>[-c.w*.48,c.w*.48].some(w=>wcLocalRoadClearance(t,c.x+Math.sin(c.a)*d+Math.cos(c.a)*w,c.z+Math.cos(c.a)*d-Math.sin(c.a)*w)>-.12)))continue;
    if(!q.bridge&&t.wcJunctionAt?.(c.x,c.z,q.w*.58+.5))continue;
    if(wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||traffic.some(o=>D(o,c)<5.5))continue;
    traffic.push(c);return true;
   }return false;
  };
  const second=[];
  for(const {q,seed} of candidates){
   if(people.length<140){const side=addPed(q,seed);if(side&&q.L>=11)second.push({q,seed,side:-side});}
   if(traffic.length<78)addCar(q,seed);
   if(people.length>=140&&traffic.length>=78)break;
  }
  for(const o of second){if(people.length>=140)break;addPed(o.q,1-o.seed,o.side);}
  wcAirportExteriorPeople(t,people);const v={people,traffic,segments};wcAirportSourceTraffic(t,v);geoLife.set(t,v);return v;
 }
 const step=Math.max(1,Math.floor(segments.length/110));
 for(let k=0;k<segments.length&&n<110;k+=step){const q=segments[k];if(q.L<(wcLocalWorld?8:18))continue;n++;
 let {a,b,L,dir,w}=q,side=n%2?1:-1,off=w/2+1.1,x=-Math.cos(dir)*off*side,z=Math.sin(dir)*off*side;
 const sidewalk=wcLocalWorld?wcGeoSidewalkRoute(t,q,n):null;
 if(!wcLocalWorld||sidewalk){if(sidewalk){a=sidewalk.a;b=sidewalk.b;L=sidewalk.L;x=z=0;}people.push({a0:[a[0]+x,a[1]+z],b0:[b[0]+x,b[1]+z],x:a[0]+x,z:a[1]+z,a:dir,L,offset:n*9,phase:n,kind:n%5,civilian:true,hp:100});}
 if(n%2===0&&!q.airport){const c=makeCar(q.a[0],q.a[1],q.dir);c.geoTraffic=true;c.mode='traffic';c.v=5;c.wcRoute=q;c.wcS=q.L*(.18+.64*((n*.618)%1));c.wcDir=n%4===0?-1:1;wcGeoPose(c);
 if(!wcLocalWorld||(!wetAt(c.x,c.z)&&geoCarClear(c,c.x,c.z,c.a)&&!traffic.some(o=>D(o,c)<5.5)))traffic.push(c);}}
 const v={people,traffic,segments};geoLife.set(t,v);return v;
}
function wcGeoPose(c){const q=c.wcRoute,k=c.wcS/q.L,dir=q.dir+(c.wcDir<0?Math.PI:0),off=q.sourceTraffic?0:Math.min(1.7,q.w*.23);c.a=dir;c.x=q.a[0]+(q.b[0]-q.a[0])*k+Math.cos(dir)*off;c.z=q.a[1]+(q.b[1]-q.a[1])*k-Math.sin(dir)*off;
 // A source lane can rotate sharply at an intersection. Blend onto that lane
 // over its first metres rather than jumping sideways by twice the offset.
 if(c.wcJoin){const j=c.wcJoin,d=c.wcDir>0?c.wcS:q.L-c.wcS,u=Math.max(0,Math.min(1,d/j.len)),f=u*u*(3-2*u);
  c.x=j.x+(c.x-j.x)*f;c.z=j.z+(c.z-j.z)*f;c.a=j.a+Math.atan2(Math.sin(dir-j.a),Math.cos(dir-j.a))*f;
  if(u>=1)c.wcJoin=null;
 }c.wcGround=wcAirportSourceTrafficGround(c);}
let wcGeoPedestrians=[];
function wcGeoTick(dt,p){
 const active=new Set(),routes=[],ped=[],newCity=wcLocalWorld&&wcLocalNewCityActive(),trafficRange=newCity?(quality>=3?240:quality===2?195:150):240,pedRange=newCity?(quality>=3?160:quality===2?145:125):160;for(const t of tiles.values()){const b=t.bounds;if(p.x<b[0]-220||p.x>b[2]+220||p.z<b[1]-220||p.z>b[3]+220)continue;const v=lifeFor(t);for(const seg of v.segments)routes.push(seg);for(const q of v.people){if(D(q,p)>pedRange)continue;ped.push(q);if(q.wcRagdoll){wcTickRagdoll(q,dt,geoClear);continue;}q.offset+=dt*1.25;const f=(q.offset%(2*q.L))/q.L,k=f<1?f:2-f;q.x=q.a0[0]+(q.b0[0]-q.a0[0])*k;q.z=q.a0[1]+(q.b0[1]-q.a0[1])*k;q.a=Math.atan2(q.b0[0]-q.a0[0],q.b0[1]-q.a0[1])+(f>1?Math.PI:0);}
 for(const c of v.traffic){if(c!==car&&D(c,p)>trafficRange)continue;active.add(c);if(!cars.includes(c)&&!cars.some(o=>D(o,c)<5))cars.push(c);}}
 cars=cars.filter(c=>!c.geoTraffic||c===car||c.mode==='player'||active.has(c));wcGeoPedestrians=ped;
 for(const c of active){if(c===car)continue;if(wcCoast(c,dt,geoCarClear))continue;if(c.mode!=='traffic'||!cars.includes(c))continue;
 const lead=cars.some(o=>o!==c&&D(c,o)<9&&Math.cos(c.a)*Math.cos(o.a)+Math.sin(c.a)*Math.sin(o.a)>.4&&Math.sin(c.a)*(o.x-c.x)+Math.cos(c.a)*(o.z-c.z)>0);
 c.v=Math.max(0,Math.min(11,c.v+(lead?-6:2.4)*dt));const prev={x:c.x,z:c.z,a:c.a,s:c.wcS,route:c.wcRoute,dir:c.wcDir,join:c.wcJoin};c.wcS+=c.wcDir*c.v*dt;
 if(c.wcS<0||c.wcS>c.wcRoute.L){const q=c.wcRoute,end=c.wcDir>0?q.b:q.a;let best=null,score=-2;for(const r of routes){if(r===q)continue;for(const d of [1,-1]){const pt=d>0?r.a:r.b;if(Math.hypot(pt[0]-end[0],pt[1]-end[1])>2.2)continue;const a=r.dir+(d<0?Math.PI:0),s=Math.cos(a-c.a);if(s>score){best={r,d};score=s;}}}if(best){c.wcRoute=best.r;c.wcDir=best.d;c.wcS=best.d>0?0:best.r.L;}else{c.wcS=Math.max(0,Math.min(q.L,c.wcS));c.wcDir*=-1;c.v=1;}
  if(newCity){const r=c.wcRoute,dir=r.dir+(c.wcDir<0?Math.PI:0),off=Math.min(1.7,r.w*.23),k=c.wcS/r.L,X=r.a[0]+(r.b[0]-r.a[0])*k+Math.cos(dir)*off,Z=r.a[1]+(r.b[1]-r.a[1])*k-Math.sin(dir)*off;
   const gap=Math.hypot(X-prev.x,Z-prev.z);if(gap>.20)c.wcJoin={x:prev.x,z:prev.z,a:prev.a,len:Math.max(1.4,Math.min(5.5,2.4+gap*.85))};else c.wcJoin=null;
  }
 }
 wcGeoPose(c);if(!geoCarClear(c,c.x,c.z,c.a)||cars.some(o=>o!==c&&D(c,o)<3.7&&boxHit(c.x,c.z,1.05,o))){Object.assign(c,{x:prev.x,z:prev.z,a:prev.a,wcS:prev.s,wcRoute:prev.route,wcDir:prev.dir,wcJoin:prev.join,v:0});continue;}
 for(const q of ped)if(wcCanImpact(q)&&boxHit(q.x,q.z,.35,c))wcVehicleImpact(q,c,c);
 }
}
function drawGeoLife(t,p,now){const v=lifeFor(t);for(const q of v.people){if(D(q,p)>100||wetAt(q.x,q.z)||collides(q.x,q.z))continue;geoY=q.wcSourceGround??heightAt(q.x,q.z);human(q,now*.006+q.phase,q.kind);geoY=0;}}
