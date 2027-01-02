// V14 roads are stored in short, roughly 10–18 m pieces. The old 18 m
// cut-off rejected every segment of the tested residential and downtown tiles.
function wcGeoSidewalkRoute(t,q,n,forceSide=0,routeGrid=null){
 if(!wcLocalWorld)return null;
 if(wcLocalNewCityActive())return wcGeoSourceSidewalkRoute(t,q,n,forceSide,routeGrid);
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
// Continuous conservative source-city sidewalk corridor, computed once
// per streamed tile population. Project nearby real road capsules and
// static collider rings onto each candidate line, then remove intervals
// that could intersect a .46m pedestrian disc. No per-frame route cost.
// .02m static tolerance; actual authored unskipped 2m pavement slabs only.
function wcGeoSourceSidewalkRoute(t,q,n,forceSide=0,routeGrid=null){
 const {a,b,L,dir,w}=q;if(L<6||q.bridge||q.airport||typeof t.wcRoadMaskAt!=='function'||!t.grid)return null;
 const ux=(b[0]-a[0])/L,uz=(b[1]-a[1])/L,R=.48,inset=Math.min(1.6,L*.20),end=L-inset;
 if(end-inset<3)return null;
 // Each source route lives entirely inside its owning tile. A larger
 // land-sample margin also covers half of the .75m sample interval.
 const landR=.865,dirs=[[1,0],[-1,0],[0,1],[0,-1],[.707107,.707107],[-.707107,.707107],[.707107,-.707107],[-.707107,-.707107]];
 let best=null,bestLen=0;
 const candidates=[];
 for(const side of (forceSide?[forceSide]:[n%2?1:-1,n%2?-1:1])){
  const slabs=Math.max(1,Math.ceil(L/2.2)),k=side*w/2,skipped=[];
  for(let i=0;i<slabs;i++){
   const from=L*i/slabs,to=L*(i+1)/slabs,at=(from+to)/2,mx=a[0]+ux*at,mz=a[1]+uz*at;
   if([.48,1.48].some(v=>wcLocalRoadClearance(t,mx-uz*(k+side*v),mz+ux*(k+side*v))<.17))skipped.push([from-R,to+R]);
  }
  for(const off of [1.12,.85,1.34,.66]){
   const ox=a[0]-uz*side*(w/2+off),oz=a[1]+ux*side*(w/2+off);
   let lo=inset,hi=end;
   for(const [o,u,min,max] of [[ox,ux,t.bounds[0]+landR,t.bounds[2]-landR],[oz,uz,t.bounds[1]+landR,t.bounds[3]-landR]]){
    if(Math.abs(u)<1e-8){if(o<min||o>max){hi=-1;break;}}
    else{let A=(min-o)/u,B=(max-o)/u;if(A>B)[A,B]=[B,A];lo=Math.max(lo,A);hi=Math.min(hi,B);}
   }
   if(hi-lo<3)continue;
   const minX=Math.min(ox+ux*lo,ox+ux*hi)-R,maxX=Math.max(ox+ux*lo,ox+ux*hi)+R,minZ=Math.min(oz+uz*lo,oz+uz*hi)-R,maxZ=Math.max(oz+uz*lo,oz+uz*hi)+R;
   const blocked=skipped.slice(),seen=new Set(),project=(x,z)=>[(x-ox)*ux+(z-oz)*uz,-(x-ox)*uz+(z-oz)*ux];
   // Collider rings may occupy several grid cells, deduplicate identity.
   for(let i=Math.floor(minX/32);i<=Math.floor(maxX/32);i++)for(let j=Math.floor(minZ/32);j<=Math.floor(maxZ/32);j++)for(const f of t.grid.get(i+','+j)||[]){
    if(seen.has(f))continue;seen.add(f);const B=f.b;
    if(!B||B[2]<minX||B[0]>maxX||B[3]<minZ||B[1]>maxZ)continue;
    let u0=Infinity,u1=-Infinity,v0=Infinity,v1=-Infinity;
    for(const p of f.rings[0]){const [u,v]=project(...p);u0=Math.min(u0,u);u1=Math.max(u1,u);v0=Math.min(v0,v);v1=Math.max(v1,v);}
    if(v0<=R&&v1>=-R)blocked.push([u0-R,u1+R]);
   }
   // Source road mask index cells include every road padded by >=2.5m,
   // so visiting all intersected 12m cells is a conservative broadphase.
   seen.clear();const roadAt=t.wcRoadMaskAt;
   for(let i=Math.floor(minX/12);i<=Math.floor(maxX/12);i++)for(let j=Math.floor(minZ/12);j<=Math.floor(maxZ/12);j++)for(const r of roadAt(i*12+6,j*12+6)){
    if(seen.has(r))continue;seen.add(r);const rad=r.w/2+R;
    const [u0,v0]=project(...r.a),[u1,v1]=project(r.a[0]+r.dx,r.a[1]+r.dz),dv=v1-v0;
    let A=0,B=1;
    if(Math.abs(dv)<1e-8){if(Math.abs(v0)>rad)continue;}
    else{A=(-rad-v0)/dv;B=(rad-v0)/dv;if(A>B)[A,B]=[B,A];A=Math.max(0,A);B=Math.min(1,B);if(A>B)continue;}
    const X=u0+(u1-u0)*A,Z=u0+(u1-u0)*B;blocked.push([Math.min(X,Z)-rad,Math.max(X,Z)+rad]);
   }
   // Each previously accepted normal patrol owns a .94m separation
   // capsule (two .46m people + margin). Both can keep walking naturally,
   // without centerline crossings or phase-dependent head-on clipping.
   if(routeGrid){
    seen.clear();const rad=.94;
    for(let i=Math.floor(minX/16);i<=Math.floor(maxX/16);i++)for(let j=Math.floor(minZ/16);j<=Math.floor(maxZ/16);j++)for(const p of routeGrid.get(i+','+j)||[]){
     if(seen.has(p))continue;seen.add(p);
     const [u0,v0]=project(...p.a),[u1,v1]=project(...p.b),dv=v1-v0;let A=0,B=1;
     if(Math.abs(dv)<1e-8){if(Math.abs(v0)>rad)continue;}
     else{A=(-rad-v0)/dv;B=(rad-v0)/dv;if(A>B)[A,B]=[B,A];A=Math.max(0,A);B=Math.min(1,B);if(A>B)continue;}
     const X=u0+(u1-u0)*A,Z=u0+(u1-u0)*B;blocked.push([Math.min(X,Z)-rad,Math.max(X,Z)+rad]);
    }
   }
   blocked.sort((a,b)=>a[0]-b[0]);
   let head=lo;
   for(const [A,B] of blocked){if(B<=head)continue;if(A>=hi)break;
    if(A-head>=3)candidates.push({ox,oz,side,lo:head,hi:Math.min(hi,A)});
    head=Math.max(head,B);if(head>=hi)break;
   }
   if(hi-head>=3)candidates.push({ox,oz,side,lo:head,hi});
  }
 }
 // Check only viable candidates, longest first, with land/reserve margin.
 // These tests do not alter collider/road authority or original paths.
 candidates.sort((a,b)=>(b.hi-b.lo)-(a.hi-a.lo));
 const onLand=(x,z)=>{if(!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,landR))return false;
  return dirs.every(([u,v])=>wcLocalOnLand(t,x+u*landR,z+v*landR));};
 for(const c of candidates){
  const length=c.hi-c.lo;if(length<=bestLen)break;const steps=Math.max(1,Math.ceil(length/.75));let run=null;
  for(let i=0;i<=steps;i++){
   const s=c.lo+length*i/steps,x=c.ox+ux*s,z=c.oz+uz*s;
   if(!onLand(x,z)){run=null;continue;}if(run===null)run=s;
   const len=s-run;if(len>bestLen){bestLen=len;best={a:[c.ox+ux*run,c.oz+uz*run],b:[x,z],L:len,dir,side:c.side};}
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
 if(!wcLocalWorld||!wcLocalNewCityActive()||!wcLocalMetadata?.airport||!t.wcFacilityGrassReady||t.z!==14||t.wcAirportWalksReady)return;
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
// Original harbor .33m sidewalk top, exact exterior polygon certification.
// Each route is confined to its actual 512m source tile; west entrance and
// east shipping opening remain disconnected. No generic sidewalk inference.
const WC_HARBOR_EXTERIOR_WALKS=[[1,-1,[[960.80783,-26.52909],[959.873,-24.774],[958.149,-21.714],[956.34,-18.674],[954.446,-15.653],[952.469,-12.654],[950.409,-9.677],[948.267,-6.723],[946.043,-3.793],[943.95359,-1.1597]]],[1,0,[[942.04536,1.15509],[941.352,1.992],[938.887,4.845],[936.344,7.67],[933.722,10.467],[931.022,13.235],[928.246,15.973],[925.395,18.68],[922.469,21.355],[919.469,23.998],[918.44113,24.871]]],[1,0,[[916.91675,26.16571],[916.396,26.608],[913.251,29.183],[910.035,31.724],[906.749,34.228],[903.394,36.697],[899.971,39.128],[896.481,41.522],[892.925,43.876],[889.84019,45.84905]]],[1,0,[[888.14378,46.90828],[885.619,48.467],[881.872,50.702],[878.063,52.895],[874.193,55.046],[870.265,57.154],[866.279,59.219],[862.236,61.24],[858.74043,62.92511]]],[1,0,[[856.93089,63.7768],[853.984,65.147],[849.779,67.032],[845.521,68.871],[841.213,70.663],[836.856,72.407],[832.451,74.103],[828.0,75.751],[825.94696,76.48071]]],[1,0,[[824.06246,77.15051],[823.504,77.349],[818.964,78.898],[814.381,80.397],[809.758,81.846],[805.095,83.243],[800.394,84.589],[795.656,85.884],[792.00301,86.83476]]],[1,0,[[790.06502,87.32874],[786.077,88.316],[781.238,89.453],[776.368,90.536],[771.469,91.567],[766.542,92.543],[761.589,93.465],[757.28851,94.21385]]],[1,0,[[755.31571,94.54241],[751.609,95.145],[746.586,95.903],[741.542,96.605],[736.479,97.253],[731.4,97.844],[726.305,98.38],[722.09161,98.77578]]],[1,0,[[720.09931,98.9507],[716.073,99.284],[710.94,99.651],[705.798,99.962],[700.648,100.217],[695.491,100.415],[690.33,100.557],[686.64765,100.61761]]],[1,0,[[684.64786,100.64481],[680.0,100.67],[674.834,100.642],[669.67,100.557],[664.509,100.415],[659.352,100.217],[654.202,99.962],[651.16583,99.77837]]],[1,0,[[649.16948,99.65762],[649.06,99.651],[643.927,99.284],[638.805,98.86],[633.695,98.38],[628.6,97.844],[623.521,97.253],[618.458,96.605],[615.85113,96.24219]]],[1,0,[[613.87022,95.96649],[613.414,95.903],[608.391,95.145],[603.39,94.332],[598.411,93.465],[593.458,92.543],[588.531,91.567],[583.632,90.536],[580.92582,89.93419]]],[1,0,[[578.97351,89.50004],[578.762,89.453],[573.923,88.316],[569.116,87.126],[564.344,85.884],[559.606,84.589],[554.905,83.243],[550.242,81.846],[546.65365,80.72129]]],[1,0,[[544.74866,80.11233],[541.036,78.898],[536.496,77.349],[532.0,75.751],[527.549,74.103],[523.144,72.407],[518.787,70.663],[514.479,68.871],[513.37706,68.39508]]],[0,0,[[510.62294,67.2056],[510.221,67.032],[506.016,65.147],[501.863,63.216],[497.764,61.24],[493.721,59.219],[489.735,57.154],[485.807,55.046],[481.937,52.895],[478.128,50.702],[477.72761,50.46318]]],[0,0,[[476.00996,49.43864],[474.381,48.467],[470.696,46.192],[467.075,43.876],[463.519,41.522],[460.029,39.128],[456.606,36.697],[453.251,34.228],[449.965,31.724],[446.749,29.183],[445.73079,28.34933]]],[0,0,[[444.18332,27.08232],[443.604,26.608],[440.531,23.998],[437.531,21.355],[434.605,18.68],[431.754,15.973],[428.978,13.235],[426.278,10.467],[423.656,7.67],[421.113,4.845],[418.648,1.992],[417.95464,1.15509]]],[0,-1,[[416.04641,-1.1597],[413.957,-3.793],[411.733,-6.723],[409.591,-9.677],[407.531,-12.654],[405.554,-15.653],[403.66,-18.674],[401.851,-21.714],[400.127,-24.774],[398.487,-27.853],[396.934,-30.949],[395.467,-34.061],[395.30805,-34.42115]]],[0,-1,[[394.50049,-36.25087],[394.086,-37.19],[392.792,-40.333],[391.586,-43.489],[390.468,-46.658],[389.438,-49.84],[388.497,-53.031],[387.644,-56.233],[386.881,-59.444],[386.206,-62.662],[385.622,-65.888],[385.126,-69.119],[384.721,-72.355],[384.5511,-74.10303]]],[0,-1,[[384.5511,-96.55697],[384.721,-98.305],[385.126,-101.541],[385.622,-104.772],[386.206,-107.998],[386.881,-111.216],[387.644,-114.427],[388.497,-117.629],[389.438,-120.82],[390.468,-124.002],[391.586,-127.171],[392.792,-130.327],[394.0115,-133.28905]]],[0,-1,[[394.81454,-135.12069],[395.467,-136.599],[396.934,-139.711],[398.487,-142.807],[400.127,-145.886],[401.851,-148.946],[403.66,-151.986],[405.554,-155.007],[407.531,-158.006],[409.591,-160.983],[411.733,-163.937],[413.957,-166.867],[414.52703,-167.58541]]],[0,-1,[[415.77016,-169.15213],[416.262,-169.772],[418.648,-172.652],[421.113,-175.505],[423.656,-178.33],[426.278,-181.127],[428.978,-183.895],[431.754,-186.633],[434.605,-189.34],[437.531,-192.015],[440.531,-194.658],[442.42445,-196.26617]]],[0,-1,[[443.95406,-197.55461],[446.749,-199.843],[449.965,-202.384],[453.251,-204.888],[456.606,-207.357],[460.029,-209.788],[463.519,-212.182],[467.075,-214.536],[470.696,-216.852],[474.381,-219.127],[475.0239,-219.51048]]],[0,-1,[[476.74155,-220.53502],[478.128,-221.362],[481.937,-223.555],[485.807,-225.706],[489.735,-227.814],[493.721,-229.879],[497.764,-231.9],[501.863,-233.876],[506.016,-235.807],[510.221,-237.692],[510.62294,-237.8656]]],[1,-1,[[513.37706,-239.05508],[514.479,-239.531],[518.787,-241.323],[523.144,-243.067],[527.549,-244.763],[532.0,-246.411],[536.496,-248.009],[541.036,-249.558],[544.61319,-250.72802]]],[1,-1,[[546.51764,-251.33866],[550.242,-252.506],[554.905,-253.903],[559.606,-255.249],[564.344,-256.544],[569.116,-257.786],[573.923,-258.976],[578.69543,-260.09736]]],[1,-1,[[580.64755,-260.53231],[583.632,-261.196],[588.531,-262.227],[593.458,-263.203],[598.411,-264.125],[603.39,-264.992],[608.391,-265.805],[613.414,-266.563],[613.4467,-266.56755]]],[1,-1,[[615.42761,-266.84324],[618.458,-267.265],[623.521,-267.913],[628.6,-268.504],[633.695,-269.04],[638.805,-269.52],[643.927,-269.944],[648.60072,-270.27816]]],[1,-1,[[650.59674,-270.40395],[654.202,-270.622],[659.352,-270.877],[664.509,-271.075],[669.67,-271.217],[674.834,-271.302],[680.0,-271.33],[683.93521,-271.30867]]],[1,-1,[[685.93509,-271.28934],[690.33,-271.217],[695.491,-271.075],[700.648,-270.877],[705.798,-270.622],[710.94,-270.311],[716.073,-269.944],[719.24703,-269.68125]]],[1,-1,[[721.24016,-269.51576],[726.305,-269.04],[731.4,-268.504],[736.479,-267.913],[741.542,-267.265],[746.586,-266.563],[751.609,-265.805],[754.33091,-265.36251]]],[1,-1,[[756.305,-265.04158],[756.61,-264.992],[761.589,-264.125],[766.542,-263.203],[771.469,-262.227],[776.368,-261.196],[781.238,-260.113],[786.077,-258.976],[788.95817,-258.26275]]],[1,-1,[[790.89952,-257.78196],[795.656,-256.544],[800.394,-255.249],[805.095,-253.903],[809.758,-252.506],[814.381,-251.057],[818.964,-249.558],[822.85086,-248.23184]]],[1,-1,[[824.73825,-247.57032],[828.0,-246.411],[832.451,-244.763],[836.856,-243.067],[841.213,-241.323],[845.521,-239.531],[849.779,-237.692],[853.984,-235.807],[855.63844,-235.03774]]],[1,-1,[[857.45199,-234.19451],[858.137,-233.876],[862.236,-231.9],[866.279,-229.879],[870.265,-227.814],[874.193,-225.706],[878.063,-223.555],[881.872,-221.362],[885.619,-219.127],[886.80968,-218.39191]]],[1,-1,[[888.51149,-217.34127],[889.304,-216.852],[892.925,-214.536],[896.481,-212.182],[899.971,-209.788],[903.394,-207.357],[906.749,-204.888],[910.035,-202.384],[913.251,-199.843],[915.60125,-197.91871]]],[1,-1,[[917.13749,-196.63823],[919.469,-194.658],[922.469,-192.015],[925.395,-189.34],[928.246,-186.633],[931.022,-183.895],[933.722,-181.127],[936.344,-178.33],[938.887,-175.505],[940.85113,-173.2317]]],[1,-1,[[942.13919,-171.70183],[943.738,-169.772],[946.043,-166.867],[948.267,-163.937],[950.409,-160.983],[952.469,-158.006],[954.446,-155.007],[956.34,-151.986],[958.149,-148.946],[959.873,-145.886],[960.80783,-144.13091]]]];
function wcHarborWalkPose(path,S,dir){
 const d=Math.max(0,Math.min(path.L,S));let i=1;
 while(i<path.p.length-1&&path.s[i]<d)i++;
 const a=path.p[i-1],b=path.p[i],u=(d-path.s[i-1])/Math.max(.000001,path.s[i]-path.s[i-1]);
 return [a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,Math.atan2(b[0]-a[0],b[1]-a[1])+(dir<0?Math.PI:0)];
}
function wcHarborExteriorPeople(t,people){
 if(!wcLocalWorld||!wcLocalNewCityActive()||!wcLocalMetadata?.landmarks?.harbor||!t.wcFacilityHarborReady||t.z!==14||t.wcHarborWalksReady)return;
 t.wcHarborWalksReady=true;
 for(let id=0;id<WC_HARBOR_EXTERIOR_WALKS.length&&people.length<140;id++){
  const [tx,tz,p]=WC_HARBOR_EXTERIOR_WALKS[id];if(tx!==t.tx||tz!==t.ty)continue;
  const s=[0];for(let i=1;i<p.length;i++)s.push(s[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));
  const L=s[s.length-1],path={p,s,L},seed=wcAssetHash(p[0][0],p[0][1],873),dir=seed<.45?-1:1,S=L*(.2+.6*seed),q=wcHarborWalkPose(path,S,dir);
  if(!wcLocalOnLand(t,q[0],q[1])||collides(q[0],q[1])||people.some(p=>Math.hypot(p.x-q[0],p.z-q[1])<2.1))continue;
  people.push({a0:p[0],b0:p[p.length-1],x:q[0],z:q[1],a:q[2],L,offset:0,phase:0,kind:Math.floor(seed*1009)%5,civilian:true,hp:100,wcV2Seed:873000+id,wcSourceGround:.33,wcHarborWalk:path,wcHarborDir:dir,wcHarborS:S,wcHarborId:id});
 }
}
// Central Park and Luna Pier actual authored paving routes. The generated
// landmarks set their tile flags only after geometry + collider registration.
// Constrained source polyline movement is shared with the harbor sidewalk.
const WC_LANDMARK_EXTERIOR_WALKS=[["park",0,-1,0.055,[[6.44171,-55.50113],[6.40851,-54.64759],[6.13492,-52.31783],[5.68187,-50.03317],[5.05371,-47.8156],[4.2565,-45.68648],[3.29792,-43.66631],[2.1872,-41.77456],[0.98089,-40.09335]]],["park",-1,-1,0.055,[[-1.04585,-37.88629],[-1.94417,-37.04473],[-3.54346,-35.83389],[-5.22901,-34.82689],[-6.98459,-34.03343],[-8.79328,-33.46115],[-10.63767,-33.11557],[-12.5,-33.0],[-14.36233,-33.11557],[-16.20672,-33.46115],[-16.72813,-33.62613]]],["park",-1,-1,0.055,[[-18.60756,-34.30106],[-19.77099,-34.82689],[-21.45654,-35.83389],[-23.05583,-37.04473],[-24.55347,-38.44775],[-25.93503,-40.02944],[-27.1872,-41.77456],[-28.29792,-43.66631],[-29.2565,-45.68648],[-29.63506,-46.69751]]],["park",-1,-1,0.055,[[-30.27341,-48.59118],[-30.68187,-50.03317],[-31.13492,-52.31783],[-31.40851,-54.64759],[-31.5,-57.0],[-31.40851,-59.35241],[-31.13492,-61.68217],[-30.68187,-63.96683],[-30.27341,-65.40882]]],["park",-1,-1,0.055,[[-29.63506,-67.30249],[-29.2565,-68.31352],[-28.29792,-70.33369],[-27.1872,-72.22544],[-25.93503,-73.97056],[-24.55347,-75.55225],[-23.05583,-76.95527],[-21.45654,-78.16611],[-19.77099,-79.17311],[-18.60756,-79.69894]]],["park",-1,-1,0.055,[[-16.72813,-80.37387],[-16.20672,-80.53885],[-14.36233,-80.88443],[-12.5,-81.0],[-10.63767,-80.88443],[-8.79328,-80.53885],[-6.98459,-79.96657],[-5.22901,-79.17311],[-3.54346,-78.16611],[-1.94417,-76.95527],[-1.04585,-76.11371]]],["park",0,-1,0.055,[[0.98089,-73.90665],[2.1872,-72.22544],[3.29792,-70.33369],[4.2565,-68.31352],[5.05371,-66.1844],[5.68187,-63.96683],[6.13492,-61.68217],[6.40851,-59.35241],[6.44171,-58.49887]]],["park",-1,-1,0.072,[[-6.62992,-53.88825],[-6.74093,-53.675],[-7.05264,-53.18572],[-7.4058,-52.72546],[-7.79774,-52.29774],[-8.22546,-51.9058],[-8.68572,-51.55264],[-9.175,-51.24093],[-9.68959,-50.97305],[-10.22557,-50.75104],[-10.77885,-50.57659],[-11.34524,-50.45103],[-11.92041,-50.37531],[-12.5,-50.35],[-13.07959,-50.37531],[-13.65476,-50.45103],[-14.22115,-50.57659],[-14.77443,-50.75104],[-15.31041,-50.97305],[-15.825,-51.24093],[-16.31428,-51.55264],[-16.77454,-51.9058],[-17.20226,-52.29774],[-17.5942,-52.72546],[-17.94736,-53.18572],[-18.25907,-53.675],[-18.37008,-53.88825]]],["park",-1,-1,0.072,[[-18.37008,-60.11175],[-18.25907,-60.325],[-17.94736,-60.81428],[-17.5942,-61.27454],[-17.20226,-61.70226],[-16.77454,-62.0942],[-16.31428,-62.44736],[-15.825,-62.75907],[-15.31041,-63.02695],[-14.77443,-63.24896],[-14.22115,-63.42341],[-13.65476,-63.54897],[-13.07959,-63.62469],[-12.5,-63.65],[-11.92041,-63.62469],[-11.34524,-63.54897],[-10.77885,-63.42341],[-10.22557,-63.24896],[-9.68959,-63.02695],[-9.175,-62.75907],[-8.68572,-62.44736],[-8.22546,-62.0942],[-7.79774,-61.70226],[-7.4058,-61.27454],[-7.05264,-60.81428],[-6.74093,-60.325],[-6.62992,-60.11175]]],["luna",0,0,0.027,[[169.75,188.1],[169.75,205.9]]],["luna",0,0,0.027,[[169.75,207.9],[169.75,225.7]]],["luna",0,0,0.027,[[169.75,227.7],[169.75,245.5]]],["luna",0,0,0.021,[[140.0,216.7],[163.8,216.7]]]];
function wcLandmarkExteriorPeople(t,people){
 if(!wcLocalWorld||!wcLocalNewCityActive()||t.z!==14||(!t.wcCentralPark&&!t.wcLuna))return;
 const ready=t.wcLandmarkWalksReady||(t.wcLandmarkWalksReady=new Set());
 for(const kind of ['park','luna']){
  if(ready.has(kind)||(kind==='park'?!t.wcCentralPark:!t.wcLuna))continue;
  ready.add(kind);
  for(let id=0;id<WC_LANDMARK_EXTERIOR_WALKS.length&&people.length<140;id++){
   const [site,tx,tz,y,p]=WC_LANDMARK_EXTERIOR_WALKS[id];if(site!==kind||tx!==t.tx||tz!==t.ty)continue;
   const s=[0];for(let i=1;i<p.length;i++)s.push(s[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));
   const L=s[s.length-1],path={p,s,L},seed=wcAssetHash(p[0][0],p[0][1],914),dir=seed<.45?-1:1,S=L*(.2+.6*seed),q=wcHarborWalkPose(path,S,dir);
   if(!wcLocalOnLand(t,q[0],q[1])||collides(q[0],q[1])||people.some(p=>Math.hypot(p.x-q[0],p.z-q[1])<2.1))continue;
   people.push({a0:p[0],b0:p[p.length-1],x:q[0],z:q[1],a:q[2],L,offset:0,phase:0,kind:Math.floor(seed*1009)%5,civilian:true,hp:100,wcV2Seed:914000+id,wcSourceGround:y,wcHarborWalk:path,wcHarborDir:dir,wcHarborS:S,wcLandmarkKind:kind,wcLandmarkId:id});
  }
 }
}
// Original Airport V4 western public terminal frontage, outside the
// terminal west wall. Only certified .30m top paving is used; no crossing
// the unverified second roundabout, aircraft apron, or terminal interior.
const WC_AIRPORT_TERMINAL_WALKS=[[2,3,0.3,[[1068.8,1996.0],[1068.8,2019.0]]],[2,3,0.3,[[1068.8,2026.0],[1068.8,2035.0]]],[2,3,0.3,[[1079.2,1959.0],[1079.2,2001.5]]],[2,3,0.3,[[1079.2,2003.5],[1079.2,2046.0]]],[2,4,0.3,[[1068.8,2295.0],[1068.8,2306.0]]],[2,4,0.3,[[1068.8,2311.0],[1068.8,2323.0]]],[2,4,0.3,[[1068.8,2343.0],[1068.8,2351.0]]],[2,4,0.3,[[1068.8,2359.0],[1068.8,2371.0]]],[2,4,0.3,[[1068.8,2391.0],[1068.8,2403.0]]],[2,4,0.3,[[1068.8,2423.0],[1068.8,2435.0]]],[2,4,0.3,[[1068.8,2439.0],[1068.8,2448.0]]],[2,4,0.3,[[1068.8,2455.0],[1068.8,2467.0]]],[2,4,0.3,[[1068.8,2471.0],[1068.8,2479.0]]],[2,4,0.3,[[1068.8,2522.0],[1068.8,2531.0]]],[2,4,0.3,[[1079.2,2050.0],[1079.2,2100.33333]]],[2,4,0.3,[[1079.2,2102.33333],[1079.2,2152.66667]]],[2,4,0.3,[[1079.2,2154.66667],[1079.2,2205.0]]],[2,4,0.3,[[1079.2,2215.0],[1079.2,2262.0]]],[2,4,0.3,[[1079.2,2264.0],[1079.2,2311.0]]],[2,4,0.3,[[1079.2,2313.0],[1079.2,2360.0]]],[2,4,0.3,[[1079.2,2362.0],[1079.2,2409.0]]],[2,4,0.3,[[1079.2,2411.0],[1079.2,2458.0]]],[2,4,0.3,[[1079.2,2460.0],[1079.2,2507.0]]],[2,4,0.3,[[1079.2,2509.0],[1079.2,2556.0]]],[2,5,0.3,[[1079.2,2562.0],[1079.2,2615.0]]],[2,5,0.3,[[1079.2,2625.0],[1079.2,2703.0]]]];
function wcAirportTerminalPeople(t,people){
 if(!wcLocalWorld||!wcLocalNewCityActive()||!wcLocalMetadata?.airport||t.z!==14||t.tx!==2||t.ty<3||t.ty>5||t.wcAirportTerminalWalksReady)return;
 // Facility queue records this exact source URL only after successful,
 // still-current GPU upload. Cached lifeFor tiles retry until it is present;
 // no grass-mask dependency and no pedestrians on still-missing geometry.
 const url=wcLocalBase+'/airport/'+t.tx+'/'+t.ty;
 if(typeof wcFacilityDone==='undefined'||!wcFacilityDone.get(t)?.has(url)||!t.meshes?.some(m=>m.wcFacility))return;
 t.wcAirportTerminalWalksReady=true;
 for(let id=0;id<WC_AIRPORT_TERMINAL_WALKS.length&&people.length<140;id++){
  const [tx,tz,y,p]=WC_AIRPORT_TERMINAL_WALKS[id];if(tx!==t.tx||tz!==t.ty)continue;
  const L=Math.hypot(p[1][0]-p[0][0],p[1][1]-p[0][1]),path={p,s:[0,L],L},seed=wcAssetHash(p[0][0],p[0][1],924),dir=seed<.45?-1:1,S=L*(.2+.6*seed),q=wcHarborWalkPose(path,S,dir);
  if(!wcLocalOnLand(t,q[0],q[1])||collides(q[0],q[1])||people.some(p=>Math.hypot(p.x-q[0],p.z-q[1])<2.1))continue;
  people.push({a0:p[0],b0:p[1],x:q[0],z:q[1],a:q[2],L,offset:0,phase:0,kind:Math.floor(seed*1009)%5,civilian:true,hp:100,wcV2Seed:924000+id,wcSourceGround:y,wcHarborWalk:path,wcHarborDir:dir,wcHarborS:S,wcTerminalWalkId:id});
 }
}
// Real paved public transfer plazas at the mainland airport and harbor
// entrances. A swept .46m corridor for every bounded path is verified against
// the current backend tile, all roads, building footprints and shelters.
// Never cross the bridge carriageway or place walkers on uncovered water.
const WC_TRANSFER_PLAZA_WALKS=[["airport",[[45,326],[45,346]]],["airport",[[70,326],[70,346]]],["airport",[[100,298],[100,321]]],["airport",[[126,323],[126,346]]],["airport",[[43,301],[55,301]]],["airport",[[73,301],[90,301]]],["harbor",[[156,82],[156,104]]],["harbor",[[173,124],[173,151]]]];
function wcTransferPlazaPeople(t,people){
 if(!wcLocalWorld||!wcLocalNewCityActive()||t.z!==14||t.tx!==0||t.ty!==0||t.wcTransferPlazaWalksReady||!t.meshes?.length||!t.accessPlazas?.length)return;
 t.wcTransferPlazaWalksReady=true;
 for(let id=0;id<WC_TRANSFER_PLAZA_WALKS.length&&people.length<140;id++){
  const [site,p]=WC_TRANSFER_PLAZA_WALKS[id],L=Math.hypot(p[1][0]-p[0][0],p[1][1]-p[0][1]),path={p,s:[0,L],L};
  // Backend safety certificate is supplemented by conservative runtime
  // checks of the current ready tile and its actual collision grid.
  let clear=true;const n=Math.ceil(L/.5);
  for(let i=0;i<=n&&clear;i++){
   const k=i/n,x=p[0][0]+(p[1][0]-p[0][0])*k,z=p[0][1]+(p[1][1]-p[0][1])*k;
   clear=t.accessPlazas.some(poly=>wcPointRing(x,z,poly))&&wcLocalOnLand(t,x,z)&&wcLocalRoadClearance(t,x,z)>2.7&&geoClear(x,z)&&!wetAt(x,z);
  }
  if(!clear)continue;
  const seed=wcAssetHash(p[0][0],p[0][1],934),dir=seed<.45?-1:1,S=L*(.2+.6*seed),q=wcHarborWalkPose(path,S,dir);
  if(people.some(p=>Math.hypot(p.x-q[0],p.z-q[1])<2.1))continue;
  people.push({a0:p[0],b0:p[1],x:q[0],z:q[1],a:q[2],L,offset:0,phase:0,kind:Math.floor(seed*1009)%5,civilian:true,hp:100,wcV2Seed:934000+id,wcSourceGround:.025,wcHarborWalk:path,wcHarborDir:dir,wcHarborS:S,wcTransferPlazaSite:site==='airport'&&!wcLocalMetadata?.airport?'south':site==='harbor'&&!wcLocalMetadata?.landmarks?.harbor?'east':site,wcTransferPlazaId:id});
 }
}
function wcHarborExteriorStep(q,dt,pace){
 const path=q.wcHarborWalk,dir=q.wcHarborDir,target=dir>0?path.L:0,distance=Math.abs(target-q.wcHarborS);
 if(distance<.015){const p=wcHarborWalkPose(path,target,dir);if(geoClear(p[0],p[1])&&!wetAt(p[0],p[1])){q.x=p[0];q.z=p[1];q.wcHarborS=target;q.wcHarborDir*=-1;q.wcHarborTurning=true;}return true;}
 const S=q.wcHarborS+dir*Math.min(distance,dt*Math.max(.65,Math.min(1.65,Number(pace)||1.25))),p=wcHarborWalkPose(path,S,dir),yaw=Math.atan2(Math.sin(p[2]-q.a),Math.cos(p[2]-q.a));
 // Gradual tangent tracking on the curve; at patrol ends turn in place
 // before retracing the exact certified path. No shortcut across water.
 q.a+=Math.sign(yaw)*Math.min(Math.abs(yaw),dt*4);
 if(q.wcHarborTurning&&Math.abs(yaw)>.035)return true;
 q.wcHarborTurning=false;
 if(geoClear(p[0],p[1])&&!wetAt(p[0],p[1])){q.x=p[0];q.z=p[1];q.wcHarborS=S;}
 return true;
}
function wcAirportExteriorStep(q,dt,pace){
 if(q.wcHarborWalk)return wcHarborExteriorStep(q,dt,pace);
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
// Authored harbor west entrance + southern quarter of the real C-shaped
// perimeter road. One directed 9m-diameter turn returns to the existing
// bridge, never approaching the east shipping opening or source walkways.
const WC_HARBOR_TRAFFIC_POINTS=[[370,-87.03],[380,-87.03],[384.89899,-88.51251],[387.98927,-92.14902],[389.8608,-96.72303],[391.10354,-101.01803],[394.40575,-116.58667],[399.88151,-131.91743],[407.48914,-146.89363],[417.17074,-161.40129],[428.85263,-175.33],[442.44591,-188.57376],[457.84711,-201.03177],[474.93903,-212.60922],[493.59159,-223.218],[512,-231.98541],[513.66283,-232.77737],[535,-241.21457],[557.4407,-248.4654],[580.81416,-254.47467],[604.94248,-259.19665],[629.64203,-262.5954],[654.72483,-264.64505],[680,-265.33],[682.25,-264.72711],[683.89711,-263.08],[684.5,-260.83],[683.89711,-258.58],[682.25,-256.93289],[680,-256.33],[655.50924,-255.67929],[631.20486,-253.73213],[607.27185,-250.50332],[583.89234,-246.01744],[561.24427,-240.30863],[539.5,-233.42034],[518.82502,-225.405],[512,-222.21806],[499.37668,-216.3236],[481.30299,-206.24526],[464.74151,-195.24668],[449.81828,-183.41157],[436.64686,-170.83],[425.32751,-157.59772],[415.94637,-143.81544],[408.57484,-129.58806],[403.26902,-115.02384],[400.06929,-100.23363],[397.93659,-95.10806],[394.00964,-89.68182],[388.8452,-85.38057],[383,-83.63],[370,-83.63]];
const WC_HARBOR_TRAFFIC_ROUTES=WC_HARBOR_TRAFFIC_POINTS.slice(1).map((b,i)=>{
 const a=WC_HARBOR_TRAFFIC_POINTS[i],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);
 return {a,b,L,dir:Math.atan2(dx,dz),w:5.2,airport:true,bridge:false,sourceTraffic:true,sourceKind:'harbor',sourceId:1000+i};
});
function wcHarborSourceTraffic(t,v){
 if(!wcLocalWorld||!wcLocalNewCityActive()||!wcLocalMetadata?.landmarks?.harbor||!t.wcFacilityHarborReady||t.z!==14||t.wcHarborTrafficReady||!v.routeSegments)return;
 t.wcHarborTrafficReady=true;
 const rows=WC_HARBOR_TRAFFIC_ROUTES.filter(q=>{const x=(q.a[0]+q.b[0])*.5,z=(q.a[1]+q.b[1])*.5;return x>=t.bounds[0]&&x<t.bounds[2]&&z>=t.bounds[1]&&z<t.bounds[3];});
 v.routeSegments=v.routeSegments.concat(rows);
 for(const q of rows){
  // Sparse approach/perimeter population only; never spawn in the gate
  // merge, the turnout, or across a streaming tile seam.
  const x=(q.a[0]+q.b[0])*.5;
  if(q.sourceId%2||q.L<10||x<414||x>655||v.traffic.length>=78)continue;
  const seed=wcAssetHash(q.a[0],q.a[1],874),c=makeCar(q.a[0],q.a[1],q.dir);
  c.geoTraffic=true;c.mode='traffic';c.v=4+seed*3;c.wcRoute=q;c.wcS=q.L*.5;c.wcDir=1;c.wcNaturalSeed=seed;c.wcHarborSourceId=q.sourceId;c.w=2.30;c.d=4.36;
  c.kind=seed<.30?1:0;c.t=colors[Math.floor(seed*colors.length)%colors.length];wcGeoPose(c);
  if(wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||v.traffic.some(o=>D(o,c)<5.5))continue;
  v.traffic.push(c);
 }
}
function wcAirportSourceTrafficGround(c){
 const source=c.wcRoute?.sourceTraffic?c.wcRoute:c.wcNaturalPlan?.r?.sourceTraffic?c.wcNaturalPlan.r:null;
 if(source?.sourceKind==='harbor'){
  // Existing access bridge grade reaches .39 at x370. Original entrance
  // asphalt .39 (seawall lip .40), source perimeter asphalt .29. Smooth
  // the 10cm actual threshold without affecting the original source mesh.
  if(c.x<370)return heightAt(c.x,c.z);
  const edge=Math.min(388-c.x,8-Math.abs(c.z+85.33));
  return .29+.10*Math.max(0,Math.min(1,(edge+1)/2));
 }
 // The generated access deck is .13m; the actual source paved strips .28m
 // and outer circle .29m. Blend the 15cm join over the first metres.
 if(!c.wcRoute?.sourceTraffic&&!c.wcNaturalPlan?.r?.sourceTraffic)return heightAt(c.x,c.z);
 return .13+.15*Math.max(0,Math.min(1,(c.z-523)/3))+.01*Math.max(0,Math.min(1,(c.z-1261)/3));
}
function wcAirportSourceTraffic(t,v){
 if(!wcLocalWorld||!wcLocalNewCityActive()||!wcLocalMetadata?.airport||!t.wcFacilityGrassReady||t.z!==14||t.wcAirportTrafficReady||!v.routeSegments)return;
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
// Preserve the fixed per-tile pedestrian budget for actual authored public
// paths. Dense street tiles previously reached 140 ordinary NPCs first,
// suppressing Central Park/Luna/transfer walkers and late-streamed harbor
// entirely. Synchronous source walkers spawn first; unready original-source
// paths reserve exactly their potential slots until the correct mesh arrives.
function wcSourcePedestrians(t,people){
 wcAirportExteriorPeople(t,people);wcHarborExteriorPeople(t,people);wcLandmarkExteriorPeople(t,people);wcAirportTerminalPeople(t,people);wcTransferPlazaPeople(t,people);
}
function wcPendingSourcePedSlots(t){
 if(t.z!==14)return 0;let n=0;
 if(wcLocalMetadata?.airport&&!t.wcAirportWalksReady)for(const [x,z0,z1] of WC_AIRPORT_EXTERIOR_WALKS){
  if(x<t.bounds[0]+.5||x>t.bounds[2]-.5)continue;
  const length=Math.min(z1,t.bounds[3]-.5)-Math.max(z0,t.bounds[1]+.5);
  if(length>=12)n+=Math.max(1,Math.floor(length/36));
 }
 if(wcLocalMetadata?.landmarks?.harbor&&!t.wcHarborWalksReady)for(const [tx,tz] of WC_HARBOR_EXTERIOR_WALKS)if(tx===t.tx&&tz===t.ty)n++;
 for(const [kind,tx,tz] of WC_LANDMARK_EXTERIOR_WALKS)if(tx===t.tx&&tz===t.ty&&!t.wcLandmarkWalksReady?.has(kind))n++;
 if(wcLocalMetadata?.airport&&!t.wcAirportTerminalWalksReady)for(const [tx,tz] of WC_AIRPORT_TERMINAL_WALKS)if(tx===t.tx&&tz===t.ty)n++;
 if(t.tx===0&&t.ty===0&&!t.wcTransferPlazaWalksReady)n+=WC_TRANSFER_PLAZA_WALKS.length;
 return Math.min(140,n);
}
function lifeFor(t){
 if(geoLife.has(t)){const v=geoLife.get(t);wcSourcePedestrians(t,v.people);wcAirportSourceTraffic(t,v);wcHarborSourceTraffic(t,v);return v;}const people=[],traffic=[],segments=[];let n=0;
 for(const r of t.roads){if(r.water||r.w<5)continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]);if(L<8)continue;const dir=Math.atan2(b[0]-a[0],b[1]-a[1]);segments.push({a,b,L,dir,w:r.w,bridge:!!r.bridge,airport:!!r.airport});}}
 // The new city owns its populations by spatial road cell, not input-array order.
 // A first pass represents every walkable street block before filling second rows
 // of pedestrians and cars. No random teleport or spawning onto carriageways.
 if(wcLocalWorld&&wcLocalNewCityActive()){
  wcSourcePedestrians(t,people);const ordinaryLimit=140-wcPendingSourcePedSlots(t);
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
  const routeGrid=new Map(),reservePedRoute=r=>{
   const rad=.94,minX=Math.min(r.a[0],r.b[0])-rad,maxX=Math.max(r.a[0],r.b[0])+rad,minZ=Math.min(r.a[1],r.b[1])-rad,maxZ=Math.max(r.a[1],r.b[1])+rad;
   for(let i=Math.floor(minX/16);i<=Math.floor(maxX/16);i++)for(let j=Math.floor(minZ/16);j<=Math.floor(maxZ/16);j++){
    const key=i+','+j;if(!routeGrid.has(key))routeGrid.set(key,[]);routeGrid.get(key).push(r);
   }
  };
  const addPed=(q,seed,side=0)=>{
   const r=wcGeoSidewalkRoute(t,q,seed>.5?1:0,side,routeGrid);if(!r||r.L<3.75||people.length>=ordinaryLimit)return false;
   const f=.24+.52*seed,x=r.a[0]+(r.b[0]-r.a[0])*f,z=r.a[1]+(r.b[1]-r.a[1])*f;
   if(people.some(p=>Math.hypot(p.x-x,p.z-z)<2.1))return false;
   const reverse=seed<.45,offset=r.L*(reverse?2-f:f),kind=Math.floor(seed*1009)%5;
   people.push({a0:r.a,b0:r.b,x,z,a:r.dir+(reverse?Math.PI:0),L:r.L,offset,phase:0,kind,civilian:true,hp:100,wcV2Seed:Math.abs(Math.floor(x*8191+z*131071))});
   reservePedRoute(r);return r.side;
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
   if(people.length<ordinaryLimit){const side=addPed(q,seed);if(side&&q.L>=11)second.push({q,seed,side:-side});}
   if(traffic.length<78)addCar(q,seed);
   if(people.length>=ordinaryLimit&&traffic.length>=78)break;
  }
  for(const o of second){if(people.length>=ordinaryLimit)break;addPed(o.q,1-o.seed,o.side);}
  const v={people,traffic,segments};wcAirportSourceTraffic(t,v);wcHarborSourceTraffic(t,v);geoLife.set(t,v);return v;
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
