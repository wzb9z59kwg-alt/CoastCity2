/* Targeted 120 Hz streaming/render CPU regression. No synthetic FPS claim. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'wc_local_world.js'),'utf8');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const cut=(a,b)=>{const x=src.indexOf(a),y=src.indexOf(b,x);assert(x>=0&&y>x);return src.slice(x,y);};
const c=vm.createContext({Math,wcFacadeView:[0,1]});
vm.runInContext(cut('function wcLocalFacadeDistance(', 'function wcGeoRenderSize('),c);
const initial=JSON.parse(read('wc_new_city_layout.json')),ext=JSON.parse(zlib.gunzipSync(read('wc_main_island_expansion.json.gz')));
const lots=[...initial.lots,...ext.lots].map(l=>({...l,owned:true,d:l.d,h:l.height}));
assert.equal(lots.length,7314);
const tiles=new Map();for(const f of lots){const tx=Math.floor(f.x/512),tz=Math.floor(f.z/512),key=tx+','+tz;let t=tiles.get(key);if(!t)tiles.set(key,t={bounds:[tx*512,tz*512,(tx+1)*512,(tz+1)*512],buildings:[]});t.buildings.push(f);}
function oldRows(t,eye,newCity){const rows=[];for(const f of t.buildings){if(!f.owned)continue;const dist=Math.hypot(f.x-eye[0],f.z-eye[2]);if(dist>145)continue;const row={f,dist,score:0};if(newCity)row.score=c.wcLocalFacadeScore(f,eye,row);rows.push(row);}if(newCity)rows.sort((a,b)=>a.score-b.score||a.dist-b.dist);return rows;}
const normalize=rows=>JSON.stringify(Array.from(rows,r=>[r.f.id,r.dist,r.score,r.facadeDistance,r.facadeVisible]));
let checks=0;
for(let i=0;i<lots.length;i+=67){
 const f=lots[i],eye=[f.x,3,f.z],a=i*.413;c.wcFacadeView=[Math.cos(a),Math.sin(a)];
 const arr=[...tiles.values()],old=[...arr].sort((a,b)=>c.wcLocalTileDetailScore(a,eye)-c.wcLocalTileDetailScore(b,eye)),fresh=c.wcLocalOrderedTiles(tiles.values(),eye);
 assert.deepEqual(Array.from(fresh),old);
 for(const tile of arr){
  const legacy=oldRows(tile,eye,true);
  assert.equal(normalize(c.wcLocalOrderedBuildings(tile,eye,true,true)),normalize(legacy.filter(row=>row.facadeDistance<113)));
  assert.equal(normalize(c.wcLocalOrderedBuildings(tile,eye,true)),normalize(legacy));
  assert.equal(normalize(c.wcLocalOrderedBuildings(tile,eye,false)),normalize(oldRows(tile,eye,false)));
  checks++;
 }
}
console.log('Real source building selection and exact ordering:',checks,'camera/tile cases PASS');
const meterContext=vm.createContext({performance:{now:()=>0},window:{}});
vm.runInContext(read('wc_frame_rate.js').toString(),meterContext);
const rate=meterContext.wcRenderRateMeter();for(let i=0;i<=120;i++)rate.complete(i*1000/120);
let stats=rate.stats(1000);assert(Math.abs(stats.renderFPS-120)<1e-8);assert(Math.abs(stats.p95Ms-1000/120)<1e-8);assert.equal(stats.samples,120);
assert.equal(rate.stats(2000).maxMs,1000);assert.equal(rate.stats(2000).renderFPS,1);
rate.reset();assert.equal(rate.stats(0).samples,0);
async function streamTest(){
 let time=0,frame=0,raf=[],timers=[],work=new Map(),deleted=[],cancel=false;
 const cc=vm.createContext({wcLocalNewCityActive:()=>true,activated:true,scene:'play',performance:{now:()=>time},requestAnimationFrame:cb=>raf.push(cb),setTimeout:cb=>timers.push(cb),gl:{deleteBuffer:b=>deleted.push(b)},bound:null,
  wcLocalBuildSteps:function*(tile,uploaded){uploaded.push({b:tile.id});for(let i=0;i<tile.steps;i++){time+=1;work.set(frame,(work.get(frame)||0)+1);yield;}}});
 vm.runInContext(cut('const wcLocalBuildTurns=', 'const wcLocalShells='),cc);
 let done=0;const a=cc.wcLocalBuildAsync({meshes:[],id:'A',steps:7}).then(v=>{assert.equal(v,true);done++;});
 const b=cc.wcLocalBuildAsync({meshes:[],id:'B',steps:8}).then(v=>{assert.equal(v,true);done++;});
 async function turn(){frame++;const next=raf.splice(0);assert(next.length<=1);next.forEach(cb=>cb());timers.splice(0).forEach(cb=>cb());for(let i=0;i<5;i++)await Promise.resolve();}
 for(let i=0;i<20&&done<2;i++)await turn();await Promise.all([a,b]);
 assert.equal([...work.values()].reduce((a,b)=>a+b,0),15);assert([...work.values()].every(n=>n<=2),'only one two-ms shared turn per simulated display frame');
 const d=cc.wcLocalBuildAsync({meshes:[],id:'cancel',steps:99},()=>cancel);await turn();cancel=true;await turn();assert.equal(await d,false);assert.deepEqual(deleted,['cancel']);
 // Initial menu keeps the old 8-ms slice, no rAF required.
 cc.scene='menu';let start=cc.wcLocalBuildAsync({meshes:[],id:'menu',steps:10});assert.equal(raf.length,0);assert.equal(timers.length,1);timers.shift()();for(let i=0;i<5;i++)await Promise.resolve();assert.equal(await start,true);
 console.log('Shared live build budget, fair scheduling, cancellation, unchanged menu slice PASS');
}
streamTest().catch(e=>{console.error(e);process.exitCode=1;});
