"""One shared lobby; Python 3.10+, standard library only."""
import base64, gzip, hashlib, json, math, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML=Path(__file__).with_name('index.html').read_bytes()
# Coast City 8.3 shared island maps and collision boundaries.
for _old, _new in [
    ("const nodes=coords.map(([x,z],i)=>({x,z,i,links:[],owner:null})), roads=[],edges=[];", "// 8.3: each destination has a deterministic, distinct street layout.\nconst islandLayouts=[(x,z)=>[x,z],(x,z)=>[clamp(x*.86+13*Math.sin(z*.019),-155,153),z*.94+15*Math.cos(x*.023)],(x,z)=>[clamp(x*.95-16*Math.cos(z*.017),-162,154),z*.85+16*Math.sin(x*.021)],(x,z)=>[clamp(x*.90+z*.13,-162,154),z*1.04-x*.09]];\nconst nodes=coords.map(([x,z],i)=>{const [X,Z]=islandLayouts[region](x,z);return {x:X,z:Z,i,links:[],owner:null};}), roads=[],edges=[];"),
    ("if(region&&(i>=23||j>=23))bend*=region===1?.45:region===2?1.4:-.65;", "if(region)bend*=region===1?.45:region===2?1.4:-.65;"),
    ("const usableProps=streetProps.filter(o=>!protectedDoors.some", "const usableProps=streetProps.filter(o=>o.kind!=='signal'&&!protectedDoors.some"),
    ("if(!(x>-360&&x<172&&Math.abs(z)<360)||wall||other)", "if(!(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154)))||wall||other)"),
    ("return x>-363&&(x<192||(x<257&&Math.abs(z-airfield.z)<98))&&Math.abs(z)<363", "return x>-369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))&&Math.abs(z)<369"),
    ("function makeAirfield(){return (()=>{let a=shops.find", "function makeAirfield(worldShops=shops){return (()=>{let a=worldShops.find"),
    ("let old=regionWorld,next=makeRegion(index);", "let old=regionWorld,next=(flight?.preview?.index===index?flight.preview.world:makeRegion(index));"),
    ("airfield=makeAirfield();bound=null;", "airfield=flight?.preview?.index===index?flight.preview.air:makeAirfield();if(flight?.preview?.index===index)flight.preview=null;bound=null;"),
    ("draw(destinationMesh,223,0,f.arrival);", "if(!f.preview&&Math.abs(f.z-f.arrival)<620){const world=makeRegion(f.destIndex),air=makeAirfield(world.shops);f.preview={index:f.destIndex,world,air,offset:f.arrival-air.z};}if(f.preview){const {world,air,offset}=f.preview;draw(world.ground,0,0,offset);draw(air.m,0,0,offset);draw(world.airportFront.m,0,0,offset);for(const o of world.chunks)if(Math.hypot(o.x-f.x,o.z+offset-f.z)<460)draw(o.m,0,0,offset);}else draw(destinationMesh,223,0,f.arrival);"),
    ("flight=null;airView=0;airHeld.clear();worldEnter(airportShop);", "if(f.preview){const {world:w,air}=f.preview;bound=null;for(const m of [w.ground,w.streetMesh,w.cityShadows,w.airportFront.m,air.m,...w.chunks.map(c=>c.m),...w.detailChunks.map(c=>c.m),...w.shops.map(o=>o.room.m),...Array.from(w.interiorCache.values(),r=>r.m)])gl.deleteBuffer(m.b);f.preview=null;}flight=null;airView=0;airHeld.clear();worldEnter(airportShop);"),
    ("changeRegion=function(i){if(releaseProfileState)releaseSyncCars();releaseOrigRegion(i);};", "changeRegion=function(i){if(i!==regionIndex){mpRegion=null;mpPending=null;mpPassenger=false;owDrivers.clear();dotNavAt=-1e9;}if(releaseProfileState)releaseSyncCars();releaseOrigRegion(i);};"),
    ("if(leader.visible&&(!mpJoinedWorld||leader.region!==regionIndex)&&['play','pause'].includes(scene)", "if(leader.visible&&(!mpJoinedWorld||(dot3D&&leader.region!==regionIndex))&&['play','pause'].includes(scene)"),
    ("if(state.visible&&(!mpJoinedWorld||state.region!==regionIndex)&&['play','pause'].includes(scene)", "if(state.visible&&(!mpJoinedWorld||(dot3D&&state.region!==regionIndex))&&['play','pause'].includes(scene)"),
    ("if(p2pHost&&!was){dotNavAt=-1e9;mpClearWeather();", "if(p2pHost&&!was){mpRegion=null;dotNavAt=-1e9;mpClearWeather();"),
    ("if(q.world.region===regionIndex)mpApplyCars(q.world.cars,q.world.region);", "if(q.world.region===regionIndex)mpApplyCars(q.world.cars,q.world.region);else mpRegion=null;"),
    ("Coast City OneWorld 8.2 – 3D-Open-World-Spiel", "Coast City OneWorld 8.3 – 3D-Open-World-Spiel"),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != 1: raise RuntimeError('8.3 island patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,1)

# Coast City 8.4 stunt park and vehicle air physics.
for _old, _new in [
    ("if(!(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154)))||wall||other)", "if(!(cc84ParkBounds(x,z)||(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))))||wall||other)"),
    ("return x>-369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))&&Math.abs(z)<369&&!blocks", "return (cc84ParkBounds(x,z)||(x>-369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))&&Math.abs(z)<369))&&!blocks"),
    ("if(car){let raw=input.brake?-1:input.gas?1:input.y,th=extraThrottle(raw);", "cc84TickOther(dt);if(car){let oldStuntZ=car.z;if(!cc84AirStep(car,dt)){let raw=input.brake?-1:input.gas?1:input.y,th=extraThrottle(raw);"),
    ("car.v=0;car.cc77Heading=a;break}let hit=", "if(!cc84Crash(car,x,z,a)){car.v=0;car.cc77Heading=a;}break}let hit="),
    ("car.x=x;car.z=z;car.a=a}updateSignalTurn(car);", "car.x=x;car.z=z;car.a=a}cc84RampStep(car,dt,oldStuntZ);}updateSignalTurn(car);"),
    ("draw(model,o.x,0,o.z,o.a,o.t,unit,st.p-.035*k*Math.sin(k*9),[0,0,0,0],[0,0,0,0],st.r);", "draw(model,o.x,o.airY||0,o.z,o.a,o.t,unit,(o.airPitch||0)+(o.airborne||o.loop?0:st.p-.035*k*Math.sin(k*9)),[0,0,0,0],[0,0,0,0],(o.airRoll||0)+(o.airborne||o.loop?0:st.r));"),
    ("let h=car?1.23:1.32+jump,rad=", "let h=car?1.23+(car.airY||0):1.32+jump,rad="),
    ("draw(ground);gl.enable(gl.BLEND);", "draw(ground);cc84DrawPark();gl.enable(gl.BLEND);"),
    ("zone(-370,-370,195,370,'#53684f');", "zone(-370,-370,195,370,'#53684f');if(regionIndex===0){zone(-520,-76,-360,132,'#665b48');point({x:-385,z:38},'#ffbc52',mini?4:6);if(!mini){let q=project(-510,75);ctx.fillStyle='#ffe0a0';ctx.font='bold 10px Arial';ctx.fillText('STUNTPARK',q[0],q[1]);}}"),
    ("heading('Spiel');if(!dot3D&&!onlineSession)", "heading('Spiel');add('Stuntpark · GPS',null,cc84ParkGPS);if(!dot3D&&!onlineSession)"),
    ("if(car){if(Math.abs(car.v)>1.8)", "if(car){if(car.airborne||car.loop||(car.airY||0)>.5){notice('Erst landen');return;}if(Math.abs(car.v)>1.8)"),
    ("mpSeatAction=function(){if(!mpConnected()", "mpSeatAction=function(){if(car&&(car.airborne||car.loop||(car.airY||0)>.5)){notice('Erst landen');return true;}if(!mpConnected()"),
    ("mpCarState=function(c){return {id:mpId(c),", "mpCarState=function(c){return {airY:c.airY||0,airPitch:c.airPitch||0,airRoll:c.airRoll||0,id:mpId(c),"),
    ("Object.assign(c,{x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind?1:0,t:d.t,", "Object.assign(c,{airY:d.airY||0,airPitch:d.airPitch||0,airRoll:d.airRoll||0,x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind?1:0,t:d.t,"),
    ("Object.assign(c,{x:q.x,z:q.z,a:q.a,v:q.v,damage:q.damage||0,", "Object.assign(c,{airY:q.airY||0,airPitch:q.airPitch||0,airRoll:q.airRoll||0,x:q.x,z:q.z,a:q.a,v:q.v,damage:q.damage||0,"),
    ("Coast City OneWorld 8.3 – 3D-Open-World-Spiel", "Coast City OneWorld 8.4 – 3D-Open-World-Spiel"),
    ("requestAnimationFrame(frame);\n</script>", "\n// 8.4 Vehicle stunt physics. Positions are metres, velocity m/s.\nfunction cc84ParkBounds(x,z){return regionIndex===0&&x>-520&&x<=-365&&z>-76&&z<132;}\nfunction cc84ParkGPS(){if(regionIndex!==0){notice('Stuntpark liegt in Coast City (COA).');return;}extraGPS({x:-349,z:38});notice('STUNTPARK WEST · GPS zum Eingang. Fahre vom West Hills nach Westen.');}\nconst cc84Ramps=[{x:-400,z:-50,len:25,h:7,w:13},{x:-500,z:-50,len:31,h:11,w:13},{x:-400,z:64,len:23,h:5,w:13}];\nconst cc84Loop={x:-451,z:6,r:8,w:11};\nlet cc84Mesh=null;\nfunction cc84ParkMesh(){\n if(cc84Mesh)return cc84Mesh;\n const b=new Mesh(),asphalt=[.19,.22,.25],steel=[.39,.45,.48],yellow=[1,.72,.10],red=[.75,.22,.12];\n b.floor(-520,-76,-360,132,-.004,asphalt,1);\n b.floor(-520,-76,-360,-73,.025,yellow);b.floor(-520,129,-360,132,.025,yellow);b.floor(-520,-76,-517,132,.025,yellow);\n b.floor(-370,26,-345,50,.03,[.29,.31,.32],1);\n for(let x=-510;x<-370;x+=10){b.floor(x,36,x+5,36.25,.04,yellow);b.floor(x,39.75,x+5,40,.04,yellow);}\n for(const r of cc84Ramps){\n  const l=r.x-r.w/2,u=r.x+r.w/2,e=r.z+r.len;\n  b.quad([l,.03,r.z],[l,r.h,e],[u,r.h,e],[u,.03,r.z],steel,1);\n  b.tri([l,0,r.z],[l,0,e],[l,r.h,e],red);b.tri([u,0,e],[u,0,r.z],[u,r.h,e],red);\n  b.quad([l,0,e],[u,0,e],[u,r.h,e],[l,r.h,e],red);\n  for(const s of [-1,1]){let x=r.x+s*(r.w/2-.35);b.quad([x-.25,.07,r.z],[x-.25,r.h+.04,e],[x+.25,r.h+.04,e],[x+.25,.07,r.z],yellow);}\n  for(let z=r.z-18;z<r.z-2;z+=5)b.floor(r.x-.2,z,r.x+.2,z+2,.04,yellow);\n }\n const L=cc84Loop;\n for(let i=0;i<64;i++){let a=i*TAU/64,t=(i+1)*TAU/64;let Y=q=>L.r*(1-Math.cos(q))+.05,Z=q=>L.z+L.r*Math.sin(q);let l=L.x-L.w/2,u=L.x+L.w/2;\n  b.quad([l,Y(a),Z(a)],[l,Y(t),Z(t)],[u,Y(t),Z(t)],[u,Y(a),Z(a)],steel,1);\n  for(const x of [l,u])b.quad([x,Y(a),Z(a)],[x,Y(t),Z(t)],[x,Y(t)+.24,Z(t)],[x,Y(a)+.24,Z(a)],yellow);\n }\n for(const s of [-1,1])for(const z of [-5,9,17])b.box(L.x+s*6.1,0,z,.65,9,.65,red);\n for(let z=-49;z<4;z+=5)b.floor(L.x-.22,z,L.x+.22,z+2,.05,yellow);\n for(let z=20;z<90;z+=12)for(const x of [-515,-375])b.box(x,0,z,.5,.75,.5,yellow);\n cc84Mesh=b.upload();return cc84Mesh;\n}\nfunction cc84DrawPark(){if(regionIndex===0)draw(cc84ParkMesh());}\nfunction cc84Launch(c,vy,roll=0,spin=0){c.airborne=true;c.airY=Math.max(.08,c.airY||0);c.airVY=vy;c.airVX=Math.sin(c.cc77Heading??c.a)*c.v;c.airVZ=Math.cos(c.cc77Heading??c.a)*c.v;c.airRoll=Number(c.airRoll)||0;c.airSpin=roll;c.airPitch=Number(c.airPitch)||0;c.airPitchSpin=spin;c.airT=0;}\nfunction cc84Crash(c,x,z,a){let speed=Math.abs(c.v);if(speed<10||c.airborne||race)return false;\n const test={x,z,a,w:c.w,d:c.d},other=cars.find(o=>o!==c&&overlaps(test,o)),wall=blocks.find(o=>overlaps(test,o));if(!other&&!wall)return false;\n if(other&&other.mode!=='remote'&&!other.airborne){release(other);other.mode='park';other.v=Math.min(13,speed*.46);other.cc77Heading=Math.atan2(other.x-c.x,other.z-c.z);cc84Launch(other,Math.min(7,2+speed*.22),.7,1.3);}\n c.v=-Math.sign(c.v)*Math.min(11,speed*.37);c.cc77Heading=a;cc84Launch(c,Math.min(10,2+speed*.25),speed>22?1.8:.65,speed>22?2.3:.55);return true;\n}\nfunction cc84AirStep(c,dt){\n if(c.loop){const L=cc84Loop,q=c.loop;q.v=Math.max(9,q.v-1.0*dt);q.t+=q.v/L.r*dt;if(q.t>=TAU){c.loop=null;c.airY=0;c.airPitch=0;c.airRoll=0;c.x=L.x;c.z=L.z+2.6;c.v=q.v;c.a=0;c.cc77Heading=0;c.loopUntil=clock+2;if(c===car){cash+=150;notice('LOOPING GESCHAFFT · +$150');}return true;}c.x=L.x;c.z=L.z+L.r*Math.sin(q.t);c.airY=L.r*(1-Math.cos(q.t));c.airPitch=-q.t;c.a=0;c.v=q.v;return true;}\n if(!c.airborne)return false;\n c.airT+=dt;c.airVY-=9.81*dt;c.airY+=c.airVY*dt;\n c.airPitch+=c.airPitchSpin*dt;c.airRoll+=c.airSpin*dt;\n const x=c.x+c.airVX*dt,z=c.z+c.airVZ*dt,test={x,z,a:c.a,w:c.w,d:c.d};\n const bounds=cc84ParkBounds(x,z)||(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154)));\n const blocked=!bounds||blocks.some(o=>(o.h??2)>c.airY+.15&&overlaps(test,o))||cars.some(o=>o!==c&&Math.abs((o.airY||0)-c.airY)<1.6&&overlaps(test,o));\n if(!blocked){c.x=x;c.z=z;}else{c.airVX*=-.33;c.airVZ*=-.33;c.airSpin*=.75;}\n if(c.airY<=0){const fall=-c.airVY;c.airY=0;if(fall>8&&c.airT<4){c.airVY=fall*.28;c.airSpin*=.35;c.airPitchSpin*=.35;c.airVX*=.66;c.airVZ*=.66;}else{c.airborne=false;c.airRoll=c.airPitch=0;c.airVY=0;c.v=blocked?0:Math.min(22,Math.hypot(c.airVX,c.airVZ))*Math.sign(c.airVX*Math.sin(c.a)+c.airVZ*Math.cos(c.a));if(c!==car)c.v=0;if(c===car&&c.stuntJump){const d=D(c,c.stuntJump);cash+=Math.round(d*2);notice('STUNT · '+Math.round(d)+' m Sprung');}c.stuntJump=null;}}\n return true;\n}\nfunction cc84RampStep(c,dt,oldZ){\n if(regionIndex!==0||race||c.airborne||c.loop)return;\n const forward=Math.cos(c.a)*c.v,L=cc84Loop;\n if(clock>(c.loopUntil||0)&&Math.abs(c.x-L.x)<L.w/2-1&&forward>13&&oldZ<L.z&&c.z>=L.z&&Math.abs(Math.sin(c.a))<.32){c.loop={t:0,v:Math.max(14,Math.abs(c.v))};c.x=L.x;c.z=L.z;c.airY=0;c.airPitch=0;return;}\n const r=cc84Ramps.find(r=>Math.abs(c.x-r.x)<r.w/2-1&&c.z>=r.z&&c.z<=r.z+r.len);\n if(r){c.airY=(c.z-r.z)/r.len*r.h;c.airPitch=-Math.atan2(r.h,r.len)*Math.cos(c.a);c.ramp84=r;return;}\n if(c.ramp84){const p=c.ramp84;c.ramp84=null;if(c.z>p.z+p.len&&forward>4){c.airY=p.h;c.airPitch=-Math.atan2(p.h,p.len);c.stuntJump={x:c.x,z:c.z};cc84Launch(c,Math.max(2,forward*p.h/p.len),0,.22);return;}if(c.airY>.2){cc84Launch(c,0,0,0);return;}}\n c.airY=0;c.airPitch=0;\n}\nfunction cc84TickOther(dt){for(const o of cars)if(o!==car&&o.mode!=='remote'&&o.airborne)cc84AirStep(o,dt);}\n\nrequestAnimationFrame(frame);\n</script>"),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != 1: raise RuntimeError('8.4 stunt patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,1)

# Coast City 8.5 render-rate multiplayer interpolation.
for _old, _new in [
    ("setInterval(()=>onlineTick(performance.now()),150);", "setInterval(()=>onlineTick(performance.now()),85);"),
    ("now-onlineLast<150)return;onlineLast=now;owBusy=true;", "now-onlineLast<80)return;onlineLast=now;owBusy=true;"),
    ("if(p2pHost){d.world={weather:{time:clock,mode:rainMode},cars:cars.slice(0,160).map(mpCarState)};", "if(p2pHost&&(now-mpLastCars>=260||!mpLastCars)){mpLastCars=now;d.world={weather:{time:clock,mode:rainMode},cars:cars.slice(0,160).map(mpCarState)};"),
    ("if(p2pHost&&!was){mpRegion=null;dotNavAt=-1e9;", "if(p2pHost&&!was){mpLastCars=0;mpRegion=null;dotNavAt=-1e9;"),
    ("drive:car&&!mpPassenger&&!p2pHost&&car.mpId?mpCarState(car):null", "drive:car&&!mpPassenger&&car.mpId?mpCarState(car):null"),
    ("s.drive=x.drive;s.agent=x.agent===true;", "s.drive=x.drive;s.netAt=Number(x.netAt)||0;s.agent=x.agent===true;"),
    ("o.drive=d.drive;o.agent=d.agent;", "o.drive=d.drive;o.netAt=d.netAt;o.agent=d.agent;"),
    ("function mpApplyCars(list,region){if(p2pHost||region!==regionIndex||!Array.isArray(list))return;mpRegion=region;let old=new Map(cars.filter(c=>c.mpId).map(c=>[c.mpId,c])),next=[];for(let d of list.slice(0,160)){if(!mpValidCar(d))continue;let c=old.get(d.id)||makeCar(d.x,d.z,d.a);c.mpId=d.id;c.mpDriver=d.driver===1?1:d.driver===2?2:0;if(!(c===car&&!mpPassenger&&c.mpDriver===2)){Object.assign(c,{x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind?1:0,t:d.t.map(v=>clamp(v,0,1)),damage:clamp(d.damage||0,0,100),panelDamage:Array.isArray(d.panels)&&d.panels.length===4?d.panels.map(v=>clamp(Number(v)||0,0,100)):[0,0,0,0],mode:'remote'});}next.push(c);}if(car&&!next.includes(car)){mpDropSeat();}cars=next;}", "function mpApplyCars(list,region){if(p2pHost||region!==regionIndex||!Array.isArray(list))return;mpRegion=region;let old=new Map(cars.filter(c=>c.mpId).map(c=>[c.mpId,c])),next=[];for(let d of list.slice(0,160)){if(!mpValidCar(d))continue;let c=old.get(d.id)||makeCar(d.x,d.z,d.a);c.mpId=d.id;c.mpDriver=Number(d.driver)||0;if(!(c===car&&!mpPassenger)){cc85Target(c,d,cc85WorldAt);Object.assign(c,{kind:d.kind?1:0,t:d.t.map(v=>clamp(v,0,1)),damage:clamp(d.damage||0,0,100),panelDamage:Array.isArray(d.panels)&&d.panels.length===4?d.panels.map(v=>clamp(Number(v)||0,0,100)):[0,0,0,0],mode:'remote'});}next.push(c);}if(car&&!next.includes(car)){mpDropSeat();}cars=next;}"),
    ("function owUpdateDrivers(){for(let [id,r] of owDrivers){let o=onlinePeers.get(r.slot),c=cars.find(c=>c.mpId===id),q=o?.drive;if(!c||!o||o.region!==regionIndex||o.dead||(performance.now()-r.at>4500&&(o.seat!=='driver'||o.carId!==id))){owRelease(id);continue;}if(o.seat==='driver'&&o.carId===id&&mpValidCar(q)&&q.id===id){r.at=performance.now();Object.assign(c,{airY:q.airY||0,airPitch:q.airPitch||0,airRoll:q.airRoll||0,x:q.x,z:q.z,a:q.a,v:q.v,damage:q.damage||0,panelDamage:q.panels||[0,0,0,0],mode:'remote'});}}}", "function owUpdateDrivers(){for(let [id,r] of owDrivers){let o=onlinePeers.get(r.slot),c=cars.find(c=>c.mpId===id),q=o?.drive;if(!c||!o||o.region!==regionIndex||o.dead||(performance.now()-r.at>4500&&(o.seat!=='driver'||o.carId!==id))){owRelease(id);continue;}if(o.seat==='driver'&&o.carId===id&&mpValidCar(q)&&q.id===id){r.at=performance.now();cc85Target(c,q,o.netAt,true);Object.assign(c,{damage:q.damage||0,panelDamage:q.panels||[0,0,0,0],mode:'remote'});}}}"),
    ("if(q.world.region===regionIndex)mpApplyCars(q.world.cars,q.world.region);else mpRegion=null;", "if(q.world.region===regionIndex){const stamp=Number(q.world.netAt)||performance.now()/1000;if(mpRegion!==regionIndex||cc85WorldSeen!==stamp||cc85WorldLeader!==owLeader){cc85WorldAt=stamp;cc85WorldSeen=stamp;cc85WorldLeader=owLeader;mpApplyCars(q.world.cars,q.world.region);}}else mpRegion=null;"),
    ("if(p2pHost)owUpdateDrivers();for(let e of q.events||[])", "if(p2pHost)owUpdateDrivers();cc85Direct(list);for(let e of q.events||[])"),
    ("last=now;try{dotUpdate(now);", "last=now;try{cc85Smooth(now,dt);dotUpdate(now);"),
    ("draw(marker,c.x,1.8,c.z,0,[.1,1,1],[.3,.3,.3]);", "draw(marker,c.x,1.8+(c.airY||0),c.z,0,[.1,1,1],[.3,.3,.3]);"),
    ("if(o.car&&!roomAt&&(p2pHost||mpRegion!==regionIndex))draw(carModels[o.kind?1:0],o.x,0,o.z,o.a,o.color);", "if(o.car&&!roomAt){const d=o.drive;draw(carModels[o.kind?1:0],o.x,Number(d?.airY)||0,o.z,o.a,o.color,unit,Number(d?.airPitch)||0,[0,0,0,0],[0,0,0,0],Number(d?.airRoll)||0);}"),
    ("Coast City OneWorld 8.4 – 3D-Open-World-Spiel", "Coast City OneWorld 8.5 – 3D-Open-World-Spiel"),
    ("requestAnimationFrame(frame);\n</script>", "\nlet cc85WorldAt=0,cc85WorldSeen=-1,cc85WorldLeader=-1;\nfunction cc85Angle(a,b,k){return a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*k;}\nfunction cc85Target(c,d,stamp,direct=false){\n if(!d||!Number.isFinite(d.x)||!Number.isFinite(d.z)||!Number.isFinite(d.a))return;\n if(c===car&&!mpPassenger){c.cc85Net=null;return;}\n const now=performance.now(),p=c.cc85Net;\n stamp=Number.isFinite(stamp)&&stamp>0?stamp:now/1000;\n if(p&&!direct&&p.direct&&now-p.received<650&&d.driver)return;\n if(p&&p.direct===direct&&stamp<=p.stamp)return;\n let v=Number(d.v)||0,vx=Math.sin(d.a)*v,vz=Math.cos(d.a)*v,vy=0,rate=0;\n const y=clamp(Number(d.airY)||0,0,100),pitch=Number(d.airPitch)||0,roll=Number(d.airRoll)||0;\n const elapsed=p?stamp-p.stamp:0,dist=p?Math.hypot(d.x-p.x,d.z-p.z):0;\n if(p&&elapsed>.025&&elapsed<1.5&&dist<70){\n vx=clamp((d.x-p.x)/elapsed,-65,65);vz=clamp((d.z-p.z)/elapsed,-65,65);vy=clamp((y-p.y)/elapsed,-35,35);\n rate=clamp(Math.atan2(Math.sin(d.a-p.a),Math.cos(d.a-p.a))/elapsed,-3.5,3.5);\n if(Math.abs(v)<.25&&dist<.12){vx=vz=0;}\n }\n if(!p||Math.hypot(c.x-d.x,c.z-d.z)>35)Object.assign(c,{x:d.x,z:d.z,a:d.a,airY:y,airPitch:pitch,airRoll:roll});\n c.cc85Net={x:d.x,z:d.z,a:d.a,y,pitch,roll,v,vx,vz,vy,rate,stamp,received:now,direct};c.v=v;\n}\nfunction cc85Smooth(now,dt){\n for(const c of cars){\n if(c===car&&!mpPassenger){c.cc85Net=null;continue;}\n if(c.mode!=='remote'){c.cc85Net=null;continue;}\n const n=c.cc85Net;if(!n)continue;\n const age=Math.max(0,(now-n.received)/1000),lead=Math.min(.35,age+.07),k=1-Math.exp(-dt*13);\n c.x+=(n.x+n.vx*lead-c.x)*k;c.z+=(n.z+n.vz*lead-c.z)*k;c.a=cc85Angle(c.a,n.a+n.rate*lead,k);\n c.airY=(c.airY||0)+(Math.max(0,n.y+n.vy*Math.min(lead,.15))-(c.airY||0))*k;\n c.airPitch=cc85Angle(c.airPitch||0,n.pitch,k);c.airRoll=cc85Angle(c.airRoll||0,n.roll,k);\n if(age>.65)c.v=0;\n }\n}\nfunction cc85Direct(list){for(const o of list){if(o.region!==regionIndex||!o.visible||o.seat!=='driver'||!mpValidCar(o.drive))continue;\n const c=cars.find(c=>c.mpId===o.carId);if(!c||c===car&&!mpPassenger)continue;c.mode='remote';cc85Target(c,o.drive,o.netAt,true);\n}}\n\nrequestAnimationFrame(frame);\n</script>"),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != 1: raise RuntimeError('8.5 network patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,1)

# Coast City 8.6 separate mountains from the stunt park.
for _old, _new, _count in [
    ("xx=-430-35*Math.sin(i*.87+region)", "xx=(region===0?-630:-430)-35*Math.sin(i*.87+region)", 1),
    ("chunks.push({x:-430,z:0,farScenery:true,m:hills.upload()});", "chunks.push({x:region===0?-630:-430,z:0,farScenery:true,m:hills.upload()});", 1),
    ("if(p.x< -180)draw(sceneryMeshes.mountains);", "if(p.x< -180)draw(sceneryMeshes.mountains,regionIndex===0?-220:0,0,0);", 1),
    ("const MAPSPAN=760, MAPCENTER=-95;", "const MAPSPAN=1000, MAPCENTER=-125;", 1),
    ("extraGPS({x:-349,z:38});notice('STUNTPARK WEST · GPS zum Eingang. Fahre vom West Hills nach Westen.');", "extraGPS({x:-385,z:38});notice('STUNTPARK WEST · Folge dem GPS durch die westliche Einfahrt.');", 1),
    ("b.floor(-520,-76,-360,132,-.004,asphalt,1);", "b.floor(-520,-76,-360,132,.009,asphalt,1);", 1),
    ("b.floor(-370,26,-345,50,.03,[.29,.31,.32],1);", "b.floor(-380,30,-340,46,.065,[.25,.26,.27],32);for(const z of [30,45.8])b.floor(-380,z,-340,z+.16,.071,yellow);", 1),
    ("for(let z=20;z<90;z+=12)for(const x of [-515,-375])b.box(x,0,z,.5,.75,.5,yellow);", "for(let z=20;z<90;z+=12)b.box(-515,0,z,.5,.75,.5,yellow);for(let z=-68;z<130;z+=5)if(z<24||z>52)b.box(-363,0,z,.25,.7,.25,yellow);", 1),
    ("*MAPSPAN+MAPCENTER,-360,175)", "*MAPSPAN+MAPCENTER,regionIndex===0?-518:-360,175)", 2),
    ("Coast City OneWorld 8.5 – 3D-Open-World-Spiel", "Coast City OneWorld 8.6 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('8.6 stunt terrain patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 8.7 30-player lobby and delta traffic snapshots.
for _old, _new, _count in [
    ("owCount+' / 8 Spieler'", "owCount+' / 30 Spieler'", 1),
    ("owCount+'/8'", "owCount+'/30'", 1),
    ("bis zu 8 Spieler. Keine Codes", "bis zu 30 Spieler. Keine Codes", 1),
    ("bis zu acht Spieler", "bis zu 30 Spieler", 2),
    ("let d={token:session.token,state:mpStateExtras(onlineState()),events:", "let d={token:session.token,knownWorld:mpRegion===regionIndex?cc85WorldSeen:-1,state:mpStateExtras(onlineState()),events:", 1),
    ("if(mpRegion!==regionIndex||cc85WorldSeen!==stamp||cc85WorldLeader!==owLeader){", "if(Array.isArray(q.world.cars)&&(mpRegion!==regionIndex||cc85WorldSeen!==stamp||cc85WorldLeader!==owLeader)){", 1),
    ("Coast City OneWorld 8.6 – 3D-Open-World-Spiel", "Coast City OneWorld 8.7 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('8.7 lobby patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 8.8 separate motion stream and adaptive snapshot buffer.
for _old, _new, _count in [
    ("setInterval(()=>onlineTick(performance.now()),85);", "setInterval(()=>onlineTick(performance.now()),200);", 1),
    ("now-onlineLast<80)return;onlineLast=now;owBusy=true;", "now-onlineLast<185)return;onlineLast=now;owBusy=true;", 1),
    ("if(p2pHost&&(now-mpLastCars>=260||!mpLastCars))", "if(p2pHost&&(now-mpLastCars>=350||!mpLastCars))", 1),
    ("else Object.assign(old,{tx:d.x,tz:d.z,ta:d.a,region:d.region,visible:d.visible,kind:d.kind,color:d.color,phase:d.phase,seen:now});", "else Object.assign(old,{...(d.netAt>=(old.cc88MotionAt||0)?{tx:d.x,tz:d.z,ta:d.a}:{}),region:d.region,visible:d.visible,kind:d.kind,color:d.color,phase:d.phase,seen:now});", 1),
    ("if(o.car&&!roomAt){const d=o.drive;draw(carModels[o.kind?1:0],o.x,Number(d?.airY)||0,o.z,o.a,o.color,unit,Number(d?.airPitch)||0,[0,0,0,0],[0,0,0,0],Number(d?.airRoll)||0);}", "if(o.car&&!roomAt){const d=o.cc88Ghost||o;draw(carModels[o.kind?1:0],d.x,d.airY||0,d.z,d.a,o.color,unit,d.airPitch||0,[0,0,0,0],[0,0,0,0],d.airRoll||0);}", 1),
    ("Coast City OneWorld 8.7 – 3D-Open-World-Spiel", "Coast City OneWorld 8.8 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 8.8: timestamped snapshots, independent lightweight motion channel. */\nlet cc88Busy=false,cc88Epoch=-1,cc88Send=0,cc88Clock=null,cc88Jitter=0,cc88Arrival=0;\nfunction cc88Sample(b,d,t,now){\n if(!b||b.source!==d.source)b={source:d.source,q:[],at:now,offset:now-t,delay:180,gap:70};\n const q=b.q,last=q[q.length-1];if(last&&t<=last.t)return b;\n if(last&&Math.hypot(d.x-last.x,d.z-last.z)>Math.max(28,(t-last.t)*.07)){q.length=0;b.offset=now-t;}\n if(last){const gap=Math.min(1000,Math.max(30,t-last.t));b.gap+=(gap-b.gap)*.18;}\n b.offset=Math.min(now-t,b.offset+Math.max(0,now-b.at)*.006);\n b.delay+=(clamp(b.gap*2.15+cc88Jitter*1.7,125,480)-b.delay)*.18;b.at=now;\n q.push({...d,t});while(q.length>40)q.shift();return b;\n}\nfunction cc88Pose(b,now){\n const q=b.q;if(!q.length)return null;\n const t=now-b.offset-b.delay;\n while(q.length>2&&q[1].t<=t)q.shift();\n let a=q[0],z=q[1];if(t<=a.t)return a;\n if(z&&t<=z.t){const k=clamp((t-a.t)/Math.max(1,z.t-a.t),0,1);return {x:mix(a.x,z.x,k),z:mix(a.z,z.z,k),a:cc85Angle(a.a,z.a,k),y:mix(a.y,z.y,k),pitch:cc85Angle(a.pitch,z.pitch,k),roll:cc85Angle(a.roll,z.roll,k),v:mix(a.v,z.v,k)};}\n let p=q[q.length-1],prev=q[q.length-2],dt=Math.min(.38,Math.max(0,(t-p.t)/1000));\n let vx=Math.sin(p.a)*p.v,vz=Math.cos(p.a)*p.v,vy=0,turnRate=0;\n if(prev&&p.t-prev.t>15){const s=(p.t-prev.t)/1000;vx=clamp((p.x-prev.x)/s,-65,65);vz=clamp((p.z-prev.z)/s,-65,65);vy=clamp((p.y-prev.y)/s,-35,35);turnRate=clamp(Math.atan2(Math.sin(p.a-prev.a),Math.cos(p.a-prev.a))/s,-3,3);}\n return {x:p.x+vx*dt,z:p.z+vz*dt,a:p.a+turnRate*dt,y:Math.max(0,p.y+vy*dt),pitch:p.pitch,roll:p.roll,v:now-b.at>700?0:p.v};\n}\nfunction cc88ApplyPose(c,b,now,dt){\n const p=cc88Pose(b,now);if(!p)return;\n const k=1-Math.exp(-dt*24),snap=Math.hypot(c.x-p.x,c.z-p.z)>35?1:k;\n c.x=mix(c.x,p.x,snap);c.z=mix(c.z,p.z,snap);c.a=cc85Angle(c.a,p.a,snap);\n c.airY=mix(c.airY||0,p.y,snap);c.airPitch=cc85Angle(c.airPitch||0,p.pitch,snap);c.airRoll=cc85Angle(c.airRoll||0,p.roll,snap);c.v=p.v;\n}\nfunction cc88Target(c,d,stamp,direct=false){\n if(!d||![d.x,d.z,d.a].every(Number.isFinite)||c===car&&!mpPassenger)return;\n const now=performance.now(),source=direct?'driver':'traffic',b=c.cc88;\n if(b&&b.source==='driver'&&!direct&&now-b.at<1100&&d.driver)return;\n const t=Number.isFinite(stamp)&&stamp>0?stamp*1000:now;\n const sample={x:d.x,z:d.z,a:d.a,v:Number(d.v)||0,y:clamp(Number(d.airY)||0,0,100),pitch:Number(d.airPitch)||0,roll:Number(d.airRoll)||0,source};\n if(!b||Math.hypot(c.x-d.x,c.z-d.z)>35){Object.assign(c,{x:sample.x,z:sample.z,a:sample.a,airY:sample.y,airPitch:sample.pitch,airRoll:sample.roll});}\n c.cc88=cc88Sample(b,sample,t,now);\n}\ncc85Target=cc88Target;\ncc85Smooth=function(now,dt){\n for(const c of cars){if(c===car&&!mpPassenger||c.mode!=='remote'){c.cc88=null;continue;}if(c.cc88)cc88ApplyPose(c,c.cc88,now,dt);}\n for(const o of onlinePeers.values())if(o.cc88Ghost?.cc88)cc88ApplyPose(o.cc88Ghost,o.cc88Ghost.cc88,now,dt);\n};\nfunction cc88DirectPeer(o,d,t){\n if(!mpValidCar(d)||o.region!==regionIndex||!o.visible||o.seat!=='driver')return;\n let c=cars.find(c=>c.mpId===d.id);\n if(c&&c===car&&!mpPassenger)return;\n if(!c){if(o.cc88Ghost?.mpId!==d.id)o.cc88Ghost={mpId:d.id,x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind,t:d.t,mode:'remote'};c=o.cc88Ghost;}\n c.mode='remote';cc88Target(c,d,t,true);\n}\ncc85Direct=function(list){for(const d of list){const o=onlinePeers.get(d.slot);if(o)cc88DirectPeer(o,d.drive,d.netAt);}};\nasync function cc88Motion(){\n if(!onlineSession?.token||!mpConnected())return;\n const epoch=onlineEpoch,now=performance.now();\n if(cc88Epoch!==epoch){cc88Epoch=epoch;cc88Busy=false;cc88Send=0;cc88Arrival=0;cc88Jitter=0;}\n if(cc88Busy||now-cc88Send<(owCount>=20?95:owCount>=10?75:50))return;\n cc88Busy=true;cc88Send=now;\n try{const s=mpStateExtras(onlineState());if(dot3D&&!mpJoinedWorld)s.visible=false;\n const q=await owAPI('motion',{token:onlineSession.token,state:s});if(epoch!==onlineEpoch)return;\n const at=performance.now(),rtt=at-now;if(cc88Arrival){const gap=at-cc88Arrival;cc88Jitter=.85*cc88Jitter+.15*Math.max(0,Math.min(250,gap-(owCount>=20?95:50)));}cc88Arrival=at;\n for(const d of q.players||[]){const o=onlinePeers.get(d.slot);if(!o||o.region!==d.region||o.room!==d.room||o.seat!==d.seat)continue;\n if(d.netAt>=(o.cc88MotionAt||0)){o.cc88MotionAt=d.netAt;o.tx=d.x;o.tz=d.z;o.ta=d.a;cc88DirectPeer(o,d.drive,d.netAt);}\n }\n }catch(e){if(epoch===onlineEpoch&&e.status===429)cc88Send=performance.now()+50;}finally{if(epoch===onlineEpoch)cc88Busy=false;}\n}\nsetInterval(cc88Motion,25);\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('8.8 motion patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 8.9 replicated destruction and low latency motion.
for _old, _new, _count in [
    ("o.x+=nx*.24;o.z+=nz*.24;updatePropCell(o);", "o.x+=nx*.24;o.z+=nz*.24;updatePropCell(o);cc89Prop(o);", 1),
    ("p.brokenAt=clock;p.fallA=test.a+(c.v<0?Math.PI:0);p.node.ccSignalDown=true;", "p.brokenAt=clock;p.fallA=test.a+(c.v<0?Math.PI:0);p.node.ccSignalDown=true;cc89Signal(p);", 1),
    ("c.bumpAt=clock;if(c===car){soundEvent('bump');", "c.bumpAt=clock;cc89CarHit(c,amount,zone);if(c===car){soundEvent('bump');", 1),
    ("o.moving=false;notice('Gegenstand aufgerichtet.');", "o.moving=false;o.cc801Knocked=false;cc89Prop(o);notice('Gegenstand aufgerichtet.');", 1),
    ("p.cc801Knocked=false;done('Aufgerichtet');", "p.cc801Knocked=false;cc89Prop(p);done('Aufgerichtet');", 1),
    ("delay:180,gap:70", "delay:65,gap:70", 1),
    ("clamp(b.gap*2.15+cc88Jitter*1.7,125,480)", "clamp(b.gap*.65+cc88Jitter*.65,35,135)", 1),
    ("const t=now-b.offset-b.delay;", "const t=now-b.offset-b.delay+(b.source==='driver'?45:0);", 1),
    ("const k=1-Math.exp(-dt*24),snap=", "const k=1-Math.exp(-dt*34),snap=", 1),
    ("owCount>=20?95:owCount>=10?75:50", "owCount>=20?75:owCount>=10?60:45", 1),
    ("const q=await owAPI('motion',{token:onlineSession.token,state:s});if(epoch!==onlineEpoch)return;", "const damage=cc89Send(),region=regionIndex;const q=await owAPI('motion',{token:onlineSession.token,state:s,damage,damageCursor:cc89Cursor});if(epoch!==onlineEpoch)return;cc89Receive(q,damage,region,epoch);", 1),
    ("c.mode='remote';cc88Target(c,d,t,true);", "c.mode='remote';if(t>=(c.cc89DamageAt||0)){c.cc89DamageAt=t;c.damage=clamp(d.damage||0,0,100);c.panelDamage=Array.isArray(d.panels)?d.panels.slice():[0,0,0,0];}cc88Target(c,d,t,true);", 1),
    ("Coast City OneWorld 8.8 – 3D-Open-World-Spiel", "Coast City OneWorld 8.9 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 8.9 shared damage, per-island authoritative object revisions. */\nlet cc89Epoch=-1,cc89Serial=0,cc89Region=-1,cc89Cursor=0,cc89Owned=new Map(),cc89Pending=[],cc89World=null;\nconst cc89Fields=['x','z','a','y','pitch','roll','vx','vy','vz','wx','wz','spin'];\nfunction cc89Ready(){\n if(cc89Epoch!==onlineEpoch||cc89Region!==regionIndex||cc89World!==regionWorld){cc89Epoch=onlineEpoch;cc89Region=regionIndex;cc89World=regionWorld;cc89Cursor=0;cc89Owned.clear();cc89Pending=[];}\n return !!onlineSession;\n}\nfunction cc89Prop(o){if(!cc89Ready()||o.fixed)return;let id='p'+regionWorld.streetProps.indexOf(o);if(id==='p-1')return;cc89Owned.set(id,{o,g:++cc89Serial,first:true,last:0});}\nfunction cc89Signal(p){if(!cc89Ready())return;cc89Pending.push({id:'s'+p.edge.id,g:++cc89Serial,claim:true,fallA:p.fallA});}\nfunction cc89CarHit(c,amount,zone){if(!cc89Ready()||c===car||!c.mpId)return;let o=[...onlinePeers.values()].find(o=>o.region===regionIndex&&o.seat==='driver'&&o.carId===c.mpId);if(o)cc89Pending.push({id:'c'+c.mpId+'-'+(++cc89Serial),g:cc89Serial,claim:true,target:o.slot,carId:c.mpId,amount,zone});else if(c.mode==='remote')cc89Pending.push({id:'c'+c.mpId+'-'+(++cc89Serial),g:cc89Serial,claim:true,target:owLeader,carId:c.mpId,amount,zone});}\nfunction cc89Send(){cc89Ready();const now=performance.now(),out=cc89Pending.slice(0,24);\n for(const [id,n] of cc89Owned){if(out.length>=48)break;if(!n.first&&now-n.last<120)continue;\n const d={id,g:n.g,claim:n.first,values:cc89Fields.map(k=>Number(n.o[k])||0),moving:!!n.o.moving,knocked:!!n.o.cc801Knocked};out.push(d);}\n return out;\n}\nfunction cc89Receive(q,sent,region,epoch){\n if(epoch!==onlineEpoch||region!==regionIndex||!cc89Ready())return;\n const now=performance.now();\n for(const d of sent){if(d.id[0]==='p'){const n=cc89Owned.get(d.id);if(n&&n.g===d.g){n.first=false;n.last=now;if(!d.moving&&!n.o.moving)cc89Owned.delete(d.id);}}else cc89Pending=cc89Pending.filter(v=>v.g!==d.g);}\n for(const d of q.damage||[]){cc89Cursor=Math.max(cc89Cursor,d.rev||0);\n if(d.id[0]==='p'){const o=regionWorld.streetProps[Number(d.id.slice(1))];if(!o||o.fixed)continue;const n=cc89Owned.get(d.id);\n if(d.owner===onlineSession.slot&&n?.g===d.g)continue;if(n?.first)continue;cc89Owned.delete(d.id);\n cc89Fields.forEach((k,i)=>o[k]=d.values[i]);o.moving=d.moving;o.cc801Knocked=d.knocked;updatePropCell(o);\n }else if(d.id[0]==='s'){const p=ccSignals().map.get(Number(d.id.slice(1)));if(!p)continue;if(p.brokenAt===null){p.brokenAt=clock-(d.age||0);p.fallA=d.fallA;p.node.ccSignalDown=true;if(p.node.owner){release(p.node.owner);p.node.owner=null;}}}\n else if(d.id[0]==='c'&&d.target===onlineSession.slot&&d.owner!==onlineSession.slot&&(d.age||0)<3){const c=cars.find(c=>c.mpId===d.carId);if(c&&(c===car&&!mpPassenger||p2pHost&&c.mode!=='remote')){c.damage=clamp((c.damage||0)+d.amount,0,100);c.panelDamage=c.panelDamage||[0,0,0,0];c.panelDamage[d.zone]=clamp(c.panelDamage[d.zone]+d.amount,0,100);c.bumpAt=clock;}}\n }\n cc89Cursor=Math.max(cc89Cursor,Number(q.damageCursor)||0);\n}\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('8.9 damage patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 9.0 four-seat multiplayer vehicles.
for _old, _new, _count in [
    ("mpApplyCars=function(list,region){if(p2pHost||region!==regionIndex||!Array.isArray(list))return;mpRegion=region;let old=new Map(cars.filter(c=>c.mpId).map(c=>[c.mpId,c])),next=[];for(let d of list.slice(0,160)){if(!mpValidCar(d))continue;let c=old.get(d.id)||makeCar(d.x,d.z,d.a);c.mpId=d.id;c.mpDriver=d.driver||0;if(!(c===car&&!mpPassenger&&c.mpDriver===onlineSession.slot)){Object.assign(c,{airY:d.airY||0,airPitch:d.airPitch||0,airRoll:d.airRoll||0,x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind?1:0,t:d.t,damage:d.damage||0,panelDamage:d.panels||[0,0,0,0],mode:'remote'});}next.push(c);}if(car&&!next.includes(car))mpDropSeat();cars=next;};", "mpApplyCars=function(list,region){if(p2pHost||region!==regionIndex||!Array.isArray(list))return;mpRegion=region;const old=new Map(cars.filter(c=>c.mpId).map(c=>[c.mpId,c])),next=[];for(const d of list.slice(0,160)){if(!mpValidCar(d))continue;let c=old.get(d.id)||makeCar(d.x,d.z,d.a);c.mpId=d.id;c.mpDriver=Number(d.driver)||0;if(!(c===car&&!mpPassenger)){cc85Target(c,d,cc85WorldAt);Object.assign(c,{kind:d.kind?1:0,t:d.t,mode:'remote'});if(!(c.cc88?.source==='driver'&&performance.now()-c.cc88.at<1100)){c.damage=d.damage||0;c.panelDamage=d.panels||[0,0,0,0];}}next.push(c);}if(car&&!next.includes(car)){if(car.mpId&&(!mpPassenger||cc90Driver(car.mpId)))next.push(car);else mpDropSeat();}cars=next;};", 1),
    ("mpSeatAction=function(){if(car&&(car.airborne||car.loop||(car.airY||0)>.5)){notice('Erst landen');return true;}if(!mpConnected()||roomAt||outdoor||race||mpDead||!active())return false;if(car){if(Math.abs(car.v)>2){notice('Erst anhalten');return true;}if(mpPassenger){mpDropSeat();return true;}if([...onlinePeers.values()].some(o=>o.seat==='passenger'&&o.carId===car.mpId&&mpSame(o))){notice('Beifahrer zuerst aussteigen lassen');return true;}if(!p2pHost){mpSend({type:'release',id:car.mpId});mpDropSeat();return true;}return false;}if(!p2pHost&&mpRegion!==regionIndex)return true;let c=cars.filter(c=>D(c,player)<5).sort((a,b)=>D(a,player)-D(b,player))[0];if(!c)return false;let id=p2pHost?mpId(c):c.mpId,driver=p2pHost?owDrivers.get(id)?.slot:c.mpDriver;if(driver&&driver!==onlineSession.slot){if(Math.abs(c.v)>3){notice('Warte, bis das Auto anhält');return true;}if([...onlinePeers.values()].some(o=>o.seat==='passenger'&&o.carId===id)){notice('Beifahrersitz besetzt');return true;}mpBoard(c,true);return true;}if(!p2pHost){if(mpPending&&performance.now()-mpPending.at<3000)return true;if(Math.abs(c.v)>3.2){notice('Warte, bis das Auto anhält');return true;}mpPending={id,at:performance.now()};mpSend({type:'claim',id});notice('Fahrersitz wird reserviert …');return true;}return false;};", "mpSeatAction=function(){if(!mpConnected()||roomAt||outdoor||race||mpDead||!active())return false;if(car){if(car.airborne||car.loop||(car.airY||0)>.5){notice('Erst landen');return true;}if(Math.abs(car.v)>2){notice('Erst anhalten');return true;}if(mpPassenger){mpDropSeat();return true;}if(cc90Occupants(mpId(car)).length){notice('Lass deine Mitfahrer zuerst aussteigen');return true;}if(!p2pHost){mpSend({type:'release',id:car.mpId});mpDropSeat();return true;}return false;}if(cc90Busy)return true;if(!p2pHost&&mpRegion!==regionIndex)return true;let c=cars.filter(c=>D(c,player)<5).sort((a,b)=>D(a,player)-D(b,player))[0];if(!c)return false;const id=p2pHost?mpId(c):c.mpId,driver=cc90Driver(id);if(driver&&driver.slot!==onlineSession.slot){cc90Request(c);return true;}if((p2pHost?owDrivers.has(id):c.mpDriver)&&!driver){notice('Fahrersitz wird synchronisiert');return true;}if(!p2pHost){if(mpPending&&performance.now()-mpPending.at<3000)return true;if(Math.abs(c.v)>3.2){notice('Warte, bis das Auto anhält');return true;}mpPending={id,at:performance.now()};mpSend({type:'claim',id});notice('Fahrersitz wird reserviert …');return true;}return false;};", 1),
    ("seat:car?(mpPassenger?'passenger':'driver'):'foot',carId:", "seat:car?(mpPassenger?'passenger':'driver'):'foot',seatIndex:car?(mpPassenger?cc90Seat:0):-1,carId:", 1),
    ("s.carId=typeof d.carId==='string'", "s.seatIndex=Number.isInteger(d.seatIndex)?clamp(d.seatIndex,-1,3):-1;s.carId=typeof d.carId==='string'", 1),
    ("room:d.room,seat:d.seat,carId:d.carId,", "room:d.room,seat:d.seat,seatIndex:d.seatIndex,carId:d.carId,", 1),
    ("if([...onlinePeers.values()].some(q=>q.seat==='passenger'&&q.carId===o.carId)){dotStatus='Beifahrersitz besetzt.';return;}mpBoard(c,true);", "cc90Request(c);", 1),
    ("let pos=car?carLightPoint(car,mpPassenger?.38:-.38,.36):p;let eye=[pos.x,car?1.32:1.66+jump,pos.z]", "let pos=car?cc90Position(car,mpPassenger?cc90Seat:0):p;let eye=[pos.x,car?1.32+(car.airY||0):1.66+jump,pos.z]", 1),
    ("(mpPassenger?'BEIFAHRER':car.v<-.2?'RÜCKWÄRTS':'KM/H');", "(onlineSession?cc90Label():car.v<-.2?'RÜCKWÄRTS':'KM/H');", 1),
    ("if(c){draw(marker,c.x,1.8+(c.airY||0),c.z,0,[.1,1,1],[.3,.3,.3]);return;}", "if(c){if(o.seat==='driver'){const n=1+cc90Occupants(o.carId).length+(mpPassenger&&car===c?1:0);draw(marker,c.x,1.8+(c.airY||0),c.z,0,[.1,1,1],[.27+.045*n,.27,.27]);}return;}", 1),
    ("if(o.car&&!roomAt){const d=o.cc88Ghost||o;", "if(o.car&&!roomAt&&o.seat==='driver'){const d=o.cc88Ghost||o;", 1),
    ("last=now;try{cc85Smooth(now,dt);", "last=now;try{cc85Smooth(now,dt);cc90Tick(now);", 1),
    ("Coast City OneWorld 8.9 – 3D-Open-World-Spiel", "Coast City OneWorld 9.0 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.0 four seats, reservations validated by the lobby server. */\nlet cc90Seat=0,cc90Busy=false,cc90DriverSeen=0,cc90RequestSeq=0;\nconst cc90Names=['FAHRER','VORNE RECHTS','HINTEN LINKS','HINTEN RECHTS'];\nfunction cc90Driver(id){return [...onlinePeers.values()].find(o=>o.visible&&!o.dead&&o.region===regionIndex&&o.seat==='driver'&&o.carId===id);}\nfunction cc90Occupants(id){return [...onlinePeers.values()].filter(o=>o.visible&&!o.dead&&o.region===regionIndex&&o.seat==='passenger'&&o.carId===id);}\nfunction cc90Position(c,seat){return carLightPoint(c,seat===0||seat===2?-.40:.40,seat<=1?.36:-.69);}\nasync function cc90Request(c){\n if(cc90Busy||car||!onlineSession||!c?.mpId)return;\n if(Math.abs(c.v)>3||(c.airY||0)>.5){notice('Warte, bis das Auto steht');return;}\n const epoch=onlineEpoch,session=onlineSession,id=c.mpId,region=regionIndex,seq=++cc90RequestSeq;cc90Busy=true;\n try{const r=await owAPI('seat',{token:session.token,carId:id,region,op:'board'});\n if(epoch!==onlineEpoch||seq!==cc90RequestSeq)return;\n if(region!==regionIndex||!active()||car||roomAt||D(c,player)>8||Math.abs(c.v)>4){owAPI('seat',{token:session.token,op:'leave',carId:id,region}).catch(()=>{});return;}\n const seat=Number(r.seatIndex);if(seat<1||seat>3||!mpBoard(c,true)){owAPI('seat',{token:session.token,op:'leave',carId:id,region}).catch(()=>{});return;}\n cc90Seat=seat;cc90DriverSeen=performance.now();notice('EINGESTIEGEN · '+cc90Names[seat]+' · 4 Sitzplätze');\n }catch(e){if(epoch===onlineEpoch)notice(e.message||'Sitzplatz nicht verfügbar');}finally{if(seq===cc90RequestSeq)cc90Busy=false;}\n}\nconst cc90Drop=mpDropSeat;\nmpDropSeat=function(){const c=car,seat=cc90Seat,was=mpPassenger,session=onlineSession,region=regionIndex;cc90Seat=0;cc90Busy=false;cc90RequestSeq++;\n cc90Drop();if(was&&c&&session){const p=carLightPoint(c,seat===2?-2.1:2.1,seat>1?-.7:.35);if(clearWalk(p.x,p.z)){player.x=p.x;player.z=p.z;}owAPI('seat',{token:session.token,op:'leave',carId:c.mpId,region}).catch(()=>{});}\n};\nfunction cc90Tick(now){\n if(!car||!mpPassenger||!onlineSession)return;\n if(cc90Driver(car.mpId)){cc90DriverSeen=now;return;}\n if(now-cc90DriverSeen>2200){mpDropSeat();notice('Fahrer nicht mehr verbunden');}\n}\nfunction cc90Label(){if(!car||!onlineSession)return '';const id=mpId(car),n=1+cc90Occupants(id).length+(mpPassenger?1:0);return Math.min(4,n)+'/4 · '+cc90Names[mpPassenger?cc90Seat:0];}\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.0 seats patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 9.1 shared pedestrians and expanded stunt park.
for _old, _new, _count in [
    ("if(p.hp<=0)return false;p.hp=Math.max(0,p.hp-amount);", "if(p.hp<=0)return false;cc91Hit(p,amount);p.hp=Math.max(0,p.hp-amount);", 1),
    ("function ccShotPanic(){if(roomAt)return;", "function ccShotPanic(){if(roomAt)return;cc91Shot();", 1),
    ("if(!roomAt&&!race){ccScanDanger(dt);traffic(dt);streetSocial(dt);for(let p of people){", "if(!roomAt&&!race){traffic(dt);if(cc91Sim()){ccScanDanger(dt);streetSocial(dt);for(let p of people){", 1),
    ("}}pedestrianMotion(dt,before);pursuit(dt);", "}}}if(cc91Sim())pedestrianMotion(dt,before);pursuit(dt);", 1),
    ("if(D(p,actor())>130)continue;", "if(!cc91Near(p,130))continue;", 1),
    ("function fallTilt(p){if(p.dead)", "function fallTilt(p){if(p.cc91Remote)return p.cc91Tilt||0;if(p.dead)", 1),
    ("const damage=cc89Send(),region=regionIndex;const q=await owAPI('motion',{token:onlineSession.token,state:s,damage,damageCursor:cc89Cursor});if(epoch!==onlineEpoch)return;cc89Receive(q,damage,region,epoch);", "const damage=cc89Send(),region=regionIndex,npcRows=cc91Pack(now),npcEvents=cc91Events.slice(0,32);const q=await owAPI('motion',{token:onlineSession.token,state:s,damage,damageCursor:cc89Cursor,npcRows,npcEvents,npcKnown:cc91Known,npcShotAt:cc91ShotAt});if(epoch!==onlineEpoch)return;cc89Receive(q,damage,region,epoch);cc91Receive(q,region,epoch,npcEvents);", 1),
    ("cc85Smooth(now,dt);cc90Tick(now);", "cc85Smooth(now,dt);cc90Tick(now);cc91Tick(dt);", 1),
    ("x>-520&&x<=-365&&z>-76&&z<132", "x>-520&&x<=-365&&z>-155&&z<215", 1),
    ("zone(-520,-76,-360,132,'#665b48')", "zone(-520,-155,-360,215,'#665b48')", 1),
    ("b.floor(-520,-76,-360,132,.009,asphalt,1);", "b.floor(-520,-155,-360,215,.009,asphalt,1);", 1),
    ("b.floor(-520,-76,-360,-73,.025,yellow);b.floor(-520,129,-360,132,.025,yellow);b.floor(-520,-76,-517,132,.025,yellow);", "b.floor(-520,-155,-360,-152,.025,yellow);b.floor(-520,212,-360,215,.025,yellow);b.floor(-520,-155,-517,215,.025,yellow);", 1),
    ("const cc84Ramps=[{x:-400,z:-50,len:25,h:7,w:13},{x:-500,z:-50,len:31,h:11,w:13},{x:-400,z:64,len:23,h:5,w:13}];", "const cc84Ramps=[{x:-400,z:-50,len:25,h:7,w:13},{x:-500,z:-50,len:31,h:11,w:13},{x:-400,z:64,len:23,h:5,w:13},{x:-470,z:-139,len:32,h:9,w:14},{x:-410,z:-139,len:38,h:14,w:15},{x:-505,z:139,len:30,h:10,w:13}];", 1),
    ("function cc84DrawPark(){if(regionIndex===0)draw(cc84ParkMesh());}", "function cc84DrawPark(){if(regionIndex===0){draw(cc84ParkMesh());draw(cc91Park());}}", 1),
    ("if(c.loop){const L=cc84Loop,q=c.loop;q.v=Math.max(9,q.v-1.0*dt);q.t+=q.v/L.r*dt;if(q.t>=TAU){c.loop=null;c.airY=0;c.airPitch=0;c.airRoll=0;c.x=L.x;c.z=L.z+2.6;c.v=q.v;c.a=0;c.cc77Heading=0;c.loopUntil=clock+2;if(c===car){cash+=150;notice('LOOPING GESCHAFFT · +$150');}return true;}c.x=L.x;c.z=L.z+L.r*Math.sin(q.t);c.airY=L.r*(1-Math.cos(q.t));c.airPitch=-q.t;c.a=0;c.v=q.v;return true;}", "if(c.loop){const q=c.loop,L=q.L||cc84Loop,dir=q.dir||1;const v=Math.max(10,Math.sqrt(Math.max(100,q.entry*q.entry-2*9.81*L.r*(1-Math.cos(q.t)))));q.t+=v/L.r*dt;if(q.t>=TAU){c.loop=null;c.airY=c.airPitch=c.airRoll=0;c.x=L.x;c.z=L.z+dir*4.2;c.v=q.entry*.9;c.a=dir>0?0:PI;c.cc77Heading=c.a;c.loopUntil=clock+2;if(c===car){cash+=150;notice('LOOPING GESCHAFFT · +$150');}return true;}c.x=L.x;c.z=L.z+dir*L.r*Math.sin(q.t);c.airY=L.r*(1-Math.cos(q.t));c.airPitch=-q.t;c.a=dir>0?0:PI;c.v=v;return true;}", 1),
    ("const forward=Math.cos(c.a)*c.v,L=cc84Loop;", "const forward=Math.cos(c.a)*c.v;", 1),
    ("if(clock>(c.loopUntil||0)&&Math.abs(c.x-L.x)<L.w/2-1&&forward>13&&oldZ<L.z&&c.z>=L.z&&Math.abs(Math.sin(c.a))<.32){c.loop={t:0,v:Math.max(14,Math.abs(c.v))};c.x=L.x;c.z=L.z;c.airY=0;c.airPitch=0;return;}", "for(const L of cc91Loops){const dir=Math.sign(forward);if(clock>(c.loopUntil||0)&&c.v>4.5&&Math.abs(c.x-L.x)<L.w/2-1&&Math.abs(Math.sin(c.a))<.60&&dir*(oldZ-L.z)<.25&&dir*(c.z-L.z)>=0){c.loop={L,dir,t:0,entry:Math.max(Math.abs(c.v),Math.sqrt(4*9.81*L.r+121))};c.x=L.x;c.z=L.z;c.airY=0;c.airPitch=0;c.a=dir>0?0:PI;c.cc77Heading=c.a;if(c===car)notice('LOOPING · AUTO BOOST');return;}}", 1),
    ("Coast City OneWorld 9.0 – 3D-Open-World-Spiel", "Coast City OneWorld 9.1 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.1 shared island pedestrian simulation */\nlet cc91Epoch=-1,cc91Region=-1,cc91Ref=null,cc91Known=-1,cc91HostReady=false,cc91Last=0,cc91Serial=0,cc91Events=[],cc91ShotAt=0;\nfunction cc91Ready(){if(cc91Epoch!==onlineEpoch||cc91Region!==regionIndex||cc91Ref!==regionWorld){cc91Epoch=onlineEpoch;cc91Region=regionIndex;cc91Ref=regionWorld;cc91Known=-1;cc91HostReady=false;cc91Last=0;cc91Events=[];cc91ShotAt=0;}return !!onlineSession;}\nfunction cc91Id(p){return p.cc91Id||(p.cc91Id=onlineSession.slot+'-'+(++cc91Serial));}\nfunction cc91Hit(p,amount){if(!cc91Ready()||p2pHost||!people.includes(p)||!p.cc91Id)return;cc91Events.push([++cc91Serial,'hit',p.cc91Id,amount]);}\nfunction cc91Shot(){if(!cc91Ready()||roomAt)return;cc91Events.push([++cc91Serial,'shot',player.x,player.z]);}\nfunction cc91Near(p,r){return D(p,actor())<=r||mpConnected()&&[...onlinePeers.values()].some(o=>o.region===regionIndex&&o.visible&&!o.room&&D(p,o)<r);}\nfunction cc91Sim(){return !mpConnected()||p2pHost;}\nfunction cc91Pack(now){if(!cc91Ready()||!p2pHost||!cc91HostReady||now-cc91Last<145||race)return null;cc91Last=now;let round=v=>Math.round((Number(v)||0)*100)/100;return people.slice(0,140).map(p=>{const i=personProfile(p);return [cc91Id(p),round(p.x),round(p.z),round(p.a),p.kind||0,round(p.hp),i.look,round(i.phase||0),round(i.walk||0),round(fallTilt(p)),round(p.motion?.y||0),p.e?.id??0,round(p.s||0),p.dir||1,round(p.fallHeading??p.a),p.dead?1:0];});}\nfunction cc91SetHealth(p,h){if(h>=p.hp)return;p.hp=h;if(h<=0){p.dead=true;p.fightUntil=p.fleeUntil=0;if(p.chatMate)endPair(p);knockdown(p,1e9);}else knockdown(p,1.2);}\nfunction cc91Receive(q,region,epoch,sent){\n if(epoch!==onlineEpoch||region!==regionIndex||!cc91Ready())return;\n const ids=new Set(sent.map(e=>e[0]));cc91Events=cc91Events.filter(e=>!ids.has(e[0]));\n if(Array.isArray(q.npcShots))for(const e of q.npcShots){if(e[0]<=cc91ShotAt)continue;cc91ShotAt=e[0];if(e[1]===onlineSession.slot)continue;if(!roomAt&&D(actor(),{x:e[2],z:e[3]})<65&&typeof ccPeaceTakePhoto==='undefined')soundEvent('shot');if(p2pHost)for(const p of people)if(p.hp>0&&D(p,{x:e[2],z:e[3]})<35)ccPanic(p,{x:e[2],z:e[3]},'shot',.1);}\n if(!Array.isArray(q.npcRows)){if(p2pHost&&!cc91HostReady)cc91HostReady=true;return;}\n const old=new Map(people.filter(p=>p.cc91Id).map(p=>[p.cc91Id,p])),next=[];\n for(const d of q.npcRows){const [id,x,z,a,kind,hp,look,phase,walk,tilt,y,e,s,dir,heading,dead]=d;\n let p=old.get(id);if(p2pHost&&cc91HostReady){if(p)cc91SetHealth(p,hp);continue;}\n if(!p){p={cc91Id:id,x,z,a,kind,hp,maxHP:NPC_HP,e:edges[e]||edges[0],s,dir,stun:0,phase:0,civilian:true};}\n const i=personProfile(p);i.look=clamp(look,0,civilianOutfits.length-1);p.hp=hp;p.dead=!!dead||hp<=0;p.e=edges[e]||edges[0];p.s=s;p.dir=dir;\n if(p2pHost){Object.assign(p,{x,z,a,fallHeading:heading});i.phase=phase;i.walk=walk;p.cc91Target=null;p.cc91Remote=false;if(p.dead){p.stun=p.stunMax=1e9;p.motion={age:1,y:0,vx:0,vz:0,vy:0,spin:0,fixed:false,seed:0,roll:0};}}\n else{p.cc91Remote=true;p.cc91Target={x,z,a,phase,walk,tilt:p.dead&&Math.abs(tilt)<.1?1.48:tilt,y,heading};if(p.cc91Tilt===undefined)p.cc91Tilt=0;}\n next.push(p);\n }\n if(!p2pHost||!cc91HostReady){if(!p2pHost||q.npcRows.length)people=next;cc91HostReady=p2pHost;}\n cc91Known=Number(q.npcRev)||0;\n}\nfunction cc91Tick(dt){if(!mpConnected()||p2pHost)return;let k=1-Math.exp(-dt*15);for(const p of people){const t=p.cc91Target;if(!t)continue;p.x=mix(p.x,t.x,k);p.z=mix(p.z,t.z,k);p.a=cc85Angle(p.a,t.a,k);const i=personProfile(p);i.phase=cc85Angle(i.phase||0,t.phase,k);i.walk=mix(i.walk||0,t.walk,k);p.cc91Tilt=mix(p.cc91Tilt||0,t.tilt,k);p.fallHeading=cc85Angle(p.fallHeading??p.a,t.heading,k);if(t.y>.01){p.motion=p.motion||{age:1,seed:0,roll:0};p.motion.y=t.y;}else p.motion=null;}}\n/* 9.1 stunt expansion and direction-aware loop track */\nconst cc91Loops=[cc84Loop,{x:-485,z:65,r:10,w:13},{x:-414,z:125,r:12,w:13}];\nlet cc91ParkExtra=null;\nfunction cc91LoopMesh(b,L){const steel=[.39,.45,.48],yellow=[1,.72,.10];for(let i=0;i<80;i++){let a=i*TAU/80,t=(i+1)*TAU/80,Y=q=>L.r*(1-Math.cos(q))+.05,Z=q=>L.z+L.r*Math.sin(q),l=L.x-L.w/2,u=L.x+L.w/2;b.quad([l,Y(a),Z(a)],[l,Y(t),Z(t)],[u,Y(t),Z(t)],[u,Y(a),Z(a)],steel,1);for(const x of [l,u])b.quad([x,Y(a),Z(a)],[x,Y(t),Z(t)],[x,Y(t)+.24,Z(t)],[x,Y(a)+.24,Z(a)],yellow);}for(const side of [-1,1]){b.box(L.x+side*(L.w/2+.5),0,L.z,.5,L.r*1.5,.5,[.75,.22,.12]);b.floor(L.x-L.w/2,L.z+side*2-15,L.x+L.w/2,L.z+side*2+15,.035,[.28,.30,.32],32);}}\nfunction cc91Park(){if(cc91ParkExtra)return cc91ParkExtra;const b=new Mesh(),yellow=[1,.73,.11];for(const L of cc91Loops.slice(1))cc91LoopMesh(b,L);for(const L of cc91Loops)for(const side of [-1,1])for(let n=0;n<4;n++){let z=L.z+side*(15+n*6);b.floor(L.x-1,z-1,L.x+1,z+1,.045,yellow);}for(let n=0;n<8;n++){let x=-451+Math.sin(n*Math.PI/2)*5,z=140+n*8;b.disk(x,z,.052,1.6,[.94,.44,.10],1);b.box(x,0,z,.3,.75,.3,yellow);}for(let x=-510;x<-365;x+=8){b.floor(x,-151,x+4,-150.7,.035,yellow);b.floor(x,210,x+4,210.3,.035,yellow);}for(let z=-145;z<210;z+=12){b.box(-517,0,z,.45,.8,.45,[.92,.55,.12]);}return cc91ParkExtra=b.upload();}\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.1 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 9.2 start every new page session in HIGH graphics; do not restore old graphics from saves.
for _old, _new, _count in [
    ("id=\"quality\">GRAFIK: AUTO", "id=\"quality\">GRAFIK: HIGH", 1),
    ("scale=.85,quality=0,fps=60", "scale=1,quality=2,fps=60", 1),
    ("quality=clamp(d.quality||0,0,2);scale=[.85,.55,1][quality];", "scale=[.85,.55,1][quality];", 1),
    ("Coast City OneWorld 9.1 – 3D-Open-World-Spiel", "Coast City OneWorld 9.2 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.2 graphics patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 9.3 countryside expansion and arcade vehicle destruction.
for _old, _new, _count in [
    ("const MAPSPAN=1000, MAPCENTER=-125;", "const MAPSPAN=1500, MAPCENTER=-125;", 1),
    ("road(hills[4],south[0],12);", "road(hills[4],south[0],12);if(region===0){for(const [base,sign] of [[north2,-1],[south2,1]]){const row=[addNode(-310,sign*470),addNode(-125,sign*450),addNode(65,sign*475),addNode(145,sign*445)],far=[addNode(-280,sign*622),addNode(-105,sign*605),addNode(115,sign*625)];for(let i=0;i<4;i++){road(base[[0,1,3,4][i]],row[i],i%2?18:-21);if(i)road(row[i-1],row[i],i%2?14:-22);}road(row[0],far[0],-21);road(row[1],far[1],25);road(row[3],far[2],-15);road(far[0],far[1],25);road(far[1],far[2],-28);}}", 1),
    ("m.floor(-370,-370,177,370,0,", "m.floor(-370,region===0?-675:-370,177,region===0?675:370,0,", 1),
    ("m.floor(177,-370,195,370,0,[.83,.75,.58],33.1);m.floor(195,-550,550,550,-.02,[.11,.44,.55],7);", "m.floor(177,region===0?-675:-370,195,region===0?675:370,0,[.83,.75,.58],33.1);m.floor(-850,-900,850,900,-.12,[.11,.44,.55],7);", 1),
    ("Math.hypot(X,Z)<85?rnd(9,27):rnd(4,8)", "Math.hypot(X,Z)<115?rnd(15,48):rnd(4,8)", 1),
    ("const cityShadows=shadeMesh.upload();return {", "cc93County(region,chunks,blocks,roadDist);const cityShadows=shadeMesh.upload();return {", 1),
    ("zone(-370,-370,195,370,'#53684f');", "zone(-370,regionIndex===0?-675:-370,195,regionIndex===0?675:370,'#53684f');if(regionIndex===0){zone(-370,-675,177,-370,'#697d45');zone(-370,370,177,675,'#687849');if(!mini){for(const [label,z] of [['NORTH COUNTY',-550],['SOUTH COUNTY',545]]){let q=project(-210,z);ctx.fillStyle='#fff0cd';ctx.font='bold 11px Arial';ctx.fillText(label,q[0],q[1]);}}}", 1),
    ("zone(177,-370,195,370,'#c7ac75');", "zone(177,regionIndex===0?-675:-370,195,regionIndex===0?675:370,'#c7ac75');", 1),
    ("-360,360)};routeKey='';", "regionIndex===0?-670:-360,regionIndex===0?670:360)};routeKey='';", 2),
    ("function realDistrict(x,z){if(z< -235", "function realDistrict(x,z){if(Math.abs(z)>375)return 'county';if(z< -235", 1),
    ("downtown:'DOWNTOWN',residential:'WOHNVIERTEL'", "downtown:'DOWNTOWN',county:'COAST COUNTY · LAND',residential:'WOHNVIERTEL'", 1),
    ("if(speed<3||clock-(c.lastCrash??-10)<.40)return;c.lastCrash=clock;let zone=contactZone(c,other),amount=speed*1.65;", "if(speed<5||clock-(c.lastCrash??-10)<.65||c.cc93Wreck)return;c.lastCrash=clock;let zone=contactZone(c,other),amount=Math.min(34,.30*(speed-5)+.024*(speed-5)*(speed-5));", 1),
    ("!(cc84ParkBounds(x,z)||(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))))", "!cc93Land(x,z)", 1),
    ("(cc84ParkBounds(x,z)||(x>-369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154))&&Math.abs(z)<369))&&!blocks", "cc93Land(x,z)&&!blocks", 1),
    ("if(!cc84AirStep(car,dt)){", "if(!cc93WreckStep(car,dt)&&!cc84AirStep(car,dt)){", 1),
    ("z=car.z+dz/count;if(!clearCar(car,x,z,a,true))", "z=car.z+dz/count;if(cc93WaterStep(car,x,z,a))break;if(!clearCar(car,x,z,a,true))", 1),
    ("const bounds=cc84ParkBounds(x,z)||(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154)));", "const bounds=cc93Land(x,z)||(c===car&&!race&&Math.abs(x)<800&&Math.abs(z)<850);", 1),
    ("draw(model,o.x,o.airY||0,o.z,o.a,o.t,unit,", "draw(model,o.x,(o.airY||0)-(o.cc93Wet?.22:0),o.z,o.a,o.cc93Wreck===2?[.16,.16,.16]:o.t,unit,", 1),
    ("}extraDrawCar(o);if(d>75", "}extraDrawCar(o);cc93Smoke(o);if(d>75", 1),
    ("function drawFX(){groundMarks=", "function drawFX(){cc93DrawFX();groundMarks=", 1),
    ("let c=cars.filter(c=>D(c,player)<5).sort", "let c=cars.filter(c=>!c.cc93Wreck&&D(c,player)<5).sort", 3),
    ("if(car){if(car.airborne||car.loop||(car.airY||0)>.5){", "if(car){if(car.cc93Wreck){notice('Fahrzeug nicht mehr fahrbereit');return true;}if(car.airborne||car.loop||(car.airY||0)>.5){", 2),
    ("cc91Tick(dt);dotUpdate(now);", "cc91Tick(dt);cc93Tick(now,dt);dotUpdate(now);", 1),
    ("else if(active()){acc=Math.min(.1,acc+dt);", "else if(active()&&!mpDead){acc=Math.min(.1,acc+dt);", 1),
    ("const names=['UNBEWAFFNET','PISTOLE','MP','KARABINER'];", "const names=['UNBEWAFFNET','PISTOLE','MP','KARABINER','GRANATE'];", 1),
    ("i*TAU/4;b.textContent=n;", "i*TAU/names.length;b.textContent=n;", 1),
    ("weapon=(weapon+d+4)%4;openWheel()", "weapon=(weapon+d+5)%5;openWheel()", 1),
    ("s.weapon=clamp(Number(d.weapon)||0,0,3)", "s.weapon=clamp(Number(d.weapon)||0,0,4)", 1),
    ("else if(d.id[0]==='s'){const p=ccSignals()", "else if(d.id[0]==='e'){cc93RemoteRow(d);}else if(d.id[0]==='g'){if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined')cc93Blast(d.x,d.z,.75);}else if(d.id[0]==='s'){const p=ccSignals()", 1),
    ("c.damage=d.damage||0;c.panelDamage=d.panels||[0,0,0,0];}}next.push(c);", "c.damage=d.damage||0;c.panelDamage=d.panels||[0,0,0,0];}cc93ApplyCar(c);}next.push(c);", 1),
    ("cc88Target(c,d,t,true);", "cc88Target(c,d,t,true);cc93ApplyCar(c);", 1),
    ("Coast City OneWorld 9.2 – 3D-Open-World-Spiel", "Coast City OneWorld 9.3 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.3 Coast County: expanded land, arcade vehicle destruction and throwable effect. */\nfunction cc93Land(x,z){const limit=regionIndex===0?675:370;return cc84ParkBounds(x,z)||(x>=-370&&x<=195&&Math.abs(z)<=limit)||(x>=177&&x<=272&&Math.abs(z-airfield.z)<=155);}\nfunction cc93County(region,chunks,blocks,roadDist){\n if(region!==0)return;\n const palette=[[.42,.49,.25],[.52,.52,.29],[.33,.43,.24],[.57,.48,.29]];\n for(const sign of [-1,1])for(let x=-354;x<177;x+=82)for(let k=0;k<4;k++){\n  const z=sign*(403+k*72),b=new Mesh(),color=palette[(Math.floor((x+354)/82)+k)%palette.length];\n  const rand=(n)=>{let v=Math.sin(x*12.9898+z*78.233+n*37.719)*43758.5453;return v-Math.floor(v);};\n  if(roadDist(x,z)>15){const w=18+rand(1)*11,d=18+rand(2)*10;b.floor(Math.max(-370,x-w),z-d,Math.min(177,x+w),z+d,.012,color,1);\n   if(k%2===0)for(let j=-w+2;j<w;j+=4)if(x+j>-369&&x+j<176)b.floor(x+j,z-d+1,x+j+.55,z+d-1,.018,[.38,.33,.20],1);\n  }\n  for(let n=0;n<8;n++){const X=x+(rand(n*3+9)-.5)*66,Z=z+(rand(n*3+10)-.5)*63;if(X< -365||X>173||Math.abs(Z)>669||Math.abs(Z)<375||roadDist(X,Z)<4.2)continue;\n   if(k%2||rand(n*3+11)>.65){const hh=3+rand(n+30)*3;b.box(X,0,Z,.34,hh,.34,[.36,.27,.15]);b.ell(X,hh,Z,1.8,1.7,1.8,[.22,.39,.17],7,5);blocks.push({x:X,z:Z,w:.38,d:.38,h:hh});}\n  }\n  if(k===1&&Math.floor((x+354)/82)%3===1&&roadDist(x,z)>22){b.box(x,0,z,12,4,9,[.64,.52,.38]);b.box(x,4,z,13,.4,10,[.42,.20,.13]);b.box(x,0,z+4.6,3,2.7,.12,[.24,.20,.17]);blocks.push({x,z,w:12,d:9,h:4.4});}\n  if(b.v.length)chunks.push({x,z,m:b.upload()});\n }\n}\nvar cc93Fx=[],cc93Throws=[],cc93Mesh=null,cc93ShakeUntil=0,cc93ShakeStart=0,cc93FxRegion=-1,cc93FxEpoch=-1,cc93Wrecks=new Map();\nfunction cc93Context(){if(cc93FxRegion!==regionIndex||cc93FxEpoch!==onlineEpoch){cc93FxRegion=regionIndex;cc93FxEpoch=onlineEpoch;cc93Fx=[];cc93Throws=[];cc93Wrecks.clear();}}\nfunction cc93Haptic(){try{navigator.vibrate?.([90,45,130]);}catch(_){}}\nfunction cc93Blast(x,z,power=1){cc93Context();cc93Fx.push({x,z,t:performance.now(),power});if(cc93Fx.length>35)cc93Fx.shift();if(!roomAt&&D(actor(),{x,z})<42){soundEvent('bump');try{tone(58,.40,.22,'sine',24);}catch(_){}if(D(actor(),{x,z})<20){cc93ShakeStart=performance.now();cc93ShakeUntil=cc93ShakeStart+650;cc93Haptic();}}}\nfunction cc93Publish(c,phase){if(!onlineSession||!cc89Ready())return;const id=mpId(c);cc89Pending.push({id:'e'+id,g:++cc89Serial,claim:true,phase,carId:id,x:c.x,z:c.z,a:c.a,wet:!!c.cc93Wet});}\nfunction cc93Start(c,wet=false){if(!c||c.cc93Wreck)return;c.cc93Wreck=1;c.cc93Wet=wet;c.cc93WreckAt=performance.now();c.cc93Local=true;c.damage=100;c.airborne=false;c.loop=null;c.airY=0;c.v=0;if(c!==car){release(c);c.mode='park';}if(c===car){resetInput();notice(wet?'WASSERSCHADEN · MOTOR RAUCHT':'MOTORSCHADEN · AUTO RAUCHT');}cc93Publish(c,1);}\nfunction cc93Finish(c){if(c.cc93Wreck===2)return;c.cc93Wreck=2;c.cc93WreckAt=performance.now();c.v=0;c.damage=100;c.panelDamage=[100,100,100,100];release(c);if(c!==car)c.mode='park';cc93Blast(c.x,c.z);cc93Publish(c,2);if(c===car&&!mpPassenger){mpDown();c.mode='park';}}\nfunction cc93WaterStep(c,x,z,a){if(c!==car||mpPassenger||race||cc93Land(x,z))return false;c.x=x;c.z=z;c.a=a;cc93Start(c,true);return true;}\nfunction cc93WreckStep(c,dt){if(!c.cc93Wreck)return false;c.v=0;return true;}\nfunction cc93RemoteRow(d){if(!d||!d.carId)return;cc93Context();const prev=cc93Wrecks.get(d.carId);if(prev&&prev.phase>=d.phase)return;cc93Wrecks.set(d.carId,d);\n const c=cars.find(c=>c.mpId===d.carId);if(c&&!(c===car&&!mpPassenger&&c.cc93Local))cc93ApplyWreck(c,d);\n if(d.phase===2&&d.owner!==onlineSession?.slot&&(d.age||0)<3){cc93Blast(d.x,d.z);if(car?.mpId===d.carId&&mpPassenger&&!mpDead)mpDown();}\n}\nfunction cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;c.cc93Wreck=d.phase;c.cc93Wet=!!d.wet;c.cc93WreckAt=performance.now()-(d.age||0)*1000;c.damage=100;c.v=0;c.x=d.x;c.z=d.z;c.a=d.a;c.cc88=null;if(d.phase===2)c.panelDamage=[100,100,100,100];}\nfunction cc93ApplyCar(c){if(!cc93Wrecks)return;const d=cc93Wrecks.get(c.mpId);if(d)cc93ApplyWreck(c,d);}\nfunction cc93MeshSet(){if(cc93Mesh)return cc93Mesh;const b=new Mesh(),s=new Mesh(),g=new Mesh();b.ell(0,0,0,1,1,1,[1,1,1],10,7);s.ell(0,0,0,1,1,1,[1,1,1],9,6);g.ell(0,0,0,.14,.16,.14,[.27,.34,.22],9,6);return cc93Mesh={flame:b.upload(),smoke:s.upload(),grenade:g.upload()};}\nfunction cc93Smoke(c){if(!c.cc93Wreck&&(c.damage||0)<72)return;if(D(c,actor())>100)return;const m=cc93MeshSet(),now=performance.now()/1000,p=carLightPoint(c,0,1.1);for(let i=0;i<5;i++){let f=(now*.72+i/5)%1,sz=.25+f*.75;draw(m.smoke,p.x+Math.sin(now*1.5+i)*f*.35,.7+f*2.7,p.z-f*.7,0,c.cc93Wet?[.67,.70,.70]:[.22+f*.18,.23+f*.18,.24+f*.18],[sz,sz*.8,sz]);}}\nfunction cc93DrawFX(){if(!cc93Fx||!cc93Throws||roomAt)return;const now=performance.now(),m=(cc93Fx.length||cc93Throws.length)?cc93MeshSet():null;if(!m)return;\n for(const g of cc93Throws)draw(m.grenade,g.x,g.y,g.z,now*.008);\n for(const e of cc93Fx){const t=(now-e.t)/1000;if(t<0||t>2.5||D(actor(),e)>100)continue;if(t<.65){let s=(.4+5*t)*e.power;draw(m.flame,e.x,1+s*.30,e.z,0,[1,.42,.045],[s,s*.8,s]);draw(m.flame,e.x,1+s*.12,e.z,0,[1,.82,.22],[s*.55,s*.5,s*.55]);}for(let i=0;i<5;i++){let f=t*.8+i*.10,s=(.4+f*.8)*e.power;draw(m.smoke,e.x+Math.sin(i*2.4)*f,1+f*2,e.z+Math.cos(i*2.4)*f,0,[.28,.29,.30],[s,s*.85,s]);}}\n}\nfunction cc93Grenade(){if(!active()||mpDead||car||roomAt||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;cc93Context();if(cc93Throws.length>=4)return;shot=1.15;cc93Throws.push({x:player.x,z:player.z,y:1.2,a:yaw,t:0});soundEvent('push');}\nfunction cc93Tick(now,dt){cc93Context();cc93Fx=cc93Fx.filter(e=>now-e.t<2500);\n if(car&&!mpPassenger&&!race&&!mpDead&&!car.airborne&&!car.loop&&!cc93Land(car.x,car.z))cc93Start(car,true);\n for(const c of cars){if(c.cc93Local&&c.cc93Wreck===1&&now-c.cc93WreckAt>1800)cc93Finish(c);else if(!c.cc93Wreck&&c.damage>=100&&(c===car&&!mpPassenger||(!onlineSession||p2pHost)&&c.mode!=='remote'))cc93Start(c);}\n if(mpPassenger&&car?.cc93Wreck===2&&!mpDead){cc93Blast(car.x,car.z);mpDown();}\n if(scene==='play'&&!mpDead){for(const g of cc93Throws){g.t+=dt;const s=dt*11,nx=g.x+Math.sin(g.a)*s,nz=g.z+Math.cos(g.a)*s;if(g.t<.85&&!blocks.some(o=>boxHit(nx,nz,.15,o))){g.x=nx;g.z=nz;}g.y=Math.max(.15,1.2+Math.sin(Math.min(1,g.t/.85)*Math.PI)*2.1-g.t*.8);if(g.t>=1.8&&!g.done){g.done=true;cc93Blast(g.x,g.z,.75);if(onlineSession&&cc89Ready())cc89Pending.push({id:'g'+onlineSession.slot+'-'+(++cc89Serial),g:cc89Serial,claim:true,x:g.x,z:g.z});for(const c of cars)if(!c.cc93Wreck&&D(c,g)<6){const amount=38*(1-D(c,g)/7);c.damage=clamp((c.damage||0)+amount,0,100);c.panelDamage=c.panelDamage||[0,0,0,0];c.panelDamage[0]=clamp(c.panelDamage[0]+amount,0,100);cc89CarHit(c,amount,0);}for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);}}cc93Throws=cc93Throws.filter(g=>!g.done);}\n}\nconst cc93OriginalCamera=camera;camera=function(){const c=cc93OriginalCamera();const now=performance.now();if(now<cc93ShakeUntil){let k=(cc93ShakeUntil-now)/650*.28,t=(now-cc93ShakeStart)*.08;return {...c,e:[c.e[0]+Math.sin(t*2.1)*k,c.e[1]+Math.sin(t*1.3)*k,c.e[2]+Math.cos(t*1.9)*k],t:[c.t[0]+Math.sin(t)*k,c.t[1],c.t[2]+Math.cos(t)*k]};}return c;};\nconst cc93OriginalShoot=shoot;shoot=function(){if(weapon===4){cc93Grenade();return;}cc93OriginalShoot();};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.3 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# Coast City 9.4 swimming and shared arcade blast effects.
for _old, _new, _count in [
    ("if(clearWalk(p.x+dx,p.z))p.x+=dx;if(clearWalk(p.x,p.z+dz))p.z+=dz", "if(cc94Walkable(p,p.x+dx,p.z))p.x+=dx;if(cc94Walkable(p,p.x,p.z+dz))p.z+=dz", 1),
    ("if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){", "if(cc94Swim(p)){cc94DrawSwim(p,model,bodyScale,phase);return;}if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){", 1),
    ("if(!car&&!outside)draw(shadowModel,p.x,0,p.z,0,white,[.42,1,.46]);", "if(!car&&!outside&&!cc94Swim(player))draw(shadowModel,p.x,0,p.z,0,white,[.42,1,.46]);", 1),
    ("if(!active()||mpDead||car||roomAt||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;", "if(!active()||mpDead||car||roomAt||cc94Swim(player)||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;", 1),
    ("for(const c of cars)if(!c.cc93Wreck&&D(c,g)<6){const amount=38*(1-D(c,g)/7);c.damage=clamp((c.damage||0)+amount,0,100);c.panelDamage=c.panelDamage||[0,0,0,0];c.panelDamage[0]=clamp(c.panelDamage[0]+amount,0,100);cc89CarHit(c,amount,0);}for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);", "cc94BlastImpact(g,true);", 1),
    ("if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined')cc93Blast(d.x,d.z,.75);", "if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined'){cc93Blast(d.x,d.z,.75);cc94BlastImpact(d,false);}", 1),
    ("a:c.a,wet:!!c.cc93Wet});", "a:c.a,wet:!!c.cc93Wet,launched:!!c.cc94Launched});", 1),
    ("c.cc93Wet=!!d.wet;c.cc93WreckAt=performance.now()-(d.age||0)*1000;", "c.cc93Wet=!!d.wet;c.cc94Launched=!!d.launched;c.cc93WreckAt=performance.now()-(d.age||0)*1000;", 1),
    ("(o.airY||0)-(o.cc93Wet?.22:0)", "(o.airY||0)-(o.cc93Wet?.22:0)+cc94Lift(o)", 1),
    ("Coast City OneWorld 9.3 – 3D-Open-World-Spiel", "Coast City OneWorld 9.4 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.4 swimming and shared arcade blast reactions. */\nfunction cc94Swim(p){return !!p&&!roomAt&&!outdoor&&!p.dead&&!((p===player)?car||mpDead:p.car||p.seat!=='foot')&&(p===player||!!p.slot)&&!cc93Land(p.x,p.z);}\nfunction cc94Walkable(p,x,z){if(p===player&&!roomAt&&!car&&!outdoor&&!cc93Land(x,z))return Math.abs(x)<800&&Math.abs(z)<850;return clearWalk(x,z);}\nfunction cc94DrawSwim(p,model,scale,phase){const t=performance.now()/1000,stroke=(p===player?Math.min(1,(p.walkSpeed||0)/2.8):Math.min(1,p.humanGait||.6)),f=t*5;\n draw(model,p.x,-.12+Math.sin(f*2)*.025,p.z,p.a,white,scale,0,[phase,0,.92,1],[.12,.22,.85+Math.sin(f)*stroke*.65,.35+Math.cos(f)*stroke*.15],0);\n if(stroke>.08){for(let i=0;i<3;i++){let d=.25+i*.28,off=Math.sin(f+i)*.33;draw(shadowModel,p.x-Math.sin(p.a)*d+Math.cos(p.a)*off,.01,p.z-Math.cos(p.a)*d-Math.sin(p.a)*off,0,[.72,.92,1],[.26+i*.12,.05,.13]);}}\n}\nfunction cc94BlastImpact(g,local){\n if(typeof ccPeaceTakePhoto!=='undefined')return;\n if(roomAt||scene!=='play')return;\n const owns=c=>!onlineSession||c===car&&!mpPassenger||p2pHost&&c.mode!=='remote';\n for(const c of cars){if(c.cc93Wreck||!owns(c)||D(c,g)>7)continue;\n c.cc94Launched=true;cc93Start(c);cc93Finish(c);}\n if(!mpDead&&D(actor(),g)<6){hp=0;mpDown();}\n if(local)for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);\n}\nfunction cc94Lift(c){if(!c.cc94Launched||c.cc93Wreck!==2)return 0;let t=(performance.now()-c.cc93WreckAt)/1000;return t>=0&&t<1.6?Math.sin(t/1.6*Math.PI)*4.8:0;}\nfunction cc94Roll(c){let t=(performance.now()-(c.cc93WreckAt||0))/1000;return c.cc94Launched&&c.cc93Wreck===2&&t>=0&&t<1.6?Math.sin(t/1.6*Math.PI)*1.45:0;}\nconst cc94Walk=gameWalk;gameWalk=function(p,dx,dz,dt,desired){if(cc94Swim(p)){desired=Math.min(desired,2.8);jump=jv=0;aim=false;input.fire=false;}return cc94Walk(p,dx,dz,dt,desired);};\nconst cc94Cam=camera;camera=function(){const c=cc94Cam();if(scene==='play'&&cc94Swim(player)){return {...c,e:[c.e[0],Math.max(.45,c.e[1]-.65),c.e[2]],t:[c.t[0],Math.max(.12,c.t[1]-.85),c.t[2]]};}return c;};\nconst cc94Shoot=shoot;shoot=function(){if(cc94Swim(player)){return;}return cc94Shoot();};\nconst cc94HUD=hud;hud=function(){cc94HUD();if(cc94Swim(player)){const s=$('speed');if(s)s.textContent='SCHWIMMEN';const b=$('brake');if(b)b.style.display='none';const a=$('aim');if(a)a.style.display='none';const w=$('weapons');if(w)w.style.display='none';}};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.4 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)

# 9.4 wreck animation correction.
for _old, _new, _count in [
    ("(o.airRoll||0)+(o.airborne||o.loop?0:st.r));", "(o.airRoll||0)+(o.airborne||o.loop?0:st.r)+cc94Roll(o));", 1),
    ("function cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;c.cc93Wreck=d.phase;", "function cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;if(c.cc93Wreck===d.phase){c.damage=100;c.v=0;c.x=d.x;c.z=d.z;c.a=d.a;c.cc88=null;return;}c.cc93Wreck=d.phase;", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.4 wreck patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 9.5 ocean exploration and visual effects.
for _old, _new, _count in [
    ("now-c.cc93WreckAt>1800", "now-c.cc93WreckAt>(c.cc93Wet?5000:1800)", 1),
    ("now-e.t<2500", "now-e.t<4500", 1),
    ("(o.airY||0)-(o.cc93Wet?.22:0)+cc94Lift(o)", "(o.airY||0)+cc95CarSink(o)+cc94Lift(o)", 1),
    ("if(character.w>3.5){bool kickLeg=side*character.x>0.;hip=kickLeg?-joints.x:-.08;knee=kickLeg?joints.y:.10;}", "if(character.w>3.5){bool kickLeg=side*character.x>0.;hip=kickLeg?-joints.x:-.08;knee=kickLeg?joints.y:.10;}if(character.w>4.5){hip=sin(character.x*1.6)*side*.28*joints.x;knee=.10+max(0.,-sin(character.x*1.6)*side)*.33*joints.x;}", 1),
    ("q.y=max(q.y,.04);q*=scale;nn/=max(abs(scale),vec3(.001));", "q.y=max(q.y,.04);if(character.w>4.5){q=rx(q-vec3(0.,.92,0.),1.36);nn=rx(nn,1.36);}q*=scale;nn/=max(abs(scale),vec3(.001));", 1),
    ("if(M>6.5&&M<7.5){float t=weatherTime;", "if(M>6.5&&M<7.5){if(eye.y<-.15&&shadowPass<.5)discard;float t=weatherTime;", 1),
    ("gl_FragColor=vec4(outc,1.);}", "if(eye.y<-.15&&interiorLight<.5){float wf=1.-exp(-dist*.055);float caustic=.5+.5*sin(P.x*1.5+sin(P.z*1.9+weatherTime*1.6))*sin(P.z*1.4-weatherTime);outc=mix(outc*vec3(.52,.85,.82)+vec3(.045,.09,.07)*caustic,vec3(.028,.24,.31),clamp(wf,0.,.97));}gl_FragColor=vec4(outc,1.);}", 1),
    ("Coast City OneWorld 9.4 – 3D-Open-World-Spiel", "Coast City OneWorld 9.5 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.5: animated fire, ocean floor and diving. */\nvar cc95Depth=0,cc95Dive=false,cc95Bed=null,cc95BedRegion=-1,cc95Fire=null;\nconst cc95Clamp=(v,a,b)=>Math.max(a,Math.min(b,v));\nfunction cc95Floor(x,z){\n const limit=regionIndex===0?675:370;\n const dist=Math.hypot(Math.max(-370-x,0,x-195),Math.max(Math.abs(z)-limit,0));\n const coast=Math.min(dist,Math.hypot(Math.max(177-x,0,x-272),Math.max(Math.abs(z-airfield.z)-155,0)));\n return -Math.max(.7,Math.min(23,.65+coast*.15+Math.min(1,coast/14)*(1.3+Math.sin(x*.044)*Math.cos(z*.051)*1.25)));\n}\nfunction cc95BuildBed(){\n if(cc95Bed&&cc95BedRegion===regionIndex)return cc95Bed;\n if(cc95Bed){gl.deleteBuffer(cc95Bed.b);bound=null;}\n const b=new Mesh(),step=15;\n const p=(x,z)=>[x,cc95Floor(x,z),z];\n for(let x=-850;x<850;x+=step)for(let z=-900;z<900;z+=step){\n  if(cc93Land(x,z)&&cc93Land(x+step,z)&&cc93Land(x,z+step)&&cc93Land(x+step,z+step))continue;\n  const X=Math.min(850,x+step),Z=Math.min(900,z+step),v=.5+.5*Math.sin(x*1.17+z*.37);\n  b.quad(p(x,z),p(x,Z),p(X,Z),p(X,z),[.48+v*.12,.43+v*.11,.30+v*.09],0);\n  if(v>.90&&!cc93Land(x+6,z+6)&&cc95Floor(x+6,z+6)<-2){\n   const y=cc95Floor(x+6,z+6),r=.6+v*.8;\n   b.ell(x+6,y+.1,z+6,r,.45+r*.30,r*.72,[.25,.31,.29],7,4);\n  }\n  if(v<.06&&!cc93Land(x+5,z+5)&&cc95Floor(x+5,z+5)<-2){\n   let y=cc95Floor(x+5,z+5);\n   for(let j=0;j<3;j++)b.ell(x+5+j*.23,y+.38,z+5,.10,.55+j*.12,.15,[.14,.32,.21],5,3);\n  }\n }\n cc95BedRegion=regionIndex;return cc95Bed=b.upload();\n}\nfunction cc95Visuals(){\n if(cc95Fire)return cc95Fire;\n const b=new Mesh(),p=new Mesh(),sm=new Mesh(),spark=new Mesh();\n b.ell(0,0,0,1,1,1,[1,1,1],11,7);for(let i=9;i<b.v.length;i+=10)b.v[i]=5;\n p.ell(0,0,0,1,1,1,[1,1,1],7,5);for(let i=9;i<p.v.length;i+=10)p.v[i]=5;\n sm.ell(0,0,0,1,1,1,[1,1,1],9,6);\n spark.ell(0,0,0,.035,.20,.035,[1,1,1],5,3);for(let i=9;i<spark.v.length;i+=10)spark.v[i]=5;\n return cc95Fire={b:b.upload(),p:p.upload(),sm:sm.upload(),spark:spark.upload()};\n}\nfunction cc95Flames(x,y,z,t,power,n=9){\n const m=cc95Visuals();\n for(let i=0;i<n;i++){\n  const a=i*2.39996,f=(t*2.5+i*.173)%1,spread=.55+f*.42;\n  const xx=x+Math.sin(a+t*1.1)*spread*power,zz=z+Math.cos(a+t*.8)*spread*power,yy=y+f*1.65*power;\n  const w=(.28+.32*Math.sin(f*Math.PI))*power,ht=(.45+.70*Math.sin(f*Math.PI))*power;\n  draw(m.p,xx,yy,zz,a,[1,.19+.42*(1-f),.025],[w,ht,w*.82],Math.sin(a)*.25);\n  if(f<.54)draw(m.p,xx,yy-.12,zz,a,[1,.76,.19],[w*.54,ht*.64,w*.54]);\n }\n}\ncc93Smoke=function(c){\n if(!c.cc93Wreck&&(c.damage||0)<72||D(c,actor())>90)return;\n const m=cc95Visuals(),t=performance.now()/1000,p=carLightPoint(c,0,1.1),y=cc95CarSink(c);\n if(c.cc93Wreck===2&&!c.cc93Wet)cc95Flames(c.x,.55,c.z,t,.85,7);\n if(c.cc93Wet&&c.cc93Wreck===2)return;\n for(let i=0;i<8;i++){\n  let f=(t*.48+i/8)%1,sz=.16+f*.85;\n  draw(m.sm,p.x+Math.sin(t*1.3+i)*f*.42,.65+y+f*3.1,p.z-f*.7,0,c.cc93Wet?[.58,.69,.70]:[.12+f*.15,.12+f*.15,.13+f*.15],[sz,sz*.78,sz]);\n }\n};\ncc93DrawFX=function(){\n if(roomAt)return;\n const now=performance.now(),m=(cc93Fx.length||cc93Throws.length)?cc95Visuals():null;if(!m)return;\n if(cc93Throws.length){const gmesh=cc93MeshSet().grenade;for(const g of cc93Throws)draw(gmesh,g.x,g.y,g.z,now*.008);}\n for(const e of cc93Fx){\n  const t=(now-e.t)/1000;if(t<0||t>4.5||D(actor(),e)>105)continue;\n  const power=e.power,wet=!cc93Land(e.x,e.z);\n  if(t<.9){const grow=.45+3.1*Math.sin(Math.min(1,t/.9)*Math.PI*.82),fade=1-t/.9;\n   for(let i=0;i<12;i++){\n    const a=i*2.39996,r=grow*(.18+(i%4)*.16)*power,s=(.32+grow*.36)*power;\n    draw(m.b,e.x+Math.sin(a)*r,.3+grow*(.30+i%3*.19)*power,e.z+Math.cos(a)*r,a,[1,.20+fade*.43,.02+fade*.13],[s,s*(.8+i%3*.18),s]);\n   }\n   if(t<.18)draw(m.b,e.x,.7,e.z,0,[1,.97,.72],[grow*power,grow*.72*power,grow*power]);\n  }\n  if(t<1.6)for(let i=0;i<13;i++){\n   const a=i*2.39996,v=2+(i%5)*.8,r=t*v*power,y=.5+(2.6+i%4)*t-2.9*t*t;\n   if(y>0)draw(m.spark,e.x+Math.sin(a)*r,y,e.z+Math.cos(a)*r,a,wet?[.72,.91,1]:[1,.51,.10],[1,.65+1.6*(1-t/1.6),1],.7);\n  }\n  if(t>.12)for(let i=0;i<10;i++){\n   const a=i*2.39996,f=Math.max(0,t-i*.055),s=(.35+f*.40)*power;\n   draw(m.sm,e.x+Math.sin(a)*f*.65*power,.5+f*(1.15+i%3*.22)*power,e.z+Math.cos(a)*f*.65*power,0,wet?[.60,.69,.70]:[.12+f*.035,.12+f*.035,.13+f*.035],[s,s*.85,s]);\n  }\n }\n};\nfunction cc95CarSink(c){\n if(!c.cc93Wet)return 0;\n const t=Math.max(0,(performance.now()-(c.cc93WreckAt||performance.now()))/1000);\n return c.cc93Wreck===2?Math.max(cc95Floor(c.x,c.z)+.6,-1.7-t*.85):-.18-Math.min(1.52,t*.30);\n}\nfunction cc95Toggle(){if(!cc94Swim(player)||!active())return;cc95Dive=!cc95Dive;cc95Button.textContent=cc95Dive?'AUFTAUCHEN':'TAUCHEN';}\nconst cc95Button=document.createElement('button');cc95Button.id='cc95Dive';cc95Button.type='button';cc95Button.textContent='TAUCHEN';cc95Button.hidden=true;\ncc95Button.style.cssText='position:fixed;right:calc(var(--right,12px) + 10px);bottom:calc(var(--bottom,12px) + 85px);min-width:100px;min-height:44px;z-index:140;border-radius:12px;background:#103448dd;color:white;border:1px solid #a6e2f8;font:700 12px system-ui;touch-action:manipulation;';\ndocument.body.append(cc95Button);cc95Button.addEventListener('pointerdown',e=>e.stopPropagation());cc95Button.addEventListener('click',e=>{e.stopPropagation();cc95Toggle();});\nwindow.addEventListener('keydown',e=>{if(e.code==='Space'&&cc94Swim(player)&&active()){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)cc95Toggle();}},true);\nconst cc95Walk=gameWalk;gameWalk=function(p,dx,dz,dt,desired){\n if(p===player&&cc94Swim(p)){\n  const maxDepth=Math.max(.15,-cc95Floor(p.x,p.z)-.36),target=cc95Dive?maxDepth:0;\n  cc95Depth+=cc95Clamp(target-cc95Depth,-dt*2.6,dt*1.85);\n  cc95Depth=cc95Clamp(cc95Depth,0,maxDepth);\n  if(cc95Depth>.4)desired=Math.min(desired,2.1);\n }else if(p===player){cc95Depth=0;cc95Dive=false;}\n return cc95Walk(p,dx,dz,dt,desired);\n};\ncc94DrawSwim=function(p,model,scale,phase){\n const t=performance.now()/1000,stroke=p===player?cc95Clamp((p.walkSpeed||0)/2.8,0,1):cc95Clamp(p.humanGait||.6,0,1),depth=p===player?cc95Depth:0,f=t*(2.5+stroke*3.5);\n const y=-.12-depth+Math.sin(f*2)*.035;\n const a=.2+stroke*(1.05+Math.sin(f)*.82),b=.2+stroke*(1.05-Math.sin(f)*.82);\n draw(model,p.x,y,p.z,p.a,white,scale,0,[f,0,0,5],[stroke,.25,a,b],0,[0,0,0,0]);\n if(depth<.35&&stroke>.08)for(let i=0;i<4;i++){let d=.22+i*.28,off=Math.sin(f+i)*.37;draw(shadowModel,p.x-Math.sin(p.a)*d+Math.cos(p.a)*off,.01,p.z-Math.cos(p.a)*d-Math.sin(p.a)*off,0,[.72,.92,1],[.22+i*.12,.05,.10]);}\n if(depth>.35&&p===player){const m=cc95Visuals();for(let i=0;i<4;i++){let k=(t*.6+i*.25)%1;draw(m.p,p.x+Math.sin(t+i)*.12,y+.28+k*.65,p.z+.22,0,[.62,.83,.88],[.027+k*.025,.027+k*.025,.027+k*.025]);}}\n};\nconst cc95Camera=camera;camera=function(){\n const c=cc95Camera();\n if(scene==='play'&&cc94Swim(player)){\n  if(cc95Depth>.38){const y=-cc95Depth+.20;return {...c,e:[c.e[0],Math.min(-.20,Math.max(cc95Floor(c.e[0],c.e[2])+.3,y+.45)),c.e[2]],t:[player.x,y,player.z]};}\n  return {...c,e:[c.e[0],Math.max(.45,c.e[1]),c.e[2]],t:[c.t[0],.05,c.t[2]]};\n }\n return c;\n};\nconst cc95DrawFX=drawFX;drawFX=function(){\n if(scene==='play'&&!roomAt&&cc94Swim(player)&&cc95Depth>.18){draw(cc95BuildBed());}\n return cc95DrawFX();\n};\nconst cc95HUD=hud;hud=function(){\n cc95HUD();const swim=scene==='play'&&cc94Swim(player)&&active();\n cc95Button.hidden=!swim;if(!swim){cc95Dive=false;cc95Depth=0;}\n cc95Button.textContent=cc95Dive?'AUFTAUCHEN':'TAUCHEN';\n};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.5 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 9.6 radial equipment selector.
_old = "requestAnimationFrame(frame);\n</script>".encode('utf-8')
_new = "\n/* 9.6 — permanent equipment access and radial touch selector */\n(()=>{\n const wheel=$('wheel'),btn=$('weapons'),items=[...wheel.querySelectorAll('button')];\n const labels=['UNBEWAFFNET','PISTOLE','MP','KARABINER','GRANATE'];\n const icons=['✋','◈','▰','▱','●'];\n const css=document.createElement('style');css.textContent=`\n body.cc96armed.cc76clean #weapons:not([hidden]){display:block!important;position:absolute!important;right:calc(var(--right) + var(--u) + 9px)!important;bottom:calc(var(--bottom) + var(--u) + 9px)!important;top:auto!important;left:auto!important;z-index:75!important}\n body.cc96armed #weapons[hidden]{display:none!important}\n body.cc96armed #wheel{width:min(320px,78vw,78dvh);height:min(320px,78vw,78dvh);border:2px solid #d5e0e5aa;background:var(--cc96ring,#14232de8);box-shadow:0 12px 50px #000b,inset 0 0 30px #0008;z-index:300;touch-action:none;pointer-events:auto}\n body.cc96armed #wheel button{width:29%;min-height:44px;padding:4px 2px;border-radius:12px;border:1px solid #d6e0e44d;font:700 clamp(8px,2.4vmin,11px) system-ui;color:#fff;touch-action:none;pointer-events:auto;line-height:1.2}\n body.cc96armed #wheel button[data-picked=true]{background:#e2c481!important;color:#18202a;box-shadow:0 0 15px #e2c48188;border-color:#fff1ce}\n body.cc96armed #wheel button span{display:block;font:700 19px system-ui}\n body.cc96armed #wheel:after{content:attr(data-current);white-space:pre-line;display:grid;place-content:center;text-align:center;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:35%;height:35%;border:1px solid #b9c9d680;border-radius:50%;background:#10202bf5;color:white;font:700 clamp(9px,2.6vmin,12px) system-ui;pointer-events:none}\n `;document.head.append(css);\n let picked=weapon,drag=null;\n function allowed(){return typeof ccPeaceTakePhoto==='undefined'&&scene==='play'&&!car&&!mpDead&&!mapOpen&&!phoneOpen&&!cc94Swim(player)&&$('hud').style.display!=='none';}\n function paint(i){picked=i;const n=items.length;const step=360/n;\n  wheel.style.setProperty('--cc96ring','conic-gradient(from '+(i*step-step/2)+'deg,#a68549e8 0deg '+step+'deg,#14232dee '+step+'deg 360deg)');\n  wheel.dataset.current=labels[i]+'\\nAUSWÄHLEN';items.forEach((b,j)=>{b.dataset.picked=String(j===i);b.setAttribute('aria-pressed',String(j===i));});}\n function select(i){if(!allowed()||i<0||i>=items.length)return;weapon=i;aim=false;input.fire=false;paint(i);closeWheel();}\n function radial(e){const r=wheel.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;if(Math.hypot(x,y)<r.width*.18)return -1;return Math.round(((Math.atan2(x,-y)+Math.PI*2)%(Math.PI*2))/(Math.PI*2/items.length))%items.length;}\n items.forEach((b,i)=>{const a=-Math.PI/2+i*Math.PI*2/items.length;\n  b.style.left=(50+Math.cos(a)*34)+'%';b.style.top=(50+Math.sin(a)*34)+'%';\n  b.textContent='';const span=document.createElement('span');span.textContent=icons[i];b.append(span,document.createTextNode(labels[i]));b.setAttribute('aria-label',labels[i]);b.onclick=e=>{e.stopPropagation();select(i);};\n });\n const oldOpen=openWheel,oldClose=closeWheel;\n openWheel=function(){if(!allowed())return;resetInput();aim=false;oldOpen();if(wheelOpen){wheelUntil=Infinity;paint(weapon);btn.setAttribute('aria-expanded','true');}};\n closeWheel=function(){drag=null;oldClose();btn.setAttribute('aria-expanded','false');};\n btn.textContent='WAFFEN';btn.setAttribute('aria-label','Waffenrad öffnen');btn.setAttribute('aria-expanded','false');\n wheel.setAttribute('role','group');wheel.setAttribute('aria-label','Rundes Waffen-Auswahlrad');\n wheel.addEventListener('pointerdown',e=>{if(!wheelOpen)return;e.stopPropagation();e.preventDefault();drag=e.pointerId;wheel.setPointerCapture(e.pointerId);const i=radial(e);if(i>=0)paint(i);});\n wheel.addEventListener('pointermove',e=>{if(drag!==e.pointerId)return;e.stopPropagation();const i=radial(e);if(i>=0)paint(i);});\n wheel.addEventListener('pointerup',e=>{if(drag!==e.pointerId)return;e.stopPropagation();e.preventDefault();drag=null;const i=radial(e);if(i>=0)select(i);else closeWheel();});\n wheel.addEventListener('pointercancel',()=>{drag=null;closeWheel();});\n wheel.addEventListener('click',e=>e.stopPropagation());\n const oldFrame=gamePolishFrame;gamePolishFrame=function(now,dt){oldFrame(now,dt);const ok=allowed();document.body.classList.toggle('cc96armed',typeof ccPeaceTakePhoto==='undefined');btn.hidden=!ok;if(!ok&&wheelOpen)closeWheel();};\n})();\n\nrequestAnimationFrame(frame);\n</script>".encode('utf-8')
if HTML.count(_old) != 1: raise RuntimeError('9.6 radial patch mismatch')
HTML=HTML.replace(_old,_new,1)
HTML=HTML.replace('Coast City OneWorld 9.5 – 3D-Open-World-Spiel'.encode(), 'Coast City OneWorld 9.6 – 3D-Open-World-Spiel'.encode(),1)


# Coast City 9.7 vehicle effects.
for _old, _new, _count in [
    ("c.cc94Launched=true;cc93Start(c);cc93Finish(c);", "c.cc94Launched=true;cc97FlightInit(c,g);cc93Start(c);cc93Finish(c);", 1),
    ("c.panelDamage=[100,100,100,100];release(c);", "c.panelDamage=(c.panelDamage||[0,0,0,0]).map(v=>Math.max(24,v));release(c);", 1),
    ("if(d.phase===2)c.panelDamage=[100,100,100,100];", "if(d.phase===2)c.panelDamage=Array.isArray(d.panels)?d.panels.slice():[65,35,30,30];", 1),
    ("launched:!!c.cc94Launched});", "launched:!!c.cc94Launched,panels:c.panelDamage||[0,0,0,0],flight:c.cc97Flight||null});", 1),
    ("o.cc93Wreck===2?[.16,.16,.16]:o.t", "o.cc93Wreck===2?[.055,.052,.049]:o.t", 1),
    ("function extraDrawCar(o){if(!extra", "function extraDrawCar(o){if(o.cc93Wreck===2)return;if(!extra", 1),
    ("function carMesh(suv,levels=null,entryOpen=false){", "function carMesh(suv,levels=null,entryOpen=false,flat=0,burn=false){", 1),
    ("for(let r of wheelRanges)for(let i=r[0];i<r[1];i+=10)b.v[i+9]+=b.v[i+2]>0?100:200;", "for(let j=0;j<wheelRanges.length;j++){let r=wheelRanges[j];for(let i=r[0];i<r[1];i+=10){if(flat&(1<<j)){b.v[i+1]=.25+(b.v[i+1]-.355)*.67;let z=j%2?1.34:-1.34;b.v[i+2]=z+(b.v[i+2]-z)*.88;}b.v[i+9]+=b.v[i+2]>0?100:200;}}if(burn){for(let i=0;i<b.v.length;i+=10){const q=.14+.09*Math.sin(b.v[i]*13+b.v[i+2]*7);b.v[i+6]*=q;b.v[i+7]*=q;b.v[i+8]*=q;}}", 1),
    ("if(!levels.some(Boolean))return carModels[o.kind];let key=o.kind+':'+levels.join('');", "const flat=o.cc97Tires||0,burn=o.cc93Wreck===2;if(!levels.some(Boolean)&&!flat&&!burn)return carModels[o.kind];let key=o.kind+':'+levels.join('')+':'+flat+':'+burn;", 1),
    ("let m=carMesh(!!o.kind,levels);carDamageCache.set(key,m);", "let m=carMesh(!!o.kind,levels,false,flat,burn);carDamageCache.set(key,m);", 1),
    ("if(c.cc93Wreck===2&&!c.cc93Wet)cc95Flames(c.x,.55,c.z,t,.85,7);", "if(c.cc93Wreck===2&&!c.cc93Wet)cc95Flames(c.x,.55+(c.airY||0),c.z,t,.52,5);", 1),
    ("Coast City OneWorld 9.6 – 3D-Open-World-Spiel", "Coast City OneWorld 9.7 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.7 — persistent local vehicle damage, physical wreck motion, fluid props. */\nvar cc97Meshes=null,cc97DamageRows=new Map(),cc97World=null;\nconst cc97Peace=()=>typeof ccPeaceTakePhoto!=='undefined';\nconst cc97Own=c=>!onlineSession||c===car&&!mpPassenger||p2pHost&&c.mode!=='remote';\nfunction cc97Context(){if(cc97World!==regionWorld){cc97World=regionWorld;cc97DamageRows.clear();}}\nfunction cc97Models(){if(cc97Meshes)return cc97Meshes;const h=new Mesh(),p=new Mesh(),d=new Mesh(),f=new Mesh();\n h.ell(0,0,0,1,1,1,[.11,.10,.09],8,5);\n p.disk(0,0,0,1,[.14,.12,.08],0);d.ell(0,0,0,.026,.045,.026,[.57,.46,.23],6,4);\n for(let i=0;i<7;i++){const a=i*TAU/7,b=(i+1)*TAU/7;f.tri([Math.sin(a)*.35,0,Math.cos(a)*.35],[Math.sin(b)*.35,0,Math.cos(b)*.35],[Math.sin(a+.8)*.16,1.3,Math.cos(a+.8)*.16],[1,1,1],5);}\n return cc97Meshes={hole:h.upload(),pool:p.upload(),drop:d.upload(),flame:f.upload()};\n}\nfunction cc97Panel(c,u,v){return Math.abs(v)/2.15>=Math.abs(u)/1.05?(v>=0?0:1):(u<0?2:3);}\nfunction cc97HitLocal(c,hit){\n const zone=cc97Panel(c,hit.u,hit.v),m=c.cc97Marks||(c.cc97Marks=[]);\n m.push({u:hit.u,v:hit.v,y:hit.y,zone});if(m.length>18)m.shift();\n if(hit.tire>=0)c.cc97Tires=(c.cc97Tires||0)|(1<<hit.tire);\n}\nfunction cc97Ray(e,d,o,lo,hi){\n const C=Math.cos(o.a||0),S=Math.sin(o.a||0),x=e[0]-o.x,z=e[2]-o.z;\n const pos=[C*x-S*z,e[1],S*x+C*z],dir=[C*d[0]-S*d[2],d[1],S*d[0]+C*d[2]];\n let enter=0,exit=60;\n for(let i=0;i<3;i++){if(Math.abs(dir[i])<.00001){if(pos[i]<lo[i]||pos[i]>hi[i])return null;continue;}\n  let a=(lo[i]-pos[i])/dir[i],b=(hi[i]-pos[i])/dir[i];if(a>b)[a,b]=[b,a];enter=Math.max(enter,a);exit=Math.min(exit,b);if(enter>exit)return null;}\n if(enter<.05||enter>55)return null;\n return {t:enter,u:pos[0]+dir[0]*enter,y:pos[1]+dir[1]*enter,v:pos[2]+dir[2]*enter};\n}\nfunction cc97RayTarget(){\n const cam=camera(),f=norm(sub(cam.t,cam.e)),r=norm(cross(f,[0,1,0])),u=cross(r,f),dir=norm(f.map((v,i)=>v+u[i]*cam.off*Math.tan(cam.fov*PI/360)));\n let best=null,dist=55;\n for(const c of cars){if(D(c,player)>60||c.cc93Wreck)continue;\n  let hit=cc97Ray(cam.e,dir,c,[-1.16,.06,-2.16],[1.16,c.kind?1.84:1.32,2.16]);if(!hit||hit.t>=dist)continue;\n  const near=hit.y<.64&&Math.abs(hit.u)>.78&&Math.abs(Math.abs(hit.v)-1.34)<.38;\n  hit.tire=near?(hit.u<0?0:2)+(hit.v>0?1:0):-1;best={c,hit};dist=hit.t;\n }\n for(const o of localProps(player.x,player.z,60)){if(o.kind!=='barrel'||o.fixed)continue;\n  const hit=cc97Ray(cam.e,dir,o,[-.37,o.y||0,-.37],[.37,(o.y||0)+.93,.37]);\n  if(hit&&hit.t<dist){best={o,hit};dist=hit.t;}\n }\n if(!best)return null;\n for(let k=1;k<dist-.4;k+=.6)if(blocks.some(o=>cam.e[1]+dir[1]*k<o.h&&boxHit(cam.e[0]+dir[0]*k,cam.e[2]+dir[2]*k,.02,o)))return null;\n return best;\n}\nfunction cc97PublishHit(c,o,hit){\n if(!cc89Ready())return;const cid=c?(c.mpId||mpId(c)):'',prop=o?regionWorld.streetProps.indexOf(o):-1;\n if(!cid&&prop<0)return;const gen=++cc89Serial;\n cc89Pending.push({id:'h'+onlineSession.slot+'-'+gen,g:gen,claim:true,carId:cid,prop,u:hit.u,v:hit.v,y:hit.y,tire:hit.tire??-1});\n}\nfunction cc97Barrel(o,hit,age=0){if(!o||o.kind!=='barrel')return;let a=o.cc97Leak;if(a)return;o.cc97Leak={u:hit.u,v:hit.v,y:hit.y,at:performance.now()-age*1000};}\nconst cc97Shoot=shoot;shoot=function(){\n if(cc97Peace()||weapon<1||weapon>3||!active()||roomAt||car||shot>0||wheelOpen||doorFireBlocked()||cc94Swim(player))return cc97Shoot();\n const hit=cc97RayTarget();if(!hit)return cc97Shoot();\n shot=[0,.38,.16,.50][weapon];soundEvent('shot');ccShotPanic();\n if(hit.c){const c=hit.c,h=hit.hit,zone=cc97Panel(c,h.u,h.v),amount=3;\n  cc97HitLocal(c,h);c.panelDamage=c.panelDamage||[0,0,0,0];\n  if(cc97Own(c)){c.damage=clamp((c.damage||0)+amount,0,100);c.panelDamage[zone]=clamp(c.panelDamage[zone]+amount,0,100);}\n  else cc89CarHit(c,amount,zone);\n  cc97PublishHit(c,null,h);\n }else{cc97Barrel(hit.o,hit.hit);cc97PublishHit(null,hit.o,hit.hit);}\n $('cross').style.color='#ffd47c';\n};\nfunction cc97ApplyHitRow(d){\n if(d.owner===onlineSession?.slot)return;\n if(d.carId){const c=cars.find(c=>c.mpId===d.carId);if(c)cc97HitLocal(c,d);}\n else if(d.prop>=0)cc97Barrel(regionWorld.streetProps[d.prop],d,d.age||0);\n}\nconst cc97Recv=cc89Receive;cc89Receive=function(q,sent,region,epoch){\n cc97Recv(q,sent,region,epoch);if(epoch!==onlineEpoch||region!==regionIndex||!onlineSession)return;cc97Context();\n for(const d of q.damage||[])if(d.id[0]==='h'&&!cc97DamageRows.has(d.id)){cc97DamageRows.set(d.id,d);cc97ApplyHitRow(d);}\n};\nfunction cc97FlightInit(c,g){\n const dx=c.x-g.x,dz=c.z-g.z,len=Math.hypot(dx,dz),a=len>.01?Math.atan2(dx,dz):c.a;\n const force=clamp(1-len/8,.12,1),v=c.v||0;\n c.cc97Flight={x:c.x,z:c.z,a:c.a,vx:Math.sin(a)*force*5.2+Math.sin(c.a)*v*.20,vz:Math.cos(a)*force*5.2+Math.cos(c.a)*v*.20,vy:1.1+force*3.0,spin:Math.sin(a-c.a)*force*1.1,roll:Math.sin(a-c.a)*force*.65,pitch:Math.cos(a-c.a)*force*.44};\n const zone=cc97Panel(c,-Math.sin(a-c.a),-Math.cos(a-c.a)*2),p=(c.panelDamage||[0,0,0,0]).slice();p[zone]=100;p[(zone+2)%4]=Math.max(p[(zone+2)%4],34);c.panelDamage=p;\n}\nfunction cc97FlightAt(c){\n const f=c.cc97Flight;if(!f||c.cc93Wet||c.cc93Wreck!==2)return null;\n const t=Math.max(0,Math.min(3,(performance.now()-c.cc93WreckAt)/1000)),land=2*f.vy/9.81;\n let air=t<land?Math.max(0,f.vy*t-4.905*t*t):0;\n if(t>land&&t<land+.35){const q=t-land;air=Math.max(0,f.vy*.20*q-4.905*q*q);}\n const dist=(1-Math.exp(-t*1.85))/1.85,turn=(1-Math.exp(-t*2.7))/2.7;\n let x=f.x+f.vx*dist,z=f.z+f.vz*dist,a=f.a+f.spin*turn;\n if(!cc93Land(x,z)||blocks.some(o=>(o.h??1)>.25&&boxHit(x,z,.85,o))){x=f.x;z=f.z;a=f.a;}\n return {x,z,a,y:air,roll:f.roll*turn*Math.exp(-t*.9),pitch:f.pitch*turn*Math.exp(-t*.9)};\n}\nconst cc97Tick=cc93Tick;cc93Tick=function(now,dt){\n cc97Tick(now,dt);cc97Context();\n for(const c of cars){const p=cc97FlightAt(c);if(p){c.x=p.x;c.z=p.z;c.a=p.a;c.airY=p.y;c.airRoll=p.roll;c.airPitch=p.pitch;c.v=0;c.cc88=null;}}\n};\ncc94Lift=function(){return 0;};cc94Roll=function(){return 0;};\nconst cc97Drive=driveStep;driveStep=function(c,dt,th){\n const a=cc97Drive(c,dt,th),n=((c.cc97Tires||0).toString(2).match(/1/g)||[]).length;\n if(n){c.v=clamp(c.v,-5,Math.max(5,22-n*5));c.v*=Math.exp(-dt*.22*n);return a+Math.sin(clock*19)*.008*n;}\n return a;\n};\nconst cc97OldWreck=cc93ApplyWreck;cc93ApplyWreck=function(c,d){\n cc97OldWreck(c,d);if(!d||c.cc93Local)return;\n if(Array.isArray(d.panels)&&d.panels.length===4)c.panelDamage=d.panels.slice();\n if(d.flight&&!c.cc97Flight)c.cc97Flight=d.flight;\n const f=cc97FlightAt(c);if(f){c.x=f.x;c.z=f.z;c.a=f.a;c.airY=f.y;c.airPitch=f.pitch;c.airRoll=f.roll;}\n};\nconst cc97DrawCar=drawCarDamage;drawCarDamage=function(o){\n cc97DrawCar(o);if(D(o,actor())>35||!o.cc97Marks||o.cc93Wreck)return;const m=cc97Models();\n for(const h of o.cc97Marks){const side=h.zone===2||h.zone===3,u=side?(h.zone===2?-1.005:1.005):h.u,v=side?h.v:(h.zone===0?2.135:-2.135),p=carLightPoint(o,u,v);\n  draw(m.hole,p.x,h.y,p.z,o.a,[.34,.32,.30],side?[.008,.032,.038]:[.037,.032,.008]);}\n};\nconst cc97DrawProps=drawStreetProps;drawStreetProps=function(p,r=85){\n cc97DrawProps(p,r);if(cc97Peace())return;const now=performance.now();\n for(const o of localProps(p.x,p.z,Math.min(r,45))){const leak=o.cc97Leak;if(!leak)continue;const t=Math.max(0,(now-leak.at)/1000),m=cc97Models(),pos=carLightPoint(o,leak.u,leak.v),amount=Math.min(1,t/11);\n  if(t<45)draw(m.pool,pos.x,.025,pos.z,0,[.72,.69,.65],[.17+amount*.85,1,.12+amount*.60]);\n  if(t<11){for(let i=0;i<6;i++){const f=(t*4+i/6)%1;draw(m.drop,pos.x+Math.sin(o.a)*f*.12,Math.max(.05,leak.y*(1-f*f)),pos.z+Math.cos(o.a)*f*.12,0,[1,1,1],[1,.8+f,1]);}}\n }\n};\ncc95Flames=function(x,y,z,t,power,n=9){\n const m=cc97Models(),old=cc95Visuals();\n for(let i=0;i<n;i++){const a=i*2.39996,f=(t*2.1+i*.173)%1,w=(.18+.32*Math.sin(f*Math.PI))*power,ht=(.45+.70*Math.sin(f*Math.PI))*power,xx=x+Math.sin(a+t*.9)*(.28+f*.42)*power,zz=z+Math.cos(a+t*.7)*(.28+f*.42)*power;\n draw(m.flame,xx,y+f*.65*power,zz,a,[1,.16+.49*(1-f),.025],[w,ht,w],Math.sin(a+t)*.28);\n if(f<.5)draw(old.p,xx,y+f*.35*power,zz,a,[1,.68,.12],[w*.62,ht*.42,w*.62]);\n }\n};\nconst cc97Smoke=cc93Smoke;cc93Smoke=function(c){\n if(c.cc93Wreck===2&&!c.cc93Wet){const age=(performance.now()-c.cc93WreckAt)/1000;\n  if(age>95)return;\n  const p=carLightPoint(c,0,1.0);cc95Flames(p.x,.4+(c.airY||0),p.z,performance.now()/1000,.9*(1-Math.min(.65,age/140)),10);\n }\n cc97Smoke(c);\n};\nconst cc97CSS=document.createElement('style');cc97CSS.textContent=\n'body.cc96armed.cc76clean #weapons:not([hidden]){right:calc(var(--right) + var(--u) + 10px)!important;bottom:calc(var(--bottom) + var(--u) + 10px)!important;width:var(--u)!important;height:var(--u)!important;pointer-events:auto!important;display:block!important;z-index:110!important}body.cc96armed.cc76clean #weapons:not([hidden]){border:1px solid #d5e0e5aa;background:#172b3de8;color:#fff}body.cc96armed #wheel button{pointer-events:auto!important}';\ndocument.head.append(cc97CSS);\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.7 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 9.8 keep quick settings open.
for _old, _new, _count in [
    ("function add(label,id,fn){const source=id?el(id):null;if(id&&!source)return;const b=document.createElement('button');b.type='button';b.textContent=label||source.textContent.trim();b.onclick=()=>{close();if(fn)fn();else source.click();};list.append(b);}", "let menuAction=false;\n const inlineIds=new Set(['cc7cam','camera','cc7pace','quickHorn','quickLeft','quickRight','quickLights','quickHazard','quickBrake','radio','recover']);\n function redrawMenu(){if(menu.hidden)return;const root=menu.querySelector('article'),pos=root.scrollTop;list.replaceChildren();fill();root.scrollTop=pos;}\n function add(label,id,fn){const source=id?el(id):null;if(id&&!source)return;const b=document.createElement('button');b.type='button';b.textContent=label||source.textContent.trim();const pressed=source?.getAttribute('aria-pressed');if(pressed!==null&&pressed!==undefined){b.setAttribute('aria-pressed',pressed);b.classList.toggle('on',pressed==='true');}\n  const keep=inlineIds.has(id)||fn===cc78Gyro.toggle||fn===cc78Gyro.calibrate;\n  b.onclick=e=>{e.stopPropagation();if(!keep){close();if(fn)fn();else source.click();return;}\n   menuAction=true;try{const result=fn?fn():source.click();if(result&&typeof result.then==='function')result.then(redrawMenu,redrawMenu);}finally{menuAction=false;}\n   redrawMenu();requestAnimationFrame(redrawMenu);\n  };list.append(b);}\n", 1),
    ("const originalActive=active;active=function(){return menu.hidden&&originalActive();};", "const originalActive=active;active=function(){return (menu.hidden||menuAction)&&originalActive();};", 1),
    ("more.onclick=show;el('cc76close').onclick=close;", "more.onclick=()=>{if(menu.hidden)show();else close();};el('cc76close').onclick=close;", 1),
    ("const list=el('cc76items');", "const list=el('cc76items');const cc98style=document.createElement('style');cc98style.textContent='#cc76items button[aria-pressed=true]{background:#365c50!important;border-color:#95d4b8!important}';document.head.append(cc98style);", 1),
    ("Coast City OneWorld 9.7 – 3D-Open-World-Spiel", "Coast City OneWorld 9.8 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.8 menu patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 9.9 real surface hits and quick settings.
for _old, _new, _count in [
    ("return {body:b.upload(),door:door.upload()};}return b.upload();}", "return {body:b.upload(),door:door.upload()};}const model=b.upload();model.cc99Vertices=new Float32Array(b.v);return model;}", 1),
    ("uniform vec4 scuff;uniform vec3 eye,tint,sky;", "uniform vec4 scuff;uniform vec4 cc99Marks[8];uniform int cc99Count;uniform vec3 eye,tint,sky;", 1),
    ("col=max(col,vec3(0.));col=mix(col,max(col,C*vec3(.30,.37,.49))", "if(cc99Count>0){for(int i=0;i<8;i++){if(i<cc99Count){vec4 mk=cc99Marks[i];float d=length(localP-mk.xyz);float edge=1.-smoothstep(mk.w*.48,mk.w,d);float core=1.-smoothstep(mk.w*.20,mk.w*.54,d);col=mix(col,col*.53+vec3(.09,.08,.07),edge*.87);col=mix(col,vec3(.025,.023,.021),core*.97);}}}col=max(col,vec3(0.));col=mix(col,max(col,C*vec3(.30,.37,.49))", 1),
    ("cc97DrawCar(o);if(D(o,actor())>35||!o.cc97Marks||o.cc93Wreck)return;const m=cc97Models();\n for(const h of o.cc97Marks){const side=h.zone===2||h.zone===3,u=side?(h.zone===2?-1.005:1.005):h.u,v=side?h.v:(h.zone===0?2.135:-2.135),p=carLightPoint(o,u,v);\n  draw(m.hole,p.x,h.y,p.z,o.a,[.34,.32,.30],side?[.008,.032,.038]:[.037,.032,.008]);}", "cc99DrawMarks(o,()=>cc97DrawCar(o));", 1),
    ("function changePace(){if(!playable()||car)return;pace=(pace+1)%4;}", "function changePace(){if((!playable()&&!(window.cc99MenuAction&&isPlay()&&!ride&&!sport))||car)return;pace=(pace+1)%4;$7('cc7pace').textContent='TEMPO: '+['NORMAL','GEHEN','JOGGEN','SPRINTEN'][pace];}", 1),
    ("menuAction=true;try{const result=fn?fn():source.click();if(result&&typeof result.then==='function')result.then(redrawMenu,redrawMenu);}finally{menuAction=false;}", "menuAction=true;window.cc99MenuAction=true;try{const result=fn?fn():source.click();if(result&&typeof result.then==='function')result.then(redrawMenu,redrawMenu);}finally{menuAction=false;window.cc99MenuAction=false;}", 1),
    ("Coast City OneWorld 9.8 – 3D-Open-World-Spiel", "Coast City OneWorld 9.9 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.9: actual car-mesh surface marks and stable quick settings. */\nconst cc99MarksUniform=gl.getUniformLocation(prog,'cc99Marks[0]'),cc99CountUniform=gl.getUniformLocation(prog,'cc99Count');\nconst cc99Packed=new Float32Array(32);\nfunction cc99MeshRay(c,origin,dir,max=60){\n const mesh=modelForCar(c),v=mesh.cc99Vertices;if(!v)return null;\n const C=Math.cos(c.a),S=Math.sin(c.a),dx=origin[0]-c.x,dz=origin[2]-c.z;\n const o=[C*dx-S*dz,origin[1]-(c.airY||0),S*dx+C*dz],d=[C*dir[0]-S*dir[2],dir[1],S*dir[0]+C*dir[2]];\n let best=max,hit=null;\n for(let i=0;i<v.length;i+=30){\n  const ax=v[i],ay=v[i+1],az=v[i+2],bx=v[i+10]-ax,by=v[i+11]-ay,bz=v[i+12]-az,cx=v[i+20]-ax,cy=v[i+21]-ay,cz=v[i+22]-az;\n  const px=d[1]*cz-d[2]*cy,py=d[2]*cx-d[0]*cz,pz=d[0]*cy-d[1]*cx,det=bx*px+by*py+bz*pz;\n  if(Math.abs(det)<1e-8)continue;\n  const tx=o[0]-ax,ty=o[1]-ay,tz=o[2]-az,u=(tx*px+ty*py+tz*pz)/det;if(u<0||u>1)continue;\n  const qx=ty*bz-tz*by,qy=tz*bx-tx*bz,qz=tx*by-ty*bx,w=(d[0]*qx+d[1]*qy+d[2]*qz)/det;if(w<0||u+w>1)continue;\n  const t=(cx*qx+cy*qy+cz*qz)/det;if(t<.05||t>=best)continue;\n  const X=o[0]+d[0]*t,Y=o[1]+d[1]*t,Z=o[2]+d[2]*t;\n  const tire=v[i+9]>99&&Y<.71?(X<0?0:2)+(Z>0?1:0):-1;\n  best=t;hit={t,u:X,y:Y,v:Z,tire};\n }\n return hit;\n}\ncc97RayTarget=function(){\n const cam=camera(),f=norm(sub(cam.t,cam.e)),r=norm(cross(f,[0,1,0])),u=cross(r,f),dir=norm(f.map((v,i)=>v+u[i]*cam.off*Math.tan(cam.fov*PI/360)));\n let best=null,dist=55;\n for(const c of cars){if(D(c,player)>60||c.cc93Wreck||!cc97Ray(cam.e,dir,c,[-1.3,-.1,-2.4],[1.3,2.1,2.4]))continue;\n  const hit=cc99MeshRay(c,cam.e,dir,dist);if(hit){best={c,hit};dist=hit.t;}\n }\n for(const o of localProps(player.x,player.z,60)){if(o.kind!=='barrel'||o.fixed)continue;const hit=cc97Ray(cam.e,dir,o,[-.37,o.y||0,-.37],[.37,(o.y||0)+.93,.37]);if(hit&&hit.t<dist){best={o,hit};dist=hit.t;}}\n if(!best)return null;\n for(let k=1;k<dist-.4;k+=.6)if(blocks.some(o=>cam.e[1]+dir[1]*k<o.h&&boxHit(cam.e[0]+dir[0]*k,cam.e[2]+dir[2]*k,.02,o)))return null;\n return best;\n};\nfunction cc99DrawMarks(c,fn){\n const marks=c.cc97Marks?.slice(-8)||[];\n if(!marks.length||D(c,actor())>48||!cc99MarksUniform){fn();return;}\n cc99Packed.fill(0);marks.forEach((h,i)=>{cc99Packed.set([h.u,h.y,h.v,.045],i*4);});\n const original=draw,mesh=modelForCar(c);\n draw=function(m,...args){\n  if(m!==mesh)return original(m,...args);\n  gl.uniform4fv(cc99MarksUniform,cc99Packed);gl.uniform1i(cc99CountUniform,marks.length);\n  try{return original(m,...args);}finally{gl.uniform1i(cc99CountUniform,0);}\n };\n try{fn();}finally{draw=original;}\n}\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.9 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 10.0 visible car damage and water entry.
for _old, _new, _count in [
    ("b.quad(A,B,F,E,[.13,.19,.24],4);b.quad(C,D,I,G,[.13,.19,.24],4);b.quad(D,A,E,I,[.13,.19,.24],4);", "b.quad(A,B,F,E,[.13,.19,.24],4.01);b.quad(C,D,I,G,[.13,.19,.24],4.02);b.quad(D,A,E,I,[.13,.19,.24],4.03);", 1),
    ("else b.quad(B,C,G,F,[.13,.19,.24],4);", "else b.quad(B,C,G,F,[.13,.19,.24],4.04);", 1),
    ("uniform int cc99Count;uniform vec3 eye,tint,sky;", "uniform int cc99Count;uniform vec4 cc100Glass;uniform vec3 eye,tint,sky;", 1),
    ("if(M>3.5&&M<4.5){vec3 v=normalize(eye-P);", "if(M>3.5&&M<4.5){float broken=0.;if(abs(M-4.01)<.004)broken=cc100Glass.x;else if(abs(M-4.02)<.004)broken=cc100Glass.y;else if(abs(M-4.03)<.004)broken=cc100Glass.z;else if(abs(M-4.04)<.004)broken=cc100Glass.w;if(broken>.5){float jag=noise2(localP.xz*21.+localP.y*17.);if(jag>.24)discard;}vec3 v=normalize(eye-P);", 1),
    ("gl_FragColor=vec4(outc,1.);}", "if(cc99Count>0){for(int i=0;i<8;i++){if(i<cc99Count){vec4 mk=cc99Marks[i];float d=length(localP-mk.xyz);float edge=1.-smoothstep(mk.w*.48,mk.w,d);float core=1.-smoothstep(mk.w*.24,mk.w*.56,d);outc=mix(outc,vec3(.39,.35,.30),edge*.86);outc=mix(outc,vec3(.014,.013,.012),core);}}}gl_FragColor=vec4(outc,1.);}", 1),
    ("best=t;hit={t,u:X,y:Y,v:Z,tire};", "const material=v[i+9],glass=material>4.006&&material<4.045?Math.round((material-4)*100)-1:-1;best=t;hit={t,u:X,y:Y,v:Z,tire,glass};", 1),
    ("y:hit.y,tire:hit.tire??-1});", "y:hit.y,tire:hit.tire??-1,glass:hit.glass??-1});", 1),
    ("zone=cc97Panel(c,h.u,h.v),amount=3;", "zone=cc97Panel(c,h.u,h.v),amount=h.glass>=0?5:7;", 1),
    ("!car.loop&&!cc93Land(car.x,car.z))cc93Start(car,true);", "!car.loop&&cc100FullyWet(car))cc93Start(car,true);", 1),
    ("Coast City OneWorld 9.9 – 3D-Open-World-Spiel", "Coast City OneWorld 10.0 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 10.0 glass, surface damage, water entry */\nconst cc100GlassUniform=gl.getUniformLocation(prog,'cc100Glass'),cc100GlassPacked=new Float32Array(4),cc100Cache=new WeakMap();\nlet cc100Shards=[];\nconst cc100HitOld=cc97HitLocal;cc97HitLocal=function(c,hit){\n cc100HitOld(c,hit);const m=c.cc97Marks[c.cc97Marks.length-1];m.glass=Number.isInteger(hit.glass)?hit.glass:-1;\n if(m.glass>=0&&m.glass<4){const bit=1<<m.glass;if(!((c.cc100Glass||0)&bit)){\n  c.cc100Glass=(c.cc100Glass||0)|bit;const p=carLightPoint(c,hit.u,hit.v);cc100Shards.push({x:p.x,z:p.z,y:hit.y,t:performance.now(),region:regionIndex});if(cc100Shards.length>16)cc100Shards.shift();\n }}\n};\nfunction cc100Closest(p,a,b,c){\n const ab=sub(b,a),ac=sub(c,a),ap=sub(p,a),d1=dot(ab,ap),d2=dot(ac,ap);\n if(d1<=0&&d2<=0)return a;\n const bp=sub(p,b),d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3)return b;\n const vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0){let v=d1/(d1-d3);return a.map((q,i)=>q+v*ab[i]);}\n const cp=sub(p,c),d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6)return c;\n const vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){let w=d2/(d2-d6);return a.map((q,i)=>q+w*ac[i]);}\n const va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0){let w=(d4-d3)/(d4-d3+d5-d6);return b.map((q,i)=>q+w*(c[i]-q));}\n let sum=va+vb+vc;if(Math.abs(sum)<1e-10)return a;return a.map((q,i)=>q+(vb*ab[i]+vc*ac[i])/sum);\n}\nfunction cc100Project(mesh,h){\n const v=mesh.cc99Vertices,p=[h.u,h.y,h.v];if(!v)return p;let best=.65*.65,result=p;\n for(let i=0;i<v.length;i+=30){const mat=v[i+9];if(mat>99||mat>3.5&&mat<4.5)continue;\n  if(Math.abs(v[i]-p[0])>1.5||Math.abs(v[i+1]-p[1])>1.2||Math.abs(v[i+2]-p[2])>2)continue;\n  const q=cc100Closest(p,[v[i],v[i+1],v[i+2]],[v[i+10],v[i+11],v[i+12]],[v[i+20],v[i+21],v[i+22]]),d=(q[0]-p[0])**2+(q[1]-p[1])**2+(q[2]-p[2])**2;\n  if(d<best){best=d;result=q;}\n }return result;\n}\ncc99DrawMarks=function(c,fn){\n const marks=(c.cc97Marks||[]).filter(h=>!(h.glass>=0)).slice(-8),glass=c.cc100Glass||0;\n if((!marks.length&&!glass)||!cc99MarksUniform){fn();return;}\n const mesh=modelForCar(c);let cached=cc100Cache.get(c);\n if(!cached||cached.mesh!==mesh||cached.last!==marks[marks.length-1]){\n  const packed=new Float32Array(32);marks.forEach((h,i)=>{let p=cc100Project(mesh,h);packed.set([p[0],p[1],p[2],.105],i*4);});cached={mesh,last:marks[marks.length-1],packed};cc100Cache.set(c,cached);\n }\n for(let i=0;i<4;i++)cc100GlassPacked[i]=(glass&(1<<i))?1:0;\n const original=draw;\n draw=function(m,...args){\n  if(m!==mesh)return original(m,...args);\n  gl.uniform4fv(cc99MarksUniform,cached.packed);gl.uniform1i(cc99CountUniform,marks.length);gl.uniform4fv(cc100GlassUniform,cc100GlassPacked);\n  try{return original(m,...args);}finally{gl.uniform1i(cc99CountUniform,0);gl.uniform4f(cc100GlassUniform,0,0,0,0);}\n };\n try{fn();}finally{draw=original;}\n};\nconst cc100FXDraw=cc93DrawFX;cc93DrawFX=function(){\n cc100FXDraw();if(roomAt)return;\n const now=performance.now();cc100Shards=cc100Shards.filter(f=>f.region===regionIndex&&now-f.t<850);if(!cc100Shards.length)return;\n const m=cc97Models().drop;\n for(const f of cc100Shards){let t=(now-f.t)/1000;if(D(f,actor())>45)continue;for(let i=0;i<12;i++){\n  const a=i*2.4,v=.7+(i%4)*.5,y=f.y+(1.4+(i%3)*.6)*t-4.9*t*t;if(y<.03)continue;\n  draw(m,f.x+Math.sin(a)*v*t,y,f.z+Math.cos(a)*v*t,a+t*8,[.8,1,1.3],[1.3,.25,.8],t*8,[0,0,0,0],[0,0,0,0],t*4);\n }}\n};\nfunction cc100FullyWet(c,x=c.x,z=c.z,a=c.a){\n if(cc93Land(x,z))return false;const C=Math.cos(a),S=Math.sin(a);\n for(const u of [-.85,.85])for(const v of [-1.95,1.95])if(cc93Land(x+C*u+S*v,z-S*u+C*v))return false;return true;\n}\ncc93WaterStep=function(c,x,z,a){\n if(c!==car||mpPassenger||race||cc93Land(x,z)||Math.abs(x)>800||Math.abs(z)>850||!cc100FullyWet(c,x,z,a))return false;\n c.x=x;c.z=z;c.a=a;cc93Start(c,true);return true;\n};\nconst cc100Drive=driveStep;driveStep=function(c,dt,th){const a=cc100Drive(c,dt,th);if(c===car&&!race&&!cc93Land(c.x,c.z)&&!c.cc93Wreck)c.v*=Math.exp(-dt*.65);return a;};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('10.0 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 10.1 collision escape.
for _old, _new, _count in [
    ("wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));", "wall=blocks.find(o=>(o.h??1)>.18&&cc101Blocks(c,test,o,impact)),other=cars.find(o=>o!==c&&cc101Blocks(c,test,o,impact));", 1),
    ("if(!impact||Math.abs(c.v)<2.5)return false;", "if(impact&&cc101Retreat(c,test,p))continue;if(!impact||Math.abs(c.v)<.15)return false;", 1),
    ("Coast City OneWorld 10.0 – 3D-Open-World-Spiel", "Coast City OneWorld 10.1 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 10.1 — escape existing contacts without disabling solid collisions. */\nfunction cc101Depth(a,b){\n if(!a||!b||![a.x,a.z,b.x,b.z,a.w,a.d,b.w,b.d].every(Number.isFinite))return 0;\n const axes=o=>{const t=o.a||0;return [[Math.cos(t),-Math.sin(t)],[Math.sin(t),Math.cos(t)]];};\n const A=axes(a),B=axes(b),d=[b.x-a.x,b.z-a.z];let depth=Infinity;\n for(const q of [...A,...B]){\n  const ar=a.w*.5*Math.abs(dot(A[0],q))+a.d*.5*Math.abs(dot(A[1],q)),br=b.w*.5*Math.abs(dot(B[0],q))+b.d*.5*Math.abs(dot(B[1],q)),t=ar+br-Math.abs(dot(d,q));\n  if(t<=0)return 0;depth=Math.min(depth,t);\n }return depth;\n}\nfunction cc101Retreat(c,test,o){\n const now=cc101Depth(c,o);if(now<=0)return false;const next=cc101Depth(test,o);\n if(next<now-1e-5)return true;\n return next<=now+1e-5&&Math.hypot(test.x-o.x,test.z-o.z)>Math.hypot(c.x-o.x,c.z-o.z)+1e-5;\n}\nfunction cc101Blocks(c,test,o,impact){\n if(!overlaps(test,o))return false;\n if(c===car&&impact&&cc101Retreat(c,test,o))return false;\n return true;\n}\nfunction cc101PropShape(o){\n if(o.fixed||o.kind==='tree')return {x:o.x,z:o.z,a:o.a,w:o.w,d:o.d};\n const lean=Math.min(1,Math.hypot(Math.sin(o.pitch||0),Math.sin(o.roll||0)));\n return {x:o.x,z:o.z,a:o.a,w:o.w+Math.min(.55,o.h*lean*.32),d:o.d+Math.min(.55,o.h*lean*.32)};\n}\nfunction cc101SolidProps(test){return localProps(test.x,test.z,6).filter(o=>o.y<1.6&&!cc801LooseLamp(o)&&overlaps(test,cc101PropShape(o)));}\nconst cc101OriginalProps=hitStreetProps;\nhitStreetProps=function(c,test){\n if(c!==car)return cc101OriginalProps(c,test);\n const hits=cc101SolidProps(test).filter(o=>!cc101Retreat(c,test,cc101PropShape(o)));\n if(hits.some(o=>o.fixed||o.kind==='tree'))return false;\n for(const o of hits){\n  const speed=Math.abs(c.v);\n  if(speed<.04&&D(c,test)<.001)continue;\n  if(!o.moving||performance.now()-(o.cc101PushAt||0)>100){\n   o.cc101PushAt=performance.now();knockProp(o,c,Math.max(1.2,speed));\n   c.v*=o.kind==='lamp'?.80:o.kind==='bench'?.87:.97;\n  }\n }\n return true;\n};\npropHits=function(test){return cc101SolidProps(test);};\nfunction cc101Embedded(c,test=c){\n return blocks.some(o=>(o.h??1)>.18&&overlaps(test,o))||cars.some(o=>o!==c&&overlaps(test,o))||cc101SolidProps(test).some(o=>o.fixed||o.kind==='tree')||ccSignals().placed.some(o=>o.brokenAt===null&&overlaps(test,o));\n}\nfunction cc101Recover(c,dt,th){\n if(c!==car||mpPassenger||race||c.cc93Wreck||c.airborne||c.loop||(c.airY||0)>.2||Math.abs(th)<.1||!cc93Land(c.x,c.z)){c.cc101Stuck=0;return;}\n if(!cc101Embedded(c)){c.cc101Stuck=0;return;}\n c.cc101Stuck=(c.cc101Stuck||0)+dt;\n if(c.cc101Stuck<.40||Math.abs(c.v)>1.3)return;\n const a=c.a+(th<0?Math.PI:0);\n for(const r of [.12,.24,.4,.6,.85,1.15,1.5,2,2.5])for(const d of [0,.45,-.45,.9,-.9,1.57,-1.57,2.35,-2.35,Math.PI]){\n  const x=c.x+Math.sin(a+d)*r,z=c.z+Math.cos(a+d)*r,test={...c,x,z};\n  if(!cc93Land(x,z)||cc101Embedded(c,test))continue;\n  c.x=x;c.z=z;c.v=0;c.cc77Heading=c.a;c.cc101Stuck=0;return;\n }\n}\nconst cc101Drive=driveStep;driveStep=function(c,dt,th){cc101Recover(c,dt,th);return cc101Drive(c,dt,th);};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('10.1 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 10.2 shore and collision recovery.
for _old, _new, _count in [
    ("!cc93Land(x,z)||wall||other", "!cc102Bounds(c,x,z)||wall||other", 1),
    ("Coast City OneWorld 10.1 – 3D-Open-World-Spiel", "Coast City OneWorld 10.2 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 10.2: shore access and non-sticky vehicle contacts. */\nfunction cc102Bounds(c,x,z){return cc93Land(x,z)||(c===car&&!mpPassenger&&!race&&Math.abs(x)<800&&Math.abs(z)<850);}\nfunction cc102Score(c,test){\n let score=0;\n for(const o of blocks){if((o.h??1)<=.18||Math.abs(test.x-o.x)>(o.w||0)/2+4||Math.abs(test.z-o.z)>(o.d||0)/2+4)continue;score+=cc101Depth(test,o);}\n for(const o of cars){if(o===c||D(test,o)>8)continue;score+=cc101Depth(test,o);}\n for(const o of localProps(test.x,test.z,6)){if(!o.fixed&&o.kind!=='tree'||o.y>=1.6)continue;score+=cc101Depth(test,cc101PropShape(o));}\n for(const o of ccSignals().placed){if(o.brokenAt===null&&D(test,o)<5)score+=cc101Depth(test,o);}\n return score;\n}\nfunction cc102Retreat(c,test,o){\n const old=cc101Depth(c,o),next=cc101Depth(test,o);\n if(old<=0)return false;\n if(next<old-1e-6)return true;\n return next<=old+1e-6&&Math.hypot(test.x-o.x,test.z-o.z)>Math.hypot(c.x-o.x,c.z-o.z)+1e-6;\n}\ncc101Retreat=cc102Retreat;\nconst cc102Props=hitStreetProps;\nhitStreetProps=function(c,test){\n if(c!==car)return cc102Props(c,test);\n const hits=cc101SolidProps(test);\n for(const o of hits){\n  const shape=cc101PropShape(o);\n  if(o.fixed||o.kind==='tree'){if(!cc102Retreat(c,test,shape))return false;continue;}\n  if(cc102Retreat(c,test,shape))continue;\n  const now=performance.now(),speed=Math.abs(c.v||0);\n  if(!o.moving||now-(o.cc102PushAt||0)>110){o.cc102PushAt=now;knockProp(o,c,Math.max(1.2,speed));c.v*=o.kind==='bench'?.90:.98;}\n }\n return true;\n};\ncc101Recover=function(c,dt,th){\n if(c!==car||mpPassenger||race||c.cc93Wreck||c.airborne||c.loop||(c.airY||0)>.2||Math.abs(th)<.1){c.cc102Blocked=0;return;}\n const score=cc102Score(c,c);\n if(score<.001){c.cc102Blocked=0;c.cc102Safe={x:c.x,z:c.z,a:c.a};return;}\n c.cc102Blocked=(c.cc102Blocked||0)+dt;\n if(c.cc102Blocked<.20)return;\n const a=c.a+(th<0?Math.PI:0);\n let candidate=null,best=score;\n for(const r of [.12,.24,.42,.65,.95,1.3,1.8,2.4,3.2]){\n  for(const d of [0,.5,-.5,1,-1,1.57,-1.57,2.3,-2.3,Math.PI]){\n   const x=c.x+Math.sin(a+d)*r,z=c.z+Math.cos(a+d)*r,test={x,z,a:c.a,w:c.w,d:c.d};\n   if(!cc102Bounds(c,x,z))continue;\n   const q=cc102Score(c,test);\n   if(q<best-1e-5){best=q;candidate=test;}\n   if(q<.001)break;\n  }if(best<.001)break;\n }\n if(candidate){c.x=candidate.x;c.z=candidate.z;c.v=0;c.cc77Heading=c.a;c.cc102Blocked=0;return;}\n const p=c.cc102Safe;if(p&&D(c,p)<4&&cc102Bounds(c,p.x,p.z)&&cc102Score(c,{...c,...p})<.001){Object.assign(c,p);c.v=0;c.cc77Heading=c.a;c.cc102Blocked=0;}\n};\nconst cc102Crash=cc84Crash;\ncc84Crash=function(c,x,z,a){\n const test={x,z,a,w:c.w,d:c.d};\n const hard=blocks.some(o=>(o.h??1)>.18&&Math.min(o.w||0,o.d||0)>.8&&cc101Blocks(c,test,o,true))||cars.some(o=>o!==c&&cc101Blocks(c,test,o,true));\n if(!hard)return false;\n return cc102Crash(c,x,z,a);\n};\nconst cc102Water=cc93WaterStep;\ncc93WaterStep=function(c,x,z,a){\n if(c!==car||mpPassenger||race||c.cc93Wreck)return false;\n if(!cc102Bounds(c,x,z)||cc93Land(x,z))return false;\n if(!cc100FullyWet(c,x,z,a))return false;\n return cc102Water(c,x,z,a);\n};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('10.2 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 10.3 aim-only firing.
for _old, _new, _count in [
    ("requestAnimationFrame(frame);\n</script>", "\n/* 10.3: aim before firing, all local and multiplayer shots. */\nconst cc103Shoot=shoot;\nshoot=function(){if(typeof ccPeaceTakePhoto==='undefined'&&weapon>0&&!aim){input.fire=false;return;}return cc103Shoot();};\n\nrequestAnimationFrame(frame);\n</script>", 1),
    ("Coast City OneWorld 10.2 – 3D-Open-World-Spiel", "Coast City OneWorld 10.3 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('10.3 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# 12.0 Bay District — applied after the historical patch chain.
for _old, _new in [
    ("function sample(e,s,lane=2.7)", "if(region===0){const zs=[-225,-120,-30,55,125],westIsland=zs.map(z=>addNode(270,z)),eastIsland=zs.map(z=>addNode(325,z));for(let i=0;i<zs.length;i++){road(westIsland[i],eastIsland[i],0);if(i){road(westIsland[i-1],westIsland[i],0);road(eastIsland[i-1],eastIsland[i],0);}}road(4,westIsland[1],0);road(14,westIsland[3],0);}\nfunction sample(e,s,lane=2.7)"),
    ("const ground=m.upload();", "if(region===0)cc12IslandGround(m);const ground=m.upload();"),
    ("const cityShadows=shadeMesh.upload();return {", "if(region===0)cc12IslandGeometry(chunks,blocks,roadDist);const cityShadows=shadeMesh.upload();return {"),
    ("return cc84ParkBounds(x,z)||(x>=-370&&x<=195", "return (regionIndex===0&&cc12IslandLand(x,z))||cc84ParkBounds(x,z)||(x>=-370&&x<=195"),
    ("cash+=Math.round(d*2);notice('STUNT · '+Math.round(d)+' m Sprung');", "const reward=c.stuntJump.ringHit?250:100;cash+=reward;notice('STUNT · +
HTML_ETAG='"'+hashlib.sha256(HTML).hexdigest()+'"'
HTML_GZIP_ETAG='"'+hashlib.sha256(HTML_GZIP).hexdigest()+'"'

# The peaceful edition is derived from the same world, without weapon gameplay.
def peaceful_html(source):
    changes = [
        (b"heading('Spiel');add('Handy','phonebtn');", b"heading('Spiel');add('Coast Life / Hauptstory',null,ccPeaceOpen);add('Handy','phonebtn');"),
        (b"add('Ausr\xc3\xbcstung','weapons');", b""),
        (b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction','pushbtn'];", b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction'];"),
        (b"aimButton.textContent=weapon?'ZIELEN':'BOXEN';aimButton.setAttribute('aria-pressed',String(!!aim&&!!weapon));", b"aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));"),
        (b"if(window.cc76Compact||dot3D)return;", b"if(window.cc76Compact)return;"),
        (b'coast-city-save-v1', b'coast-city-peaceful-save-v1'),
        (b'function active(){return ', b'function active(){return !window.ccPeaceMenuOpen&&'),
        (b"function clearCar(c,x,z,a,impact=false){", b"function ccPeaceDepth(a,b){let axes=o=>{let h=o.a||0;return [[Math.cos(h),-Math.sin(h)],[Math.sin(h),Math.cos(h)]]},A=axes(a),B=axes(b),d=[b.x-a.x,b.z-a.z],depth=Infinity;for(let q of [...A,...B]){let n=a.w/2*Math.abs(dot(A[0],q))+a.d/2*Math.abs(dot(A[1],q))+b.w/2*Math.abs(dot(B[0],q))+b.d/2*Math.abs(dot(B[1],q))-Math.abs(dot(d,q));if(n<=0)return 0;depth=Math.min(depth,n);}return depth;} function ccPeaceBlocks(c,test,o){if(!overlaps(test,o))return false;if(c===car){let before=ccPeaceDepth(c,o);if(before>0&&ccPeaceDepth(test,o)<before-.00001)return false;}return true;} function clearCar(c,x,z,a,impact=false){"),
        (b"wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));", b"wall=blocks.find(o=>(o.h??1)>.18&&ccPeaceBlocks(c,test,o)),other=cars.find(o=>o!==c&&ccPeaceBlocks(c,test,o));"),
        (b"if(!impact||Math.abs(c.v)<2.5)return false;", b"if(overlaps(c,p)&&ccPeaceDepth(test,p)<ccPeaceDepth(c,p))continue;if(!impact)return false;"),
        (b"if(hits.some(o=>o.fixed||(o.kind==='lamp'&&!o.moving&&Math.abs(c.v)<5)))return false;for(let o of hits){if(Math.abs(c.v)<.7)return false;knockProp(o,c,Math.abs(c.v));", b"hits=hits.filter(o=>!overlaps(c,propShape(o))||ccPeaceDepth(test,propShape(o))>=ccPeaceDepth(c,propShape(o))-.00001);if(hits.some(o=>o.fixed))return false;for(let o of hits){knockProp(o,c,Math.max(1.2,Math.abs(c.v)));"),
        (b".find(p=>boxHit(p.x,p.z,.4,{...car,x,z,a}))", b".find(p=>p.hp>0&&!p.dead&&boxHit(p.x,p.z,.4,{...car,x,z,a}))"),
        (b"if(!p.stun&&speed>3){npcHit(p,25,'vehicle');", b"if(false){npcHit(p,25,'vehicle');"),
        (b'weapon=1', b'weapon=0'),
        (b'weapon=i;closeWheel()', b'weapon=0;closeWheel()'),
        (b'weapon=(weapon+d+5)%5;openWheel()', b'weapon=0;closeWheel()'),
        (b'function shoot(){', b'function shoot(){ccPeaceTakePhoto();return;'),
        (b'function openWheel(){', b'function openWheel(){return;'),
        (b'function playerPunch(){', b'function playerPunch(){return false;'),
        (b'function playerShove(){', b'function playerShove(){return false;'),
        (b'function combatNPC(p,dt){', b'function combatNPC(p,dt){return false;'),
        (b'function pursuit(dt){', b'function pursuit(dt){wanted=0;guards=[];policeHeli=null;return;'),
        (b'function mpReceiveHit(d){', b'function mpReceiveHit(d){return;'),
        (b'weapon:d.weapon', b'weapon:0'),
        (b's.weapon=clamp(Number(d.weapon)||0,0,4)', b's.weapon=0'),
    ]
    for old,new in changes:
        source=source.replace(old,new)
    style=b'<style>#weapons,#wheel,#cross,#punchbtn,#pushbtn{display:none!important}#ccPeaceFinder[hidden],#ccPeaceShutter[hidden]{display:none!important}#ccPeaceHub,#ccPeaceTourButton,#ccPeaceTask,#ccPeaceStoryBar,#ccPeaceShutter{display:none!important}body.ccPeacePlaying #sideActions,body.ccPeacePlaying #cc7tools,body.ccPeacePlaying #cc5HUD,body.ccPeacePlaying #gameSpeed,body.ccPeacePlaying #lock,body.ccPeacePlaying #recover,body.ccPeacePlaying #camera,body.ccPeacePlaying #phonebtn,body.ccPeacePlaying #ccChatToggle,body.ccPeacePlaying #cc6open,body.ccPeacePlaying #speed,body.ccPeacePlaying #releaseRank{display:none!important}#ccPeacePanel{touch-action:pan-y!important;-webkit-overflow-scrolling:touch}body.ccPeacePlaying #cc76mission{max-width:100%;overflow-wrap:break-word}</style>'
    script=b"""<script>
    document.title='Coast City - Peaceful Edition';
    (function(){
      function peacefulFrame(){
        weapon=0;shot=0;input.fire=false;wanted=0;
        if(wheelOpen)closeWheel();
        if(typeof onlinePeers!=='undefined')for(const peer of onlinePeers.values())peer.weapon=0;
        requestAnimationFrame(peacefulFrame);
      }
      requestAnimationFrame(peacefulFrame);
    })();
    </script>"""
    tour=b"""
const ccPeaceTour={points:[],index:0,region:-1,vehicle:null,done:0};
const ccPeaceTourButton=document.createElement('button');
ccPeaceTourButton.id='ccPeaceTourButton';
ccPeaceTourButton.textContent='ROADTRIP';
ccPeaceTourButton.style.cssText='position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:615;pointer-events:auto;background:#173b39;color:#fff;border:1px solid #78d6b7;border-radius:12px;padding:8px 13px;font:700 12px system-ui;max-width:48vw';
ccPeaceTourButton.hidden=true;
document.body.append(ccPeaceTourButton);
ccPeaceTourButton.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceTourButton.onclick=()=>{
 if(!active()||!car||race||roomAt||ccPeaceJob.kind)return;
 if(ccPeaceTour.points.length){extraGPS(ccPeaceTour.points[ccPeaceTour.index]);notice('ROADTRIP: Folge dem GPS');return;}
 const pts=expPoints(actor(),4,35);
 if(!pts){notice('Hier keine Tour verfuegbar.');return;}
 Object.assign(ccPeaceTour,{points:pts.map(p=>p.road),index:0,region:regionIndex,vehicle:car});
 extraGPS(ccPeaceTour.points[0]);notice('ROADTRIP gestartet: 4 Stationen, $600 Belohnung');
};
function ccPeaceTourTick(){
 const t=ccPeaceTour,show=scene==='play'&&!!car&&!race&&!mapOpen&&!phoneOpen&&!roomAt&&!vehicleEntry&&active();
 ccPeaceTourButton.hidden=true;
 if(!t.points.length){ccPeaceTourButton.textContent='ROADTRIP';return;}
 if(t.region!==regionIndex){t.points=[];way=null;return;}
 const target=t.points[t.index],distance=Math.round(D(actor(),target));
 ccPeaceTourButton.textContent='TOUR '+(t.index+1)+'/4 | '+distance+' m';
 if(!show||D(car,target)>9||Math.abs(car.v)>3)return;
 t.index++;cash+=150;
 if(t.index===t.points.length){t.done++;t.points=[];way=null;ccPeaceAward(100,'tours');notice('ROADTRIP beendet! $600 verdient');return;}
 extraGPS(t.points[t.index]);notice('Station '+t.index+'/4 erreicht | +$150');
}

let ccPeacePhotoMode=false,ccPeacePhotoAt=-10000,ccPeacePhotoCount=0;
const ccPeaceSubjects=new Set();
const ccPeaceFinder=document.createElement('div'),ccPeaceShutter=document.createElement('button');
ccPeaceFinder.id='ccPeaceFinder';ccPeaceShutter.id='ccPeaceShutter';
ccPeaceFinder.hidden=ccPeaceShutter.hidden=true;
ccPeaceFinder.style.cssText='position:fixed;inset:23% 26%;z-index:610;border:2px solid #ffffffb0;border-radius:12px;pointer-events:none;color:white;text-shadow:0 1px 5px black;text-align:center;display:flex;align-items:flex-end;justify-content:center;padding:8px;font:700 13px system-ui';
ccPeaceShutter.style.cssText='position:fixed;z-index:616;right:calc(var(--right,18px) + var(--u,60px) + 10px);bottom:calc(var(--bottom,18px) + var(--u,60px) + 10px);width:clamp(54px,11dvh,72px);height:clamp(54px,11dvh,72px);border:3px solid white;border-radius:50%;background:#167f70;color:white;font:700 11px system-ui;touch-action:none';
ccPeaceShutter.textContent='FOTO';
document.body.append(ccPeaceFinder,ccPeaceShutter);
const ccPeacePhotoButton=$('aim');
ccPeacePhotoButton.addEventListener('click',e=>{
 e.preventDefault();e.stopImmediatePropagation();
 if(!active()||car)return;
 ccPeacePhotoMode=!ccPeacePhotoMode;aim=ccPeacePhotoMode;input.fire=false;
 if(ccPeacePhotoMode)notice('FOTOMODUS: Motiv anvisieren und auf das Bild tippen');
},true);
ccPeaceShutter.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceShutter.onclick=e=>{e.stopPropagation();ccPeaceTakePhoto();};
function ccPeaceSubject(){
 if(roomAt)return {name:roomAt.name||'Innenraum',key:regionIndex+':room:'+roomAt.type+':'+roomAt.x+':'+roomAt.z};
 const cam=camera(),f=norm(sub(cam.t,cam.e)),items=[];
 for(const o of shops)items.push({o,y:Math.max(1,(o.h||2)*.5),name:o.name||'Stadtmotiv',key:'place:'+o.x+':'+o.z});
 for(const o of cars)if(o!==car)items.push({o,y:1,name:'Auto',key:'car:'+Math.round(o.x/35)+':'+Math.round(o.z/35)+':'+o.kind});
 for(const o of (regionWorld.animals||[]))items.push({o,y:.65,name:o.name||'Tier',key:'animal:'+o.type+':'+Math.round(o.x/45)+':'+Math.round(o.z/45)});
 let best=null,score=0;
 for(const i of items){
   const v=sub([i.o.x,i.y,i.o.z],cam.e),d=Math.hypot(...v);if(d<2||d>65)continue;
   const alignment=dot(f,v)/d;if(alignment<.96)continue;
   if(blocks.some(b=>b!==i.o&&b.h>1&&[.25,.5,.75].some(k=>cam.e[1]+v[1]*k<b.h&&boxHit(cam.e[0]+v[0]*k,cam.e[2]+v[2]*k,.05,b))))continue;
   const value=alignment-.001*d;if(value>score){score=value;best=i;}
 }
 return best?{name:best.name,key:regionIndex+':'+best.key}:null;
}
function ccPeaceTakePhoto(){
 if(!ccPeacePhotoMode||!active()||car||performance.now()-ccPeacePhotoAt<850)return;
 ccPeacePhotoAt=performance.now();
 const subject=ccPeaceSubject(),name=subject?.name||'Freies Stadtfoto';
 if(!lifeCapture(name+' #'+(ccPeacePhotoCount+1))){notice('Foto konnte nicht gespeichert werden');return;}
 ccPeacePhotoCount++;
 ccPeaceFinder.animate([{background:'rgba(255,255,255,.9)'},{background:'transparent'}],{duration:240});
 if(subject&&!ccPeaceSubjects.has(subject.key)){
   ccPeaceSubjects.add(subject.key);cash+=75;ccPeaceAward(35,'photos');
   let bonus=ccPeaceSubjects.size%5===0?250:0;cash+=bonus;
   notice('NEUES MOTIV: '+name+' | +$75'+(bonus?' + $250 Fotobonus':''));
 }else notice('Foto gespeichert - Handy / Galerie');
}
let ccPeaceLastScan=0;
function ccPeacePhotoTick(){
 const show=active()&&!car&&!vehicleEntry;
 if(!show)ccPeacePhotoMode=false;
 aim=show&&ccPeacePhotoMode;
 ccPeacePhotoButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 ccPeacePhotoButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 ccPeaceFinder.hidden=!show||!ccPeacePhotoMode;ccPeaceShutter.hidden=true;
 if(show&&ccPeacePhotoMode&&performance.now()-ccPeaceLastScan>180){
   ccPeaceLastScan=performance.now();const s=ccPeaceSubject();ccPeaceFinder.textContent=s?(ccPeaceSubjects.has(s.key)?s.name+' | fotografiert':s.name+' | neues Motiv +$75'):'Motiv suchen | '+ccPeaceSubjects.size+' entdeckt';
   ccPeaceFinder.style.borderColor=s?'#70efad':'#ffffffb0';
 }
}


window.ccPeaceMenuOpen=false;
const ccPeaceProfile={xp:0,photos:0,tours:0,deliveries:0,walks:0,places:[],chapter:0,festival:false};
try{const saved=JSON.parse(localStorage.getItem('cc-peaceful-career-v2')||'null');if(saved){for(const k of ['xp','photos','tours','deliveries','walks'])ccPeaceProfile[k]=Math.max(0,Number(saved[k])||0);ccPeaceProfile.chapter=Math.max(0,Math.min(6,Math.floor(Number(saved.chapter)||0)));ccPeaceProfile.festival=saved.festival===true;ccPeaceProfile.places=Array.isArray(saved.places)?saved.places.filter(v=>typeof v==='string').slice(0,100):[];for(const k of (Array.isArray(saved.subjects)?saved.subjects:[]).slice(0,500))if(typeof k==='string')ccPeaceSubjects.add(k);}}catch(e){}
function ccPeaceSave(){try{localStorage.setItem('cc-peaceful-career-v2',JSON.stringify({...ccPeaceProfile,subjects:[...ccPeaceSubjects].slice(-500)}));}catch(e){}}
function ccPeaceLevel(){return 1+Math.floor(ccPeaceProfile.xp/200);}
function ccPeaceAward(xp,kind){const old=ccPeaceLevel();ccPeaceProfile.xp+=xp;if(kind)ccPeaceProfile[kind]=(ccPeaceProfile[kind]||0)+1;ccPeaceSave();if(ccPeaceLevel()>old)notice('NEUES LEVEL: '+ccPeaceLevel());}
const ccPeaceJob={kind:'',points:[],index:0,region:-1,paid:0};
const ccPeaceHub=document.createElement('button'),ccPeacePanel=document.createElement('section'),ccPeaceTask=document.createElement('div');
ccPeaceHub.id='ccPeaceHub';ccPeacePanel.id='ccPeacePanel';ccPeaceTask.id='ccPeaceTask';
ccPeaceHub.hidden=ccPeacePanel.hidden=ccPeaceTask.hidden=true;
const ccPeaceCSS=document.createElement('style');ccPeaceCSS.textContent='#ccPeaceHub[hidden],#ccPeacePanel[hidden],#ccPeaceTask[hidden],#ccPeaceTourButton[hidden]{display:none!important}#ccPeaceHub{position:fixed;z-index:616;left:50%;bottom:max(10px,env(safe-area-inset-bottom));transform:translateX(-50%);border:1px solid #70d5b6;border-radius:12px;padding:8px 13px;background:#102e35ed;color:#effffb;font:700 12px system-ui;touch-action:manipulation}#ccPeaceTask{position:fixed;z-index:600;top:44px;left:50%;transform:translateX(-50%);max-width:48vw;text-align:center;padding:6px 10px;background:#102e35d9;color:white;border-radius:8px;font:600 11px system-ui;pointer-events:none}#ccPeacePanel{position:fixed;z-index:1500;inset:5% max(8%,12px);max-width:620px;margin:auto;background:#10232df5;color:#f0fff9;border:1px solid #507a78;border-radius:18px;padding:16px;overflow:auto;touch-action:pan-y;overscroll-behavior:contain;font:14px system-ui;box-sizing:border-box}#ccPeacePanel h2{margin:0 0 8px}#ccPeacePanel p{color:#c1d9d4;line-height:1.4;margin:8px 0}#ccPeacePanel button{display:block;width:100%;margin:7px 0;padding:12px;text-align:left;border-radius:9px;border:1px solid #426964;background:#1a3b43;color:white;font:600 14px system-ui}#ccPeacePanel button:disabled{opacity:.42}#ccPeacePanel progress{width:100%;height:12px;accent-color:#68dbac}';
document.head.append(ccPeaceCSS);document.body.append(ccPeaceHub,ccPeacePanel,ccPeaceTask);
for(const el of [ccPeaceHub,ccPeacePanel]){el.addEventListener('pointerdown',e=>e.stopPropagation());el.addEventListener('wheel',e=>e.stopPropagation(),{passive:true});}
function ccPeaceClose(){window.ccPeaceMenuOpen=false;ccPeacePanel.hidden=true;resetInput();}
function ccPeaceOpen(){if(!active())return;resetInput();unlock();ccPeacePhotoMode=false;aim=false;window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeaceBuildHub();}
ccPeaceHub.onclick=ccPeaceOpen;
window.addEventListener('keydown',e=>{if(window.ccPeaceMenuOpen&&e.key==='Escape'){e.stopImmediatePropagation();ccPeaceClose();}},true);
function ccPeaceStartJob(kind){
 if(ccPeaceJob.kind||ccPeaceTour.points.length||roomAt||race||scene!=='play')return;
 if(kind==='delivery'&&!car)return;
 if(kind==='walk'&&car)return;
 const pts=expPoints(actor(),kind==='delivery'?3:4,kind==='delivery'?35:18);
 if(!pts){ccPeaceClose();notice('Keine passenden Ziele in der Umgebung');return;}
 Object.assign(ccPeaceJob,{kind,points:pts.map(p=>kind==='delivery'?p.road:p),index:0,region:regionIndex,paid:0});
 extraGPS(ccPeaceJob.points[0]);ccPeaceClose();notice(kind==='delivery'?'Kurierdienst gestartet':'Entdeckungstour gestartet');
}
function ccPeaceRescue(){
 if(!car||roomAt||race)return false;
 const c=car,old={x:c.x,z:c.z,a:c.a};
 for(const radius of [1.5,2.5,4,6,9,12]){
  for(const off of [Math.PI,0,Math.PI/2,-Math.PI/2,.7,-.7,2.4,-2.4]){
   const x=old.x+Math.sin(old.a+off)*radius,z=old.z+Math.cos(old.a+off)*radius;
   const test={x,z,a:old.a,w:c.w,d:c.d};
   if(x<=-360||x>=172||Math.abs(z)>=360||blocks.some(o=>(o.h??1)>.18&&overlaps(test,o))||cars.some(o=>o!==c&&overlaps(test,o))||propHits(test).length||ccSignals().placed.some(o=>o.brokenAt===null&&overlaps(test,o)))continue;
   c.x=x;c.z=z;c.v=0;c.steer=0;c.cc77Heading=c.a;resetInput();return true;
  }
 }
 return false;
}

function ccPeaceGallery(){
 ccPeacePanel.replaceChildren();
 const back=document.createElement('button');back.textContent='ZURUECK ZU COAST LIFE';back.onclick=ccPeaceBuildHub;ccPeacePanel.append(back);
 const h=document.createElement('h2');h.textContent='DEINE FOTOS';ccPeacePanel.append(h);
 if(!lifeState.photos.length){const p=document.createElement('p');p.textContent='Noch keine Fotos. Benutze die Kamera beim Herumlaufen.';ccPeacePanel.append(p);return;}
 const grid=document.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px';
 for(const item of [...lifeState.photos].reverse()){const card=document.createElement('div'),image=document.createElement('img'),label=document.createElement('p');image.src=item.src;image.alt=item.name;image.style.cssText='display:block;width:100%;border-radius:8px';label.textContent=item.name;card.append(image,label);grid.append(card);}
 ccPeacePanel.append(grid);
}

function ccPeaceBuildHub(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 add('h2','COAST LIFE | LEVEL '+ccPeaceLevel());
 add('p','Dein Stadtleben. Keine Waffen, keine Kampfpunkte.');
 const progress=add('progress','');progress.max=200;progress.value=ccPeaceProfile.xp%200;
 add('p',ccPeaceProfile.xp+' XP | '+ccPeaceProfile.places.length+' Orte entdeckt | '+ccPeaceProfile.photos+' Fotomotive');
 button('ZURUECK ZUM SPIEL',ccPeaceClose);
 button('HAUPTSTORY | '+(ccPeaceProfile.festival?'ABGESCHLOSSEN':(ccPeaceProfile.chapter+1)+'/6'),ccPeaceStoryPage);
 button('KURIERDIENST | 3 Stopps | $450 + XP',()=>ccPeaceStartJob('delivery'),!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('STADTWANDERUNG | 4 Ziele | $320 + XP',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('ROADTRIP | 4 Stationen | $600',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!race);
 if(ccPeaceJob.kind||ccPeaceTour.points.length)button('GPS-AUFTRAG ABBRECHEN',()=>{ccPeaceJob.kind='';ccPeaceJob.points=[];ccPeaceTour.points=[];way=null;ccPeaceClose();notice('Auftrag beendet');});
 button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);
 button('PANNENHILFE | Auto aus Hindernis befreien',()=>{ccPeaceClose();notice(ccPeaceRescue()?'Fahrzeug befreit':'Kein freier Platz in der Naehe');},!car||!!race);
 add('p','PASS: '+ccPeaceProfile.deliveries+' Lieferungen | '+ccPeaceProfile.walks+' Wanderungen | '+ccPeaceProfile.tours+' Roadtrips');
 const missing=['residential','downtown','industrial','coast','forest','desert'].filter(k=>!ccPeaceProfile.places.includes(regionIndex+':'+k));
 add('p',missing.length?'Noch zu entdecken: '+missing.map(k=>realDistrictLabel(k)||k).join(', '):'Alle sechs Stadtviertel dieser Region entdeckt!');
}
let ccPeaceDiscoverAt=0;
function ccPeaceLifeTick(now){
 const show=active()&&!race&&!vehicleEntry;
 ccPeaceHub.hidden=true;ccPeaceHub.textContent='COAST LIFE | LV '+ccPeaceLevel();
 ccPeaceTask.hidden=true;
 if(window.ccPeaceMenuOpen)return;
 if(!show)return;
 if(!roomAt&&now-ccPeaceDiscoverAt>1500){
  ccPeaceDiscoverAt=now;const a=actor(),d=realDistrict(a.x,a.z),key=regionIndex+':'+d;
  if(d&&!ccPeaceProfile.places.includes(key)){ccPeaceProfile.places.push(key);ccPeaceAward(40);notice('NEUER ORT: '+realDistrictLabel(d)+' | +40 XP');}
 }
 const j=ccPeaceJob;if(!j.kind)return;
 if(j.region!==regionIndex){j.kind='';j.points=[];way=null;return;}
 const goal=j.points[j.index],distance=D(actor(),goal);
 ccPeaceTask.hidden=false;ccPeaceTask.textContent=(j.kind==='delivery'?'KURIER':'WANDERUNG')+' '+(j.index+1)+'/'+j.points.length+' | '+Math.round(distance)+' m';
 if(roomAt||j.kind==='delivery'&&(!car||Math.abs(car.v)>3)||j.kind==='walk'&&car||distance>(j.kind==='delivery'?9:5))return;
 const reward=j.kind==='delivery'?150:80;cash+=reward;j.index++;j.paid+=reward;
 if(j.index>=j.points.length){const kind=j.kind;ccPeaceAward(kind==='delivery'?120:90,kind==='delivery'?'deliveries':'walks');j.kind='';j.points=[];way=null;notice('AUFTRAG FERTIG | $'+j.paid+' verdient');return;}
 extraGPS(j.points[j.index]);notice('Station erreicht | +$'+reward);
}


const ccPeaceChapters=[
 {name:'Ankunft an der Kueste',story:'Mia braucht Hilfe: Das grosse Stadtfest am Luna Pier soll wieder stattfinden. Melde dich zuerst im Hafenbuero, um das Projekt zu starten.',goal:'Zum Harbor Office gehen',visit:'harbor',reward:250},
 {name:'Die Vorbereitungen',story:'Die Stadt braucht Material fuer das Fest. Liefere die Pakete aus und baue dir einen Ruf als zuverlaessiger Kurier auf.',goal:'2 Kurierauftraege abschliessen',stat:'deliveries',need:2,job:'delivery',reward:400},
 {name:'Eine Stadt im Rampenlicht',story:'Mia moechte Bilder fuer die Einladung zum Fest. Fotografiere verschiedene Motive in der Stadt.',goal:'5 verschiedene Fotomotive entdecken',stat:'photos',need:5,reward:500},
 {name:'Die Menschen der Stadt',story:'Das Fest soll alle Viertel zusammenbringen. Erkunde die Stadt und lerne ihre Umgebung kennen.',goal:'4 Stadtviertel in Coast City entdecken',stat:'districts',need:4,job:'walk',reward:600},
 {name:'Die letzte Probefahrt',story:'Die Vorbereitungen laufen. Pruefe die Feststrecke und erledige einen Roadtrip sowie eine Stadtwanderung.',goal:'1 Roadtrip und 1 Stadtwanderung abschliessen',stat:'routes',need:2,reward:750},
 {name:'Das grosse Stadtfest',story:'Alle Vorbereitungen sind geschafft. Kehre zum Luna Pier Park zurueck und eroeffne das Stadtfest.',goal:'Zu Fuss zum Luna Pier Park gehen',visit:'park',reward:5000}
];
const ccPeaceStoryBar=document.createElement('div');ccPeaceStoryBar.id='ccPeaceStoryBar';ccPeaceStoryBar.hidden=true;
ccPeaceStoryBar.style.cssText='position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:598;background:#102e35e8;border:1px solid #477f74;border-radius:10px;padding:6px 12px;color:#effffb;font:600 11px system-ui;text-align:center;max-width:48vw;pointer-events:none';
document.body.append(ccPeaceStoryBar);
function ccPeaceStoryProgress(c){if(c.stat==='districts')return ccPeaceProfile.places.filter(k=>k.startsWith('0:')).length;if(c.stat==='routes')return Number(ccPeaceProfile.tours>0)+Number(ccPeaceProfile.walks>0);return ccPeaceProfile[c.stat]||0;}
function ccPeaceStoryLocation(c){return regionIndex===0?shops.find(o=>o.type===c.visit)?.door:null;}
function ccPeaceStoryPage(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 button('ZURUECK ZU COAST LIFE',ccPeaceBuildHub);
 add('h2','COAST CITY | DAS STADTFEST');
 const prog=add('progress','');prog.max=6;prog.value=ccPeaceProfile.chapter;
 add('p',ccPeaceProfile.chapter+' von 6 Kapiteln abgeschlossen');
 if(ccPeaceProfile.festival){
  add('h2','STORY ABGESCHLOSSEN');
  add('p','Du hast das Stadtfest ermoeglicht und bist Ehrenbuerger von Coast City. Dein Abenteuer geht im freien Spiel weiter.');
  button('FREI WEITERSPIELEN',ccPeaceClose);return;
 }
 const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 add('h3','KAPITEL '+(ccPeaceProfile.chapter+1)+' | '+c.name);
 add('p',c.story);add('p','ZIEL: '+c.goal+(c.stat?' | '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:''));
 add('p','Belohnung: $'+c.reward);
 if(c.visit){
  const pos=ccPeaceStoryLocation(c);
  button(pos?'GPS ZUM ZIEL':'ZUERST NACH COAST CITY ZURUECKKEHREN',()=>{if(pos){extraGPS(pos);ccPeaceClose();}},!pos||!!ccPeaceJob.kind||!!ccPeaceTour.points.length);
 }
 if(c.job)button(c.job==='delivery'?'KURIER STARTEN (IM AUTO)':'STADTWANDERUNG STARTEN (ZU FUSS)',()=>ccPeaceStartJob(c.job),!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||(c.job==='delivery'?!car:!!car));
 if(c.stat==='photos')button('KAMERA BENUTZEN',()=>{ccPeaceClose();notice('Tippe auf KAMERA und fotografiere neue Motive');});
 if(c.stat==='routes'){
  button('ROADTRIP STARTEN (IM AUTO)',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!roomAt);
  button('STADTWANDERUNG STARTEN',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt);
 }
 add('h3','DEIN WEG ZUM FEST');
 for(let i=0;i<ccPeaceChapters.length;i++)add('p',(i<ccPeaceProfile.chapter?'[FERTIG] ':i===ccPeaceProfile.chapter?'[AKTIV] ':'[GESPERRT] ')+(i+1)+'. '+ccPeaceChapters[i].name);
 button('WEITERSPIELEN',ccPeaceClose);
}
function ccPeaceStoryFinish(c){
 if(ccPeaceProfile.festival)return;
 ccPeaceProfile.chapter++;cash+=c.reward;
 if(ccPeaceProfile.chapter>=6){ccPeaceProfile.festival=true;ccPeaceProfile.chapter=6;}
 ccPeaceAward(ccPeaceProfile.festival?500:100);
 ccPeaceSave();
 notice(ccPeaceProfile.festival?'STORY ABGESCHLOSSEN | EHRENBUERGER | +$5000':'KAPITEL ABGESCHLOSSEN | +$'+c.reward);
 if(ccPeaceProfile.festival){
  releaseSave();
  resetInput();unlock();window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeacePanel.replaceChildren();
  const h=document.createElement('h2');h.textContent='STADTFEST EROEFFNET!';
  const t=document.createElement('p');t.textContent='Du hast Coast City zusammengebracht. Das Fest am Luna Pier ist bereit. Alle sechs Kapitel geschafft: $5.000, 500 XP und der Titel Ehrenbuerger. Danke, dass du diese Stadt zu einem besseren Ort gemacht hast.';
  const b=document.createElement('button');b.textContent='FREI WEITERSPIELEN';b.onclick=ccPeaceClose;ccPeacePanel.append(h,t,b);
 }
}
let ccPeaceStoryAt=0;
function ccPeaceStoryTick(now){
 const show=active()&&!race&&!ccPeacePhotoMode&&!ccPeaceJob.kind&&!ccPeaceTour.points.length;
 ccPeaceStoryBar.hidden=!show||ccPeaceProfile.festival;
 if(!show||ccPeaceProfile.festival||now-ccPeaceStoryAt<600)return;
 ccPeaceStoryAt=now;const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 const pos=c.visit?ccPeaceStoryLocation(c):null;
 ccPeaceStoryBar.textContent='STORY '+(ccPeaceProfile.chapter+1)+'/6 | '+c.goal+(c.stat?' '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:pos?' | '+Math.round(D(actor(),pos))+' m':'');
 if(c.visit){
  if(pos&&!roomAt&&!way)extraGPS(pos);
  if(pos&&!roomAt&&!car&&D(player,pos)<7){way=null;ccPeaceStoryFinish(c);}
 }else if(ccPeaceStoryProgress(c)>=c.need)ccPeaceStoryFinish(c);
}
const ccPeaceOriginalStart=$('start').onclick;
$('start').onclick=function(){
 if(scene==='pause')return ccPeaceOriginalStart.call(this);
 init(true);notice('HAUPTSTORY: Hilf Mia, das Stadtfest am Luna Pier zu ermoeglichen');
 if(active()){ccPeaceOpen();ccPeaceStoryPage();}
};
if(scene==='menu')$('start').textContent='HAUPTSTORY STARTEN';


function ccPeaceCompactTick(){
 const playing=scene==='play'&&!mapOpen&&!phoneOpen&&$('hud').style.display!=='none';
 document.body.classList.toggle('ccPeacePlaying',playing);
 if(!playing)return;
 if($('cc76more')){
  document.body.classList.add('cc76clean');
  document.body.classList.toggle('cc76driving',!!car);
 }
 const aimButton=$('aim');aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 const mission=$('cc76mission');
 if(mission){
  if(ccPeaceJob.kind)mission.textContent=ccPeaceTask.textContent;
  else if(ccPeaceTour.points.length)mission.textContent=ccPeaceTourButton.textContent;
  else if(!ccPeaceProfile.festival)mission.textContent=ccPeaceStoryBar.textContent;
  else mission.textContent='EHRENBUERGER | LEVEL '+ccPeaceLevel();
 }
}

const ccPeaceBaseFrame=gamePolishFrame;
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();ccPeaceLifeTick(now);ccPeaceStoryTick(now);ccPeaceCompactTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=30; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0
ISLAND_WORLDS={}
def island_leader(region):
    return next((k for k,p in PLAYERS.items() if not p.get('agent') and p['state']['region']==region),None)

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(airY=num(d.get('airY'),0,100),airPitch=num(d.get('airPitch'),-100,100),airRoll=num(d.get('airRoll'),-100,100),id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,MAX_PLAYERS)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),seatIndex=int(num(d.get('seatIndex'),-1,3,-1)),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,4)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear(); ISLAND_WORLDS.clear(); DAMAGE_WORLDS.clear(); SEAT_BOOK.clear(); NPC_WORLDS.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None


DAMAGE_WORLDS={}
def sync_damage(token,p,region,d,now):
    world=DAMAGE_WORLDS.setdefault(region,{'rev':0,'objects':{},'hits':{}})
    objects=world['objects'];hits=world['hits']
    for k,v in list(hits.items()):
        if now-v['at']>12:del hits[k]
    incoming=d.get('damage')
    for item in incoming[:48] if isinstance(incoming,list) else []:
        if not isinstance(item,dict):continue
        key=txt(item.get('id'),60);gen=int(num(item.get('g'),1,1000000000));claim=item.get('claim') is True
        if not key or not gen:continue
        kind=key[0];old=objects.get(key)
        row={'id':key,'g':gen,'owner':p['slot'],'at':now}
        if kind in ('p','s'):
            if not key[1:].isdigit() or int(key[1:])>100000:continue
            if old and old['token']==token and gen<old['g']:continue
            if not claim and (not old or old['token']!=token or old['g']!=gen):continue
            if kind=='p':
                v=item.get('values')
                if not isinstance(v,list) or len(v)!=12:continue
                row.update(values=[num(x,-1000,1000) for x in v],moving=item.get('moving') is True,knocked=item.get('knocked') is True)
            else:
                if old:continue
                row.update(fallA=num(item.get('fallA'),-100,100))
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='e' and claim:
            cid=txt(item.get('carId'),29);phase=int(num(item.get('phase'),1,2))
            if not cid or key!='e'+cid or old and old['phase']>=phase:continue
            row.update(carId=cid,phase=phase,x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000),a=num(item.get('a'),-100,100),wet=item.get('wet') is True,launched=item.get('launched') is True,panels=[num(v,0,100) for v in item['panels']] if isinstance(item.get('panels'),list) and len(item['panels'])==4 else [65,35,30,30],flight={k:num(item['flight'].get(k),-1000 if k in ('x','z') else -20,1000 if k in ('x','z') else 20) for k in ('x','z','a','vx','vz','vy','spin','roll','pitch')} if isinstance(item.get('flight'),dict) else None)
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='h' and claim:
            if old or len(objects)>=5000:continue
            cid=txt(item.get('carId'),29);prop=int(num(item.get('prop'),-1,100000,-1))
            if not cid and prop<0:continue
            row.update(carId=cid,prop=prop,u=num(item.get('u'),-3,3),v=num(item.get('v'),-3,3),y=num(item.get('y'),-1,4),tire=int(num(item.get('tire'),-1,3,-1)),glass=int(num(item.get('glass'),-1,3,-1)))
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='g' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            row.update(x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000));world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
        elif kind=='c' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            target=int(num(item.get('target'),1,MAX_PLAYERS));cid=txt(item.get('carId'),29)
            if not cid or not any(q['slot']==target and q['state']['region']==region for q in PLAYERS.values()):continue
            row.update(target=target,carId=cid,amount=num(item.get('amount'),0,100),zone=int(num(item.get('zone'),0,3)))
            world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
    cursor=int(num(d.get('damageCursor'),0,world['rev']))
    changes=sorted((v for v in [*objects.values(),*hits.values()] if v['rev']>cursor),key=lambda v:v['rev'])[:100]
    out=[dict({k:x for k,x in v.items() if k not in ('token','at')},age=max(0,now-v['at'])) for v in changes]
    return out, changes[-1]['rev'] if changes else world['rev']


SEAT_BOOK={}
def latest_player(p):
    return p.get('motion',p['state']) if p.get('motionAt',0)>=p['last'] else p['state']
def seat_cleanup(now):
    for key,res in list(SEAT_BOOK.items()):
        token,region,cid,idx=res['token'],key[0],key[1],key[2]
        p=PLAYERS.get(token)
        if p is None:
            del SEAT_BOOK[key];continue
        s=latest_player(p)
        if s['region']==region and s['seat']=='passenger' and s['carId']==cid and s.get('seatIndex')==idx and not s['dead']:
            res['until']=now+5
        elif now>res['until']:
            del SEAT_BOOK[key]
def seat_request(token,p,d,now):
    seat_cleanup(now)
    cid=txt(d.get('carId'),29);region=int(num(d.get('region'),0,3))
    if d.get('op')=='leave':
        for k,r in list(SEAT_BOOK.items()):
            if r['token']==token and k[:2]==(region,cid):del SEAT_BOOK[k]
        return 200,{'ok':True}
    if not cid or d.get('op')!='board':return 400,{'error':'Ungültiger Sitzplatz.'}
    s=latest_player(p)
    if s['region']!=region or s['dead'] or s['room'] or s['seat']!='foot':return 409,{'error':'Du musst neben dem Auto stehen.'}
    driver=next((v for k,q in PLAYERS.items() if k!=token and (v:=latest_player(q))['region']==region and v['visible'] and not v['dead'] and v['seat']=='driver' and v['carId']==cid),None)
    if driver is None:return 409,{'error':'Fahrer nicht verfügbar.'}
    pose=driver['drive'] or driver
    if math.hypot(s['x']-pose['x'],s['z']-pose['z'])>9 or abs(pose.get('v',0))>4 or pose.get('airY',0)>.7:return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
    for k,r in list(SEAT_BOOK.items()):
        if r['token']==token:
            if k[:2]==(region,cid):return 200,{'seatIndex':k[2]}
            del SEAT_BOOK[k]
    taken={k[2] for k in SEAT_BOOK if k[:2]==(region,cid)}
    for q in PLAYERS.values():
        v=latest_player(q)
        if v['region']==region and v['seat']=='passenger' and v['carId']==cid and not v['dead']:taken.add(v.get('seatIndex',-1))
    idx=next((i for i in (1,2,3) if i not in taken),None)
    if idx is None:return 409,{'error':'Auto voll (4/4).'}
    SEAT_BOOK[(region,cid,idx)]={'token':token,'until':now+5}
    return 200,{'seatIndex':idx}


NPC_WORLDS={}
def sync_npcs(token,p,region,d,now):
    w=NPC_WORLDS.setdefault(region,{'rev':0,'rows':{},'shots':[],'seq':0})
    rows=w['rows'];host=island_leader(region)
    incoming=d.get('npcRows')
    if token==host and isinstance(incoming,list):
        nxt={}
        for r in incoming[:140]:
            if not isinstance(r,list) or len(r)!=16:continue
            key=txt(r[0],40)
            if not key:continue
            h=num(r[5],0,100)
            if key in rows:h=min(h,rows[key][5])
            nxt[key]=[key,num(r[1],-1000,1000),num(r[2],-1000,1000),num(r[3],-100,100),int(num(r[4],0,100)),h,int(num(r[6],0,100)),num(r[7],-100,100),num(r[8],0,1),num(r[9],-2,2),num(r[10],0,20),int(num(r[11],0,10000)),num(r[12],0,1000),-1 if r[13]==-1 else 1,num(r[14],-100,100),int(h<=0)]
        w['rows']=rows=nxt;w['rev']+=1
    ev=d.get('npcEvents')
    for e in ev[:32] if isinstance(ev,list) else []:
        if not isinstance(e,list) or len(e)!=4 or type(e[0]) is not int or e[0]<=p.get('npcSeq',0):continue
        p['npcSeq']=e[0]
        if e[1]=='hit' and token!=host:
            key=txt(e[2],40);r=rows.get(key);s=p.get('motion',p['state'])
            if r is not None and math.hypot(s['x']-r[1],s['z']-r[2])<70:
                r[5]=max(0,r[5]-num(e[3],0,25));r[15]=int(r[5]<=0);w['rev']+=1
        elif e[1]=='shot':
            s=p.get('motion',p['state']);x=num(e[2],-1000,1000);z=num(e[3],-1000,1000)
            if math.hypot(s['x']-x,s['z']-z)<8:
                w['seq']+=1;w['shots'].append([w['seq'],p['slot'],x,z,now])
    w['shots']=[v for v in w['shots'][-100:] if now-v[4]<3]
    return {'npcRev':w['rev'],'npcRows':list(rows.values()) if d.get('npcKnown')!=w['rev'] else None,'npcShots':[v[:4] for v in w['shots'] if v[0]>num(d.get('npcShotAt'),0,1e12)]}

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':f'Die gemeinsame Welt ist voll ({MAX_PLAYERS}/{MAX_PLAYERS}).'}
            slot=next(i for i in range(1,MAX_PLAYERS+1) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if action=='seat':return seat_request(token,p,d,now)
        if action=='motion':
            if now-p.get('motionAt',0)<.035:return 429,{'error':'Zu viele Bewegungsanfragen'}
            p['motionAt']=p['seen']=now;p['motion']=state(d.get('state'))
            region=p['motion']['region']; peers=[]
            for k,q in PLAYERS.items():
                if k==token:continue
                stamp=q.get('motionAt',0);s=q.get('motion') if stamp>=q['last'] else q['state']
                if s is None:s=q['state'];stamp=q['last']
                if s['region']!=region:continue
                peers.append(dict(slot=q['slot'],netAt=max(stamp,q['last']),x=s['x'],z=s['z'],a=s['a'],region=s['region'],room=s['room'],seat=s['seat'],drive=s['drive']))
            damage,cursor=sync_damage(token,p,region,d,now)
            return 200,{'players':peers,'damage':damage,'damageCursor':cursor,**sync_npcs(token,p,region,d,now)}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        region=p['state']['region']
        regional_leader=island_leader(region)
        # Agents initially meet the lobby host; human players stay on their own island.
        if regional_leader is None and p.get('agent'):
            regional_leader=LEADER
            region=PLAYERS[LEADER]['state']['region']
        if regional_leader is None: regional_leader=LEADER
        if token==regional_leader:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                world={'region':region,'netAt':now,'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
                ISLAND_WORLDS[region]=(token,world)
                if token==LEADER:
                    if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],region)
                    WORLD=world
        cached=ISLAND_WORLDS.get(region)
        regional_world=cached[1] if cached and cached[0]==regional_leader else None
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if target['state']['region']!=p['state']['region']:continue
            if typ in ('claim','release') and target is not PLAYERS[regional_leader]:continue
            if typ=='claimResult' and token!=regional_leader:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[regional_leader]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent')),netAt=q['last']) for k,q in PLAYERS.items() if k!=token],'world':({k:v for k,v in regional_world.items() if k!='cars'} if regional_world and d.get('knownWorld')==regional_world.get('netAt') else regional_world),'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class LobbyServer(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        zipped=mime.startswith('application/json') and len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding','').lower()
        if zipped:body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if zipped:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu 30 Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'12.0','maxPlayers':MAX_PLAYERS,'htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/motion','/api/seat','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);LobbyServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+reward+' · '+Math.round(d)+' m');"),
    ("c.stuntJump={x:c.x,z:c.z};", "c.stuntJump={x:c.x,z:c.z,ring:!!p.ring,ringHit:false};"),
    ("{shirt:[.13,.32,.49],pants:[.13,.19,.25],skin:[.69,.47,.33],hair:[.085,.06,.045],style:0,build:1}", "{shirt:[.115,.245,.31],pants:[.105,.12,.135],skin:[.39,.24,.155],hair:[.035,.029,.026],style:0,build:1.10,wear:'jacket',haircut:'short',cc12:true}"),
    ("let shirt=o.shirt,pants=o.pants,skin=o.skin,hair=o.hair,shoe=[.055,.065,.075],sole=[.12,.13,.14];", "let shirt=o.shirt,pants=o.pants,skin=o.skin,hair=o.hair,shoe=o.cc12?[.82,.82,.78]:[.055,.065,.075],sole=o.cc12?[.62,.64,.61]:[.12,.13,.14];"),
    ("if(detail){box(.265,.862,0,.098,.032,.108,", "if(o.cc12){for(let side of [-1,1]){let ax=side*.265,fore=side>0?6:8;profile(ax,[[.83,.044,.049],[.91,.052,.059],[1.08,.063,.07],[1.12,.055,.061]],[.85,.85,.82],fore,.25);box(side*.074,1.285,.145,.096,.105,.017,shade(shirt,.90));box(side*.074,1.398,.135,.10,.045,.02,shade(shirt,.75));}box(0,1.05,.145,.034,.36,.015,shade(shirt,.68));box(0,1.43,.084,.085,.067,.018,[.83,.84,.80]);}if(detail){box(.265,.862,0,.098,.032,.108,"),
    ("const defaults={skin:2,hair:0,shirt:0,pants:0,haircut:'short',wear:'tee'", "const defaults={skin:4,hair:0,shirt:0,pants:1,haircut:'short',wear:'jacket'"),
    ("style:30,build:+l.build,wear:l.wear", "style:30,cc12:l.shirt===0&&l.wear==='jacket'&&l.skin===4,build:+l.build,wear:l.wear"),
    ("const lookKey=dot3D?'cc-look-dot':'cc-look';", "const lookKey=dot3D?'cc-look-dot':'cc-look-v12';"),
    ("if(custom)apply();", "if(custom)apply();else if(!dot3D)apply();"),
    ("requestAnimationFrame(frame);\n</script>", "\n/* COAST CITY 12 — BAY DISTRICT */\nfunction cc12IslandLand(x,z){return (x>=245&&x<=355&&z>=-255&&z<=155)||(x>=194&&x<245&&(Math.abs(z+120)<8||Math.abs(z-55)<8))||(x>=207&&x<=231&&Math.abs(z+120)<13);}\nfunction cc12IslandGround(m){\n const sand=[.86,.77,.57],green=[.40,.53,.30],pavement=[.57,.58,.54];\n m.floor(245,-255,355,155,.004,sand,33.1);m.floor(250,-248,343,148,.009,green,6);m.floor(343,-248,348,148,.016,pavement,9.6);\n m.floor(207,-133,231,-107,.008,green,6);\n for(const z of [-120,55]){m.floor(194,z-7.5,245,z+7.5,.015,[.52,.55,.56],9.6);}\n}\nfunction cc12IslandGeometry(chunks,blocks,roadDist){\n const glass=[.22,.40,.48],trim=[.83,.80,.71],dark=[.22,.29,.32],leaf=[.20,.42,.19];\n for(let z=-238;z<145;z+=26){const b=new Mesh();\n  for(const x of [256,296,341]){const w=x===296?15:8,d=14;if(roadDist(x,z)<Math.hypot(w,d)/2+.8)continue;const key=Math.abs(Math.sin(x*.17+z*.37));const h=x===296?12+key*19:5+key*8;\n   b.box(x,0,z,w,h,d,x===296?[.58,.65,.66]:[.86,.78,.65],x===296?33.7:33.5);blocks.push({x,z,w,d,h});\n   b.box(x,h,z,w+.28,.23,d+.28,trim);b.box(x,h+.23,z,w*.55,.55,d*.40,dark);\n   for(let y=1.1;y<h-1;y+=2.7){for(const side of [-1,1]){b.box(x,y,z+side*(d/2+.03),w*.79,1.42,.07,glass,4.2);b.box(x+side*(w/2+.04),y,z,.07,1.42,d*.72,glass,4.2);b.box(x,y-.13,z+side*(d/2+.12),w*.85,.12,.17,trim);}}\n   for(const side of [-1,1])b.box(x+side*w*.32,.15,z+d/2+.08,.15,h-.25,.12,trim);\n  }\n  for(const x of [251,349]){if(roadDist(x,z)>2.0){b.box(x,0,z,.28,4.7,.28,[.43,.31,.20]);blocks.push({x,z,w:.30,d:.30,h:4.7});for(let i=0;i<9;i++){let a=i*TAU/9,dx=Math.cos(a),dz=Math.sin(a);b.quad([x,4.65,z],[x+dx*1.6-dz*.45,5.25,z+dz*1.6+dx*.45],[x+dx*3.1,4.15,z+dz*3.1],[x+dx*1.6+dz*.45,5.25,z+dz*1.6-dx*.45],leaf);}}}\n  if(b.v.length)chunks.push({x:300,z,skyline:true,m:b.upload()});\n }\n for(const z of [-120,55]){const b=new Mesh();for(let x=196;x<245;x+=5){for(const side of [-1,1]){b.box(x,0,z+side*7.1,.20,.75,.20,trim);b.box(x+2.5,.68,z+side*7.1,5,.085,.12,trim);}}chunks.push({x:220,z,m:b.upload()});}\n}\nconst cc12MapView={x:-125,z:0,zoom:1,region:-1},cc12Mini={x:0,z:0,a:0,at:0,region:-1};\nlet cc12Layer=null,cc12LayerWorld=null,cc12DrawAt=0,cc12RouteNow=[],cc12RouteOld=[],cc12RouteKey='',cc12RouteAt=0;\nfunction cc12MapLayer(){\n if(cc12LayerWorld===regionWorld&&cc12Layer)return cc12Layer;\n const b=document.createElement('canvas');b.width=b.height=1700;const g=b.getContext('2d');g.fillStyle='#275261';g.fillRect(0,0,1700,1700);\n function rect(x,z,X,Z,col){g.fillStyle=col;g.fillRect(x+850,850-Z,X-x,Z-z);}\n const span=regionIndex===0?675:370;rect(-370,-span,195,span,'#65776a');rect(-370,-370,-165,-235,'#a18c69');rect(-370,105,-260,245,'#3f6653');rect(177,-span,195,span,'#ceb995');\n if(regionIndex===0){rect(-520,-150,-360,175,'#666c70');rect(245,-255,355,155,'#d7c6a4');rect(250,-248,343,148,'#758b73');rect(207,-133,231,-107,'#78917b');for(const z of [-120,55])rect(194,z-7.5,245,z+7.5,'#949e9f');}\n for(const o of [...extraBuildings,...shops,...(regionIndex===0?blocks.filter(o=>o.x>=245&&o.x<=355&&o.h>=4):[])])if(o.w&&o.d)rect(o.x-o.w/2,o.z-o.d/2,o.x+o.w/2,o.z+o.d/2,o.landmark?'#c5bca3':'#929c96');\n function roadsPass(color,width){g.lineJoin=g.lineCap='round';g.strokeStyle=color;for(const road of roads){g.beginPath();road.pts.forEach((p,i)=>i?g.lineTo(p.x+850,850-p.z):g.moveTo(p.x+850,850-p.z));g.lineWidth=road.w+width;g.stroke();}}\n roadsPass('#41494d',3);roadsPass('#e2e0d9',-1);\n cc12LayerWorld=regionWorld;cc12Layer=b;return b;\n}\nfunction cc12RoutePoints(dest){let a=[];for(const edge of route)for(const p of edge.p){if(!a.length||D(a[a.length-1],p)>.02)a.push(p);}if(dest){const n=nearestNode(dest);if(!a.length)a.push(n);if(D(a[a.length-1],dest)>.2)a.push(dest);}return a;}\nfunction cc12Trim(points,p){if(points.length<2)return points;let best=Infinity,idx=0,t0=0;for(let i=0;i<points.length-1;i++){let a=points[i],b=points[i+1],dx=b.x-a.x,dz=b.z-a.z,t=clamp(((p.x-a.x)*dx+(p.z-a.z)*dz)/(dx*dx+dz*dz||1),0,1),d=Math.hypot(p.x-a.x-t*dx,p.z-a.z-t*dz);if(d<best){best=d;idx=i;t0=t;}}let a=points[idx],b=points[idx+1];return [{x:mix(a.x,b.x,t0),z:mix(a.z,b.z,t0)},...points.slice(idx+1)];}\nfunction cc12SmoothLine(g,points,project,width,color,alpha){if(points.length<2||alpha<=0)return;const q=points.map(p=>project(p.x,p.z));g.save();g.globalAlpha=alpha;g.lineJoin=g.lineCap='round';g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(...q[0]);for(let i=1;i<q.length-1;i++){const a=q[i-1],b=q[i],c=q[i+1],l=Math.hypot(b[0]-a[0],b[1]-a[1])||1,r=Math.hypot(c[0]-b[0],c[1]-b[1])||1,d=Math.min(9,l*.35,r*.35);g.lineTo(b[0]+(a[0]-b[0])*d/l,b[1]+(a[1]-b[1])*d/l);g.quadraticCurveTo(b[0],b[1],b[0]+(c[0]-b[0])*d/r,b[1]+(c[1]-b[1])*d/r);}g.lineTo(...q[q.length-1]);g.stroke();g.restore();}\nconst cc12OldMap=drawMap;\ndrawMap=function(c,mini){\n if(!mini&&c.id!=='map')return cc12OldMap(c,mini);\n if(!player||!regionWorld)return;\n const now=performance.now(),g=c.getContext('2d'),W=c.width,H=c.height,p=roomAt?roomAt.door:actor(),base=Math.min(W,H)/(regionIndex===0?1500:820);\n if(cc12MapView.region!==regionIndex){Object.assign(cc12MapView,{x:regionIndex===0?-90:MAPCENTER,z:0,zoom:1,region:regionIndex});}\n let center=cc12MapView,a=0,k=base*center.zoom;\n if(mini){const dt=clamp((now-cc12Mini.at)/1000,0,.12),q=1-Math.exp(-dt*20);if(cc12Mini.region!==regionIndex||!cc12Mini.at||D(cc12Mini,p)>35)Object.assign(cc12Mini,{x:p.x,z:p.z,a:yaw,region:regionIndex});else{cc12Mini.x=mix(cc12Mini.x,p.x,q);cc12Mini.z=mix(cc12Mini.z,p.z,q);cc12Mini.a=turn(cc12Mini.a,yaw,q);}cc12Mini.at=now;center=cc12Mini;a=center.a;k=W/220;}\n const C=Math.cos(a),S=Math.sin(a);\n function project(x,z){let dx=x-center.x,dz=z-center.z;return mini?[W/2+(-C*dx+S*dz)*k,H/2-(S*dx+C*dz)*k]:[W/2+dx*k,H/2-dz*k];}\n g.fillStyle='#275261';g.fillRect(0,0,W,H);g.save();\n if(mini)g.transform(-C*k,-S*k,S*k,-C*k,W/2,H/2);else g.transform(k,0,0,-k,W/2,H/2);\n g.translate(-center.x,-center.z);g.scale(1,-1);g.drawImage(cc12MapLayer(),-850,-850,1700,1700);g.restore();\n const dest=way||target(),key=regionIndex+':'+routeKey+':'+(dest?Math.round(dest.x)+','+Math.round(dest.z):'');\n if(key!==cc12RouteKey){cc12RouteOld=cc12RouteNow;cc12RouteNow=cc12RoutePoints(dest);cc12RouteKey=key;cc12RouteAt=now;}\n const alpha=clamp((now-cc12RouteAt)/260,0,1);\n function paintRoute(r,op){const pts=cc12Trim(r,p);cc12SmoothLine(g,pts,project,mini?7:10,'#4d2779',op);cc12SmoothLine(g,pts,project,mini?4.3:6.5,'#c493ff',op);}\n if(alpha<1)paintRoute(cc12RouteOld,1-alpha);paintRoute(cc12RouteNow,alpha);\n if(race)cc12SmoothLine(g,race.course.points,project,mini?4:6,'#ffc76e',1);\n function point(o,col,r,label){if(!o||!Number.isFinite(o.x)||!Number.isFinite(o.z))return;let [x,y]=project(o.x,o.z);if(x<-10||y<-10||x>W+10||y>H+10)return;g.fillStyle=col;g.beginPath();g.arc(x,y,r,0,TAU);g.fill();if(label&&!mini){g.font='600 11px system-ui';g.fillStyle='#fff';g.strokeStyle='#23343a';g.lineWidth=3;g.strokeText(label,x+7,y-5);g.fillText(label,x+7,y-5);}}\n for(const s of shops)point(s.door,s===home?'#ffcf78':'#54d4c2',mini?3:4,!mini&&cc12MapView.zoom>1.3?s.name:'');\n if(!mini&&regionIndex===0){for(const [x,z,n] of [[-45,-50,'DOWNTOWN'],[300,-190,'BAY BEACH'],[300,110,'OCEAN DRIVE'],[220,-120,'VENETIAN BRIDGE'],[-445,0,'STUNTPARK']]){const [X,Y]=project(x,z);g.font='bold 11px system-ui';g.fillStyle='#f8f2d9';g.fillText(n,X,Y);}}\n if(dest)point(dest,'#d59aff',mini?5:6);for(const o of onlinePeers.values())if(o.region===regionIndex&&o.visible)point(o,'#5ff5f1',4,o.name||'Spieler '+o.slot);\n const [x,y]=project(p.x,p.z),f=project(p.x+Math.sin(p.a||0)*10,p.z+Math.cos(p.a||0)*10);g.save();g.translate(x,y);g.rotate(Math.atan2(f[1]-y,f[0]-x));g.fillStyle='#fff';g.strokeStyle='#17252b';g.lineWidth=1.5;g.beginPath();g.moveTo(10,0);g.lineTo(-6,5);g.lineTo(-3,0);g.lineTo(-6,-5);g.closePath();g.stroke();g.fill();g.restore();\n};\n(function cc12MapInput(){\n const c=$('map'),bar=$('mapbar'),ptr=new Map();let moved=false,prev=null;const hint=$('bigmap').querySelector('span');if(hint)hint.textContent='Ziehen zum Verschieben · Zwei Finger / Mausrad zum Zoomen · Tippen für GPS';\n c.style.touchAction='none';c.style.cursor='grab';c.onclick=null;\n function coord(e){const r=c.getBoundingClientRect();return {x:(e.clientX-r.left)*c.width/r.width,y:(e.clientY-r.top)*c.height/r.height};}\n function factor(){return Math.min(c.width,c.height)/(regionIndex===0?1500:820)*cc12MapView.zoom;}\n function world(x,y){const k=factor();return {x:cc12MapView.x+(x-c.width/2)/k,z:cc12MapView.z-(y-c.height/2)/k};}\n function redraw(){cc12MapView.x=clamp(cc12MapView.x,-800,800);cc12MapView.z=clamp(cc12MapView.z,-850,850);drawMap(c,false);}\n function zoom(f,x=c.width/2,y=c.height/2){let p=world(x,y);cc12MapView.zoom=clamp(cc12MapView.zoom*f,.8,5);let q=world(x,y);cc12MapView.x+=p.x-q.x;cc12MapView.z+=p.z-q.z;redraw();}\n function gesture(){const a=[...ptr.values()];return a.length>1?{x:(a[0].x+a[1].x)/2,y:(a[0].y+a[1].y)/2,d:Math.max(1,Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y))}:a[0]?{...a[0],d:0}:null;}\n c.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();if(!ptr.size)moved=false;else moved=true;ptr.set(e.pointerId,coord(e));prev=gesture();c.setPointerCapture?.(e.pointerId);c.style.cursor='grabbing';});\n c.addEventListener('pointermove',e=>{if(!ptr.has(e.pointerId))return;e.preventDefault();e.stopPropagation();ptr.set(e.pointerId,coord(e));let next=gesture();if(prev&&next){let dx=next.x-prev.x,dy=next.y-prev.y;if(Math.abs(dx)+Math.abs(dy)>.6||next.d)moved=true;if(moved){let k=factor();cc12MapView.x-=dx/k;cc12MapView.z+=dy/k;if(prev.d&&next.d)zoom(next.d/prev.d,next.x,next.y);else redraw();}prev=next;}});\n function finish(e){if(!ptr.has(e.pointerId))return;e.preventDefault();e.stopPropagation();const p=coord(e),tap=!moved&&ptr.size===1&&e.type==='pointerup';ptr.delete(e.pointerId);prev=gesture();if(!ptr.size)c.style.cursor='grab';if(tap){const q=world(p.x,p.y);if(!cc93Land(q.x,q.z)){notice('Bitte ein Ziel an Land wählen');return;}way=q;routeKey='';updateRoute();redraw();}}\n c.addEventListener('pointerup',finish);c.addEventListener('pointercancel',finish);c.addEventListener('wheel',e=>{e.preventDefault();e.stopPropagation();const p=coord(e);zoom(Math.exp(-e.deltaY*.0015),p.x,p.y);},{passive:false});\n for(const [label,fn] of [['−',()=>zoom(.75)],['+',()=>zoom(1.33)],['Zentrieren',()=>{let p=roomAt?roomAt.door:actor();Object.assign(cc12MapView,{x:p.x,z:p.z,zoom:1.9});redraw();}]]){const b=document.createElement('button');b.textContent=label;b.onclick=fn;bar.prepend(b);}\n $('mini').width=$('mini').height=256;\n const old=gamePolishFrame;gamePolishFrame=function(now,dt){old(now,dt);if(scene==='play'&&!phoneOpen&&$('hud').style.display!=='none'&&now-cc12DrawAt>=25){cc12DrawAt=now;drawMap($('mini'),true);}if(mapOpen&&now-cc12DrawAt>=25){cc12DrawAt=now;drawMap(c,false);}};\n})();\nreleaseCatalog.push({id:'coast-lambo',name:'Lamborghini',price:10000,kind:0,t:[.96,.68,.06],label:'Supersportwagen',speed:200/3.6,accel:1.9,steer:.96},{id:'coast-bolide',name:'Bugatti Bolide',price:100000,kind:0,t:[.12,.36,.78],label:'Hypercar',speed:400/3.6,accel:2.9,steer:1.10});\nconst cc12Damage=damageCar;damageCar=function(c,...args){if(c.ownedId==='coast-bolide')return;return cc12Damage(c,...args);};\nconst cc12StartWreck=cc93Start;cc93Start=function(c,wet=false){if(c?.ownedId==='coast-bolide'&&!wet){c.damage=0;c.panelDamage=[0,0,0,0];return;}return cc12StartWreck(c,wet);};\ncc84Ramps.push({x:270,z:-198,len:12,h:2.8,w:6},{x:325,z:76,len:14,h:3.1,w:6,ring:true});\nlet cc12Ring=null;\nfunction cc12RingModel(){if(cc12Ring)return cc12Ring;const b=new Mesh(),r=3.0;for(let i=0;i<32;i++){const a=i*TAU/32,t=(i+1)*TAU/32;for(const [inner,outer,z,col] of [[r-.27,r+.24,0,[.90,.32,.045]],[r-.06,r+.09,.035,[1,.82,.22]]])b.quad([Math.cos(a)*inner,Math.sin(a)*inner,z],[Math.cos(a)*outer,Math.sin(a)*outer,z],[Math.cos(t)*outer,Math.sin(t)*outer,z],[Math.cos(t)*inner,Math.sin(t)*inner,z],col,5);}return cc12Ring=b.upload();}\nconst cc12ParkDraw=cc84DrawPark;cc84DrawPark=function(){cc12ParkDraw();if(regionIndex===0)draw(cc12RingModel(),325,4.9,95);};\nconst cc12Air=cc84AirStep;cc84AirStep=function(c,dt){if(c.stuntJump?.ring&&!c.stuntJump.ringHit&&c.z<95&&c.z+c.airVZ*dt>=95&&Math.hypot(c.x-325,(c.airY||0)+.7-4.9)<2.7)c.stuntJump.ringHit=true;return cc12Air(c,dt);};\nconst cc12PetNames=['Normal','Selten','Legendär','Mythisch','Ultra Episch','Pro Max Episch'],cc12PetPay=[1,5,10,30,100,1000],cc12PetWeights=[90,70,50,30,20,10];let cc12Pet=null,cc12PetAt=0,cc12PetEarn=0;\ntry{const p=JSON.parse(localStorage.getItem('cc12-pet')||'null');if(Number.isInteger(p)&&p>=0&&p<6)cc12Pet=p;}catch(_){}\nphApps.push(['cc12pets','Haustiere','#447d62','<path d=\"M12 12c-3 0-7 4-7 7 0 2 3 2 7 0 4 2 7 2 7 0 0-3-4-7-7-7Z\"/><circle cx=\"7\" cy=\"8\" r=\"2\"/><circle cx=\"12\" cy=\"5\" r=\"2\"/><circle cx=\"17\" cy=\"8\" r=\"2\"/>']);\nconst cc12Ph=phRender;phRender=function(){if(phView!=='cc12pets')return cc12Ph();const p=phPages[phView];if(!p)return;p.replaceChildren();phHeading(p,'Chip & Haustiere');phCard(p,'Aktives Haustier',cc12Pet===null?'Noch keines':cc12PetNames[cc12Pet]+' · 
HTML_ETAG='"'+hashlib.sha256(HTML).hexdigest()+'"'
HTML_GZIP_ETAG='"'+hashlib.sha256(HTML_GZIP).hexdigest()+'"'

# The peaceful edition is derived from the same world, without weapon gameplay.
def peaceful_html(source):
    changes = [
        (b"heading('Spiel');add('Handy','phonebtn');", b"heading('Spiel');add('Coast Life / Hauptstory',null,ccPeaceOpen);add('Handy','phonebtn');"),
        (b"add('Ausr\xc3\xbcstung','weapons');", b""),
        (b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction','pushbtn'];", b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction'];"),
        (b"aimButton.textContent=weapon?'ZIELEN':'BOXEN';aimButton.setAttribute('aria-pressed',String(!!aim&&!!weapon));", b"aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));"),
        (b"if(window.cc76Compact||dot3D)return;", b"if(window.cc76Compact)return;"),
        (b'coast-city-save-v1', b'coast-city-peaceful-save-v1'),
        (b'function active(){return ', b'function active(){return !window.ccPeaceMenuOpen&&'),
        (b"function clearCar(c,x,z,a,impact=false){", b"function ccPeaceDepth(a,b){let axes=o=>{let h=o.a||0;return [[Math.cos(h),-Math.sin(h)],[Math.sin(h),Math.cos(h)]]},A=axes(a),B=axes(b),d=[b.x-a.x,b.z-a.z],depth=Infinity;for(let q of [...A,...B]){let n=a.w/2*Math.abs(dot(A[0],q))+a.d/2*Math.abs(dot(A[1],q))+b.w/2*Math.abs(dot(B[0],q))+b.d/2*Math.abs(dot(B[1],q))-Math.abs(dot(d,q));if(n<=0)return 0;depth=Math.min(depth,n);}return depth;} function ccPeaceBlocks(c,test,o){if(!overlaps(test,o))return false;if(c===car){let before=ccPeaceDepth(c,o);if(before>0&&ccPeaceDepth(test,o)<before-.00001)return false;}return true;} function clearCar(c,x,z,a,impact=false){"),
        (b"wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));", b"wall=blocks.find(o=>(o.h??1)>.18&&ccPeaceBlocks(c,test,o)),other=cars.find(o=>o!==c&&ccPeaceBlocks(c,test,o));"),
        (b"if(!impact||Math.abs(c.v)<2.5)return false;", b"if(overlaps(c,p)&&ccPeaceDepth(test,p)<ccPeaceDepth(c,p))continue;if(!impact)return false;"),
        (b"if(hits.some(o=>o.fixed||(o.kind==='lamp'&&!o.moving&&Math.abs(c.v)<5)))return false;for(let o of hits){if(Math.abs(c.v)<.7)return false;knockProp(o,c,Math.abs(c.v));", b"hits=hits.filter(o=>!overlaps(c,propShape(o))||ccPeaceDepth(test,propShape(o))>=ccPeaceDepth(c,propShape(o))-.00001);if(hits.some(o=>o.fixed))return false;for(let o of hits){knockProp(o,c,Math.max(1.2,Math.abs(c.v)));"),
        (b".find(p=>boxHit(p.x,p.z,.4,{...car,x,z,a}))", b".find(p=>p.hp>0&&!p.dead&&boxHit(p.x,p.z,.4,{...car,x,z,a}))"),
        (b"if(!p.stun&&speed>3){npcHit(p,25,'vehicle');", b"if(false){npcHit(p,25,'vehicle');"),
        (b'weapon=1', b'weapon=0'),
        (b'weapon=i;closeWheel()', b'weapon=0;closeWheel()'),
        (b'weapon=(weapon+d+5)%5;openWheel()', b'weapon=0;closeWheel()'),
        (b'function shoot(){', b'function shoot(){ccPeaceTakePhoto();return;'),
        (b'function openWheel(){', b'function openWheel(){return;'),
        (b'function playerPunch(){', b'function playerPunch(){return false;'),
        (b'function playerShove(){', b'function playerShove(){return false;'),
        (b'function combatNPC(p,dt){', b'function combatNPC(p,dt){return false;'),
        (b'function pursuit(dt){', b'function pursuit(dt){wanted=0;guards=[];policeHeli=null;return;'),
        (b'function mpReceiveHit(d){', b'function mpReceiveHit(d){return;'),
        (b'weapon:d.weapon', b'weapon:0'),
        (b's.weapon=clamp(Number(d.weapon)||0,0,4)', b's.weapon=0'),
    ]
    for old,new in changes:
        source=source.replace(old,new)
    style=b'<style>#weapons,#wheel,#cross,#punchbtn,#pushbtn{display:none!important}#ccPeaceFinder[hidden],#ccPeaceShutter[hidden]{display:none!important}#ccPeaceHub,#ccPeaceTourButton,#ccPeaceTask,#ccPeaceStoryBar,#ccPeaceShutter{display:none!important}body.ccPeacePlaying #sideActions,body.ccPeacePlaying #cc7tools,body.ccPeacePlaying #cc5HUD,body.ccPeacePlaying #gameSpeed,body.ccPeacePlaying #lock,body.ccPeacePlaying #recover,body.ccPeacePlaying #camera,body.ccPeacePlaying #phonebtn,body.ccPeacePlaying #ccChatToggle,body.ccPeacePlaying #cc6open,body.ccPeacePlaying #speed,body.ccPeacePlaying #releaseRank{display:none!important}#ccPeacePanel{touch-action:pan-y!important;-webkit-overflow-scrolling:touch}body.ccPeacePlaying #cc76mission{max-width:100%;overflow-wrap:break-word}</style>'
    script=b"""<script>
    document.title='Coast City - Peaceful Edition';
    (function(){
      function peacefulFrame(){
        weapon=0;shot=0;input.fire=false;wanted=0;
        if(wheelOpen)closeWheel();
        if(typeof onlinePeers!=='undefined')for(const peer of onlinePeers.values())peer.weapon=0;
        requestAnimationFrame(peacefulFrame);
      }
      requestAnimationFrame(peacefulFrame);
    })();
    </script>"""
    tour=b"""
const ccPeaceTour={points:[],index:0,region:-1,vehicle:null,done:0};
const ccPeaceTourButton=document.createElement('button');
ccPeaceTourButton.id='ccPeaceTourButton';
ccPeaceTourButton.textContent='ROADTRIP';
ccPeaceTourButton.style.cssText='position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:615;pointer-events:auto;background:#173b39;color:#fff;border:1px solid #78d6b7;border-radius:12px;padding:8px 13px;font:700 12px system-ui;max-width:48vw';
ccPeaceTourButton.hidden=true;
document.body.append(ccPeaceTourButton);
ccPeaceTourButton.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceTourButton.onclick=()=>{
 if(!active()||!car||race||roomAt||ccPeaceJob.kind)return;
 if(ccPeaceTour.points.length){extraGPS(ccPeaceTour.points[ccPeaceTour.index]);notice('ROADTRIP: Folge dem GPS');return;}
 const pts=expPoints(actor(),4,35);
 if(!pts){notice('Hier keine Tour verfuegbar.');return;}
 Object.assign(ccPeaceTour,{points:pts.map(p=>p.road),index:0,region:regionIndex,vehicle:car});
 extraGPS(ccPeaceTour.points[0]);notice('ROADTRIP gestartet: 4 Stationen, $600 Belohnung');
};
function ccPeaceTourTick(){
 const t=ccPeaceTour,show=scene==='play'&&!!car&&!race&&!mapOpen&&!phoneOpen&&!roomAt&&!vehicleEntry&&active();
 ccPeaceTourButton.hidden=true;
 if(!t.points.length){ccPeaceTourButton.textContent='ROADTRIP';return;}
 if(t.region!==regionIndex){t.points=[];way=null;return;}
 const target=t.points[t.index],distance=Math.round(D(actor(),target));
 ccPeaceTourButton.textContent='TOUR '+(t.index+1)+'/4 | '+distance+' m';
 if(!show||D(car,target)>9||Math.abs(car.v)>3)return;
 t.index++;cash+=150;
 if(t.index===t.points.length){t.done++;t.points=[];way=null;ccPeaceAward(100,'tours');notice('ROADTRIP beendet! $600 verdient');return;}
 extraGPS(t.points[t.index]);notice('Station '+t.index+'/4 erreicht | +$150');
}

let ccPeacePhotoMode=false,ccPeacePhotoAt=-10000,ccPeacePhotoCount=0;
const ccPeaceSubjects=new Set();
const ccPeaceFinder=document.createElement('div'),ccPeaceShutter=document.createElement('button');
ccPeaceFinder.id='ccPeaceFinder';ccPeaceShutter.id='ccPeaceShutter';
ccPeaceFinder.hidden=ccPeaceShutter.hidden=true;
ccPeaceFinder.style.cssText='position:fixed;inset:23% 26%;z-index:610;border:2px solid #ffffffb0;border-radius:12px;pointer-events:none;color:white;text-shadow:0 1px 5px black;text-align:center;display:flex;align-items:flex-end;justify-content:center;padding:8px;font:700 13px system-ui';
ccPeaceShutter.style.cssText='position:fixed;z-index:616;right:calc(var(--right,18px) + var(--u,60px) + 10px);bottom:calc(var(--bottom,18px) + var(--u,60px) + 10px);width:clamp(54px,11dvh,72px);height:clamp(54px,11dvh,72px);border:3px solid white;border-radius:50%;background:#167f70;color:white;font:700 11px system-ui;touch-action:none';
ccPeaceShutter.textContent='FOTO';
document.body.append(ccPeaceFinder,ccPeaceShutter);
const ccPeacePhotoButton=$('aim');
ccPeacePhotoButton.addEventListener('click',e=>{
 e.preventDefault();e.stopImmediatePropagation();
 if(!active()||car)return;
 ccPeacePhotoMode=!ccPeacePhotoMode;aim=ccPeacePhotoMode;input.fire=false;
 if(ccPeacePhotoMode)notice('FOTOMODUS: Motiv anvisieren und auf das Bild tippen');
},true);
ccPeaceShutter.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceShutter.onclick=e=>{e.stopPropagation();ccPeaceTakePhoto();};
function ccPeaceSubject(){
 if(roomAt)return {name:roomAt.name||'Innenraum',key:regionIndex+':room:'+roomAt.type+':'+roomAt.x+':'+roomAt.z};
 const cam=camera(),f=norm(sub(cam.t,cam.e)),items=[];
 for(const o of shops)items.push({o,y:Math.max(1,(o.h||2)*.5),name:o.name||'Stadtmotiv',key:'place:'+o.x+':'+o.z});
 for(const o of cars)if(o!==car)items.push({o,y:1,name:'Auto',key:'car:'+Math.round(o.x/35)+':'+Math.round(o.z/35)+':'+o.kind});
 for(const o of (regionWorld.animals||[]))items.push({o,y:.65,name:o.name||'Tier',key:'animal:'+o.type+':'+Math.round(o.x/45)+':'+Math.round(o.z/45)});
 let best=null,score=0;
 for(const i of items){
   const v=sub([i.o.x,i.y,i.o.z],cam.e),d=Math.hypot(...v);if(d<2||d>65)continue;
   const alignment=dot(f,v)/d;if(alignment<.96)continue;
   if(blocks.some(b=>b!==i.o&&b.h>1&&[.25,.5,.75].some(k=>cam.e[1]+v[1]*k<b.h&&boxHit(cam.e[0]+v[0]*k,cam.e[2]+v[2]*k,.05,b))))continue;
   const value=alignment-.001*d;if(value>score){score=value;best=i;}
 }
 return best?{name:best.name,key:regionIndex+':'+best.key}:null;
}
function ccPeaceTakePhoto(){
 if(!ccPeacePhotoMode||!active()||car||performance.now()-ccPeacePhotoAt<850)return;
 ccPeacePhotoAt=performance.now();
 const subject=ccPeaceSubject(),name=subject?.name||'Freies Stadtfoto';
 if(!lifeCapture(name+' #'+(ccPeacePhotoCount+1))){notice('Foto konnte nicht gespeichert werden');return;}
 ccPeacePhotoCount++;
 ccPeaceFinder.animate([{background:'rgba(255,255,255,.9)'},{background:'transparent'}],{duration:240});
 if(subject&&!ccPeaceSubjects.has(subject.key)){
   ccPeaceSubjects.add(subject.key);cash+=75;ccPeaceAward(35,'photos');
   let bonus=ccPeaceSubjects.size%5===0?250:0;cash+=bonus;
   notice('NEUES MOTIV: '+name+' | +$75'+(bonus?' + $250 Fotobonus':''));
 }else notice('Foto gespeichert - Handy / Galerie');
}
let ccPeaceLastScan=0;
function ccPeacePhotoTick(){
 const show=active()&&!car&&!vehicleEntry;
 if(!show)ccPeacePhotoMode=false;
 aim=show&&ccPeacePhotoMode;
 ccPeacePhotoButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 ccPeacePhotoButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 ccPeaceFinder.hidden=!show||!ccPeacePhotoMode;ccPeaceShutter.hidden=true;
 if(show&&ccPeacePhotoMode&&performance.now()-ccPeaceLastScan>180){
   ccPeaceLastScan=performance.now();const s=ccPeaceSubject();ccPeaceFinder.textContent=s?(ccPeaceSubjects.has(s.key)?s.name+' | fotografiert':s.name+' | neues Motiv +$75'):'Motiv suchen | '+ccPeaceSubjects.size+' entdeckt';
   ccPeaceFinder.style.borderColor=s?'#70efad':'#ffffffb0';
 }
}


window.ccPeaceMenuOpen=false;
const ccPeaceProfile={xp:0,photos:0,tours:0,deliveries:0,walks:0,places:[],chapter:0,festival:false};
try{const saved=JSON.parse(localStorage.getItem('cc-peaceful-career-v2')||'null');if(saved){for(const k of ['xp','photos','tours','deliveries','walks'])ccPeaceProfile[k]=Math.max(0,Number(saved[k])||0);ccPeaceProfile.chapter=Math.max(0,Math.min(6,Math.floor(Number(saved.chapter)||0)));ccPeaceProfile.festival=saved.festival===true;ccPeaceProfile.places=Array.isArray(saved.places)?saved.places.filter(v=>typeof v==='string').slice(0,100):[];for(const k of (Array.isArray(saved.subjects)?saved.subjects:[]).slice(0,500))if(typeof k==='string')ccPeaceSubjects.add(k);}}catch(e){}
function ccPeaceSave(){try{localStorage.setItem('cc-peaceful-career-v2',JSON.stringify({...ccPeaceProfile,subjects:[...ccPeaceSubjects].slice(-500)}));}catch(e){}}
function ccPeaceLevel(){return 1+Math.floor(ccPeaceProfile.xp/200);}
function ccPeaceAward(xp,kind){const old=ccPeaceLevel();ccPeaceProfile.xp+=xp;if(kind)ccPeaceProfile[kind]=(ccPeaceProfile[kind]||0)+1;ccPeaceSave();if(ccPeaceLevel()>old)notice('NEUES LEVEL: '+ccPeaceLevel());}
const ccPeaceJob={kind:'',points:[],index:0,region:-1,paid:0};
const ccPeaceHub=document.createElement('button'),ccPeacePanel=document.createElement('section'),ccPeaceTask=document.createElement('div');
ccPeaceHub.id='ccPeaceHub';ccPeacePanel.id='ccPeacePanel';ccPeaceTask.id='ccPeaceTask';
ccPeaceHub.hidden=ccPeacePanel.hidden=ccPeaceTask.hidden=true;
const ccPeaceCSS=document.createElement('style');ccPeaceCSS.textContent='#ccPeaceHub[hidden],#ccPeacePanel[hidden],#ccPeaceTask[hidden],#ccPeaceTourButton[hidden]{display:none!important}#ccPeaceHub{position:fixed;z-index:616;left:50%;bottom:max(10px,env(safe-area-inset-bottom));transform:translateX(-50%);border:1px solid #70d5b6;border-radius:12px;padding:8px 13px;background:#102e35ed;color:#effffb;font:700 12px system-ui;touch-action:manipulation}#ccPeaceTask{position:fixed;z-index:600;top:44px;left:50%;transform:translateX(-50%);max-width:48vw;text-align:center;padding:6px 10px;background:#102e35d9;color:white;border-radius:8px;font:600 11px system-ui;pointer-events:none}#ccPeacePanel{position:fixed;z-index:1500;inset:5% max(8%,12px);max-width:620px;margin:auto;background:#10232df5;color:#f0fff9;border:1px solid #507a78;border-radius:18px;padding:16px;overflow:auto;touch-action:pan-y;overscroll-behavior:contain;font:14px system-ui;box-sizing:border-box}#ccPeacePanel h2{margin:0 0 8px}#ccPeacePanel p{color:#c1d9d4;line-height:1.4;margin:8px 0}#ccPeacePanel button{display:block;width:100%;margin:7px 0;padding:12px;text-align:left;border-radius:9px;border:1px solid #426964;background:#1a3b43;color:white;font:600 14px system-ui}#ccPeacePanel button:disabled{opacity:.42}#ccPeacePanel progress{width:100%;height:12px;accent-color:#68dbac}';
document.head.append(ccPeaceCSS);document.body.append(ccPeaceHub,ccPeacePanel,ccPeaceTask);
for(const el of [ccPeaceHub,ccPeacePanel]){el.addEventListener('pointerdown',e=>e.stopPropagation());el.addEventListener('wheel',e=>e.stopPropagation(),{passive:true});}
function ccPeaceClose(){window.ccPeaceMenuOpen=false;ccPeacePanel.hidden=true;resetInput();}
function ccPeaceOpen(){if(!active())return;resetInput();unlock();ccPeacePhotoMode=false;aim=false;window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeaceBuildHub();}
ccPeaceHub.onclick=ccPeaceOpen;
window.addEventListener('keydown',e=>{if(window.ccPeaceMenuOpen&&e.key==='Escape'){e.stopImmediatePropagation();ccPeaceClose();}},true);
function ccPeaceStartJob(kind){
 if(ccPeaceJob.kind||ccPeaceTour.points.length||roomAt||race||scene!=='play')return;
 if(kind==='delivery'&&!car)return;
 if(kind==='walk'&&car)return;
 const pts=expPoints(actor(),kind==='delivery'?3:4,kind==='delivery'?35:18);
 if(!pts){ccPeaceClose();notice('Keine passenden Ziele in der Umgebung');return;}
 Object.assign(ccPeaceJob,{kind,points:pts.map(p=>kind==='delivery'?p.road:p),index:0,region:regionIndex,paid:0});
 extraGPS(ccPeaceJob.points[0]);ccPeaceClose();notice(kind==='delivery'?'Kurierdienst gestartet':'Entdeckungstour gestartet');
}
function ccPeaceRescue(){
 if(!car||roomAt||race)return false;
 const c=car,old={x:c.x,z:c.z,a:c.a};
 for(const radius of [1.5,2.5,4,6,9,12]){
  for(const off of [Math.PI,0,Math.PI/2,-Math.PI/2,.7,-.7,2.4,-2.4]){
   const x=old.x+Math.sin(old.a+off)*radius,z=old.z+Math.cos(old.a+off)*radius;
   const test={x,z,a:old.a,w:c.w,d:c.d};
   if(x<=-360||x>=172||Math.abs(z)>=360||blocks.some(o=>(o.h??1)>.18&&overlaps(test,o))||cars.some(o=>o!==c&&overlaps(test,o))||propHits(test).length||ccSignals().placed.some(o=>o.brokenAt===null&&overlaps(test,o)))continue;
   c.x=x;c.z=z;c.v=0;c.steer=0;c.cc77Heading=c.a;resetInput();return true;
  }
 }
 return false;
}

function ccPeaceGallery(){
 ccPeacePanel.replaceChildren();
 const back=document.createElement('button');back.textContent='ZURUECK ZU COAST LIFE';back.onclick=ccPeaceBuildHub;ccPeacePanel.append(back);
 const h=document.createElement('h2');h.textContent='DEINE FOTOS';ccPeacePanel.append(h);
 if(!lifeState.photos.length){const p=document.createElement('p');p.textContent='Noch keine Fotos. Benutze die Kamera beim Herumlaufen.';ccPeacePanel.append(p);return;}
 const grid=document.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px';
 for(const item of [...lifeState.photos].reverse()){const card=document.createElement('div'),image=document.createElement('img'),label=document.createElement('p');image.src=item.src;image.alt=item.name;image.style.cssText='display:block;width:100%;border-radius:8px';label.textContent=item.name;card.append(image,label);grid.append(card);}
 ccPeacePanel.append(grid);
}

function ccPeaceBuildHub(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 add('h2','COAST LIFE | LEVEL '+ccPeaceLevel());
 add('p','Dein Stadtleben. Keine Waffen, keine Kampfpunkte.');
 const progress=add('progress','');progress.max=200;progress.value=ccPeaceProfile.xp%200;
 add('p',ccPeaceProfile.xp+' XP | '+ccPeaceProfile.places.length+' Orte entdeckt | '+ccPeaceProfile.photos+' Fotomotive');
 button('ZURUECK ZUM SPIEL',ccPeaceClose);
 button('HAUPTSTORY | '+(ccPeaceProfile.festival?'ABGESCHLOSSEN':(ccPeaceProfile.chapter+1)+'/6'),ccPeaceStoryPage);
 button('KURIERDIENST | 3 Stopps | $450 + XP',()=>ccPeaceStartJob('delivery'),!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('STADTWANDERUNG | 4 Ziele | $320 + XP',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('ROADTRIP | 4 Stationen | $600',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!race);
 if(ccPeaceJob.kind||ccPeaceTour.points.length)button('GPS-AUFTRAG ABBRECHEN',()=>{ccPeaceJob.kind='';ccPeaceJob.points=[];ccPeaceTour.points=[];way=null;ccPeaceClose();notice('Auftrag beendet');});
 button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);
 button('PANNENHILFE | Auto aus Hindernis befreien',()=>{ccPeaceClose();notice(ccPeaceRescue()?'Fahrzeug befreit':'Kein freier Platz in der Naehe');},!car||!!race);
 add('p','PASS: '+ccPeaceProfile.deliveries+' Lieferungen | '+ccPeaceProfile.walks+' Wanderungen | '+ccPeaceProfile.tours+' Roadtrips');
 const missing=['residential','downtown','industrial','coast','forest','desert'].filter(k=>!ccPeaceProfile.places.includes(regionIndex+':'+k));
 add('p',missing.length?'Noch zu entdecken: '+missing.map(k=>realDistrictLabel(k)||k).join(', '):'Alle sechs Stadtviertel dieser Region entdeckt!');
}
let ccPeaceDiscoverAt=0;
function ccPeaceLifeTick(now){
 const show=active()&&!race&&!vehicleEntry;
 ccPeaceHub.hidden=true;ccPeaceHub.textContent='COAST LIFE | LV '+ccPeaceLevel();
 ccPeaceTask.hidden=true;
 if(window.ccPeaceMenuOpen)return;
 if(!show)return;
 if(!roomAt&&now-ccPeaceDiscoverAt>1500){
  ccPeaceDiscoverAt=now;const a=actor(),d=realDistrict(a.x,a.z),key=regionIndex+':'+d;
  if(d&&!ccPeaceProfile.places.includes(key)){ccPeaceProfile.places.push(key);ccPeaceAward(40);notice('NEUER ORT: '+realDistrictLabel(d)+' | +40 XP');}
 }
 const j=ccPeaceJob;if(!j.kind)return;
 if(j.region!==regionIndex){j.kind='';j.points=[];way=null;return;}
 const goal=j.points[j.index],distance=D(actor(),goal);
 ccPeaceTask.hidden=false;ccPeaceTask.textContent=(j.kind==='delivery'?'KURIER':'WANDERUNG')+' '+(j.index+1)+'/'+j.points.length+' | '+Math.round(distance)+' m';
 if(roomAt||j.kind==='delivery'&&(!car||Math.abs(car.v)>3)||j.kind==='walk'&&car||distance>(j.kind==='delivery'?9:5))return;
 const reward=j.kind==='delivery'?150:80;cash+=reward;j.index++;j.paid+=reward;
 if(j.index>=j.points.length){const kind=j.kind;ccPeaceAward(kind==='delivery'?120:90,kind==='delivery'?'deliveries':'walks');j.kind='';j.points=[];way=null;notice('AUFTRAG FERTIG | $'+j.paid+' verdient');return;}
 extraGPS(j.points[j.index]);notice('Station erreicht | +$'+reward);
}


const ccPeaceChapters=[
 {name:'Ankunft an der Kueste',story:'Mia braucht Hilfe: Das grosse Stadtfest am Luna Pier soll wieder stattfinden. Melde dich zuerst im Hafenbuero, um das Projekt zu starten.',goal:'Zum Harbor Office gehen',visit:'harbor',reward:250},
 {name:'Die Vorbereitungen',story:'Die Stadt braucht Material fuer das Fest. Liefere die Pakete aus und baue dir einen Ruf als zuverlaessiger Kurier auf.',goal:'2 Kurierauftraege abschliessen',stat:'deliveries',need:2,job:'delivery',reward:400},
 {name:'Eine Stadt im Rampenlicht',story:'Mia moechte Bilder fuer die Einladung zum Fest. Fotografiere verschiedene Motive in der Stadt.',goal:'5 verschiedene Fotomotive entdecken',stat:'photos',need:5,reward:500},
 {name:'Die Menschen der Stadt',story:'Das Fest soll alle Viertel zusammenbringen. Erkunde die Stadt und lerne ihre Umgebung kennen.',goal:'4 Stadtviertel in Coast City entdecken',stat:'districts',need:4,job:'walk',reward:600},
 {name:'Die letzte Probefahrt',story:'Die Vorbereitungen laufen. Pruefe die Feststrecke und erledige einen Roadtrip sowie eine Stadtwanderung.',goal:'1 Roadtrip und 1 Stadtwanderung abschliessen',stat:'routes',need:2,reward:750},
 {name:'Das grosse Stadtfest',story:'Alle Vorbereitungen sind geschafft. Kehre zum Luna Pier Park zurueck und eroeffne das Stadtfest.',goal:'Zu Fuss zum Luna Pier Park gehen',visit:'park',reward:5000}
];
const ccPeaceStoryBar=document.createElement('div');ccPeaceStoryBar.id='ccPeaceStoryBar';ccPeaceStoryBar.hidden=true;
ccPeaceStoryBar.style.cssText='position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:598;background:#102e35e8;border:1px solid #477f74;border-radius:10px;padding:6px 12px;color:#effffb;font:600 11px system-ui;text-align:center;max-width:48vw;pointer-events:none';
document.body.append(ccPeaceStoryBar);
function ccPeaceStoryProgress(c){if(c.stat==='districts')return ccPeaceProfile.places.filter(k=>k.startsWith('0:')).length;if(c.stat==='routes')return Number(ccPeaceProfile.tours>0)+Number(ccPeaceProfile.walks>0);return ccPeaceProfile[c.stat]||0;}
function ccPeaceStoryLocation(c){return regionIndex===0?shops.find(o=>o.type===c.visit)?.door:null;}
function ccPeaceStoryPage(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 button('ZURUECK ZU COAST LIFE',ccPeaceBuildHub);
 add('h2','COAST CITY | DAS STADTFEST');
 const prog=add('progress','');prog.max=6;prog.value=ccPeaceProfile.chapter;
 add('p',ccPeaceProfile.chapter+' von 6 Kapiteln abgeschlossen');
 if(ccPeaceProfile.festival){
  add('h2','STORY ABGESCHLOSSEN');
  add('p','Du hast das Stadtfest ermoeglicht und bist Ehrenbuerger von Coast City. Dein Abenteuer geht im freien Spiel weiter.');
  button('FREI WEITERSPIELEN',ccPeaceClose);return;
 }
 const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 add('h3','KAPITEL '+(ccPeaceProfile.chapter+1)+' | '+c.name);
 add('p',c.story);add('p','ZIEL: '+c.goal+(c.stat?' | '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:''));
 add('p','Belohnung: $'+c.reward);
 if(c.visit){
  const pos=ccPeaceStoryLocation(c);
  button(pos?'GPS ZUM ZIEL':'ZUERST NACH COAST CITY ZURUECKKEHREN',()=>{if(pos){extraGPS(pos);ccPeaceClose();}},!pos||!!ccPeaceJob.kind||!!ccPeaceTour.points.length);
 }
 if(c.job)button(c.job==='delivery'?'KURIER STARTEN (IM AUTO)':'STADTWANDERUNG STARTEN (ZU FUSS)',()=>ccPeaceStartJob(c.job),!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||(c.job==='delivery'?!car:!!car));
 if(c.stat==='photos')button('KAMERA BENUTZEN',()=>{ccPeaceClose();notice('Tippe auf KAMERA und fotografiere neue Motive');});
 if(c.stat==='routes'){
  button('ROADTRIP STARTEN (IM AUTO)',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!roomAt);
  button('STADTWANDERUNG STARTEN',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt);
 }
 add('h3','DEIN WEG ZUM FEST');
 for(let i=0;i<ccPeaceChapters.length;i++)add('p',(i<ccPeaceProfile.chapter?'[FERTIG] ':i===ccPeaceProfile.chapter?'[AKTIV] ':'[GESPERRT] ')+(i+1)+'. '+ccPeaceChapters[i].name);
 button('WEITERSPIELEN',ccPeaceClose);
}
function ccPeaceStoryFinish(c){
 if(ccPeaceProfile.festival)return;
 ccPeaceProfile.chapter++;cash+=c.reward;
 if(ccPeaceProfile.chapter>=6){ccPeaceProfile.festival=true;ccPeaceProfile.chapter=6;}
 ccPeaceAward(ccPeaceProfile.festival?500:100);
 ccPeaceSave();
 notice(ccPeaceProfile.festival?'STORY ABGESCHLOSSEN | EHRENBUERGER | +$5000':'KAPITEL ABGESCHLOSSEN | +$'+c.reward);
 if(ccPeaceProfile.festival){
  releaseSave();
  resetInput();unlock();window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeacePanel.replaceChildren();
  const h=document.createElement('h2');h.textContent='STADTFEST EROEFFNET!';
  const t=document.createElement('p');t.textContent='Du hast Coast City zusammengebracht. Das Fest am Luna Pier ist bereit. Alle sechs Kapitel geschafft: $5.000, 500 XP und der Titel Ehrenbuerger. Danke, dass du diese Stadt zu einem besseren Ort gemacht hast.';
  const b=document.createElement('button');b.textContent='FREI WEITERSPIELEN';b.onclick=ccPeaceClose;ccPeacePanel.append(h,t,b);
 }
}
let ccPeaceStoryAt=0;
function ccPeaceStoryTick(now){
 const show=active()&&!race&&!ccPeacePhotoMode&&!ccPeaceJob.kind&&!ccPeaceTour.points.length;
 ccPeaceStoryBar.hidden=!show||ccPeaceProfile.festival;
 if(!show||ccPeaceProfile.festival||now-ccPeaceStoryAt<600)return;
 ccPeaceStoryAt=now;const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 const pos=c.visit?ccPeaceStoryLocation(c):null;
 ccPeaceStoryBar.textContent='STORY '+(ccPeaceProfile.chapter+1)+'/6 | '+c.goal+(c.stat?' '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:pos?' | '+Math.round(D(actor(),pos))+' m':'');
 if(c.visit){
  if(pos&&!roomAt&&!way)extraGPS(pos);
  if(pos&&!roomAt&&!car&&D(player,pos)<7){way=null;ccPeaceStoryFinish(c);}
 }else if(ccPeaceStoryProgress(c)>=c.need)ccPeaceStoryFinish(c);
}
const ccPeaceOriginalStart=$('start').onclick;
$('start').onclick=function(){
 if(scene==='pause')return ccPeaceOriginalStart.call(this);
 init(true);notice('HAUPTSTORY: Hilf Mia, das Stadtfest am Luna Pier zu ermoeglichen');
 if(active()){ccPeaceOpen();ccPeaceStoryPage();}
};
if(scene==='menu')$('start').textContent='HAUPTSTORY STARTEN';


function ccPeaceCompactTick(){
 const playing=scene==='play'&&!mapOpen&&!phoneOpen&&$('hud').style.display!=='none';
 document.body.classList.toggle('ccPeacePlaying',playing);
 if(!playing)return;
 if($('cc76more')){
  document.body.classList.add('cc76clean');
  document.body.classList.toggle('cc76driving',!!car);
 }
 const aimButton=$('aim');aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 const mission=$('cc76mission');
 if(mission){
  if(ccPeaceJob.kind)mission.textContent=ccPeaceTask.textContent;
  else if(ccPeaceTour.points.length)mission.textContent=ccPeaceTourButton.textContent;
  else if(!ccPeaceProfile.festival)mission.textContent=ccPeaceStoryBar.textContent;
  else mission.textContent='EHRENBUERGER | LEVEL '+ccPeaceLevel();
 }
}

const ccPeaceBaseFrame=gamePolishFrame;
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();ccPeaceLifeTick(now);ccPeaceStoryTick(now);ccPeaceCompactTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=30; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0
ISLAND_WORLDS={}
def island_leader(region):
    return next((k for k,p in PLAYERS.items() if not p.get('agent') and p['state']['region']==region),None)

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(airY=num(d.get('airY'),0,100),airPitch=num(d.get('airPitch'),-100,100),airRoll=num(d.get('airRoll'),-100,100),id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,MAX_PLAYERS)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),seatIndex=int(num(d.get('seatIndex'),-1,3,-1)),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,4)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear(); ISLAND_WORLDS.clear(); DAMAGE_WORLDS.clear(); SEAT_BOOK.clear(); NPC_WORLDS.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None


DAMAGE_WORLDS={}
def sync_damage(token,p,region,d,now):
    world=DAMAGE_WORLDS.setdefault(region,{'rev':0,'objects':{},'hits':{}})
    objects=world['objects'];hits=world['hits']
    for k,v in list(hits.items()):
        if now-v['at']>12:del hits[k]
    incoming=d.get('damage')
    for item in incoming[:48] if isinstance(incoming,list) else []:
        if not isinstance(item,dict):continue
        key=txt(item.get('id'),60);gen=int(num(item.get('g'),1,1000000000));claim=item.get('claim') is True
        if not key or not gen:continue
        kind=key[0];old=objects.get(key)
        row={'id':key,'g':gen,'owner':p['slot'],'at':now}
        if kind in ('p','s'):
            if not key[1:].isdigit() or int(key[1:])>100000:continue
            if old and old['token']==token and gen<old['g']:continue
            if not claim and (not old or old['token']!=token or old['g']!=gen):continue
            if kind=='p':
                v=item.get('values')
                if not isinstance(v,list) or len(v)!=12:continue
                row.update(values=[num(x,-1000,1000) for x in v],moving=item.get('moving') is True,knocked=item.get('knocked') is True)
            else:
                if old:continue
                row.update(fallA=num(item.get('fallA'),-100,100))
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='e' and claim:
            cid=txt(item.get('carId'),29);phase=int(num(item.get('phase'),1,2))
            if not cid or key!='e'+cid or old and old['phase']>=phase:continue
            row.update(carId=cid,phase=phase,x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000),a=num(item.get('a'),-100,100),wet=item.get('wet') is True,launched=item.get('launched') is True,panels=[num(v,0,100) for v in item['panels']] if isinstance(item.get('panels'),list) and len(item['panels'])==4 else [65,35,30,30],flight={k:num(item['flight'].get(k),-1000 if k in ('x','z') else -20,1000 if k in ('x','z') else 20) for k in ('x','z','a','vx','vz','vy','spin','roll','pitch')} if isinstance(item.get('flight'),dict) else None)
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='h' and claim:
            if old or len(objects)>=5000:continue
            cid=txt(item.get('carId'),29);prop=int(num(item.get('prop'),-1,100000,-1))
            if not cid and prop<0:continue
            row.update(carId=cid,prop=prop,u=num(item.get('u'),-3,3),v=num(item.get('v'),-3,3),y=num(item.get('y'),-1,4),tire=int(num(item.get('tire'),-1,3,-1)),glass=int(num(item.get('glass'),-1,3,-1)))
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='g' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            row.update(x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000));world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
        elif kind=='c' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            target=int(num(item.get('target'),1,MAX_PLAYERS));cid=txt(item.get('carId'),29)
            if not cid or not any(q['slot']==target and q['state']['region']==region for q in PLAYERS.values()):continue
            row.update(target=target,carId=cid,amount=num(item.get('amount'),0,100),zone=int(num(item.get('zone'),0,3)))
            world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
    cursor=int(num(d.get('damageCursor'),0,world['rev']))
    changes=sorted((v for v in [*objects.values(),*hits.values()] if v['rev']>cursor),key=lambda v:v['rev'])[:100]
    out=[dict({k:x for k,x in v.items() if k not in ('token','at')},age=max(0,now-v['at'])) for v in changes]
    return out, changes[-1]['rev'] if changes else world['rev']


SEAT_BOOK={}
def latest_player(p):
    return p.get('motion',p['state']) if p.get('motionAt',0)>=p['last'] else p['state']
def seat_cleanup(now):
    for key,res in list(SEAT_BOOK.items()):
        token,region,cid,idx=res['token'],key[0],key[1],key[2]
        p=PLAYERS.get(token)
        if p is None:
            del SEAT_BOOK[key];continue
        s=latest_player(p)
        if s['region']==region and s['seat']=='passenger' and s['carId']==cid and s.get('seatIndex')==idx and not s['dead']:
            res['until']=now+5
        elif now>res['until']:
            del SEAT_BOOK[key]
def seat_request(token,p,d,now):
    seat_cleanup(now)
    cid=txt(d.get('carId'),29);region=int(num(d.get('region'),0,3))
    if d.get('op')=='leave':
        for k,r in list(SEAT_BOOK.items()):
            if r['token']==token and k[:2]==(region,cid):del SEAT_BOOK[k]
        return 200,{'ok':True}
    if not cid or d.get('op')!='board':return 400,{'error':'Ungültiger Sitzplatz.'}
    s=latest_player(p)
    if s['region']!=region or s['dead'] or s['room'] or s['seat']!='foot':return 409,{'error':'Du musst neben dem Auto stehen.'}
    driver=next((v for k,q in PLAYERS.items() if k!=token and (v:=latest_player(q))['region']==region and v['visible'] and not v['dead'] and v['seat']=='driver' and v['carId']==cid),None)
    if driver is None:return 409,{'error':'Fahrer nicht verfügbar.'}
    pose=driver['drive'] or driver
    if math.hypot(s['x']-pose['x'],s['z']-pose['z'])>9 or abs(pose.get('v',0))>4 or pose.get('airY',0)>.7:return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
    for k,r in list(SEAT_BOOK.items()):
        if r['token']==token:
            if k[:2]==(region,cid):return 200,{'seatIndex':k[2]}
            del SEAT_BOOK[k]
    taken={k[2] for k in SEAT_BOOK if k[:2]==(region,cid)}
    for q in PLAYERS.values():
        v=latest_player(q)
        if v['region']==region and v['seat']=='passenger' and v['carId']==cid and not v['dead']:taken.add(v.get('seatIndex',-1))
    idx=next((i for i in (1,2,3) if i not in taken),None)
    if idx is None:return 409,{'error':'Auto voll (4/4).'}
    SEAT_BOOK[(region,cid,idx)]={'token':token,'until':now+5}
    return 200,{'seatIndex':idx}


NPC_WORLDS={}
def sync_npcs(token,p,region,d,now):
    w=NPC_WORLDS.setdefault(region,{'rev':0,'rows':{},'shots':[],'seq':0})
    rows=w['rows'];host=island_leader(region)
    incoming=d.get('npcRows')
    if token==host and isinstance(incoming,list):
        nxt={}
        for r in incoming[:140]:
            if not isinstance(r,list) or len(r)!=16:continue
            key=txt(r[0],40)
            if not key:continue
            h=num(r[5],0,100)
            if key in rows:h=min(h,rows[key][5])
            nxt[key]=[key,num(r[1],-1000,1000),num(r[2],-1000,1000),num(r[3],-100,100),int(num(r[4],0,100)),h,int(num(r[6],0,100)),num(r[7],-100,100),num(r[8],0,1),num(r[9],-2,2),num(r[10],0,20),int(num(r[11],0,10000)),num(r[12],0,1000),-1 if r[13]==-1 else 1,num(r[14],-100,100),int(h<=0)]
        w['rows']=rows=nxt;w['rev']+=1
    ev=d.get('npcEvents')
    for e in ev[:32] if isinstance(ev,list) else []:
        if not isinstance(e,list) or len(e)!=4 or type(e[0]) is not int or e[0]<=p.get('npcSeq',0):continue
        p['npcSeq']=e[0]
        if e[1]=='hit' and token!=host:
            key=txt(e[2],40);r=rows.get(key);s=p.get('motion',p['state'])
            if r is not None and math.hypot(s['x']-r[1],s['z']-r[2])<70:
                r[5]=max(0,r[5]-num(e[3],0,25));r[15]=int(r[5]<=0);w['rev']+=1
        elif e[1]=='shot':
            s=p.get('motion',p['state']);x=num(e[2],-1000,1000);z=num(e[3],-1000,1000)
            if math.hypot(s['x']-x,s['z']-z)<8:
                w['seq']+=1;w['shots'].append([w['seq'],p['slot'],x,z,now])
    w['shots']=[v for v in w['shots'][-100:] if now-v[4]<3]
    return {'npcRev':w['rev'],'npcRows':list(rows.values()) if d.get('npcKnown')!=w['rev'] else None,'npcShots':[v[:4] for v in w['shots'] if v[0]>num(d.get('npcShotAt'),0,1e12)]}

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':f'Die gemeinsame Welt ist voll ({MAX_PLAYERS}/{MAX_PLAYERS}).'}
            slot=next(i for i in range(1,MAX_PLAYERS+1) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if action=='seat':return seat_request(token,p,d,now)
        if action=='motion':
            if now-p.get('motionAt',0)<.035:return 429,{'error':'Zu viele Bewegungsanfragen'}
            p['motionAt']=p['seen']=now;p['motion']=state(d.get('state'))
            region=p['motion']['region']; peers=[]
            for k,q in PLAYERS.items():
                if k==token:continue
                stamp=q.get('motionAt',0);s=q.get('motion') if stamp>=q['last'] else q['state']
                if s is None:s=q['state'];stamp=q['last']
                if s['region']!=region:continue
                peers.append(dict(slot=q['slot'],netAt=max(stamp,q['last']),x=s['x'],z=s['z'],a=s['a'],region=s['region'],room=s['room'],seat=s['seat'],drive=s['drive']))
            damage,cursor=sync_damage(token,p,region,d,now)
            return 200,{'players':peers,'damage':damage,'damageCursor':cursor,**sync_npcs(token,p,region,d,now)}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        region=p['state']['region']
        regional_leader=island_leader(region)
        # Agents initially meet the lobby host; human players stay on their own island.
        if regional_leader is None and p.get('agent'):
            regional_leader=LEADER
            region=PLAYERS[LEADER]['state']['region']
        if regional_leader is None: regional_leader=LEADER
        if token==regional_leader:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                world={'region':region,'netAt':now,'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
                ISLAND_WORLDS[region]=(token,world)
                if token==LEADER:
                    if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],region)
                    WORLD=world
        cached=ISLAND_WORLDS.get(region)
        regional_world=cached[1] if cached and cached[0]==regional_leader else None
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if target['state']['region']!=p['state']['region']:continue
            if typ in ('claim','release') and target is not PLAYERS[regional_leader]:continue
            if typ=='claimResult' and token!=regional_leader:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[regional_leader]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent')),netAt=q['last']) for k,q in PLAYERS.items() if k!=token],'world':({k:v for k,v in regional_world.items() if k!='cars'} if regional_world and d.get('knownWorld')==regional_world.get('netAt') else regional_world),'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class LobbyServer(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        zipped=mime.startswith('application/json') and len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding','').lower()
        if zipped:body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if zipped:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu 30 Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'10.3','maxPlayers':MAX_PLAYERS,'htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/motion','/api/seat','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);LobbyServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+cc12PetPay[cc12Pet]+'/s');phNode('p',p,'phmuted','Kostenlose Ziehung, höchstens einmal pro 60 Spielsekunden. Nur Spielgeld. Die Wunschlistenwerte werden als relative Gewichte verwendet.');const btn=phButton(p,'Haustier ziehen',()=>{if(clock<cc12PetAt)return;let v=Math.random()*270,n=0;while(n<5&&v>=cc12PetWeights[n])v-=cc12PetWeights[n++];cc12Pet=n;cc12PetAt=clock+60;try{localStorage.setItem('cc12-pet',JSON.stringify(n));}catch(_){}phRender();},true);btn.disabled=clock<cc12PetAt;};\nconst cc12Release=releaseTick;releaseTick=function(dt){cc12Release(dt);if(cc12Pet!==null&&releaseStarted){cc12PetEarn+=dt;while(cc12PetEarn>=1){cc12PetEarn-=1;cash+=cc12PetPay[cc12Pet];}}};\nconst cc12Init=init;init=function(...args){const result=cc12Init(...args);cc12PetAt=0;cc12PetEarn=0;try{if(!localStorage.getItem('cc12-start-money')){cash+=10000;localStorage.setItem('cc12-start-money','1');}}catch(_){}return result;};\ndocument.title='Coast City 12 – Bay District';\n\nrequestAnimationFrame(frame);\n</script>"),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != 1: raise RuntimeError('12.0 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,1)

HTML_GZIP=gzip.compress(HTML,compresslevel=6,mtime=0)
HTML_ETAG='"'+hashlib.sha256(HTML).hexdigest()+'"'
HTML_GZIP_ETAG='"'+hashlib.sha256(HTML_GZIP).hexdigest()+'"'

# The peaceful edition is derived from the same world, without weapon gameplay.
def peaceful_html(source):
    changes = [
        (b"heading('Spiel');add('Handy','phonebtn');", b"heading('Spiel');add('Coast Life / Hauptstory',null,ccPeaceOpen);add('Handy','phonebtn');"),
        (b"add('Ausr\xc3\xbcstung','weapons');", b""),
        (b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction','pushbtn'];", b"const context=['storyAction','lifebtn','worldAction','airlaunch','outdoorpick','cc7ride','socialbtn','talkbtn','animalbtn','propAction'];"),
        (b"aimButton.textContent=weapon?'ZIELEN':'BOXEN';aimButton.setAttribute('aria-pressed',String(!!aim&&!!weapon));", b"aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));"),
        (b"if(window.cc76Compact||dot3D)return;", b"if(window.cc76Compact)return;"),
        (b'coast-city-save-v1', b'coast-city-peaceful-save-v1'),
        (b'function active(){return ', b'function active(){return !window.ccPeaceMenuOpen&&'),
        (b"function clearCar(c,x,z,a,impact=false){", b"function ccPeaceDepth(a,b){let axes=o=>{let h=o.a||0;return [[Math.cos(h),-Math.sin(h)],[Math.sin(h),Math.cos(h)]]},A=axes(a),B=axes(b),d=[b.x-a.x,b.z-a.z],depth=Infinity;for(let q of [...A,...B]){let n=a.w/2*Math.abs(dot(A[0],q))+a.d/2*Math.abs(dot(A[1],q))+b.w/2*Math.abs(dot(B[0],q))+b.d/2*Math.abs(dot(B[1],q))-Math.abs(dot(d,q));if(n<=0)return 0;depth=Math.min(depth,n);}return depth;} function ccPeaceBlocks(c,test,o){if(!overlaps(test,o))return false;if(c===car){let before=ccPeaceDepth(c,o);if(before>0&&ccPeaceDepth(test,o)<before-.00001)return false;}return true;} function clearCar(c,x,z,a,impact=false){"),
        (b"wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));", b"wall=blocks.find(o=>(o.h??1)>.18&&ccPeaceBlocks(c,test,o)),other=cars.find(o=>o!==c&&ccPeaceBlocks(c,test,o));"),
        (b"if(!impact||Math.abs(c.v)<2.5)return false;", b"if(overlaps(c,p)&&ccPeaceDepth(test,p)<ccPeaceDepth(c,p))continue;if(!impact)return false;"),
        (b"if(hits.some(o=>o.fixed||(o.kind==='lamp'&&!o.moving&&Math.abs(c.v)<5)))return false;for(let o of hits){if(Math.abs(c.v)<.7)return false;knockProp(o,c,Math.abs(c.v));", b"hits=hits.filter(o=>!overlaps(c,propShape(o))||ccPeaceDepth(test,propShape(o))>=ccPeaceDepth(c,propShape(o))-.00001);if(hits.some(o=>o.fixed))return false;for(let o of hits){knockProp(o,c,Math.max(1.2,Math.abs(c.v)));"),
        (b".find(p=>boxHit(p.x,p.z,.4,{...car,x,z,a}))", b".find(p=>p.hp>0&&!p.dead&&boxHit(p.x,p.z,.4,{...car,x,z,a}))"),
        (b"if(!p.stun&&speed>3){npcHit(p,25,'vehicle');", b"if(false){npcHit(p,25,'vehicle');"),
        (b'weapon=1', b'weapon=0'),
        (b'weapon=i;closeWheel()', b'weapon=0;closeWheel()'),
        (b'weapon=(weapon+d+5)%5;openWheel()', b'weapon=0;closeWheel()'),
        (b'function shoot(){', b'function shoot(){ccPeaceTakePhoto();return;'),
        (b'function openWheel(){', b'function openWheel(){return;'),
        (b'function playerPunch(){', b'function playerPunch(){return false;'),
        (b'function playerShove(){', b'function playerShove(){return false;'),
        (b'function combatNPC(p,dt){', b'function combatNPC(p,dt){return false;'),
        (b'function pursuit(dt){', b'function pursuit(dt){wanted=0;guards=[];policeHeli=null;return;'),
        (b'function mpReceiveHit(d){', b'function mpReceiveHit(d){return;'),
        (b'weapon:d.weapon', b'weapon:0'),
        (b's.weapon=clamp(Number(d.weapon)||0,0,4)', b's.weapon=0'),
    ]
    for old,new in changes:
        source=source.replace(old,new)
    style=b'<style>#weapons,#wheel,#cross,#punchbtn,#pushbtn{display:none!important}#ccPeaceFinder[hidden],#ccPeaceShutter[hidden]{display:none!important}#ccPeaceHub,#ccPeaceTourButton,#ccPeaceTask,#ccPeaceStoryBar,#ccPeaceShutter{display:none!important}body.ccPeacePlaying #sideActions,body.ccPeacePlaying #cc7tools,body.ccPeacePlaying #cc5HUD,body.ccPeacePlaying #gameSpeed,body.ccPeacePlaying #lock,body.ccPeacePlaying #recover,body.ccPeacePlaying #camera,body.ccPeacePlaying #phonebtn,body.ccPeacePlaying #ccChatToggle,body.ccPeacePlaying #cc6open,body.ccPeacePlaying #speed,body.ccPeacePlaying #releaseRank{display:none!important}#ccPeacePanel{touch-action:pan-y!important;-webkit-overflow-scrolling:touch}body.ccPeacePlaying #cc76mission{max-width:100%;overflow-wrap:break-word}</style>'
    script=b"""<script>
    document.title='Coast City - Peaceful Edition';
    (function(){
      function peacefulFrame(){
        weapon=0;shot=0;input.fire=false;wanted=0;
        if(wheelOpen)closeWheel();
        if(typeof onlinePeers!=='undefined')for(const peer of onlinePeers.values())peer.weapon=0;
        requestAnimationFrame(peacefulFrame);
      }
      requestAnimationFrame(peacefulFrame);
    })();
    </script>"""
    tour=b"""
const ccPeaceTour={points:[],index:0,region:-1,vehicle:null,done:0};
const ccPeaceTourButton=document.createElement('button');
ccPeaceTourButton.id='ccPeaceTourButton';
ccPeaceTourButton.textContent='ROADTRIP';
ccPeaceTourButton.style.cssText='position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:615;pointer-events:auto;background:#173b39;color:#fff;border:1px solid #78d6b7;border-radius:12px;padding:8px 13px;font:700 12px system-ui;max-width:48vw';
ccPeaceTourButton.hidden=true;
document.body.append(ccPeaceTourButton);
ccPeaceTourButton.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceTourButton.onclick=()=>{
 if(!active()||!car||race||roomAt||ccPeaceJob.kind)return;
 if(ccPeaceTour.points.length){extraGPS(ccPeaceTour.points[ccPeaceTour.index]);notice('ROADTRIP: Folge dem GPS');return;}
 const pts=expPoints(actor(),4,35);
 if(!pts){notice('Hier keine Tour verfuegbar.');return;}
 Object.assign(ccPeaceTour,{points:pts.map(p=>p.road),index:0,region:regionIndex,vehicle:car});
 extraGPS(ccPeaceTour.points[0]);notice('ROADTRIP gestartet: 4 Stationen, $600 Belohnung');
};
function ccPeaceTourTick(){
 const t=ccPeaceTour,show=scene==='play'&&!!car&&!race&&!mapOpen&&!phoneOpen&&!roomAt&&!vehicleEntry&&active();
 ccPeaceTourButton.hidden=true;
 if(!t.points.length){ccPeaceTourButton.textContent='ROADTRIP';return;}
 if(t.region!==regionIndex){t.points=[];way=null;return;}
 const target=t.points[t.index],distance=Math.round(D(actor(),target));
 ccPeaceTourButton.textContent='TOUR '+(t.index+1)+'/4 | '+distance+' m';
 if(!show||D(car,target)>9||Math.abs(car.v)>3)return;
 t.index++;cash+=150;
 if(t.index===t.points.length){t.done++;t.points=[];way=null;ccPeaceAward(100,'tours');notice('ROADTRIP beendet! $600 verdient');return;}
 extraGPS(t.points[t.index]);notice('Station '+t.index+'/4 erreicht | +$150');
}

let ccPeacePhotoMode=false,ccPeacePhotoAt=-10000,ccPeacePhotoCount=0;
const ccPeaceSubjects=new Set();
const ccPeaceFinder=document.createElement('div'),ccPeaceShutter=document.createElement('button');
ccPeaceFinder.id='ccPeaceFinder';ccPeaceShutter.id='ccPeaceShutter';
ccPeaceFinder.hidden=ccPeaceShutter.hidden=true;
ccPeaceFinder.style.cssText='position:fixed;inset:23% 26%;z-index:610;border:2px solid #ffffffb0;border-radius:12px;pointer-events:none;color:white;text-shadow:0 1px 5px black;text-align:center;display:flex;align-items:flex-end;justify-content:center;padding:8px;font:700 13px system-ui';
ccPeaceShutter.style.cssText='position:fixed;z-index:616;right:calc(var(--right,18px) + var(--u,60px) + 10px);bottom:calc(var(--bottom,18px) + var(--u,60px) + 10px);width:clamp(54px,11dvh,72px);height:clamp(54px,11dvh,72px);border:3px solid white;border-radius:50%;background:#167f70;color:white;font:700 11px system-ui;touch-action:none';
ccPeaceShutter.textContent='FOTO';
document.body.append(ccPeaceFinder,ccPeaceShutter);
const ccPeacePhotoButton=$('aim');
ccPeacePhotoButton.addEventListener('click',e=>{
 e.preventDefault();e.stopImmediatePropagation();
 if(!active()||car)return;
 ccPeacePhotoMode=!ccPeacePhotoMode;aim=ccPeacePhotoMode;input.fire=false;
 if(ccPeacePhotoMode)notice('FOTOMODUS: Motiv anvisieren und auf das Bild tippen');
},true);
ccPeaceShutter.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceShutter.onclick=e=>{e.stopPropagation();ccPeaceTakePhoto();};
function ccPeaceSubject(){
 if(roomAt)return {name:roomAt.name||'Innenraum',key:regionIndex+':room:'+roomAt.type+':'+roomAt.x+':'+roomAt.z};
 const cam=camera(),f=norm(sub(cam.t,cam.e)),items=[];
 for(const o of shops)items.push({o,y:Math.max(1,(o.h||2)*.5),name:o.name||'Stadtmotiv',key:'place:'+o.x+':'+o.z});
 for(const o of cars)if(o!==car)items.push({o,y:1,name:'Auto',key:'car:'+Math.round(o.x/35)+':'+Math.round(o.z/35)+':'+o.kind});
 for(const o of (regionWorld.animals||[]))items.push({o,y:.65,name:o.name||'Tier',key:'animal:'+o.type+':'+Math.round(o.x/45)+':'+Math.round(o.z/45)});
 let best=null,score=0;
 for(const i of items){
   const v=sub([i.o.x,i.y,i.o.z],cam.e),d=Math.hypot(...v);if(d<2||d>65)continue;
   const alignment=dot(f,v)/d;if(alignment<.96)continue;
   if(blocks.some(b=>b!==i.o&&b.h>1&&[.25,.5,.75].some(k=>cam.e[1]+v[1]*k<b.h&&boxHit(cam.e[0]+v[0]*k,cam.e[2]+v[2]*k,.05,b))))continue;
   const value=alignment-.001*d;if(value>score){score=value;best=i;}
 }
 return best?{name:best.name,key:regionIndex+':'+best.key}:null;
}
function ccPeaceTakePhoto(){
 if(!ccPeacePhotoMode||!active()||car||performance.now()-ccPeacePhotoAt<850)return;
 ccPeacePhotoAt=performance.now();
 const subject=ccPeaceSubject(),name=subject?.name||'Freies Stadtfoto';
 if(!lifeCapture(name+' #'+(ccPeacePhotoCount+1))){notice('Foto konnte nicht gespeichert werden');return;}
 ccPeacePhotoCount++;
 ccPeaceFinder.animate([{background:'rgba(255,255,255,.9)'},{background:'transparent'}],{duration:240});
 if(subject&&!ccPeaceSubjects.has(subject.key)){
   ccPeaceSubjects.add(subject.key);cash+=75;ccPeaceAward(35,'photos');
   let bonus=ccPeaceSubjects.size%5===0?250:0;cash+=bonus;
   notice('NEUES MOTIV: '+name+' | +$75'+(bonus?' + $250 Fotobonus':''));
 }else notice('Foto gespeichert - Handy / Galerie');
}
let ccPeaceLastScan=0;
function ccPeacePhotoTick(){
 const show=active()&&!car&&!vehicleEntry;
 if(!show)ccPeacePhotoMode=false;
 aim=show&&ccPeacePhotoMode;
 ccPeacePhotoButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 ccPeacePhotoButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 ccPeaceFinder.hidden=!show||!ccPeacePhotoMode;ccPeaceShutter.hidden=true;
 if(show&&ccPeacePhotoMode&&performance.now()-ccPeaceLastScan>180){
   ccPeaceLastScan=performance.now();const s=ccPeaceSubject();ccPeaceFinder.textContent=s?(ccPeaceSubjects.has(s.key)?s.name+' | fotografiert':s.name+' | neues Motiv +$75'):'Motiv suchen | '+ccPeaceSubjects.size+' entdeckt';
   ccPeaceFinder.style.borderColor=s?'#70efad':'#ffffffb0';
 }
}


window.ccPeaceMenuOpen=false;
const ccPeaceProfile={xp:0,photos:0,tours:0,deliveries:0,walks:0,places:[],chapter:0,festival:false};
try{const saved=JSON.parse(localStorage.getItem('cc-peaceful-career-v2')||'null');if(saved){for(const k of ['xp','photos','tours','deliveries','walks'])ccPeaceProfile[k]=Math.max(0,Number(saved[k])||0);ccPeaceProfile.chapter=Math.max(0,Math.min(6,Math.floor(Number(saved.chapter)||0)));ccPeaceProfile.festival=saved.festival===true;ccPeaceProfile.places=Array.isArray(saved.places)?saved.places.filter(v=>typeof v==='string').slice(0,100):[];for(const k of (Array.isArray(saved.subjects)?saved.subjects:[]).slice(0,500))if(typeof k==='string')ccPeaceSubjects.add(k);}}catch(e){}
function ccPeaceSave(){try{localStorage.setItem('cc-peaceful-career-v2',JSON.stringify({...ccPeaceProfile,subjects:[...ccPeaceSubjects].slice(-500)}));}catch(e){}}
function ccPeaceLevel(){return 1+Math.floor(ccPeaceProfile.xp/200);}
function ccPeaceAward(xp,kind){const old=ccPeaceLevel();ccPeaceProfile.xp+=xp;if(kind)ccPeaceProfile[kind]=(ccPeaceProfile[kind]||0)+1;ccPeaceSave();if(ccPeaceLevel()>old)notice('NEUES LEVEL: '+ccPeaceLevel());}
const ccPeaceJob={kind:'',points:[],index:0,region:-1,paid:0};
const ccPeaceHub=document.createElement('button'),ccPeacePanel=document.createElement('section'),ccPeaceTask=document.createElement('div');
ccPeaceHub.id='ccPeaceHub';ccPeacePanel.id='ccPeacePanel';ccPeaceTask.id='ccPeaceTask';
ccPeaceHub.hidden=ccPeacePanel.hidden=ccPeaceTask.hidden=true;
const ccPeaceCSS=document.createElement('style');ccPeaceCSS.textContent='#ccPeaceHub[hidden],#ccPeacePanel[hidden],#ccPeaceTask[hidden],#ccPeaceTourButton[hidden]{display:none!important}#ccPeaceHub{position:fixed;z-index:616;left:50%;bottom:max(10px,env(safe-area-inset-bottom));transform:translateX(-50%);border:1px solid #70d5b6;border-radius:12px;padding:8px 13px;background:#102e35ed;color:#effffb;font:700 12px system-ui;touch-action:manipulation}#ccPeaceTask{position:fixed;z-index:600;top:44px;left:50%;transform:translateX(-50%);max-width:48vw;text-align:center;padding:6px 10px;background:#102e35d9;color:white;border-radius:8px;font:600 11px system-ui;pointer-events:none}#ccPeacePanel{position:fixed;z-index:1500;inset:5% max(8%,12px);max-width:620px;margin:auto;background:#10232df5;color:#f0fff9;border:1px solid #507a78;border-radius:18px;padding:16px;overflow:auto;touch-action:pan-y;overscroll-behavior:contain;font:14px system-ui;box-sizing:border-box}#ccPeacePanel h2{margin:0 0 8px}#ccPeacePanel p{color:#c1d9d4;line-height:1.4;margin:8px 0}#ccPeacePanel button{display:block;width:100%;margin:7px 0;padding:12px;text-align:left;border-radius:9px;border:1px solid #426964;background:#1a3b43;color:white;font:600 14px system-ui}#ccPeacePanel button:disabled{opacity:.42}#ccPeacePanel progress{width:100%;height:12px;accent-color:#68dbac}';
document.head.append(ccPeaceCSS);document.body.append(ccPeaceHub,ccPeacePanel,ccPeaceTask);
for(const el of [ccPeaceHub,ccPeacePanel]){el.addEventListener('pointerdown',e=>e.stopPropagation());el.addEventListener('wheel',e=>e.stopPropagation(),{passive:true});}
function ccPeaceClose(){window.ccPeaceMenuOpen=false;ccPeacePanel.hidden=true;resetInput();}
function ccPeaceOpen(){if(!active())return;resetInput();unlock();ccPeacePhotoMode=false;aim=false;window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeaceBuildHub();}
ccPeaceHub.onclick=ccPeaceOpen;
window.addEventListener('keydown',e=>{if(window.ccPeaceMenuOpen&&e.key==='Escape'){e.stopImmediatePropagation();ccPeaceClose();}},true);
function ccPeaceStartJob(kind){
 if(ccPeaceJob.kind||ccPeaceTour.points.length||roomAt||race||scene!=='play')return;
 if(kind==='delivery'&&!car)return;
 if(kind==='walk'&&car)return;
 const pts=expPoints(actor(),kind==='delivery'?3:4,kind==='delivery'?35:18);
 if(!pts){ccPeaceClose();notice('Keine passenden Ziele in der Umgebung');return;}
 Object.assign(ccPeaceJob,{kind,points:pts.map(p=>kind==='delivery'?p.road:p),index:0,region:regionIndex,paid:0});
 extraGPS(ccPeaceJob.points[0]);ccPeaceClose();notice(kind==='delivery'?'Kurierdienst gestartet':'Entdeckungstour gestartet');
}
function ccPeaceRescue(){
 if(!car||roomAt||race)return false;
 const c=car,old={x:c.x,z:c.z,a:c.a};
 for(const radius of [1.5,2.5,4,6,9,12]){
  for(const off of [Math.PI,0,Math.PI/2,-Math.PI/2,.7,-.7,2.4,-2.4]){
   const x=old.x+Math.sin(old.a+off)*radius,z=old.z+Math.cos(old.a+off)*radius;
   const test={x,z,a:old.a,w:c.w,d:c.d};
   if(x<=-360||x>=172||Math.abs(z)>=360||blocks.some(o=>(o.h??1)>.18&&overlaps(test,o))||cars.some(o=>o!==c&&overlaps(test,o))||propHits(test).length||ccSignals().placed.some(o=>o.brokenAt===null&&overlaps(test,o)))continue;
   c.x=x;c.z=z;c.v=0;c.steer=0;c.cc77Heading=c.a;resetInput();return true;
  }
 }
 return false;
}

function ccPeaceGallery(){
 ccPeacePanel.replaceChildren();
 const back=document.createElement('button');back.textContent='ZURUECK ZU COAST LIFE';back.onclick=ccPeaceBuildHub;ccPeacePanel.append(back);
 const h=document.createElement('h2');h.textContent='DEINE FOTOS';ccPeacePanel.append(h);
 if(!lifeState.photos.length){const p=document.createElement('p');p.textContent='Noch keine Fotos. Benutze die Kamera beim Herumlaufen.';ccPeacePanel.append(p);return;}
 const grid=document.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px';
 for(const item of [...lifeState.photos].reverse()){const card=document.createElement('div'),image=document.createElement('img'),label=document.createElement('p');image.src=item.src;image.alt=item.name;image.style.cssText='display:block;width:100%;border-radius:8px';label.textContent=item.name;card.append(image,label);grid.append(card);}
 ccPeacePanel.append(grid);
}

function ccPeaceBuildHub(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 add('h2','COAST LIFE | LEVEL '+ccPeaceLevel());
 add('p','Dein Stadtleben. Keine Waffen, keine Kampfpunkte.');
 const progress=add('progress','');progress.max=200;progress.value=ccPeaceProfile.xp%200;
 add('p',ccPeaceProfile.xp+' XP | '+ccPeaceProfile.places.length+' Orte entdeckt | '+ccPeaceProfile.photos+' Fotomotive');
 button('ZURUECK ZUM SPIEL',ccPeaceClose);
 button('HAUPTSTORY | '+(ccPeaceProfile.festival?'ABGESCHLOSSEN':(ccPeaceProfile.chapter+1)+'/6'),ccPeaceStoryPage);
 button('KURIERDIENST | 3 Stopps | $450 + XP',()=>ccPeaceStartJob('delivery'),!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('STADTWANDERUNG | 4 Ziele | $320 + XP',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('ROADTRIP | 4 Stationen | $600',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!race);
 if(ccPeaceJob.kind||ccPeaceTour.points.length)button('GPS-AUFTRAG ABBRECHEN',()=>{ccPeaceJob.kind='';ccPeaceJob.points=[];ccPeaceTour.points=[];way=null;ccPeaceClose();notice('Auftrag beendet');});
 button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);
 button('PANNENHILFE | Auto aus Hindernis befreien',()=>{ccPeaceClose();notice(ccPeaceRescue()?'Fahrzeug befreit':'Kein freier Platz in der Naehe');},!car||!!race);
 add('p','PASS: '+ccPeaceProfile.deliveries+' Lieferungen | '+ccPeaceProfile.walks+' Wanderungen | '+ccPeaceProfile.tours+' Roadtrips');
 const missing=['residential','downtown','industrial','coast','forest','desert'].filter(k=>!ccPeaceProfile.places.includes(regionIndex+':'+k));
 add('p',missing.length?'Noch zu entdecken: '+missing.map(k=>realDistrictLabel(k)||k).join(', '):'Alle sechs Stadtviertel dieser Region entdeckt!');
}
let ccPeaceDiscoverAt=0;
function ccPeaceLifeTick(now){
 const show=active()&&!race&&!vehicleEntry;
 ccPeaceHub.hidden=true;ccPeaceHub.textContent='COAST LIFE | LV '+ccPeaceLevel();
 ccPeaceTask.hidden=true;
 if(window.ccPeaceMenuOpen)return;
 if(!show)return;
 if(!roomAt&&now-ccPeaceDiscoverAt>1500){
  ccPeaceDiscoverAt=now;const a=actor(),d=realDistrict(a.x,a.z),key=regionIndex+':'+d;
  if(d&&!ccPeaceProfile.places.includes(key)){ccPeaceProfile.places.push(key);ccPeaceAward(40);notice('NEUER ORT: '+realDistrictLabel(d)+' | +40 XP');}
 }
 const j=ccPeaceJob;if(!j.kind)return;
 if(j.region!==regionIndex){j.kind='';j.points=[];way=null;return;}
 const goal=j.points[j.index],distance=D(actor(),goal);
 ccPeaceTask.hidden=false;ccPeaceTask.textContent=(j.kind==='delivery'?'KURIER':'WANDERUNG')+' '+(j.index+1)+'/'+j.points.length+' | '+Math.round(distance)+' m';
 if(roomAt||j.kind==='delivery'&&(!car||Math.abs(car.v)>3)||j.kind==='walk'&&car||distance>(j.kind==='delivery'?9:5))return;
 const reward=j.kind==='delivery'?150:80;cash+=reward;j.index++;j.paid+=reward;
 if(j.index>=j.points.length){const kind=j.kind;ccPeaceAward(kind==='delivery'?120:90,kind==='delivery'?'deliveries':'walks');j.kind='';j.points=[];way=null;notice('AUFTRAG FERTIG | $'+j.paid+' verdient');return;}
 extraGPS(j.points[j.index]);notice('Station erreicht | +$'+reward);
}


const ccPeaceChapters=[
 {name:'Ankunft an der Kueste',story:'Mia braucht Hilfe: Das grosse Stadtfest am Luna Pier soll wieder stattfinden. Melde dich zuerst im Hafenbuero, um das Projekt zu starten.',goal:'Zum Harbor Office gehen',visit:'harbor',reward:250},
 {name:'Die Vorbereitungen',story:'Die Stadt braucht Material fuer das Fest. Liefere die Pakete aus und baue dir einen Ruf als zuverlaessiger Kurier auf.',goal:'2 Kurierauftraege abschliessen',stat:'deliveries',need:2,job:'delivery',reward:400},
 {name:'Eine Stadt im Rampenlicht',story:'Mia moechte Bilder fuer die Einladung zum Fest. Fotografiere verschiedene Motive in der Stadt.',goal:'5 verschiedene Fotomotive entdecken',stat:'photos',need:5,reward:500},
 {name:'Die Menschen der Stadt',story:'Das Fest soll alle Viertel zusammenbringen. Erkunde die Stadt und lerne ihre Umgebung kennen.',goal:'4 Stadtviertel in Coast City entdecken',stat:'districts',need:4,job:'walk',reward:600},
 {name:'Die letzte Probefahrt',story:'Die Vorbereitungen laufen. Pruefe die Feststrecke und erledige einen Roadtrip sowie eine Stadtwanderung.',goal:'1 Roadtrip und 1 Stadtwanderung abschliessen',stat:'routes',need:2,reward:750},
 {name:'Das grosse Stadtfest',story:'Alle Vorbereitungen sind geschafft. Kehre zum Luna Pier Park zurueck und eroeffne das Stadtfest.',goal:'Zu Fuss zum Luna Pier Park gehen',visit:'park',reward:5000}
];
const ccPeaceStoryBar=document.createElement('div');ccPeaceStoryBar.id='ccPeaceStoryBar';ccPeaceStoryBar.hidden=true;
ccPeaceStoryBar.style.cssText='position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:598;background:#102e35e8;border:1px solid #477f74;border-radius:10px;padding:6px 12px;color:#effffb;font:600 11px system-ui;text-align:center;max-width:48vw;pointer-events:none';
document.body.append(ccPeaceStoryBar);
function ccPeaceStoryProgress(c){if(c.stat==='districts')return ccPeaceProfile.places.filter(k=>k.startsWith('0:')).length;if(c.stat==='routes')return Number(ccPeaceProfile.tours>0)+Number(ccPeaceProfile.walks>0);return ccPeaceProfile[c.stat]||0;}
function ccPeaceStoryLocation(c){return regionIndex===0?shops.find(o=>o.type===c.visit)?.door:null;}
function ccPeaceStoryPage(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 button('ZURUECK ZU COAST LIFE',ccPeaceBuildHub);
 add('h2','COAST CITY | DAS STADTFEST');
 const prog=add('progress','');prog.max=6;prog.value=ccPeaceProfile.chapter;
 add('p',ccPeaceProfile.chapter+' von 6 Kapiteln abgeschlossen');
 if(ccPeaceProfile.festival){
  add('h2','STORY ABGESCHLOSSEN');
  add('p','Du hast das Stadtfest ermoeglicht und bist Ehrenbuerger von Coast City. Dein Abenteuer geht im freien Spiel weiter.');
  button('FREI WEITERSPIELEN',ccPeaceClose);return;
 }
 const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 add('h3','KAPITEL '+(ccPeaceProfile.chapter+1)+' | '+c.name);
 add('p',c.story);add('p','ZIEL: '+c.goal+(c.stat?' | '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:''));
 add('p','Belohnung: $'+c.reward);
 if(c.visit){
  const pos=ccPeaceStoryLocation(c);
  button(pos?'GPS ZUM ZIEL':'ZUERST NACH COAST CITY ZURUECKKEHREN',()=>{if(pos){extraGPS(pos);ccPeaceClose();}},!pos||!!ccPeaceJob.kind||!!ccPeaceTour.points.length);
 }
 if(c.job)button(c.job==='delivery'?'KURIER STARTEN (IM AUTO)':'STADTWANDERUNG STARTEN (ZU FUSS)',()=>ccPeaceStartJob(c.job),!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||(c.job==='delivery'?!car:!!car));
 if(c.stat==='photos')button('KAMERA BENUTZEN',()=>{ccPeaceClose();notice('Tippe auf KAMERA und fotografiere neue Motive');});
 if(c.stat==='routes'){
  button('ROADTRIP STARTEN (IM AUTO)',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!roomAt);
  button('STADTWANDERUNG STARTEN',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt);
 }
 add('h3','DEIN WEG ZUM FEST');
 for(let i=0;i<ccPeaceChapters.length;i++)add('p',(i<ccPeaceProfile.chapter?'[FERTIG] ':i===ccPeaceProfile.chapter?'[AKTIV] ':'[GESPERRT] ')+(i+1)+'. '+ccPeaceChapters[i].name);
 button('WEITERSPIELEN',ccPeaceClose);
}
function ccPeaceStoryFinish(c){
 if(ccPeaceProfile.festival)return;
 ccPeaceProfile.chapter++;cash+=c.reward;
 if(ccPeaceProfile.chapter>=6){ccPeaceProfile.festival=true;ccPeaceProfile.chapter=6;}
 ccPeaceAward(ccPeaceProfile.festival?500:100);
 ccPeaceSave();
 notice(ccPeaceProfile.festival?'STORY ABGESCHLOSSEN | EHRENBUERGER | +$5000':'KAPITEL ABGESCHLOSSEN | +$'+c.reward);
 if(ccPeaceProfile.festival){
  releaseSave();
  resetInput();unlock();window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeacePanel.replaceChildren();
  const h=document.createElement('h2');h.textContent='STADTFEST EROEFFNET!';
  const t=document.createElement('p');t.textContent='Du hast Coast City zusammengebracht. Das Fest am Luna Pier ist bereit. Alle sechs Kapitel geschafft: $5.000, 500 XP und der Titel Ehrenbuerger. Danke, dass du diese Stadt zu einem besseren Ort gemacht hast.';
  const b=document.createElement('button');b.textContent='FREI WEITERSPIELEN';b.onclick=ccPeaceClose;ccPeacePanel.append(h,t,b);
 }
}
let ccPeaceStoryAt=0;
function ccPeaceStoryTick(now){
 const show=active()&&!race&&!ccPeacePhotoMode&&!ccPeaceJob.kind&&!ccPeaceTour.points.length;
 ccPeaceStoryBar.hidden=!show||ccPeaceProfile.festival;
 if(!show||ccPeaceProfile.festival||now-ccPeaceStoryAt<600)return;
 ccPeaceStoryAt=now;const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 const pos=c.visit?ccPeaceStoryLocation(c):null;
 ccPeaceStoryBar.textContent='STORY '+(ccPeaceProfile.chapter+1)+'/6 | '+c.goal+(c.stat?' '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:pos?' | '+Math.round(D(actor(),pos))+' m':'');
 if(c.visit){
  if(pos&&!roomAt&&!way)extraGPS(pos);
  if(pos&&!roomAt&&!car&&D(player,pos)<7){way=null;ccPeaceStoryFinish(c);}
 }else if(ccPeaceStoryProgress(c)>=c.need)ccPeaceStoryFinish(c);
}
const ccPeaceOriginalStart=$('start').onclick;
$('start').onclick=function(){
 if(scene==='pause')return ccPeaceOriginalStart.call(this);
 init(true);notice('HAUPTSTORY: Hilf Mia, das Stadtfest am Luna Pier zu ermoeglichen');
 if(active()){ccPeaceOpen();ccPeaceStoryPage();}
};
if(scene==='menu')$('start').textContent='HAUPTSTORY STARTEN';


function ccPeaceCompactTick(){
 const playing=scene==='play'&&!mapOpen&&!phoneOpen&&$('hud').style.display!=='none';
 document.body.classList.toggle('ccPeacePlaying',playing);
 if(!playing)return;
 if($('cc76more')){
  document.body.classList.add('cc76clean');
  document.body.classList.toggle('cc76driving',!!car);
 }
 const aimButton=$('aim');aimButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 aimButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 const mission=$('cc76mission');
 if(mission){
  if(ccPeaceJob.kind)mission.textContent=ccPeaceTask.textContent;
  else if(ccPeaceTour.points.length)mission.textContent=ccPeaceTourButton.textContent;
  else if(!ccPeaceProfile.festival)mission.textContent=ccPeaceStoryBar.textContent;
  else mission.textContent='EHRENBUERGER | LEVEL '+ccPeaceLevel();
 }
}

const ccPeaceBaseFrame=gamePolishFrame;
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();ccPeaceLifeTick(now);ccPeaceStoryTick(now);ccPeaceCompactTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=30; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0
ISLAND_WORLDS={}
def island_leader(region):
    return next((k for k,p in PLAYERS.items() if not p.get('agent') and p['state']['region']==region),None)

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(airY=num(d.get('airY'),0,100),airPitch=num(d.get('airPitch'),-100,100),airRoll=num(d.get('airRoll'),-100,100),id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,MAX_PLAYERS)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),seatIndex=int(num(d.get('seatIndex'),-1,3,-1)),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,4)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear(); ISLAND_WORLDS.clear(); DAMAGE_WORLDS.clear(); SEAT_BOOK.clear(); NPC_WORLDS.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None


DAMAGE_WORLDS={}
def sync_damage(token,p,region,d,now):
    world=DAMAGE_WORLDS.setdefault(region,{'rev':0,'objects':{},'hits':{}})
    objects=world['objects'];hits=world['hits']
    for k,v in list(hits.items()):
        if now-v['at']>12:del hits[k]
    incoming=d.get('damage')
    for item in incoming[:48] if isinstance(incoming,list) else []:
        if not isinstance(item,dict):continue
        key=txt(item.get('id'),60);gen=int(num(item.get('g'),1,1000000000));claim=item.get('claim') is True
        if not key or not gen:continue
        kind=key[0];old=objects.get(key)
        row={'id':key,'g':gen,'owner':p['slot'],'at':now}
        if kind in ('p','s'):
            if not key[1:].isdigit() or int(key[1:])>100000:continue
            if old and old['token']==token and gen<old['g']:continue
            if not claim and (not old or old['token']!=token or old['g']!=gen):continue
            if kind=='p':
                v=item.get('values')
                if not isinstance(v,list) or len(v)!=12:continue
                row.update(values=[num(x,-1000,1000) for x in v],moving=item.get('moving') is True,knocked=item.get('knocked') is True)
            else:
                if old:continue
                row.update(fallA=num(item.get('fallA'),-100,100))
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='e' and claim:
            cid=txt(item.get('carId'),29);phase=int(num(item.get('phase'),1,2))
            if not cid or key!='e'+cid or old and old['phase']>=phase:continue
            row.update(carId=cid,phase=phase,x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000),a=num(item.get('a'),-100,100),wet=item.get('wet') is True,launched=item.get('launched') is True,panels=[num(v,0,100) for v in item['panels']] if isinstance(item.get('panels'),list) and len(item['panels'])==4 else [65,35,30,30],flight={k:num(item['flight'].get(k),-1000 if k in ('x','z') else -20,1000 if k in ('x','z') else 20) for k in ('x','z','a','vx','vz','vy','spin','roll','pitch')} if isinstance(item.get('flight'),dict) else None)
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='h' and claim:
            if old or len(objects)>=5000:continue
            cid=txt(item.get('carId'),29);prop=int(num(item.get('prop'),-1,100000,-1))
            if not cid and prop<0:continue
            row.update(carId=cid,prop=prop,u=num(item.get('u'),-3,3),v=num(item.get('v'),-3,3),y=num(item.get('y'),-1,4),tire=int(num(item.get('tire'),-1,3,-1)),glass=int(num(item.get('glass'),-1,3,-1)))
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='g' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            row.update(x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000));world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
        elif kind=='c' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            target=int(num(item.get('target'),1,MAX_PLAYERS));cid=txt(item.get('carId'),29)
            if not cid or not any(q['slot']==target and q['state']['region']==region for q in PLAYERS.values()):continue
            row.update(target=target,carId=cid,amount=num(item.get('amount'),0,100),zone=int(num(item.get('zone'),0,3)))
            world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
    cursor=int(num(d.get('damageCursor'),0,world['rev']))
    changes=sorted((v for v in [*objects.values(),*hits.values()] if v['rev']>cursor),key=lambda v:v['rev'])[:100]
    out=[dict({k:x for k,x in v.items() if k not in ('token','at')},age=max(0,now-v['at'])) for v in changes]
    return out, changes[-1]['rev'] if changes else world['rev']


SEAT_BOOK={}
def latest_player(p):
    return p.get('motion',p['state']) if p.get('motionAt',0)>=p['last'] else p['state']
def seat_cleanup(now):
    for key,res in list(SEAT_BOOK.items()):
        token,region,cid,idx=res['token'],key[0],key[1],key[2]
        p=PLAYERS.get(token)
        if p is None:
            del SEAT_BOOK[key];continue
        s=latest_player(p)
        if s['region']==region and s['seat']=='passenger' and s['carId']==cid and s.get('seatIndex')==idx and not s['dead']:
            res['until']=now+5
        elif now>res['until']:
            del SEAT_BOOK[key]
def seat_request(token,p,d,now):
    seat_cleanup(now)
    cid=txt(d.get('carId'),29);region=int(num(d.get('region'),0,3))
    if d.get('op')=='leave':
        for k,r in list(SEAT_BOOK.items()):
            if r['token']==token and k[:2]==(region,cid):del SEAT_BOOK[k]
        return 200,{'ok':True}
    if not cid or d.get('op')!='board':return 400,{'error':'Ungültiger Sitzplatz.'}
    s=latest_player(p)
    if s['region']!=region or s['dead'] or s['room'] or s['seat']!='foot':return 409,{'error':'Du musst neben dem Auto stehen.'}
    driver=next((v for k,q in PLAYERS.items() if k!=token and (v:=latest_player(q))['region']==region and v['visible'] and not v['dead'] and v['seat']=='driver' and v['carId']==cid),None)
    if driver is None:return 409,{'error':'Fahrer nicht verfügbar.'}
    pose=driver['drive'] or driver
    if math.hypot(s['x']-pose['x'],s['z']-pose['z'])>9 or abs(pose.get('v',0))>4 or pose.get('airY',0)>.7:return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
    for k,r in list(SEAT_BOOK.items()):
        if r['token']==token:
            if k[:2]==(region,cid):return 200,{'seatIndex':k[2]}
            del SEAT_BOOK[k]
    taken={k[2] for k in SEAT_BOOK if k[:2]==(region,cid)}
    for q in PLAYERS.values():
        v=latest_player(q)
        if v['region']==region and v['seat']=='passenger' and v['carId']==cid and not v['dead']:taken.add(v.get('seatIndex',-1))
    idx=next((i for i in (1,2,3) if i not in taken),None)
    if idx is None:return 409,{'error':'Auto voll (4/4).'}
    SEAT_BOOK[(region,cid,idx)]={'token':token,'until':now+5}
    return 200,{'seatIndex':idx}


NPC_WORLDS={}
def sync_npcs(token,p,region,d,now):
    w=NPC_WORLDS.setdefault(region,{'rev':0,'rows':{},'shots':[],'seq':0})
    rows=w['rows'];host=island_leader(region)
    incoming=d.get('npcRows')
    if token==host and isinstance(incoming,list):
        nxt={}
        for r in incoming[:140]:
            if not isinstance(r,list) or len(r)!=16:continue
            key=txt(r[0],40)
            if not key:continue
            h=num(r[5],0,100)
            if key in rows:h=min(h,rows[key][5])
            nxt[key]=[key,num(r[1],-1000,1000),num(r[2],-1000,1000),num(r[3],-100,100),int(num(r[4],0,100)),h,int(num(r[6],0,100)),num(r[7],-100,100),num(r[8],0,1),num(r[9],-2,2),num(r[10],0,20),int(num(r[11],0,10000)),num(r[12],0,1000),-1 if r[13]==-1 else 1,num(r[14],-100,100),int(h<=0)]
        w['rows']=rows=nxt;w['rev']+=1
    ev=d.get('npcEvents')
    for e in ev[:32] if isinstance(ev,list) else []:
        if not isinstance(e,list) or len(e)!=4 or type(e[0]) is not int or e[0]<=p.get('npcSeq',0):continue
        p['npcSeq']=e[0]
        if e[1]=='hit' and token!=host:
            key=txt(e[2],40);r=rows.get(key);s=p.get('motion',p['state'])
            if r is not None and math.hypot(s['x']-r[1],s['z']-r[2])<70:
                r[5]=max(0,r[5]-num(e[3],0,25));r[15]=int(r[5]<=0);w['rev']+=1
        elif e[1]=='shot':
            s=p.get('motion',p['state']);x=num(e[2],-1000,1000);z=num(e[3],-1000,1000)
            if math.hypot(s['x']-x,s['z']-z)<8:
                w['seq']+=1;w['shots'].append([w['seq'],p['slot'],x,z,now])
    w['shots']=[v for v in w['shots'][-100:] if now-v[4]<3]
    return {'npcRev':w['rev'],'npcRows':list(rows.values()) if d.get('npcKnown')!=w['rev'] else None,'npcShots':[v[:4] for v in w['shots'] if v[0]>num(d.get('npcShotAt'),0,1e12)]}

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':f'Die gemeinsame Welt ist voll ({MAX_PLAYERS}/{MAX_PLAYERS}).'}
            slot=next(i for i in range(1,MAX_PLAYERS+1) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if action=='seat':return seat_request(token,p,d,now)
        if action=='motion':
            if now-p.get('motionAt',0)<.035:return 429,{'error':'Zu viele Bewegungsanfragen'}
            p['motionAt']=p['seen']=now;p['motion']=state(d.get('state'))
            region=p['motion']['region']; peers=[]
            for k,q in PLAYERS.items():
                if k==token:continue
                stamp=q.get('motionAt',0);s=q.get('motion') if stamp>=q['last'] else q['state']
                if s is None:s=q['state'];stamp=q['last']
                if s['region']!=region:continue
                peers.append(dict(slot=q['slot'],netAt=max(stamp,q['last']),x=s['x'],z=s['z'],a=s['a'],region=s['region'],room=s['room'],seat=s['seat'],drive=s['drive']))
            damage,cursor=sync_damage(token,p,region,d,now)
            return 200,{'players':peers,'damage':damage,'damageCursor':cursor,**sync_npcs(token,p,region,d,now)}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        region=p['state']['region']
        regional_leader=island_leader(region)
        # Agents initially meet the lobby host; human players stay on their own island.
        if regional_leader is None and p.get('agent'):
            regional_leader=LEADER
            region=PLAYERS[LEADER]['state']['region']
        if regional_leader is None: regional_leader=LEADER
        if token==regional_leader:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                world={'region':region,'netAt':now,'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
                ISLAND_WORLDS[region]=(token,world)
                if token==LEADER:
                    if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],region)
                    WORLD=world
        cached=ISLAND_WORLDS.get(region)
        regional_world=cached[1] if cached and cached[0]==regional_leader else None
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if target['state']['region']!=p['state']['region']:continue
            if typ in ('claim','release') and target is not PLAYERS[regional_leader]:continue
            if typ=='claimResult' and token!=regional_leader:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[regional_leader]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent')),netAt=q['last']) for k,q in PLAYERS.items() if k!=token],'world':({k:v for k,v in regional_world.items() if k!='cars'} if regional_world and d.get('knownWorld')==regional_world.get('netAt') else regional_world),'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class LobbyServer(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        zipped=mime.startswith('application/json') and len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding','').lower()
        if zipped:body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if zipped:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu 30 Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'10.3','maxPlayers':MAX_PLAYERS,'htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/motion','/api/seat','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);LobbyServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
