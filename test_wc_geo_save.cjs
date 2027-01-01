const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const moduleSource=fs.readFileSync(process.argv[2]||require.resolve('./wc_geo_save.js'),'utf8');
const startSource=process.argv[3]?fs.readFileSync(process.argv[3],'utf8'):'';
const W=require('./wc_geo_save.js');
const roles={version:1,active:0,wallets:{0:{cash:27000,bank:105,weapon:3},3:{cash:190000,bank:500,weapon:1}}};
const p={x:22,z:17,a:.5},record=W.pack('main',p,roles,10);
assert.equal(W.parse('main',JSON.stringify(record)).lead.wallets[0].cash,27000);
assert.equal(W.parse('peaceful',JSON.stringify(record)),null);
const peaceful=W.pack('peaceful',p,roles,10);
assert.equal(peaceful.lead.wallets[0].weapon,0);assert.equal(W.key('peaceful')==='wc-geo-save-v1:newcity:peaceful',true);
assert.equal(W.key('main')==='wc-geo-save-v1:newcity:main',true);
assert.equal(W.parse('main',JSON.stringify({...record,world:'miami'})),null);
assert.equal(W.parse('main',JSON.stringify({...record,version:99})),null);
assert.equal(W.parse('main',JSON.stringify({...record,lead:{...roles,active:2}})),null);
assert.equal(W.pack('main',{x:Infinity,z:9,a:0},roles),null);
assert.equal(W.parse('main',JSON.stringify({...record,lead:{...roles,wallets:{0:{cash:1,bank:-1,weapon:1}}}})),null);
const valid={within:()=>true,loaded:()=>true,clear:()=>true,dry:()=>true};
assert.equal(W.locationStatus(p,valid),'safe');
assert.equal(W.locationStatus(p,{...valid,loaded:x=>x<=22}),'loading');
assert.equal(W.locationStatus(p,{...valid,dry:x=>x<=22}),'blocked');
assert.equal(W.locationStatus(p,{...valid,clear:x=>x<=22}),'blocked');
assert.equal(W.locationStatus(p,{...valid,within:x=>x<=22}),'blocked');

