// Actual emitted LOD scheduling policy; mock GPU models, no FPS claim.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
for(const script of process.argv.slice(2)){
 const s=fs.readFileSync(script,'utf8'),a=s.indexOf('function wcMoreVehicleModel(c){'),b=s.indexOf('function modelForCar(',a);assert(a>=0&&b>a);
 const cx=vm.createContext({Math,wcOriginalEye:[0,0,0],vehicleEntry:null,roomAt:false,quality:3,fps:60,car:null,wcMoreCache:new Map(),wcMoreMidSet:new Set(),wcRefCarNear:new Set(),wcMoreSourceKey:o=>o.key,wcMoreGet:(key,l)=>({key,l}),wcMoreDamageModel:(c,m)=>m});vm.runInContext(s.slice(a,b)+'\nthis.choose=wcMoreVehicleModel;',cx);
 const first={key:'sport',x:32,z:0},second={key:'sport',x:33,z:0},sedan={key:'sedan',x:34,z:0};assert.equal(cx.choose(first).l,'mid');assert.equal(cx.choose(second).l,'tiny');assert.equal(cx.choose(first).l,'mid');assert.equal(cx.choose(sedan).l,'mid');
 cx.car=second;assert.equal(cx.choose(second).l,'near','player never downgraded by traffic budget');cx.fps=15;assert.equal(cx.choose(second).l,'mid','low-FPS player still retains genuine source mid');
 cx.car=null;cx.wcMoreMidSet.clear();cx.quality=1;first.x=10;second.x=11;assert.equal(cx.choose(first).l,'mid');assert.equal(cx.choose(second).l,'tiny');assert.equal(cx.choose(first).l,'mid');
 cx.wcMoreMidSet.clear();assert.equal(cx.choose(second).l,'mid','budget resets on next frame');
 console.log('PASS',script,'actual one heavy Sport traffic mid per frame, other models unaffected, own genuine near/mid source priority, low quality source retained');
}
