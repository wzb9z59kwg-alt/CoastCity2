const assert=require('assert'),fs=require('fs'),vm=require('vm');
const s=fs.readFileSync(__dirname+'/wc_crash_particles.js','utf8');
const env={Float32Array,Math,location:{search:'?world=newcity'}};
vm.runInNewContext(s+'\nthis.make=wcCrashCreate;this.billboards=wcCrashBillboards;',env);
let seed=123456;const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
const make=()=>env.make(random),base=()=>({x:1,z:2,a:0,w:2.1,d:4.3,v:18,damage:0});
const c=base(),v=make();assert(!v.impact(c,2,null,0,0,0,1000));assert.equal(v.p.length,0);
assert(v.impact(c,20,null,0,.12,0,1000));const first=v.p.length;
assert(!v.impact(c,20,null,0,.12,0,1250));assert.equal(v.p.length,first);
assert(v.p.some(q=>q.kind===4));assert(v.p.some(q=>q.kind===2));assert(v.p.some(q=>q.kind===1));assert(!v.p.some(q=>q.kind===3));
assert(v.p.every(q=>q.z>3.7&&q.z<4.4)); // collision at front, not car center
assert(v.impact(c,20,null,0,.12,0,1700));assert(v.p.length>first);
const soft=make(),wet=make();soft.impact(base(),24,{kind:'tree'},0,0,0,1000);assert(soft.p.every(q=>q.kind===1));
wet.impact(base(),24,null,0,0,1,1000);assert(wet.p.filter(q=>q.kind===2).length<v.p.filter(q=>q.kind===2).length);
const dust=make();dust.dust(0,.15,0,8,0,0);assert(dust.p.every(q=>q.kind===1));
const w=make();w.wreck(base(),0,false,1000);assert(w.p.some(q=>q.kind===3));assert(w.p.some(q=>q.kind===0));const sw=make();sw.wreck(base(),0,true,1000);assert(sw.p.every(q=>q.kind===0));assert(!sw.wreck(null,0,true,1000));
const c2=base();c2.damage=85;assert(w.plume(c2,0,0,1500));assert(!w.plume(c2,0,0,1600));assert(w.plume(c2,0,0,1800));
const hit=make(),c3=base();hit.impact(c3,20,null,0,.12,0,1000);const sparks=hit.p.filter(q=>q.kind===2);assert(sparks.length>0);
const p=sparks[0];p.y=.14;p.vy=-3;hit.step(.025,0,0,120);assert(p.y>=.138);assert(p.vy>0);assert(p.vy<3);
for(let i=0;i<80;i++)hit.step(.05,.4,.2,120);assert.equal(hit.p.length,0);
const cap=make();for(let i=0;i<80;i++)cap.impact({...base(),x:i*3},20,null,0,0,0,i*700);assert(cap.p.length<=320);cap.step(.01,0,0,120);assert(cap.p.length<=120);
const arr=new Float32Array(320*6*10),n=env.billboards({e:[0,2,0],t:[1,1,4]},v.p,arr);assert(n>0&&n%60===0);assert(arr.slice(0,n).every(Number.isFinite));for(let i=9;i<n;i+=10)assert(arr[i]>39&&arr[i]<39.49);
const far=env.billboards({e:[1000,2,0],t:[1001,1,4]},v.p,arr);assert.equal(far,0);
cap.reset();assert.equal(cap.p.length,0);console.log('energy threshold, collision position, cooldown, material classification, dry/wet wreck, smoke rate, bounce, lifetimes, pool cap, visibility, billboard UV: PASS');

// The same runtime trail API consumes certified ground surface tags only.
const tr=make();assert(!tr.trail(0,0,0,'road',0,3,0,3));assert(!tr.trail(0,0,0,'grass',.8,3,0,3));assert(!tr.trail(0,0,0,'water',1,5,0,5));
assert(tr.trail(0,12,0,'grass',0,4,0,4));assert.equal(tr.p.length,2);assert(tr.p.every(q=>q.g===12&&q.y>12&&q.kind===1));
assert(tr.trail(0,15,0,'road',.8,5,0,5));assert.equal(tr.p.length,4);assert(tr.p.slice(2).every(q=>q.g===15&&q.y>15&&q.kind===1&&q.life<.43));
const recycled=tr.p.slice();tr.reset();tr.trail(0,2,0,'grass',0,4,0,4);assert(tr.p.every(q=>recycled.includes(q)));
// Actual in-game tick adapter: real motion, selected local/near car only,
// no particles on stopped, airborne, unstreamed, road-dry, or wet-grass state.
let now=1000,kind='grass',water=0,air=false,lookups=0;const local={x:0,z:0,a:0,v:5,w:2,d:4.3}, distant={x:100,z:0,a:0,v:8,w:2,d:4.3};
const fixture={Float32Array,Math,location:{search:'?world=newcity'},active:()=>true,roomAt:null,regionIndex:0,clock:0,quality:2,cars:[local,distant],actor:()=>local,D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),worldClock:()=>0,currentClimate:()=>({wet:water}),performance:{now:()=>now},wcGeoRules:{active:()=>true,heightAt:()=>12,surfaceAt(){lookups++;return kind?{kind,y:12}:null},airborne:()=>air}};
vm.runInNewContext(s+'\nthis.p=wcCrashRuntime.p;this.tick=wcCrashTick;this.reset=()=>wcCrashRuntime.reset()',fixture);
const step=(dx=0)=>{now+=200;local.x+=dx;fixture.tick(now,.016);};step();assert.equal(fixture.p.length,0);step(1.2);assert.equal(fixture.p.length,4);assert.equal(lookups,2);assert(fixture.p.every(q=>q.g===12));
fixture.reset();step();assert.equal(fixture.p.length,0);air=true;step(1.2);assert.equal(fixture.p.length,0);air=false;kind='road';step(1.2);assert.equal(fixture.p.length,0);water=.7;step(1.2);assert.equal(fixture.p.length,4);
fixture.reset();kind=null;step(1.2);assert.equal(fixture.p.length,0);kind='grass';step(1.2);assert.equal(fixture.p.length,0);
fixture.cars=[distant];water=0;step(1.2);assert.equal(fixture.p.length,2); // local pedestrian dry foot dust
console.log('surface-certified dry wheel dust, wet road spray, pedestrian dust, no stationary/airborne/unloaded particles; fixed pool record reuse PASS');
