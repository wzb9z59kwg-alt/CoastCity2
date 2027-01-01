const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(process.argv[2],'utf8'),reg=JSON.parse(fs.readFileSync('wc_author_car_registry.json')),layout=JSON.parse(fs.readFileSync('wc_new_city_layout.json'));
const part=(start,end)=>{let a=source.indexOf(start),b=source.indexOf(end,a+start.length);assert(a>=0&&b>a);return source.slice(a,b);};
const plate=source.includes('const wcSVPlateGeometry=')?part('const wcSVPlateGeometry=','function wcMoreVehicleDecode('):'';
const geometry=Object.fromEntries(Object.entries(reg).map(([k,v])=>[k,v.fit]));
const cache=new Map(),cars=[],player={x:-306.048,z:82.039},dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const roads=layout.roads.filter(r=>r.pts&&r.width>=5).map(r=>{const points=[r.pts[0]];for(let i=1;i<r.pts.length;i++){const a=points.at(-1),b=r.pts[i];if(Math.hypot(b[0]-a[0],b[1]-a[1])>=9||i===r.pts.length-1)points.push(b);}return {w:r.width,points,bridge:!!r.bridge,water:!!r.water};});
if(!roads.length)throw Error('Missing source world road points');
const segments=roads.flatMap(r=>r.points.slice(1).map((b,i)=>{const a=r.points[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]);return {a,b,L,w:r.w,dir:Math.atan2(b[0]-a[0],b[1]-a[1]),bridge:r.bridge}})).filter(q=>q.L>=8);
const c=vm.createContext({window:{},performance:{now:()=>1000},console,Math,Map,WeakMap,Set,wcMoreCache:cache,wcMoreSourceFits:geometry,wcMoreData:Object.fromEntries(Object.keys(reg).map(k=>[k,[]])),wcMorePriorityKeys:new Set,car:null,wcOriginalEye:[0,0,0],roomAt:null,wcMorePlanTraffic:()=>{},wcMoreGet:(k,l)=>cache.get(k+'-'+l)?.model,wcMoreDamageModel:(c,m)=>m,wcLocalWorld:true,wcLocalNewCityActive:()=>true,wcAssetHash:(x,z,n)=>Math.abs(Math.sin(x*.021+z*.007+n)*4351)%1,colors:[[.8,.2,.1]],rnd:(a,b)=>(a+b)/2,D:dist,player,cars,geoCar:null,clampG:(v,a,b)=>Math.max(a,Math.min(v,b)),wetAt:()=>false,geoCarClear:()=>true,wcLocalRoadClearance:()=>-2,wcAirportSourceTrafficGround:()=>0});
vm.runInContext(part('const wcAuthorKeys=','function wcMoreEvict')+plate+part('function wcMoreVehicleModel(c){','function modelForCar(o){return wcMoreVehicleModel(o);}')+part('function makeCar(x,z,a=0,model=null){','function ') +part('function wcAuthorParkStarter','function geoStart')+part('function wcAuthorProgressTraffic','function lifeFor')+part('function wcGeoPose(c){','let wcGeoPedestrians=')+'\nthis.starter=wcAuthorParkStarter;this.progress=wcAuthorProgressTraffic;this.key=wcMoreSourceKey;this.ready=wcAuthorReady;this.model=wcMoreVehicleModel;this.region=wcAuthorTileKeys;this.setPlan=v=>wcAuthorLoadPlan=v;',c);
const base={tx:0,ty:0,bounds:[-90,-90,90,90],roads},v={segments,traffic:[]},region=c.region(Math.floor(player.x/180),Math.floor(player.z/180));c.setPlan(region);
assert(!c.starter(base,player));c.progress(base,v);assert.equal(cars.length,0);assert.equal(v.traffic.length,0);
function add(k,l){const model={wcMoreLevel:l,k,wcSourceTexture:l==='tiny'?null:{texture:{}}};cache.set(k+'-'+l,{model});return model;}
const near=add('fastback','near');assert(c.starter(base,player));assert.equal(cars.length,1);const starter=cars[0];assert.equal(c.key(starter),'fastback');assert(c.ready(starter));c.progress(base,v);assert.equal(v.traffic.length,0);assert(dist(starter,player)>=3.2&&dist(starter,player)<=25);
c.wcOriginalEye=[starter.x,0,starter.z];assert.equal(c.model(starter),near);c.wcOriginalEye=[starter.x+100,0,starter.z];assert.equal(c.model(starter),near,'source fallback only upward (same near geometry), never invisible');
for(const k of region){
 if(k!=='fastback')add(k,'near');
 add(k,'mid');add(k,'tiny');
 const previous=v.traffic.slice();c.progress(base,v);
 assert(previous.every((o,i)=>v.traffic[i]===o),'previous active traffic retained');
 assert(v.traffic.slice(previous.length).every(o=>o.wcSourceModel===k));
 assert(v.traffic.length-previous.length<=13);
 const count=v.traffic.length;c.progress(base,v);assert.equal(v.traffic.length,count);
}
assert(v.traffic.length>0&&v.traffic.length<=78);assert(v.traffic.every(o=>c.ready(o)&&v.traffic.every(p=>p===o||dist(p,o)>=5.5-1e-8)));
assert.equal(cars.length,1);assert.equal(c.key(starter),'fastback');assert.equal(v.wcAuthorPrepared.size,region.length);
console.log('PASS actual authored progressive helper: no invisible car before source, starter near-only ready, immutable starter and live models, six family fill, source road segments',segments.length,'traffic',v.traffic.length);
