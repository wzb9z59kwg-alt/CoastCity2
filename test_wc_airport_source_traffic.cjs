// Run against actual generated main/peace engine script (extracted from HTTP).
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const file=process.argv[2]||'entry_main.js',raw=fs.readFileSync(file,'utf8');const start=raw.indexOf('function wcGeoSidewalkRoute'),end=raw.indexOf('physics=function(dt){if(!activated',start);assert(start>=0&&end>start);
const source=raw.slice(start,end);let newcity=true,blocked=false;
const D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),colors=[[.2,.3,.4],[.9,.9,.9],[.1,.1,.1],[.5,.1,.2]],makeCar=(x,z,a)=>({x,z,a,w:2.1,d:4.3,v:0,kind:0,t:colors[0],mode:'park'});
const s={wcLocalWorld:true,wcLocalNewCityActive:()=>newcity,geoLife:new WeakMap(),wcAssetHash:(x,z,k)=>((Math.sin(x+z+k)*1234)%1+1)%1,colors,makeCar,D,wcLocalOnLand:()=>true,collides:()=>false,geoClear:()=>true,geoCarClear:()=>!blocked,wetAt:()=>false,heightAt:()=>.13,clock:0};
vm.createContext(s);vm.runInContext(source+'\nthis.F={lifeFor,wcNaturalGraph,wcNaturalGrid,wcNaturalStep,wcTrafficOverlap,wcNaturalLane,wcNaturalPlan,wcNaturalCurveAt,wcNaturalOptions,WC_AIRPORT_TRAFFIC_ROUTES,wcAirportSourceTrafficGround};',s);const F=s.F;
const tile=(ty,ready,z=14)=>({z,tx:2,ty,bounds:[1024,ty*512,1536,(ty+1)*512],roads:[],grid:new Map(),wcFacilityGrassReady:ready});
const t1=tile(1,false),t2=tile(2,true),v1=F.lifeFor(t1),v2=F.lifeFor(t2);assert.equal(v1.routeSegments.length,0);const old=v1.routeSegments;t1.wcFacilityGrassReady=true;assert.strictEqual(F.lifeFor(t1),v1);assert(v1.routeSegments.length>0&&v1.routeSegments!==old);let count=v1.routeSegments.length;F.lifeFor(t1);assert.equal(v1.routeSegments.length,count);
newcity=false;assert.equal(F.lifeFor(tile(2,true)).routeSegments.length,0);newcity=true;assert.equal(F.lifeFor(tile(2,true,11)).routeSegments.length,0);
const routes=[...v1.routeSegments,...v2.routeSegments].sort((a,b)=>a.sourceId-b.sourceId);assert.equal(routes.length,108);assert.equal(new Set(routes.map(r=>r.sourceId)).size,108);assert(routes.every(r=>r.sourceTraffic&&r.airport&&!r.bridge));
const bridgeRows=JSON.parse(fs.readFileSync('airport_bridge_audit.json')).map(([a,b,w,kind])=>({a:a.slice(0,2),b:b.slice(0,2),L:Math.hypot(b[0]-a[0],b[1]-a[1]),dir:Math.atan2(b[0]-a[0],b[1]-a[1]),w,bridge:kind===1,airport:false})),bridge=bridgeRows.at(-1),graph=F.wcNaturalGraph([bridgeRows,v1.routeSegments,v2.routeSegments]);assert.equal(graph.total,108+bridgeRows.length);assert(F.wcNaturalOptions(bridge,1,graph).some(o=>o.r.sourceId===0&&o.d===1));assert(F.wcNaturalOptions(routes.at(-1),1,graph).some(o=>o.r===bridge&&o.d===-1));
// Source graph never exposes the next tile until its original mesh is ready.
const seam=routes.find(r=>r.a[1]<1024&&r.b[1]===1024),after=routes.find(r=>r.a[1]===1024&&r.b[1]>1024);assert(seam&&after);
const partial=F.wcNaturalGraph([[bridge],v1.routeSegments]);assert(!F.wcNaturalOptions(seam,1,partial).some(o=>o.r===after));
assert(F.wcNaturalOptions(seam,1,graph).some(o=>o.r===after));
const oversized={wcRoute:bridge,wcDir:1,wcS:0,w:2.5,d:4.7};assert(!F.wcNaturalPlan(oversized,graph));
const carOn=(r,at,w=2.1,d=4.3)=>{const c={...makeCar(0,0,0),w,d,geoTraffic:true,mode:'traffic',v:3,wcRoute:r,wcDir:1,wcS:at,wcNaturalSeed:.4};[c.x,c.z,c.a]=F.wcNaturalLane(r,1,at);return c;};
// A source-boundary vehicle brakes when the next mesh tile is unavailable,
// then resumes forward once the ready tile's new graph group appears.
const seamCar=carOn(seam,seam.L-1);for(let f=0;f<200;f++){s.clock=f*.05;F.wcNaturalStep(seamCar,.05,partial,F.wcNaturalGrid([seamCar]));}assert.equal(seamCar.wcRoute,seam);assert(seamCar.v<.05);assert(seamCar.z<1024);
for(let f=200;f<400;f++){s.clock=f*.05;F.wcNaturalStep(seamCar,.05,graph,F.wcNaturalGrid([seamCar]));}assert(seamCar.z>1024&&seamCar.wcRoute.sourceTraffic&&seamCar.wcDir===1);
// An ordinary bridge car takes the certified body envelope only in the
// airport and restores exact old physics dimensions when returning.
const regular=carOn(bridge,1);let sourceEntered=false,restored=false;
for(let f=0;f<15000;f++){s.clock=f*.05;F.wcNaturalStep(regular,.05,graph,F.wcNaturalGrid([regular]));if(regular.wcRoute.sourceTraffic){sourceEntered=true;assert.equal(regular.w,2.30);assert.equal(regular.d,4.36);}else if(sourceEntered&&!regular.wcAirportSavedBody){assert.equal(regular.w,2.1);assert.equal(regular.d,4.3);restored=true;break;}}
assert(sourceEntered&&restored);

