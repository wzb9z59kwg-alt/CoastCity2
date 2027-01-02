const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const N=require('./wc_geo_navigation.js');
const road=(a,b,h=[0,0],extras={})=>({points:[a,b],heights:h,w:8,...extras});
const tile=roads=>({roads});
const network=N.build([tile([road([0,0],[20,0]),road([20,0],[20,20]),road([20,20],[50,20])])]);
let r=N.find(network,{x:10,z:0},{x:40,z:20});
assert.equal(r.status,'route');assert.equal(r.meters,50);assert.deepEqual(r.points,[[10,0],[20,0],[20,20],[40,20]]);
r=N.find(network,{x:3,z:0},{x:13,z:0});assert.equal(r.meters,10);assert.deepEqual(r.points,[[3,0],[13,0]]);
assert.equal(N.find(network,{x:0,z:100},{x:10,z:0}).status,'start-offroad');
assert.equal(N.find(network,{x:0,z:0},{x:100,z:150}).status,'target-offroad');
const disconnected=N.build([tile([road([0,0],[40,0]),road([41,0],[80,0])])]);
assert.equal(N.find(disconnected,{x:0,z:0},{x:80,z:0}).status,'disconnected');
const grade=N.build([tile([road([0,0],[30,0]),road([30,0],[30,40],[8,8])])]);
assert.equal(N.find(grade,{x:0,z:0},{x:30,z:40}).status,'disconnected');
const restricted=N.build([tile([road([0,0],[30,0]),road([30,0],[60,0],[0,0],{water:true}),road([60,0],[100,0],[0,0],{airport:true}),road([100,0],[130,0])])]);
assert.equal(restricted.segments.length,2);
assert.equal(N.find(restricted,{x:0,z:0},{x:130,z:0}).status,'disconnected');
const duplicates=N.build([tile([road([0,0],[20,0]),road([20,0],[30,0],[0,0],{bridge:true})]),tile([road([20,0],[0,0])])]);
assert.equal(duplicates.segments.length,2);assert.equal(N.find(duplicates,{x:0,z:0},{x:30,z:0}).meters,30);
assert.deepEqual(N.worldPoint({width:1200,height:800},{x:100,z:200,zoom:2},{x:700,y:450},.2),{x:150,z:225});

const T=N.taps();T.down(1,10,10);assert.equal(T.up(1,11,11),true);
T.down(1,10,10);T.move(1,30,30);assert.equal(T.up(1,10,10),false);
T.down(1,10,10);T.down(2,20,20);assert.equal(T.up(1,10,10),false);assert.equal(T.up(2,20,20),false);
T.down(1,10,10);T.cancel(1);assert.equal(T.up(1,10,10),false);
T.down(1,10,10,false);assert.equal(T.up(1,10,10),false);

// Real overview tile source, no invented off-road route segments.
if(process.argv[2]){
 const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),graph=N.build(d.tiles),[x,z]=d.spawn;
 function onSegment(p,s){
  const f=Math.max(0,Math.min(1,((p[0]-s.a[0])*s.dx+(p[1]-s.a[1])*s.dz)/(s.length*s.length)));
  return Math.hypot(p[0]-s.a[0]-s.dx*f,p[1]-s.a[1]-s.dz*f)<.016;
 }
 const points=d.destinationAccesses;let count=0;
 for(const p of points){
  const r=N.find(graph,{x,z},{x:p[0],z:p[1]});assert.equal(r.status,'route',JSON.stringify(p));
  for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i];assert.ok(graph.segments.some(s=>onSegment(a,s)&&onSegment(b,s)),JSON.stringify([a,b]));}
  count++;
 }
 assert.equal(count,19); // includes the actual new southwest skyline label
 console.log('Actual New City overview graph:',graph.nodes.length,'nodes,',graph.segments.length,'real roads,',count,'connected destination routes, all path pieces lie on source segments.');
}

