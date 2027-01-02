/* Exact emitted client functions + actual HTTP server, headless DOM harness.
 * This is not a GPU/browser rendering test. */
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const html=fs.readFileSync(process.env.QA_HTML,'utf8'),origin=process.env.QA_ORIGIN;
const extract=(a,b)=>{const ia=html.indexOf(a),ib=html.indexOf(b,ia+1);assert(ia>=0&&ib>ia,[a,b]);return html.slice(ia,ib)};
const code=[extract('async function accountApi(a,d={}){','const accountPanel='),extract('function wcNewcityOnlineReady(){','addEventListener(\'pagehide\',leave);'),extract('function online(){','function exit(){')].join('\n');
async function post(path,data){const r=await fetch(origin+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});assert(r.ok,r.status);return r.json()}
async function context(name,meta){
 const account=await post('/ccsv/api/account/register',{name,password:'Qa!passWord123'}),roles=[],calls=[],originLon=-80.185,originLat=25.780,mx=111320*Math.cos(originLat*Math.PI/180),mz=111320;
 const c={location:{search:'?world=newcity'},URLSearchParams,crypto:require('node:crypto').webcrypto,Math,performance,Number,Array,Object,Map,Set,Error,console,
 fetch:async(path,opts)=>{calls.push(path);return fetch(origin+path,opts)},wcNewCity:true,wcLocalWorld:true,geoNewCity:true,geoLocal:true,wcLocalMetadata:meta,readyGeo:true,
 accountToken:account.account_token,accountProfile:null,accountOpen:false,activated:false,cash:0,joinRole:'',adminCode:'',geoJoinNonce:'',net:null,netBusy:false,netEpoch:0,netCount:0,netAt:0,geoSeatBusy:false,geoSeatRevision:0,geoOwnVehicle:'',peers:new Map(),roomAt:null,car:null,flightHeight:0,
 player:{x:meta.spawn[0],z:meta.spawn[1],a:0,walkSpeed:0},storage:{},window:{wcV3AvatarCode:()=>3},wcMoreData:{},wcMoreSourceKey:()=>null,
 ll:(x,z)=>[originLon+x/mx,originLat-z/mz],coord:(lon,lat)=>[(lon-originLon)*mx,(originLat-lat)*mz],
 onlineButton:{disabled:false},nameInput:{value:name},accountPanel:{hidden:true,style:{}},accountBox:{replaceChildren(){}},sheet:{},statusText:'',notices:[],
 localStorage:{setItem(){}},sessionStorage:{setItem(){}},stat(s){c.statusText=s},panelShow(){throw Error('unexpected auth prompt')},panelClose(){c.accountOpen=false},geoStart(){c.activated=true;return true},geoDropRide(){},geoAcceptSeat(row){c.lastSeat=row},notice(v){c.notices.push(v)},
 el(tag,label){const b={tag,label,hidden:false,textContent:label,value:'',focus(){},addEventListener(){}};if(tag==='button')roles.push(b);return b;},field(){return {hidden:false,value:'',focus(){},addEventListener(){}}},
 onlineSource(){return c.onlineButton},by(id){return id==='wcCrownGeoName'?c.nameInput:id==='wcCrownClassic'?{click(){throw Error('Classic fallback')}}:null},invoke(b){b.onclick();return true},openPanel(){c.panelOpened=true},closePanel(){},button(){return {}}};
 vm.createContext(c);vm.runInContext(code,c);vm.runInContext('online()',c);const play=roles.find(x=>x.label==='Spieler');assert(play,'actual title invokes native role selector');play.onclick();
 const end=Date.now()+15000;while(!c.activated&&Date.now()<end)await new Promise(r=>setTimeout(r,25));assert(c.activated&&c.net,c.statusText);assert(calls.includes('/ccsv/api/wc-new-city/online/join'));assert(!calls.some(x=>x.includes('/api/miami/')));return c;
}
async function tick(c){const now=performance.now()+10000;vm.runInContext(`tickNet(${now})`,c);const end=Date.now()+10000;while(c.netBusy&&Date.now()<end)await new Promise(r=>setTimeout(r,20));assert(!c.netBusy);await new Promise(r=>setTimeout(r,135));}
(async()=>{const meta=await fetch(origin+'/ccsv/api/wc-new-city/meta').then(r=>r.json());const A=await context('qa_client_a',meta),B=await context('qa_client_b',meta);await tick(A);B.player.x+=2;B.player.z+=3;await tick(B);A.player.x+=6;A.player.z+=4;A.netAt=0;await tick(A);B.netAt=0;await tick(B);const ap=[...A.peers.values()][0],bp=[...B.peers.values()][0];assert(ap.name==='qa_client_b'&&bp.name==='qa_client_a');assert(Math.abs(ap.tx-B.player.x)<1e-6&&Math.abs(ap.tz-B.player.z)<1e-6);assert(Math.abs(bp.tx-A.player.x)<1e-6&&Math.abs(bp.tz-A.player.z)<1e-6);assert(A.netCount===2&&B.netCount===2);
 A.onlineButton.disabled=true;A.panelOpened=false;vm.runInContext('online()',A);assert(A.panelOpened,'disabled new city shows own status rather than Classic switch');
 vm.runInContext('leave()',A);vm.runInContext('leave()',B);console.log('PASS exact emitted title/native join callbacks, two authenticated clients, real HTTP metric state -> existing peer coordinates, no Classic fallback; DOM harness only');})().catch(e=>{console.error(e);process.exit(1)});