for(const r of routes){let valid=F.wcNaturalOptions(r,1,graph);assert(valid.some(o=>o.r.sourceTraffic?o.d===1:o.r===bridge));assert(!valid.some(o=>o.r.sourceTraffic&&o.d!==1));}
const spawned=[...v1.traffic,...v2.traffic];assert(spawned.length>20&&spawned.length<60);assert.equal(new Set(spawned.map(c=>c.wcAirportSourceId)).size,spawned.length);for(const c of spawned){assert.equal(c.wcDir,1);assert(c.wcGround>=.279&&c.wcGround<=.291);assert.equal(c.w,2.30);assert.equal(c.d,4.36);assert(c.z<1234);}
// Check actual natural planner curved lane transitions, including look-through
// of short connectors, at 5cm intervals and full all-eight-type envelope.
const poses=[],plans=[],all=[bridge,...routes];for(let i=0;i<all.length;){const r=all[i],c={wcRoute:r,wcDir:1,wcS:Math.max(0,r.L-14),wcNaturalTurns:i,wcNaturalSeed:.25,w:2.3,d:4.36},p=F.wcNaturalPlan(c,graph);assert(p,`plan ${i}`);const next=p.r===bridge?all.length:all.indexOf(p.r);assert(next>i&&next<=i+4);let a=i?plans.at(-1).out:r.L-4,b=p.start;assert(b>=a-.001);let n=Math.max(1,Math.ceil((b-a)/.05));for(let j=0;j<=n;j++)poses.push(F.wcNaturalLane(r,1,a+(b-a)*j/n));n=Math.ceil(p.total/.05);for(let j=0;j<=n;j++)poses.push(F.wcNaturalCurveAt(p,p.total*j/n));plans.push(p);i=next;}
fs.writeFileSync('route_poses.json',JSON.stringify(poses));
// Actual natural runtime, 12 cars approaching and traversing the source ring,
// including one temporarily stopped car. Use source-max body dimensions.
const cars=[];for(let i=0;i<12;i++){const r=routes[23+i];const c={...makeCar(0,0,0),w:2.3,d:4.36,geoTraffic:true,mode:'traffic',v:5,wcRoute:r,wcDir:1,wcS:r.L*.3,wcNaturalSeed:i/12};const p=F.wcNaturalLane(r,1,c.wcS);[c.x,c.z,c.a]=p;cars.push(c);}
let maxOverlap=0,ringCars=new Set(),exits=new Set(),stops=0,runtime=[];
for(let f=0;f<6500;f++){s.clock=f*.05;const grid=F.wcNaturalGrid(cars);for(let i=0;i<cars.length;i++){const c=cars[i];if(i===11&&f>300&&f<500){c.v=0;continue;}F.wcNaturalStep(c,.05,graph,grid);if(c.wcRoute.sourceTraffic){assert.equal(c.wcDir,1);if(c.z>1240){ringCars.add(i);runtime.push([c.x,c.z,c.a]);}}else if(c.wcDir<0)exits.add(i);if(c.v<.05)stops++;}
 for(let i=0;i<cars.length;i++)for(let j=i+1;j<cars.length;j++){const q=F.wcTrafficOverlap(cars[i],cars[j]);maxOverlap=Math.max(q,maxOverlap);assert(q<=.016,`overlap ${f} ${i},${j} ${q}`);}}
assert(ringCars.size>=10);assert(exits.size>=10);assert(stops>12);fs.writeFileSync('runtime_poses.json',JSON.stringify(runtime));
console.log('PASS source-ready tile routes',routes.length,'sparse spawns',spawned.length,'curves',plans.length,'certification poses',poses.length,'runtime cars',cars.length,'ring',ringCars.size,'bridge returns',exits.size,'stopped frames',stops,'max body overlap',maxOverlap,'runtime ring poses',runtime.length);
