// Run exact emitted source selector with real manifest triangle counts. No FPS claim.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
for(const script of process.argv.slice(2)){
 const s=fs.readFileSync(script,'utf8'),part=(a,b)=>{const x=s.indexOf(a),y=s.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return s.slice(x,y);};
 const counts=JSON.parse(part('const wcMoreData=',';').slice('const wcMoreData='.length)),fit=JSON.parse(part('const wcMoreSourceFits=',';').slice('const wcMoreSourceFits='.length)),mid=JSON.parse(part('const wcTexCarMidCounts=',';').slice('const wcTexCarMidCounts='.length));
 const requests=[],car=(key,x,z=0)=>({key,x,z}),cx=vm.createContext({Math,wcOriginalEye:[0,0,0],player:{x:4,z:0},vehicleEntry:null,roomAt:false,quality:1,fps:19,car:null,wcMoreTick:1,wcMoreCache:new Map(),wcMoreMidSet:new Set(),wcRefCarNear:new Set(),wcMoreData:counts,wcTexCarMidCounts:mid,wcMoreVehicleFit:k=>fit[k],wcMoreSourceKey:o=>o.key,wcMoreGet:(key,l,p)=>{requests.push([key,l,p]);return {key,l};},wcMoreDamageModel:(c,m)=>m,peers:new Map()});
 vm.runInContext(part('const wcMoreDetailPlan=','let wcMoreTick=0')+part('function wcMoreVehicleModel(c){','function modelForCar(')+'\nthis.choose=wcMoreVehicleModel;this.plan=wcMoreDetailPlan;this.keys=wcMorePriorityKeys;',cx);
 const a=car('sedan',5),b=car('luxury',8,2),c=car('black',12,-1),d=car('suv',-12,0),e=car('van',22),f=car('sport',70);const p=car('classic',7,1);p.car=true;p.seat='driver';cx.peers=new Map([['peer',p]]);cx.cars=[f,e,d,c,b,a];
 const initial=cx.choose(f);assert.equal(initial.l,'tiny');assert.equal(cx.choose(a).l,'mid');assert.equal(cx.choose(p).l,'mid');assert.equal(cx.choose(b).l,'mid');assert.equal(cx.choose(c).l,'tiny');assert.equal(cx.choose(d).l,'tiny');assert.equal(cx.plan.size,3);assert.equal(cx.keys.size,3);assert(requests.some(r=>r[0]==='luxury'&&r[1]==='mid'&&r[2]===9));
 // Reverse draw order within same frame: shadows or far objects never steal the rank.
 cx.cars.reverse();assert.equal(cx.choose(b).l,'mid');assert.equal(cx.choose(a).l,'mid');assert.equal(cx.choose(p).l,'mid');assert.equal(cx.plan.size,3);
 cx.wcMoreTick++;cx.fps=8;assert.equal(cx.choose(a).l,'mid');assert.equal(cx.choose(p).l,'mid');assert.equal(cx.plan.size,2);
 cx.wcMoreTick++;cx.quality=3;cx.fps=60;assert.equal(cx.choose(a).l,'near');assert.equal(cx.choose(p).l,'near');assert.equal(cx.choose(b).l,'mid');assert(cx.plan.size<=6);
 cx.car=a;cx.wcMoreTick++;cx.fps=8;assert.equal(cx.choose(a).l,'mid');assert(!cx.plan.has(a));assert(cx.plan.size<=2);
 // No real near mid readiness yet: genuine compact source only while requested model loads.
 cx.car=null;cx.wcMoreTick++;cx.fps=19;cx.wcMoreGet=(key,l,p)=>{requests.push([key,l,p]);return l==='tiny'?{key,l}:null;};assert.equal(cx.choose(a).l,'tiny');assert(cx.plan.has(a));assert(requests.some(r=>r[0]==='sedan'&&r[1]==='mid'&&r[2]===9));
 console.log('PASS',script,'actual nearest source traffic planning, shadow-order independence, remote vehicle, 3 low-FPS mid / 2 critical, high near, own reserve, source load priority');
}