// Run actual emitted map event handlers and navigation code extracted from the server.
if(process.argv[3]){
 const e=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),events={},messages=[],draws=[],styles=[],hint={textContent:''},title={textContent:'Classic'},view={x:100,z:200,zoom:2};
 let now=1000,redraws=0,prevented=0,stopped=0,prevStart=true;
 const map={width:1200,height:800,getBoundingClientRect:()=>({left:20,top:30,width:600,height:400}),setPointerCapture:()=>{},addEventListener:(type,fn)=>events[type]=fn};
 const clear={addEventListener:(type,fn)=>events.clear=fn};
 const sandbox={
   wcNewCity:true,wcLocalMetadata:null,activated:true,mapOpen:true,mapView:view,mapCanvas:map,range:[-512,2560,-1024,4608],
   performance:{now:()=>now},overviewTiles:new Map(),within:(x,z)=>Math.abs(x)<10000&&Math.abs(z)<10000,
   $g:id=>id==='clear'?clear:id==='maptitle'?title:{querySelector:()=>hint},notice:m=>messages.push(m),
   scheduleMap:()=>redraws++,clampG:(v,a,b)=>Math.max(a,Math.min(b,v)),tileXY:(x,z)=>[Math.floor(x/4096),Math.floor(z/4096)],
   geoStart:()=>prevStart,pointers:new Map(),previous:null,
 };
 const ctx=vm.createContext(sandbox);
 vm.runInContext(e.module+'\n'+e.wrapper+'\n'+e.fit+'\n'+e.reset+'\n'+e.zoom+'\n'+e.pos+'\n'+e.gesture+'\n'+e.pointer+'\n'+e.clear,ctx);
 const target=()=>JSON.parse(vm.runInContext('JSON.stringify(wcGeoNav.target)',ctx));
 const fire=(type,id,x,y,extra={})=>events[type]({pointerId:id,clientX:x,clientY:y,button:0,pointerType:'touch',preventDefault:()=>prevented++,stopImmediatePropagation:()=>stopped++,...extra});
 fire('pointerdown',1,370,255);fire('pointerup',1,370,255);
 assert.deepEqual(target(),{x:150,z:225});
 fire('pointerdown',1,100,100);fire('pointermove',1,150,100);fire('pointerup',1,150,100);
 assert.deepEqual(target(),{x:150,z:225});assert.equal(view.x,50);
 fire('pointerdown',1,100,100);fire('pointerdown',2,200,200);fire('pointermove',2,220,220);fire('pointerup',1,100,100);fire('pointerup',2,220,220);assert.deepEqual(target(),{x:150,z:225});
 fire('pointerdown',1,100,100);fire('lostpointercapture',1,100,100);fire('pointerup',1,100,100);assert.deepEqual(target(),{x:150,z:225});
 fire('pointerdown',1,300,300,{button:2,pointerType:'mouse'});fire('pointerup',1,300,300,{button:2,pointerType:'mouse'});assert.deepEqual(target(),{x:150,z:225});
 // Classic passes through the native handler; Miami pans but does not create New City targets.
 sandbox.activated=false;const before=prevented;fire('pointerdown',1,300,300);fire('pointerup',1,300,300);assert.equal(prevented,before);
 sandbox.activated=true;sandbox.wcNewCity=false;fire('pointerdown',1,300,300);fire('pointerup',1,300,300);assert.deepEqual(target(),{x:150,z:225});
 const oldStop=stopped;events.clear({stopImmediatePropagation:()=>stopped++});assert.equal(stopped,oldStop);assert.deepEqual(target(),{x:150,z:225});
 sandbox.wcNewCity=true;events.clear({stopImmediatePropagation:()=>stopped++});assert.equal(target(),null);
 // Whole loaded route and movement-based stale-path refresh.
 sandbox.overviewTiles.set('a',tile([road([0,0],[100,0])]));
 vm.runInContext("wcGeoNav.target={x:90,z:0}",ctx);
 let status=vm.runInContext("wcGeoNavStatus({x:0,z:0})",ctx);assert.ok(status.includes('90 m'));
 now+=600;status=vm.runInContext("wcGeoNavStatus({x:40,z:0})",ctx);assert.ok(status.includes('50 m'));
 const g={canvas:{width:180,height:180},save(){},restore(){},beginPath(){},moveTo(){},lineTo(){},stroke(){styles.push(this.strokeStyle)},arc(){draws.push([...arguments])},fill(){},fillRect(){},fillText(){}};
 sandbox.g=g;
 vm.runInContext('wcGeoNavPaint(g,(x,z)=>[x,z],{x:40,z:0},false)',ctx);
 assert.match(title.textContent,/^(WURST CITY|CROWN CITY: SV) · NEUE STADT$/);assert.ok(hint.textContent.includes('50 m'));assert.ok(styles.includes('#c148ff'));assert.equal(draws.at(-1)[0],90);
 // No path on missing data, then no disconnected invented path.
 sandbox.overviewTiles.clear();assert.ok(vm.runInContext("wcGeoNavStatus({x:0,z:0})",ctx).includes('lädt'));
 for(let i=0;i<6;i++)sandbox.overviewTiles.set('t'+i,tile([road([0,0],[20,0]),road([70,0],[100,0])]));
 assert.ok(vm.runInContext("wcGeoNavStatus({x:0,z:0})",ctx).includes('Keine verbundene'));
 // Only a successful New City start clears its temporary waypoint.
 prevStart=false;vm.runInContext('geoStart()',ctx);assert.ok(target());
 prevStart=true;vm.runInContext('geoStart()',ctx);assert.equal(target(),null);
 console.log('Actual emitted map input: tap, drag, pinch, cancellation, right click, DPR/pan/zoom, mode isolation, route movement, clear and display passed.');
}
console.log('Geo navigation unit checks passed.');
