const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const assembled=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(assembled,{ecmaVersion:'latest'}),runtime=fs.readFileSync(__dirname+'/wc_more_vehicles.js','utf8');
const actual=name=>{const f=ast.body.find(n=>n.type==='FunctionDeclaration'&&n.id.name===name);assert(f,name);return assembled.slice(f.start,f.end);};
const dm=runtime.slice(runtime.indexOf('function wcMoreDamageState('),runtime.indexOf('function wcMoreUploadDamage('));
const events=[],glue=vm.createContext({Math,Float32Array,events});
vm.runInContext("let clock=0,car=null;const clamp=(v,l,h)=>Math.max(l,Math.min(h,v)),wcCrashImpact=()=>{},cc89CarHit=(c,amount,zone)=>events.push({amount,zone}),soundEvent=()=>{},notice=()=>{};"+['contactZone','damageCar','damageLevels'].map(actual).join('\n')+dm+";this.hit=(c,s,o,t)=>{clock=t;damageCar(c,s,o);return wcMoreDamageState(c)};this.deform=wcMoreDeform;",glue);
const car=()=>({x:0,z:0,a:0,w:2.1,d:4.3,v:20,damage:0,panelDamage:[0,0,0,0]});
const front={x:0,z:5,a:0,w:2,d:4},side={x:-3,z:0,a:0,w:2,d:4};
const mild=car(),fast=car(),heavy=car(),lateral=car(),f1=glue.hit(mild,30/3.6,front,1),f2=glue.hit(fast,80/3.6,front,1),f3=glue.hit(heavy,140/3.6,front,1),lat=glue.hit(lateral,100/3.6,side,1);
assert.deepEqual(Array.from(f1.levels),[0,0,0,0]);assert.deepEqual(Array.from(f2.levels),[3,0,0,0]);assert.deepEqual(Array.from(f3.levels),[5,0,0,0]);assert.equal(lat.levels[2],4);
const saved=heavy.panelDamage[0];glue.hit(heavy,140/3.6,front,1.3);assert.equal(heavy.panelDamage[0],saved,'real cooldown');
const f4=glue.hit(heavy,140/3.6,front,2);assert.deepEqual(Array.from(f4.levels),[6,0,0,0]);assert(heavy.damage>55&&heavy.damage<100);
const disk=zlib.gunzipSync(fs.readFileSync(__dirname+'/wc_reference_sedan.bin.gz')),d=new DataView(disk.buffer,disk.byteOffset,disk.byteLength),a=new Float32Array(disk.length/14*10);
for(let i=0,j=0;i<disk.length;i+=14,j+=10){a.set([d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,d.getUint16(i+12,true)*.01],j);}
function frontCrush(state){const v=glue.deform(a,a.length,'sedan',state,false);let max=0;for(let i=0;i<a.length;i+=10)if(a[i+9]<99&&a[i+2]>1.8)max=Math.max(max,a[i+2]-v[i+2]);return max;}
function sideDent(state){const v=glue.deform(a,a.length,'sedan',state,false);let max=0;for(let i=0;i<a.length;i+=10)if(a[i+9]<99&&a[i]<-.65&&Math.abs(a[i+2])<.8)max=Math.max(max,v[i]-a[i]);return max;}
const results=[f1,f2,f3,f4].map(frontCrush);assert(results[0]===0&&results[1]>.28&&results[2]>.5&&results[3]>.65);assert(sideDent(lat)>.29);
assert(events.length===5&&events[3].zone===2);
console.log('PASS actual served game damageCar/contactZone and source mesh: 30/80/140km/h/2x140',results.map(x=>+x.toFixed(3)),'m; real 100km/h side',sideDent(lat).toFixed(3),'m, cooldown and health unchanged (CPU simulation, not live collision)');
