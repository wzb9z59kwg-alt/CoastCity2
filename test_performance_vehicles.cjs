const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const script=fs.readFileSync('wc_more_vehicles.js','utf8'),fn=script.slice(script.indexOf('function wcMoreVehicleModel('));
const o=vm.createContext({console,Math});vm.runInContext(`
let quality=1,fps=60,car=null,vehicleEntry=null,roomAt=null,wcOriginalEye=[0,1.8,0],wcMoreMidSet=new Set(),wcRefCarNear=new Set(),requests=[],available=true;
const wcMoreSourceKey=c=>c.key;
const wcMoreGet=(key,level,priority)=>{requests.push({key,level,priority});return level==='mid'&&!available?null:{key,level}};
const wcMoreDamageModel=(c,m)=>m;
${fn}
const a={key:'sedan',x:3,z:2},b={key:'suv',x:7,z:3},f={key:'sport',x:13,z:0};
assert.equal(wcMoreVehicleModel(a).level,'mid');
assert.equal(wcMoreVehicleModel(a).level,'mid','same source mesh on second draw pass');
assert.equal(wcMoreVehicleModel(b).level,'tiny','one extra mid model per frame');
assert.equal(wcMoreVehicleModel(f).level,'tiny','no texture-heavy far geometry');
wcMoreMidSet.clear();quality=2;fps=15;assert.equal(wcMoreVehicleModel(a).level,'mid','slow frame retains one source medium');
wcMoreMidSet.clear();quality=1;available=false;assert.equal(wcMoreVehicleModel(a).level,'tiny','source compact during async request');
assert(requests.some(r=>r.level==='mid'&&r.priority===7));
wcMoreMidSet.clear();car=b;available=true;assert.equal(wcMoreVehicleModel(b).level,'near','player near unaffected');`,Object.assign(o,{assert}));
console.log('PASS performance/slow frame 1 nearest source mid, 12m range, async tiny fallback, player near unchanged');
