// Actual emitted local surface mask, authored per-wheel fit, runtime upload and expiry.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):fs.readFileSync(0,'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const map=JSON.parse(cp.execFileSync('python',['-B','-c',"import json;from wc_new_city_tiles import world;w=world();print(json.dumps({'meta':w.meta(),'tiles':[w.tile(14,x,z) for x,z in sorted(w.houses)]}))"],{maxBuffer:24*1024*1024}));
const fns=new Set(['wcLocalTileDecode','bbox','wcLocalGridInsert','wcLocalRoadMaskIndex','wcLocalRoadSegments','wcLocalRoadClearance','wcRoadDistance','wcLocalOnLand','wcLocalHarborZone','wcLocalLandContains','inRing','wcLocalAtAirport','wcLocalReserved','wcLocalGrassGround','wcParkInside','wcPointRing','wcAirportSourceGrassAt','wcLocalHeight','wcMakeTireTracks','wcTireGeoSurface','wcTireRoadIndex','wcMakeTireRuntime','wcMoreVehicleFit']);
const vars=new Set(['wcLocalLandIndex','WC_LOCAL_SIDEWALK','WC_AIRPORT_SOURCE_GRASS','WC_PARK_BOUNDS','WC_LUNA_BOUNDS','wcMoreSourceFits','wcLocalMetadata']);
const pieces=[],found=new Set();
(function visit(n){if(!n||typeof n!=='object')return;
 if(n.type==='FunctionDeclaration'&&fns.has(n.id.name)&&!found.has(n.id.name)){pieces.push(src.slice(n.start,n.end));found.add(n.id.name);}
 else if(n.type==='VariableDeclaration'&&n.declarations.some(d=>vars.has(d.id.name))&&!n.declarations.some(d=>found.has(d.id.name))){pieces.push(src.slice(n.start,n.end));for(const d of n.declarations)found.add(d.id.name);}
 for(const v of Object.values(n))if(v&&typeof v==='object')Array.isArray(v)?v.forEach(visit):visit(v);
})(ast);
assert(src.includes('wcTireGeoRuntime.tick(wcTrackTime,tiles'));assert(src.includes('quality,wcLocalWorld?wcTireGeoRuntime:null,c)'));assert(src.includes('trackRev:v.rev'));assert(src.includes('if(M<=-8.&&M>-9.)'));
const ctx=vm.createContext({console,Math,map,assert,atob,performance});
vm.runInContext(pieces.join('\n')+`
 wcLocalMetadata=map.meta;
 const wcLocalNewCityActive=()=>true,wcNewCityCentralParkGrassMask=()=>true,wcNewLunaGrassAt=()=>false;
 const wcMoreSourceKey=c=>c.wcSourceModel;
 const tiles=new Map();
 for(const raw of map.tiles){
  const t=wcLocalTileDecode(raw);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);
  t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask),5);t.wcGround=(x,z)=>wcLocalGrassGround(t,x,z);t.meshes=[{}];tiles.set(t.tx+','+t.ty,t);
 }
 const need=(x,z)=>tiles.get(Math.floor(x/512)+','+Math.floor(z/512));
 const surface=(x,z,road)=>wcTireGeoSurface(need,wcLocalOnLand,wcLocalReserved,wcPointRing,x,z,road);
 const fit=wcMoreVehicleFit('fastback');assert(fit.wheelBounds.length===4);assert(Object.keys(wcMoreSourceFits).length>=61);
 // Find actual unreserved grass -> sidewalk -> actual asphalt perpendicular
 // to an authored road, with both wheel lanes on the same eligible surface.
 let chosen=null;
 outer:for(const t of tiles.values())for(const r of t.roads){
  if(r.bridge||r.airport||r.w<5)continue;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],l=Math.hypot(dx,dz);if(l<6)continue;
  const sx=dx/l,sz=dz/l,ux=-sz,uz=sx;
  for(let dist=2;dist<l-2;dist+=2)for(const side of [-1,1]){
   const X=A[0]+sx*dist,Z=A[1]+sz*dist,vx=ux*side,vz=uz*side;
   const path=(d,lat=0)=>[X+vx*d+sx*lat,Z+vz*d+sz*lat];
   const start=r.w/2+7;
   if(![-.8,0,.8].every(a=>[start,start-2,start-3].every(d=>surface(...path(d,a),false)?.kind==='grass')))continue;
   if(![-.8,0,.8].every(a=>[0,1,-1].every(d=>surface(...path(d,a),true)?.kind==='road')))continue;
   chosen={X,Z,vx,vz,start,path};break outer;
  }
 }
 assert(chosen,'source grass/asphalt transition found');
 const {X,Z,vx,vz,start,path}=chosen,c={x:path(start)[0],z:path(start)[1],a:Math.atan2(-vx,-vz),wcSourceModel:'fastback'};
 // The same runtime wheel path consumes every authored fit's literal bounds.
 for(const [key,f] of Object.entries(wcMoreSourceFits)){
  const track=wcMakeTireTracks(),car={x:0,z:0,a:0,wcSourceModel:key},w={};
  track.tick(0,w,[car],()=>({kind:'grass',y:0}));car.z=.12;track.tick(100,w,[car],()=>({kind:'grass',y:0}));
  assert.equal(track.segments.length,4,key);
  track.segments.forEach((s,i)=>{const box=f.wheelBounds[i];assert(Math.abs(s.x0-f.wheels[i][0])<1e-10);assert(Math.abs(s.width-(box[1][0]-box[0][0])*.5)<1e-10);});
 }
 const m=wcMakeTireTracks({chunkSize:4});let now=0;
 m.tick(now,tiles,[c],surface);
 for(let d=start-.10;d>=-2.5;d-=.10){[c.x,c.z]=path(d);m.tick(now+=80,tiles,[c],surface);}
 const g=m.segments.filter(s=>s.kind==='grass'),road=m.segments.filter(s=>s.kind==='road');
 assert(g.length>10&&road.length>10,'actual source marks on grass and road');
 const lanes=[0,0];for(const s of road){const u=(s.x0-X)*Math.cos(c.a)-(s.z0-Z)*Math.sin(c.a);lanes[u>0?1:0]+=Math.hypot(s.x1-s.x0,s.z1-s.z0);}
 assert(lanes.every(v=>Math.abs(v-4)<.0001),JSON.stringify(lanes));
 for(const s of m.segments){const dx=s.x1-s.x0,dz=s.z1-s.z0,d=Math.hypot(dx,dz),nx=-dz/d*s.width,nz=dx/d*s.width;
  for(const k of [0,.5,1])for(const w of [-1,0,1]){const x=s.x0+dx*k+nx*w,z=s.z0+dz*k+nz*w;assert(surface(x,z,true)?.kind===s.kind,JSON.stringify({s,k,w,x,z,kind:surface(x,z,true),chosen:[X,Z],laneMeters:lanes}));}
 }
 assert(m.segments.length<=4096);
 let blend=false,depth=true,factors=[1,0,1,0],draws=0,uploaded=null,bound=null;
 const gl={ARRAY_BUFFER:0,DYNAMIC_DRAW:1,BLEND:2,DEPTH_WRITEMASK:3,BLEND_SRC_RGB:4,BLEND_DST_RGB:5,BLEND_SRC_ALPHA:6,BLEND_DST_ALPHA:7,SRC_ALPHA:8,ONE_MINUS_SRC_ALPHA:9,ONE:1,createBuffer(){return {}},bindBuffer(){},bufferData(_,v){uploaded=v},isEnabled(){return blend},getParameter(k){return k===3?depth:factors[k-4]},enable(){blend=true},disable(){blend=false},blendFuncSeparate(...f){factors=f},depthMask(v){depth=v}};
 function draw(g){assert(blend&&!depth);assert(g.n===uploaded.length/10);draws++}
 const runtime=wcMakeTireRuntime(),car={...c};[car.x,car.z]=path(start);now=0;
 runtime.tick(now,tiles,car,[],car,surface);
 for(let i=1;i<=16;i++){[car.x,car.z]=path(start-i*.10);runtime.tick(now+=80,tiles,car,[],car,surface);}
 runtime.draw(now,car,need,'loaded');assert(draws===1&&uploaded.length>0&&uploaded.length<=1800*18*10);
 assert(!blend&&depth&&factors.join(',')==='1,0,1,0');assert(uploaded.every(Number.isFinite));
 let revision=false;for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)revision||=runtime.chunkRevision(Math.floor(car.x/4)+i,Math.floor(car.z/4)+j)>0;
 assert(revision,'grass cutout invalidation');
 runtime.draw(now+200,car,()=>null,'unloaded');assert(draws===1&&uploaded.length===0,'no marks drawn for unloaded tile');
 runtime.draw(now+400,car,need,'loaded');assert(draws===2,'still-live tracks restored on same tile');
 runtime.draw(now+60001,car,need,'loaded');assert(draws===2,'60 sec expiry');
 this.report={models:Object.keys(wcMoreSourceFits).length,sourceGrass:g.length,sourceRoad:road.length,laneMeters:lanes,sourceLocation:[X,Z],geometryUpload:true,tileUnloadReload:true,expire:true};
 `,ctx);
console.log('PASS actual authored New City source tire marks + road carry, surface mask, draw output & expiry',JSON.stringify(ctx.report));
