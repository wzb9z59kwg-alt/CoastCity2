// Run actual emitted camera/collision adapters against certified source lots
// and the existing Classic spatial-index implementation, not GPU FPS.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):fs.readFileSync(0,'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const map=JSON.parse(cp.execFileSync('python',['-B','-c',"import json;from wc_new_city_tiles import world;w=world();print(json.dumps({'meta':w.meta(),'tiles':[w.tile(14,x,z) for x,z in sorted(w.houses)]}))"],{maxBuffer:24*1024*1024}));
assert.equal(map.tiles.reduce((n,t)=>n+t.houses.filter(h=>h[7]).length,0),1260);
const names=new Set(['cc36Nearby','wcLegacyNearby','cc81ChaseHeading','wcLocalTileDecode','wcLocalGridInsert','bbox']);
const pieces=[];(function visit(n){if(!n||typeof n!=='object')return;if(n.type==='FunctionDeclaration'&&names.has(n.id.name)&&!pieces.some(r=>r.name===n.id.name))pieces.push({name:n.id.name,s:src.slice(n.start,n.end)});
for(const v of Object.values(n))if(v&&typeof v==='object')Array.isArray(v)?v.forEach(visit):visit(v);})(ast);
const module=ast.body.find(n=>n.type==='VariableDeclaration'&&n.declarations.some(d=>d.id.name==='WCCameraWalls'));assert(module);
const a=src.indexOf('const wcClassicWallCam='),b=src.indexOf('function render(){wcFacadePass=false;',a),c=src.indexOf('const wcGeoWallCam='),d=src.indexOf('const originalDraw=draw;',c);assert(a>=0&&b>a&&c>=0&&d>c);
const ctx=vm.createContext({console,Math,map,WCGeometry:require('./engine_geometry_runtime.js'),WCWorldRuntime:require('./engine_world_runtime.js')});
vm.runInContext(pieces.map(p=>p.s).join('\n')+'\n'+src.slice(module.start,module.end)+'\n'+src.slice(a,b)+'\nlet camera=()=>({e:[0,1,0],t:[0,2,0],fov:57,off:0});\n'+src.slice(c,d)+`
 let time=1000,mode=0,scene='play',roomAt=null,regionIndex=0,activated=true,wcLocalWorld=true,car=null,geoRide=null,vehicleEntry=null,jump=0,clock=1,yaw=0,pitch=.3,gameLookYaw=0,gameLookPitch=.30,gameLookAt=0,flightHeight=0,geoStuntHeight=0,wcGeoRideYaw=0,wcGeoRidePitch=.3,dot3D=false,first=false,mpPassenger=false;
 const performance={now:()=>time},window={wcCameraMode:()=>mode,wcCameraFirstPerson:v=>{first=v}},clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),PI=Math.PI;
 let player={x:0,z:0},cc81Chase={car:null,at:0,a:0,x:0,z:0};
 function actor(){return car||player;}function active(){return true;}
 function geoRideDriver(){return null;}function geoSwim(){return false;}function heightAt(){return 0;}
 function within(x,z){return x>=map.meta.range[0]&&x<=map.meta.range[1]&&z>=map.meta.range[2]&&z<=map.meta.range[3];}
 function carLightPoint(p,x,z){return {x:p.x+x*Math.cos(p.a||0)+z*Math.sin(p.a||0),z:p.z-x*Math.sin(p.a||0)+z*Math.cos(p.a||0)};}
 const tileMap=new Map(),lots=[],blocks=[];
 for(const raw of map.tiles){const t=wcLocalTileDecode(raw);t.grid=new Map();for(const f of t.buildings){wcLocalGridInsert(t,f);if(f.owned){lots.push(f);blocks.push({x:f.x,z:f.z,w:f.w,d:f.d,h:f.h,a:f.a});}}tileMap.set(t.tx+','+t.ty,t);}
 const allGeo=lots.map(WCCameraWalls.geo),allClassic=blocks.map(WCCameraWalls.rect);
 let queries=0,nearRows=0;const nativeNear=cc36Nearby;cc36Nearby=(...args)=>{queries++;const v=nativeNear(...args);nearRows+=v.length;return v;};
 function need(x,z){return tileMap.get(Math.floor(x/512)+','+Math.floor(z/512));}
 function wcGeoStaticPlayerCandidates(){throw Error('local camera should not use old ray samples');}
 function wcGeoStaticPlayerSeparation(){throw Error('local camera should not use old point samples');}
 function openPoint(p,rows){return WCCameraWalls.path(p,p,rows).fraction===1;}
 this.run=()=>{
 let n=0,views=0,shortened=0,classicShort=0,maxLocal=0,checks=0;
 for(let i=0;i<lots.length;i+=3){if(n>=160)break;const house=lots[i],a=house.a||0,s=Math.sin(a),q=Math.cos(a),point=[house.x+s*(house.d/2+1.1),1.32,house.z+q*(house.d/2+1.1)];
  if(!need(point[0],point[2])||!openPoint(point,allGeo))continue;n++;
  player={x:point[0],z:point[2],a};car=null;clock=1;wcGeoWallCam.reset();
  for(const m of [0,1,2,3,4]){
   mode=m;yaw=a-(m===4?.8+Math.sin(clock*.16)*1.1:0);pitch=.14;time+=16;const view=camera();views++;
   if(!view.e.every(Number.isFinite)||first!==(m===3))throw Error('mode broken '+m);
   if(!openPoint(view.e,allGeo))throw Error('camera eye in source house '+i+' '+m+' '+JSON.stringify(view.e));
   if(m!==3){const dist=Math.hypot(view.e[0]-point[0],view.e[2]-point[2]);if(dist<1.10)shortened++;
    if(WCCameraWalls.path(point,view.e,allGeo).fraction<.99999)throw Error('source house cross '+i+' mode '+m);}
  }
  // Existing Classic engine nearby index, queried once for actual rotated
  // source footprint objects in the same representation as Classic blocks.
  // This is a geometry/index adapter fixture, not a rebuilt Classic city.
  mode=0;wcClassicWallCam.reset();const desired={e:[point[0]-s*6,point[1]+.5,point[2]-q*6],t:point.slice(),fov:57,off:.24};
  const old=queries,oldRows=nearRows;const cv=wcClassicWallCamera(desired);checks++;maxLocal=Math.max(maxLocal,nearRows-oldRows);
  if(queries-old!==1)throw Error('Classic did not use exactly one local index query');
  if(!openPoint(cv.e,allClassic)||WCCameraWalls.path(point,cv.e,allClassic).fraction<.99999)throw Error('Classic swept wall cross');
  if(Math.hypot(cv.e[0]-point[0],cv.e[2]-point[2])<1.10)classicShort++;
 }
 if(n<100||shortened<n*2||classicShort<n*.8)throw Error('source camera coverage insufficient '+[n,shortened,classicShort]);
 // Actual emitted driver helper + camera orientation. Deliberate look
 // remains when stopped, reversing, recently active or in first person.
 car={x:0,z:0,a:.8,v:0};player={x:0,z:0};mode=0;gameLookYaw=1.3;gameLookPitch=.52;gameLookAt=1000;
 wcUpdateDriverLook(5000,1/60,car,false);if(gameLookYaw!==1.3)throw Error('stopped view reset');
 car.v=-8;wcUpdateDriverLook(5000,1/60,car,false);if(gameLookYaw!==1.3)throw Error('reverse view reset');
 car.v=14;wcUpdateDriverLook(2500,1/60,car,false);if(gameLookYaw!==1.3)throw Error('recent manual view reset');
 wcUpdateDriverLook(5000,1/60,car,true);if(gameLookYaw!==1.3)throw Error('passenger view reset');
 mode=3;wcUpdateDriverLook(5000,1/60,car,false);if(gameLookYaw!==1.3)throw Error('first-person view reset');
 mode=0;for(let i=0;i<180;i++)wcUpdateDriverLook(5000+i*16,1/60,car,false);
 if(Math.abs(gameLookYaw)>.001||Math.abs(gameLookPitch-.3)>.001)throw Error('car did not align');
 // Pick open loaded source space so collision does not mask the heading check.
 car.x=400;car.z=400;car.a=.8;time=9000;const view=camera(),dx=car.x-view.e[0],dz=car.z-view.e[2],len=Math.hypot(dx,dz);
 if(len>.2&&Math.abs(Math.atan2(dx,dz)-car.a)>.005)throw Error('follow heading not actual car heading');
 return {lots:lots.length,houses:n,views,shortened,classicShort,localQueries:checks,maxLocal,alignedOffset:gameLookYaw};
 };
 `,ctx);
// Global camera var must pre-exist; source adapter reassigns it immediately.
// (The emitted script normally defines the base Classic camera earlier.)
console.log('PASS actual generated camera geometry',JSON.stringify(ctx.run()));
