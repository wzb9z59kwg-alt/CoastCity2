// Real emitted traffic admission + authored source roads and hulls. No GPU/FPS claim.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(process.argv[2],'utf8'),raw=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
function pick(n){const a=src.indexOf('function '+n+'(');assert(a>=0,n);let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}assert.equal(depth,0,n);return src.slice(a,p);}
const start=src.indexOf('const wcGeoCarHullMM='),end=src.indexOf('window.wcGeoRuntimeActive=',start);assert(start>=0&&end>start);
const hull=src.slice(start,end),fits=JSON.parse(src.match(/const wcMoreSourceFits=(\{.*?\});/)[1]);
const keys=Object.keys(fits).filter(k=>!/(police|pursuit|patrol)/.test(k)).slice(0,6);assert.equal(keys.length,6);
const admissionStart=src.indexOf('for(const c of v.traffic){if(!wcAuthorFamilyReady(c.wcSourceModel)');const admissionEnd=src.indexOf('admitted++;',admissionStart);assert(admissionStart>=0&&admissionEnd>admissionStart);const admission=src.slice(admissionStart,admissionEnd+'admitted++;'.length)+'}';
const F=['wcTrafficSpawnCapture','wcTrafficSpawnCone','wcTrafficSpawnAllowed','wcGeoSpawnBodyClear','wcAuthorProgressTraffic','wcAssetHash','wcAuthorHash','wcGeoPose','bbox','wcLocalTileDecode','wcLocalGridInsert','wcFacilityColliderGrid','wcLocalRoadSegments','wcLocalRoadMaskIndex','wcLocalRoadClearance','wcRoadDistance','trafficSpawn','cc40ParkSpawn'];
const cx=vm.createContext({console,Math,assert,raw,fits,keys});
vm.runInContext(`let wcTrafficView=null,geo=true,scene='play',regionIndex=0,clock=1,yaw=0,gameLookYaw=0,player={x:-400,z:-400},car={x:100,z:100,a:0,v:12},cars=[],people=[];const window={wcV3GeoActive:()=>geo};const D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),wcLocalWorld=true,wcLocalNewCityActive=()=>true,wcMoreSourceKey=c=>c.wcSourceModel,wcAuthorFamilyReady=k=>keys.includes(k),wcAuthorReady=c=>keys.includes(c.wcSourceModel),wcVehicleCollisionPresent=()=>true,wcAuthorTileKeys=()=>keys,wcAuthorKeys=keys,wcAuthorSpecialKeys=new Set(),wcAuthorPortfolio=6,wcAuthorLoadPlan=keys,WC_LOCAL_SIDEWALK=2;const ts=new Map(),tk=(x,z)=>Math.floor(x/512)+','+Math.floor(z/512),need=(x,z)=>ts.get(tk(x,z)),within=(x,z)=>!!need(x,z),geoClear=()=>true,wetAt=()=>false,boxHit=()=>false,geoFootprint=()=>true,wcAirportSourceTrafficGround=()=>0;
function makeCar(x,z,a,key=keys[0]){const f=fits[key];return {x,z,a,w:f.dimensions[0],d:f.dimensions[2],kind:0,v:0,wcSourceModel:key,mode:'park'};}
let classic=[],TRAFFIC_MAX=140,TRAFFIC_NEAR=30,CC40_WORLD_MAX=180;const cc40LocalEdges=()=>classic,rnd=(a,b)=>(a+b)/2,clearCar=()=>true,placeTraffic=(c,e,s)=>Object.assign(c,sample(e,s),{mode:'traffic'}),sample=(e,s,side=0)=>({x:e.x+Math.sin(e.a)*s+Math.cos(e.a)*side,z:e.z+Math.cos(e.a)*s-Math.sin(e.a)*side,a:e.a});
`+F.map(pick).join('\n')+'\n'+hull+'\nfunction admitFixture(v,p,trafficRange){let admitted=0;const active=new Set();'+admission+'return {admitted,active};}'+`
for(const r of raw){const t=wcLocalTileDecode(r);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);wcFacilityColliderGrid(t);t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));ts.set(t.tx+','+t.ty,t);}
function capture(a=0){car.a=a;yaw=a;wcTrafficSpawnCapture({e:[car.x-Math.sin(a)*5,3,car.z-Math.cos(a)*5],t:[car.x,1,car.z],fov:57},1280,720);}
capture(0);const front=makeCar(100,115,0),rear=makeCar(100,85,0),visible=makeCar(100,195,0),hidden=makeCar(100,5,0),far=makeCar(100,310,0);assert(!wcTrafficSpawnAllowed(front,car));assert(!wcTrafficSpawnAllowed(rear,car));assert(!wcTrafficSpawnAllowed(visible,car));assert(wcTrafficSpawnAllowed(hidden,car));assert(wcTrafficSpawnAllowed(far,car));
// A look change before the next render must not expose a just-admitted car.
car.a=Math.PI;assert(!wcTrafficSpawnAllowed(hidden,car));car.a=0;
const t=ts.get('0,0'),v={segments:t.roads.filter(r=>!r.airport&&r.w>=5).map(r=>{const [a,b]=r.points;return {a,b,L:Math.hypot(b[0]-a[0],b[1]-a[1]),dir:Math.atan2(b[0]-a[0],b[1]-a[1]),w:r.w,bridge:r.bridge,airport:r.airport};}),traffic:[]};
// Use real authored road graph and source hull/static collision, allow each
// family its existing 13-vehicle target. Same function retries deferred rows.
let created=0,unsafe=0,checked=0;for(let i=0;i<60;i++){clock+=1.05;capture((i%8)*Math.PI/4);const before=v.traffic.length;wcAuthorProgressTraffic(t,v);for(const q of v.traffic.slice(before)){created++;checked++;if(!wcTrafficSpawnAllowed(q,car)||!wcGeoSpawnBodyClear(q))unsafe++;assert(D(q,car)>35);}}
assert.equal(unsafe,0);assert.equal(v.traffic.length,78);assert.equal(v.wcAuthorPrepared.size,6);assert.equal(v.wcAuthorZone,'0|0');assert.equal(created,78);
// Exact emitted admission loop: a dormant car in view must not appear or
// move; an already-safe source car enters once and keeps its identity.
capture(0);const deferred=v.traffic.find(q=>D(q,car)<180&&!wcTrafficSpawnAllowed(q,car)),safeCar=v.traffic.find(q=>D(q,car)<195&&wcTrafficSpawnAllowed(q,car)&&(!deferred||D(q,deferred)>8));assert(deferred&&safeCar);const oldPose=[deferred.x,deferred.z,deferred.a];cars=[];const first=admitFixture({traffic:[deferred,safeCar]},car,195);assert.equal(first.admitted,1);assert(cars.includes(safeCar)&&!cars.includes(deferred));assert.deepEqual([deferred.x,deferred.z,deferred.a],oldPose);const again=admitFixture({traffic:[deferred,safeCar]},car,195);assert.equal(again.admitted,0);assert(first.active.has(safeCar)&&again.active.has(safeCar));cars=[];
// Actual physical admission rejects an occupied source shell or wall.
const valid=v.traffic[0],other={...valid};cars=[other];assert(!wcGeoSpawnBodyClear(valid));cars=[];const wall=t.buildings[0];assert(!wcGeoSpawnBodyClear(makeCar(wall.x,wall.z,wall.a)));
// Classic refresh: same isolated live gate, initial scene still supports parked cars.
geo=false;car=null;player={x:0,z:0};yaw=0;wcTrafficSpawnCapture({e:[0,3,-5],t:[0,1,0],fov:57},1280,720);
classic=[{x:0,z:65,a:0,L:50}];assert(!trafficSpawn(player,40,140));assert.equal(cars.length,0);
classic=[{x:0,z:-115,a:0,L:50}];assert(trafficSpawn(player,40,140));assert.equal(cars.length,1);const id=cars[0];assert(!trafficSpawn(player,40,140,id));cars=[];classic=[{x:0,z:65,a:0,L:50}];assert(trafficSpawn(player,14,140,null,true));
console.log(JSON.stringify({sourceRoads:v.segments.length,planned:created,families:v.wcAuthorPrepared.size,unsafe,sourceHullChecks:checked,classicLiveVisibleRejected:true,classicInitialPopulationRetained:true,stalePlayerIgnored:true,dormantVisibleDeferred:true,activeIdentityRetained:true}));
`,cx,{timeout:120000});
