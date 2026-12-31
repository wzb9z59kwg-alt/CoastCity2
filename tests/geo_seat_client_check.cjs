const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),{execFileSync}=require('node:child_process');
const html=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.HTML)'],{encoding:'utf8',maxBuffer:10*1024*1024});
const source=process.argv[2]?html:[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
const a=source.indexOf('let geoRide=null,geoOwnVehicle='),b=source.indexOf('function geoPeerInterpolation',a);
assert.ok(a>=0&&b>a);
const ctx=vm.createContext({assert,console});
vm.runInContext(`
let car=null,player={x:1,z:0,a:0},net='session',netEpoch=1,aim=false,blocked=false,notices=[],rendered=[],requests=[],seatState;
const peers=new Map(),D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),geoDry=()=>!blocked,geoShore=()=>({x:1,z:2,a:0}),coord=(x,z)=>[x,z],notice=x=>notices.push(x),resetInput=()=>{},closeWheel=()=>{},
carLightPoint=(c,side,front)=>({x:c.x+Math.cos(c.a)*side+Math.sin(c.a)*front,z:c.z-Math.sin(c.a)*side+Math.cos(c.a)*front}),
window={},characterHigh=['jannick','a','b','c','d','e'],expansion={avatar:0},white=[1,1,1],draw=(model,x,y,z)=>rendered.push({model,x,y,z}),api=async(action,data)=>{requests.push([action,data]);return {self:seatState}};
`,ctx);
vm.runInContext(source.slice(a,b),ctx);
(async()=>{
 await vm.runInContext(`(async()=>{
  const driver={slot:8,car:true,vehicleId:'car-1',x:0,z:0,a:0,v:0,alt:0};
  peers.set(8,driver);
  assert.equal(geoNearbyDriver(),driver);
  seatState={seat:'passenger',seatIndex:1,vehicleId:'car-1',lon:0,lat:0,heading:0};
  await geoBoard(driver);
  assert.equal(geoRide.seatIndex,1);assert.equal(geoRideDriver(),driver);assert.equal(car,null);
  peers.set(9,{seat:'passenger',seatIndex:2,vehicleId:'car-1',slot:9});
  peers.set(10,{seat:'passenger',seatIndex:3,vehicleId:'car-1',slot:10});
  geoDrawOccupant(driver,driver,0);geoDrawRiders(driver,'car-1');
  assert.equal(rendered.length,4);assert.equal(new Set(rendered.map(p=>p.x+','+p.z)).size,4);
  driver.v=8;await geoLeaveSeat();assert.ok(geoRide);assert.equal(requests.length,1);
  driver.v=0;blocked=true;await geoLeaveSeat();assert.ok(geoRide);assert.equal(requests.length,1);
  blocked=false;await geoLeaveSeat();assert.equal(geoRide,null);assert.ok(Math.abs(player.x)>2);assert.equal(requests.length,2);
  geoAcceptSeat(seatState);peers.delete(8);geoAcceptSeat({seat:'foot'});assert.equal(geoRide,null);
  console.log('PASS: geographic client boarding, distinct four seated models, safe exit, server-driven detach');
 })()`,ctx);
})().catch(err=>{console.error(err);process.exitCode=1});