function make(mode='main',initial=W.pack(mode,p,roles,10),opts={}){
 const key=W.key(mode),saves=new Map([['coast-city-save-v1','classic'],['coast-city-peaceful-save-v1','peaceful'],[W.key(mode==='main'?'peaceful':'main'),'other-newcity']]);
 if(initial!==null)saves.set(key,typeof initial==='string'?initial:JSON.stringify(initial));
 const events=[],btns=[],spawn=[1,2],tile={roads:[]};let now=0,reads=0,writes=0,selected=3,live=roles,timeoutCalls=0,loads=0;
 const soloButton={disabled:false},window={
  wcSelectMainCharacter:(value,persist)=>{events.push(['select',value,persist]);selected=value;return true},
  wcLeadRestore:({leadProfiles})=>{events.push(['restore',leadProfiles]);live=leadProfiles},
  wcLeadBegin:()=>{events.push(['fresh']);live={version:1,active:selected,wallets:{[selected]:{cash:999,bank:0,weapon:0}}}},
  wcLeadSnapshot:()=>live,
 };
 const sandbox={
   document:{hidden:false,createElement:()=>{const b={style:{}};btns.push(b);return b},addEventListener:()=>{}},
   actions:{insertBefore:()=>{}},soloButton,window,spawn,
   localStorage:{getItem:k=>{reads++;return saves.get(k)??null},setItem:(k,v)=>{writes++;saves.set(k,v)}},
   stat:t=>events.push(['status',t]),notice:t=>events.push(['notice',t]),within:(x,z)=>Math.abs(x)<1000&&Math.abs(z)<1000,
   need:(x,z)=>opts.timeout&&x>10?null:opts.loadLater&&x>10&&!loads?null:tile,
   geoClear:(x,z)=>!(opts.blocked&&x>10),wetAt:(x,z)=>!!opts.water&&x>10,collides:(x,z)=>!!opts.blocked&&x>10,
   tileXY:(x,z)=>[x,z],enqueue:()=>{},pump:()=>{},
   performance:{now:()=>now},setTimeout:f=>{now+=150;timeoutCalls++;if(!opts.timeout)loads++;queueMicrotask(f)},setInterval:()=>{},addEventListener:()=>{},
   activated:false,readyGeo:false,scene:'menu',net:null,roomAt:null,car:null,geoRide:null,geoFlight:false,flightHeight:0,flightTarget:0,
   vehicleEntry:null,race:null,outdoor:null,flight:null,cut:null,pending:null,lifeJob:null,player:null,hp:100,
   wcNewCity:true,wcLocalWorld:true,wcLocalChooseSpawn:(t,pt,clear)=>clear(...pt)?{x:pt[0],z:pt[1],a:0}:null,
   free:false,releaseStarted:false,yaw:0,pitch:.2,way:null,route:[],routeKey:'',clock:0,wanted:0,aim:false,cash:0,weapon:0,accountProfile:null,
   cars:[],people:[],guards:[],geoCar:null,geoLastSafe:null,geoPlaces:[],geoRamps:[],resetInput:()=>{},
   menu:{style:{}},$g:()=>({style:{}}),leave:()=>events.push(['leave']),
 };
 const ctx=vm.createContext(sandbox);
 const fallbackStart="function geoStart(saved,atSpawn){if(!readyGeo)return false;if(saved){window.wcSelectMainCharacter(saved.lead.active,false);window.wcLeadRestore({leadProfiles:saved.lead})}else window.wcLeadBegin(true);const p=saved&&!atSpawn?saved.position:{x:1,z:2,a:0};player={...p};activated=true;scene='play';return true;}";
 vm.runInContext(moduleSource+'\n'+(startSource||fallbackStart)+'\nconst controller=wcInstallGeoSave('+JSON.stringify(mode)+');',ctx);
 const b=btns[0],read=()=>JSON.parse(saves.get(key)),set=(k,v)=>sandbox[k]=v;
 const checkpoint=()=>vm.runInContext('controller.checkpoint()',ctx);
 const ready=()=>{sandbox.readyGeo=true;vm.runInContext('controller.refresh()',ctx)};
 const wait=async()=>{for(let i=0;i<200;i++)await Promise.resolve()};
 const checkOther=()=>{assert.equal(saves.get('coast-city-save-v1'),'classic');assert.equal(saves.get('coast-city-peaceful-save-v1'),'peaceful');assert.equal(saves.get(W.key(mode==='main'?'peaceful':'main')),'other-newcity')};
 return {key,saves,events,b,soloButton,sandbox,set,checkpoint,ready,wait,read,checkOther,get writes(){return writes},get timeoutCalls(){return timeoutCalls}};
}
(async()=>{
 for(const mode of ['main','peaceful']){
  const e=make(mode,W.pack(mode,p,roles,10),{loadLater:true});
  assert.equal(e.b.hidden,false);assert.equal(e.b.disabled,true);assert.equal(e.writes,0);assert.equal(e.events.length,0);
  e.ready();assert.equal(e.b.disabled,false);e.b.onclick();assert.equal(e.sandbox.activated,false);await e.wait();
  assert.ok(e.timeoutCalls>0,'must wait for missing tile');
  assert.equal(e.sandbox.activated,true);assert.equal(e.sandbox.player.x,p.x);assert.equal(e.sandbox.player.z,p.z);
  assert.deepEqual(e.events.find(x=>x[0]==='select'),['select',0,false]);
  assert.equal(e.events.find(x=>x[0]==='restore')[1].wallets[0].cash,27000);
  assert.equal(e.read().mode,mode);assert.equal(e.read().lead.wallets[0].weapon,mode==='peaceful'?0:3);e.checkOther();
  const prior=e.writes;e.set('car',{});e.sandbox.player.x=23;assert.equal(e.checkpoint(),false);assert.equal(e.writes,prior);
  e.set('car',null);e.set('roomAt',{});assert.equal(e.checkpoint(),false);e.set('roomAt',null);e.set('net','live');assert.equal(e.checkpoint(),false);
  e.set('net',null);assert.equal(e.checkpoint(),true);assert.equal(e.read().position.x,23);
  const external=JSON.stringify(W.pack(mode,{x:88,z:17,a:0},roles,100));e.saves.set(e.key,external);e.sandbox.player.x=24;
  assert.equal(e.checkpoint(),false);assert.equal(e.saves.get(e.key),external);e.checkOther();
 }
 {
  const e=make('main',record,{blocked:true});e.ready();e.b.onclick();await e.wait();
  assert.equal(e.sandbox.activated,false);assert.equal(e.writes,0);assert.equal(e.b.textContent,'AM STARTPUNKT FORTSETZEN');
  e.b.onclick();await e.wait();assert.equal(e.sandbox.activated,true);assert.equal(e.sandbox.player.x,1);assert.equal(e.read().lead.wallets[0].cash,27000);e.checkOther();
 }
 {
  const e=make('main',record,{water:true});e.ready();e.b.onclick();await e.wait();
  assert.equal(e.sandbox.activated,false);assert.equal(e.writes,0);assert.equal(e.b.textContent,'AM STARTPUNKT FORTSETZEN');
 }
 {
  const e=make('main',record,{timeout:true});e.ready();e.b.onclick();await e.wait();
  assert.equal(e.sandbox.activated,false);assert.equal(e.writes,0);assert.ok(e.timeoutCalls>=100);assert.ok(e.b.textContent.startsWith('SPIELSTAND LADEN'));
 }
 {
  const invalid=JSON.stringify({...record,mode:'peaceful'}),e=make('main',invalid);e.ready();assert.equal(e.b.hidden,true);
  e.soloButton.onclick();await e.wait();assert.equal(e.sandbox.activated,false);assert.equal(e.saves.get(e.key),invalid);
  e.soloButton.onclick();await e.wait();assert.equal(e.sandbox.activated,true);assert.equal(e.read().mode,'main');e.checkOther();
 }
 {
  const e=make('main',null);e.ready();assert.equal(e.b.hidden,true);assert.equal(e.writes,0);
  e.soloButton.onclick();await e.wait();assert.equal(e.sandbox.activated,true);assert.equal(e.writes,1);e.checkOther();
 }
 console.log('New City checkpoint storage, mode isolation, safe restore, fallback, timeout, invalid data and active-session guards passed.');
})().catch(err=>{console.error(err);process.exitCode=1});
