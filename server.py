"""One shared lobby; Python 3.10+, standard library only."""
import base64, gzip, hashlib, json, math, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML=Path(__file__).with_name('index.html').read_bytes()
# IV wheel geometry, before legacy vehicle damage patches.
for _ivwheel_a, _ivwheel_b in [
    ("function carMesh(suv,levels=null,entryOpen=false){", "// IV: layered wheel rim, machined lip, tapered spokes and hub bolts.\nfunction ccIVRim(b,side,z,suv){\n const y=.355, silver=[.63,.66,.69], edge=[.81,.83,.85], dark=[.12,.14,.16], steel=[.31,.33,.35], n=24;\n const point=(x,r,a)=>[side*x,y+r*Math.cos(a),z+r*Math.sin(a)];\n function face(a,c,d,e,col){if(side>0)b.quad(a,c,d,e,col);else b.quad(e,d,c,a,col);}\n function ring(x,ri,ro,col){for(let i=0;i<n;i++){const a=i*TAU/n,c=(i+1)*TAU/n;face(point(x,ro,a),point(x,ro,c),point(x,ri,c),point(x,ri,a),col);}}\n ring(1.115,.025,.225,dark);\n ring(1.129,.085,.202,steel);\n ring(1.141,.212,.246,silver);\n ring(1.147,.233,.246,edge);\n const spokes=suv?6:8;\n for(let i=0;i<spokes;i++){const a=i*TAU/spokes;\n  face(point(1.145,.061,a-.24),point(1.145,.221,a-.065),point(1.145,.221,a+.065),point(1.145,.061,a+.24),silver);\n }\n ring(1.151,.025,.078,silver);\n ring(1.155,.0,.029,edge);\n for(let i=0;i<5;i++){const a=i*TAU/5;\n  face(point(1.158,.048,a-.12),point(1.158,.061,a-.10),point(1.158,.061,a+.10),point(1.158,.048,a+.12),dark);\n }\n // Fine sidewall rings remain inside the original tire outline.\n ring(1.098,.267,.270,[.075,.079,.084]);ring(1.085,.298,.301,[.065,.070,.075]);\n}\nfunction carMesh(suv,levels=null,entryOpen=false){"),
    ("b.ell(side*1.10,.355,z,.028,.245,.245,chrome,16,6);b.ell(side*1.13,.355,z,.012,.17,.17,black,14,5);for(let k=0;k<6;k++){let a=k*TAU/6,dy=Math.cos(a),dz=Math.sin(a),ty=-dz*.026,tz=dy*.026;let X=side*1.145;b.quad([X,.355+dy*.05+ty,z+dz*.05+tz],[X,.355+dy*.21+ty,z+dz*.21+tz],[X,.355+dy*.21-ty,z+dz*.21-tz],[X,.355+dy*.05-ty,z+dz*.05-tz],chrome);}b.ell(side*1.15,.355,z,.019,.062,.062,chrome,10,5);", "ccIVRim(b,side,z,suv);"),
]:
    _ivwheel_a, _ivwheel_b = _ivwheel_a.encode('utf-8'), _ivwheel_b.encode('utf-8')
    if HTML.count(_ivwheel_a)!=1: raise RuntimeError('IV wheel patch mismatch: '+repr(_ivwheel_a[:100]))
    HTML=HTML.replace(_ivwheel_a,_ivwheel_b,1)

# IV player HP: migrate legacy saves by fraction; preserve NPC and vehicle limits.
for _hp_old, _hp_new, _hp_count in [
    ("hp=100", "hp=500", 5),
    ("hp=Math.min(100", "hp=Math.min(500", 9),
    ("hp>=100", "hp>=500", 1),
    ("hp=clamp(d.hp,1,100)", "hp=ccIVRestoreHP(d)", 1),
    ("s.hp=clamp(Number(d.hp)||0,0,100)", "s.hp=clamp(Number(d.hp)||0,0,500)", 1),
    ("hp+' / 100 HP'", "hp+' / 500 HP'", 1),
    ("style.width=hp+'%'", "style.width=(hp/5)+'%'", 1),
    ("limit(finite(hp),0,100)", "limit(finite(hp)/5,0,100)", 1),
    ("Ausgeruht · 100 HP", "Ausgeruht · 500 HP", 1),
    ("story,cash,hp,clock,wanted,cool,campaign:", "story,cash,hp,hpMax:500,clock,wanted,cool,campaign:", 1),
    ("function releaseRestore(d){", "function ccIVRestoreHP(d){const modern=d?.hpMax===500;const v=Number.isFinite(d?.hp)?d.hp:(modern?500:100);return Math.max(1,Math.min(500,modern?v:v*5));}\nfunction releaseRestore(d){", 1),
]:
    _hp_old, _hp_new = _hp_old.encode('utf-8'), _hp_new.encode('utf-8')
    if HTML.count(_hp_old) != _hp_count: raise RuntimeError('IV player HP patch mismatch: '+repr(_hp_old))
    HTML=HTML.replace(_hp_old,_hp_new)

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
    ("*MAPSPAN+MAPCENTER,-360,175)", "*MAPSPAN+MAPCENTER,regionIndex===0?-1650:-360,175)", 2),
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
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.1 shared island pedestrian simulation */\nlet cc91Epoch=-1,cc91Region=-1,cc91Ref=null,cc91Known=-1,cc91HostReady=false,cc91Last=0,cc91Serial=0,cc91Events=[],cc91ShotAt=0;\nfunction cc91Ready(){if(cc91Epoch!==onlineEpoch||cc91Region!==regionIndex||cc91Ref!==regionWorld){cc91Epoch=onlineEpoch;cc91Region=regionIndex;cc91Ref=regionWorld;cc91Known=-1;cc91HostReady=false;cc91Last=0;cc91Events=[];cc91ShotAt=0;}return !!onlineSession;}\nfunction cc91Id(p){return p.cc91Id||(p.cc91Id=onlineSession.slot+'-'+(++cc91Serial));}\nfunction cc91Hit(p,amount){if(!cc91Ready()||p2pHost||!people.includes(p)||!p.cc91Id)return;cc91Events.push([++cc91Serial,'hit',p.cc91Id,amount]);}\nfunction cc91Shot(){if(!cc91Ready()||roomAt)return;cc91Events.push([++cc91Serial,'shot',player.x,player.z]);}\nfunction cc91Near(p,r){return D(p,actor())<=r||mpConnected()&&[...onlinePeers.values()].some(o=>o.region===regionIndex&&o.visible&&!o.room&&D(p,o)<r);}\nfunction cc91Sim(){return !mpConnected()||p2pHost;}\nfunction cc91Pack(now){if(!cc91Ready()||!p2pHost||!cc91HostReady||now-cc91Last<145||race)return null;cc91Last=now;let round=v=>Math.round((Number(v)||0)*100)/100;return people.slice(0,140).map(p=>{const i=personProfile(p);return [cc91Id(p),round(p.x),round(p.z),round(p.a),p.kind||0,round(p.hp),i.look,round(i.phase||0),round(i.walk||0),round(fallTilt(p)),round(p.motion?.y||0),p.e?.id??0,round(p.s||0),p.dir||1,round(p.fallHeading??p.a),p.dead?1:0];});}\nfunction cc91SetHealth(p,h){if(h>=p.hp)return;p.hp=h;if(h<=0){p.dead=true;p.fightUntil=p.fleeUntil=0;if(p.chatMate)endPair(p);knockdown(p,1e9);}else{knockdown(p,.35);if(p.motion){p.motion.ivStandingHit=true;p.motion.y=0;p.motion.vy=0;}}}\nfunction cc91Receive(q,region,epoch,sent){\n if(epoch!==onlineEpoch||region!==regionIndex||!cc91Ready())return;\n const ids=new Set(sent.map(e=>e[0]));cc91Events=cc91Events.filter(e=>!ids.has(e[0]));\n if(Array.isArray(q.npcShots))for(const e of q.npcShots){if(e[0]<=cc91ShotAt)continue;cc91ShotAt=e[0];if(e[1]===onlineSession.slot)continue;if(!roomAt&&D(actor(),{x:e[2],z:e[3]})<65&&typeof ccPeaceTakePhoto==='undefined')soundEvent('shot');if(p2pHost)for(const p of people)if(p.hp>0&&D(p,{x:e[2],z:e[3]})<35)ccPanic(p,{x:e[2],z:e[3]},'shot',.1);}\n if(!Array.isArray(q.npcRows)){if(p2pHost&&!cc91HostReady)cc91HostReady=true;return;}\n const old=new Map(people.filter(p=>p.cc91Id).map(p=>[p.cc91Id,p])),next=[];\n for(const d of q.npcRows){const [id,x,z,a,kind,hp,look,phase,walk,tilt,y,e,s,dir,heading,dead]=d;\n let p=old.get(id);if(p2pHost&&cc91HostReady){if(p)cc91SetHealth(p,hp);continue;}\n if(!p){p={cc91Id:id,x,z,a,kind,hp,maxHP:NPC_HP,e:edges[e]||edges[0],s,dir,stun:0,phase:0,civilian:true};}\n const i=personProfile(p);i.look=clamp(look,0,civilianOutfits.length-1);p.hp=hp;p.dead=!!dead||hp<=0;p.e=edges[e]||edges[0];p.s=s;p.dir=dir;\n if(p2pHost){Object.assign(p,{x,z,a,fallHeading:heading});i.phase=phase;i.walk=walk;p.cc91Target=null;p.cc91Remote=false;if(p.dead){p.stun=p.stunMax=1e9;p.motion={age:1,y:0,vx:0,vz:0,vy:0,spin:0,fixed:false,seed:0,roll:0};}}\n else{p.cc91Remote=true;p.cc91Target={x,z,a,phase,walk,tilt:p.dead&&Math.abs(tilt)<.1?1.48:tilt,y,heading};if(p.cc91Tilt===undefined)p.cc91Tilt=0;}\n next.push(p);\n }\n if(!p2pHost||!cc91HostReady){if(!p2pHost||q.npcRows.length)people=next;cc91HostReady=p2pHost;}\n cc91Known=Number(q.npcRev)||0;\n}\nfunction cc91Tick(dt){if(!mpConnected()||p2pHost)return;let k=1-Math.exp(-dt*15);for(const p of people){const t=p.cc91Target;if(!t)continue;p.x=mix(p.x,t.x,k);p.z=mix(p.z,t.z,k);p.a=cc85Angle(p.a,t.a,k);const i=personProfile(p);i.phase=cc85Angle(i.phase||0,t.phase,k);i.walk=mix(i.walk||0,t.walk,k);p.cc91Tilt=mix(p.cc91Tilt||0,t.tilt,k);p.fallHeading=cc85Angle(p.fallHeading??p.a,t.heading,k);if(t.y>.01){p.motion=p.motion||{age:1,seed:0,roll:0};p.motion.y=t.y;}else p.motion=null;}}\n/* 9.1 stunt expansion and direction-aware loop track */\nconst cc91Loops=[cc84Loop,{x:-485,z:65,r:10,w:13},{x:-414,z:125,r:12,w:13}];\nlet cc91ParkExtra=null;\nfunction cc91LoopMesh(b,L){const steel=[.39,.45,.48],yellow=[1,.72,.10];for(let i=0;i<80;i++){let a=i*TAU/80,t=(i+1)*TAU/80,Y=q=>L.r*(1-Math.cos(q))+.05,Z=q=>L.z+L.r*Math.sin(q),l=L.x-L.w/2,u=L.x+L.w/2;b.quad([l,Y(a),Z(a)],[l,Y(t),Z(t)],[u,Y(t),Z(t)],[u,Y(a),Z(a)],steel,1);for(const x of [l,u])b.quad([x,Y(a),Z(a)],[x,Y(t),Z(t)],[x,Y(t)+.24,Z(t)],[x,Y(a)+.24,Z(a)],yellow);}for(const side of [-1,1]){b.box(L.x+side*(L.w/2+.5),0,L.z,.5,L.r*1.5,.5,[.75,.22,.12]);b.floor(L.x-L.w/2,L.z+side*2-15,L.x+L.w/2,L.z+side*2+15,.035,[.28,.30,.32],32);}}\nfunction cc91Park(){if(cc91ParkExtra)return cc91ParkExtra;const b=new Mesh(),yellow=[1,.73,.11];for(const L of cc91Loops.slice(1))cc91LoopMesh(b,L);for(const L of cc91Loops)for(const side of [-1,1])for(let n=0;n<4;n++){let z=L.z+side*(15+n*6);b.floor(L.x-1,z-1,L.x+1,z+1,.045,yellow);}for(let n=0;n<8;n++){let x=-451+Math.sin(n*Math.PI/2)*5,z=140+n*8;b.disk(x,z,.052,1.6,[.94,.44,.10],1);b.box(x,0,z,.3,.75,.3,yellow);}for(let x=-510;x<-365;x+=8){b.floor(x,-151,x+4,-150.7,.035,yellow);b.floor(x,210,x+4,210.3,.035,yellow);}for(let z=-145;z<210;z+=12){b.box(-517,0,z,.45,.8,.45,[.92,.55,.12]);}return cc91ParkExtra=b.upload();}\n\nrequestAnimationFrame(frame);\n</script>", 1),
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
    ("const MAPSPAN=1000, MAPCENTER=-125;", "const MAPSPAN=3500, MAPCENTER=-800;const cc33Map={zoom:1,x:0,z:0};", 1),
    ("road(hills[4],south[0],12);", "road(hills[4],south[0],12);if(region===0){\n const hash=(i,j)=>{let v=Math.sin(i*12.9898+j*78.233)*43758.5453;return v-Math.floor(v);};\n const core=nodes.slice(),grid=[],cols=[-2150,-1770,-1370,-990,-590],rows=[-1430,-1050,-655,-245,190,615,1010,1430];\n for(let j=0;j<rows.length;j++){let row=[];for(let i=0;i<cols.length;i++){let x=cols[i]+(hash(i,j)-.5)*260+55*Math.sin(j*1.7+i*.8),z=rows[j]+(hash(j+31,i)-.5)*225+35*Math.cos(i*1.8+j);if(i===2&&Math.abs(z)<215)x=-1210;row.push(addNode(x,z));}grid.push(row);}\n for(let j=0;j<grid.length;j++)for(let i=0;i<cols.length;i++){let n=grid[j][i];if(i)road(grid[j][i-1],n,(hash(i+10,j)-.5)*175,j===1||j===5?25:11);if(j)road(grid[j-1][i],n,(hash(i,j+20)-.5)*160,i===1||i===4?24:11);if(i&&j&&(i+j)%3===0)road(grid[j-1][i-1],n,90*(hash(i,j)-.5),17);if(i<4&&j&&((i*3+j)%5===0))road(grid[j-1][i+1],n,(hash(j,i)-.5)*80,13);}\n for(let j=0;j<grid.length;j++){const n=nodes[grid[j][4]],z=n.z;let x=-215+85*Math.sin(j*2.15),p=addNode(x,z+(hash(j,12)-.5)*90);road(n.i,p,35);if(j){const prev=nodes.find(q=>q.i===grid[j-1][4]);if(prev&&Math.abs(z)<850)road(prev.i,p,-20);}const nearest=core.slice().sort((a,b)=>D(a,nodes[p])-D(b,nodes[p]))[0];if(Math.abs(z)<850&&nearest)road(p,nearest.i,22);}\n const townSeeds=grid.flat().filter((id,i)=>i%2===0);for(const id of townSeeds){const n=nodes[id],rot=hash(id,77)*Math.PI*2,ring=[];for(let k=0;k<5;k++){const a=rot+k*Math.PI*2/5,r=65+hash(id,k)*40;ring.push(addNode(n.x+Math.cos(a)*r,n.z+Math.sin(a)*r));}for(let k=0;k<5;k++){road(ring[k],ring[(k+1)%5],(hash(id,k)-.5)*20);if(k%2===0)road(id,ring[k],0);}}\n const island=[];for(let j=0;j<7;j++){const z=-1120+j*375,row=[addNode(460+Math.sin(j*.9)*27,z+Math.sin(j*2)*24),addNode(650+Math.cos(j*1.7)*23,z-30+Math.cos(j)*27)];road(row[0],row[1],(hash(j,40)-.5)*30,13);if(j)for(let i=0;i<2;i++)road(island[j-1][i],row[i],(hash(i,j+80)-.5)*65,i===0?22:14);island.push(row);}\n for(const j of [1,3,5]){const z=[-745,5,755][[1,3,5].indexOf(j)],a=addNode(160,z),b=addNode(420,z),near=core.slice().sort((p,q)=>D(p,nodes[a])-D(q,nodes[a]))[0];if(near)road(near.i,a,8);road(a,b,0,24);road(b,island[j][0],0,22);}\n const ap=addNode(-1500,125),aq=addNode(-1500,55),ar=addNode(-1455,55);const near=grid.flat().map(i=>nodes[i]).sort((a,b)=>D(a,nodes[ap])-D(b,nodes[ap]))[0];road(near.i,ap,8);road(ap,aq,0);road(aq,ar,0);\n}", 1),
    ("m.floor(-370,-370,177,370,0,", "if(region===0)cc34LandMesh(m);else m.floor(-370,-370,177,370,0,", 1),
    ("m.floor(177,-370,195,370,0,[.83,.75,.58],33.1);m.floor(195,-550,550,550,-.02,[.11,.44,.55],7);", "if(region!==0)m.floor(177,-370,195,370,0,[.83,.75,.58],33.1);m.floor(-2550,-1850,1050,1850,-.12,[.11,.44,.55],7);", 1),
    ("Math.hypot(X,Z)<85?rnd(9,27):rnd(4,8)", "Math.hypot(X,Z)<115?rnd(15,48):rnd(4,8)", 1),
    ("const cityShadows=shadeMesh.upload();return {", "cc93County(region,chunks,blocks,roadDist);cc30Country(region,chunks,blocks,roadDist);const cityShadows=shadeMesh.upload();return {", 1),
    ("zone(-370,-370,195,370,'#53684f');", "if(regionIndex===0){for(const [poly,color] of [[cc34Main(),'#677c66'],[cc34Island(),'#80947b'],...cc35Keys().map(p=>[p,'#82977d'])]){ctx.beginPath();poly.forEach(([x,z],i)=>{const q=project(x,z);i?ctx.lineTo(...q):ctx.moveTo(...q);});ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='#c9be98';ctx.lineWidth=1.3;ctx.stroke();}for(const z of [-745,5,755])zone(177,z-12,425,z+12,'#b4b8ac');if(!mini){for(const [label,x,z] of [['WEST COUNTY',-1700,1150],['COAST BEACH',550,920],['BISCAYNE BAY',285,360]]){let q=project(x,z);ctx.fillStyle='#fff0cd';ctx.font='bold 11px Arial';ctx.fillText(label,q[0],q[1]);}}}else zone(-370,-370,195,370,'#53684f');", 1),
    ("zone(177,-370,195,370,'#c7ac75');", "if(regionIndex!==0)zone(177,-370,195,370,'#c7ac75');", 1),
    ("-360,360)};routeKey='';", "regionIndex===0?-2490:-360,regionIndex===0?2490:360)};routeKey='';", 2),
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
    ("const names=['UNBEWAFFNET','PISTOLE','MP','KARABINER'];", "const names=['UNBEWAFFNET','PISTOLE','MP','KARABINER','GRANATE','C4'];", 1),
    ("i*TAU/4;b.textContent=n;", "i*TAU/names.length;b.textContent=n;", 1),
    ("weapon=(weapon+d+4)%4;openWheel()", "weapon=(weapon+d+6)%6;openWheel()", 1),
    ("s.weapon=clamp(Number(d.weapon)||0,0,3)", "s.weapon=clamp(Number(d.weapon)||0,0,4)", 1),
    ("else if(d.id[0]==='s'){const p=ccSignals()", "else if(d.id[0]==='e'){cc93RemoteRow(d);}else if(d.id[0]==='g'){if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined')cc93Blast(d.x,d.z,.75);}else if(d.id[0]==='s'){const p=ccSignals()", 1),
    ("c.damage=d.damage||0;c.panelDamage=d.panels||[0,0,0,0];}}next.push(c);", "c.damage=d.damage||0;c.panelDamage=d.panels||[0,0,0,0];}cc93ApplyCar(c);}next.push(c);", 1),
    ("cc88Target(c,d,t,true);", "cc88Target(c,d,t,true);cc93ApplyCar(c);", 1),
    ("Coast City OneWorld 9.2 – 3D-Open-World-Spiel", "Coast City OneWorld 9.3 – 3D-Open-World-Spiel", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.3 Coast County: expanded land, arcade vehicle destruction and throwable effect. */\nfunction cc93Land(x,z){return cc84ParkBounds(x,z)||(regionIndex===0?cc34Land(x,z):x>=-370&&x<=195&&Math.abs(z)<=370)||(x>=177&&x<=272&&Math.abs(z-airfield.z)<=155);}\nfunction cc93County(region,chunks,blocks,roadDist){\n if(region!==0)return;\n const palette=[[.42,.49,.25],[.52,.52,.29],[.33,.43,.24],[.57,.48,.29]];\n for(const sign of [-1,1])for(let x=-354;x<177;x+=82)for(let k=0;k<6;k++){\n  const z=sign*(403+k*72),b=new Mesh(),color=palette[(Math.floor((x+354)/82)+k)%palette.length];\n  const rand=(n)=>{let v=Math.sin(x*12.9898+z*78.233+n*37.719)*43758.5453;return v-Math.floor(v);};\n  if(roadDist(x,z)>15){const w=18+rand(1)*11,d=18+rand(2)*10;b.floor(Math.max(-370,x-w),z-d,Math.min(177,x+w),z+d,.012,color,1);\n   if(k%2===0)for(let j=-w+2;j<w;j+=4)if(x+j>-369&&x+j<176)b.floor(x+j,z-d+1,x+j+.55,z+d-1,.018,[.38,.33,.20],1);\n  }\n  for(let n=0;n<8;n++){const X=x+(rand(n*3+9)-.5)*66,Z=z+(rand(n*3+10)-.5)*63;if(X< -365||X>173||Math.abs(Z)>804||Math.abs(Z)<375||roadDist(X,Z)<4.2)continue;\n   if(k%2||rand(n*3+11)>.65){const hh=3+rand(n+30)*3;b.box(X,0,Z,.34,hh,.34,[.36,.27,.15]);b.ell(X,hh,Z,1.8,1.7,1.8,[.22,.39,.17],7,5);blocks.push({x:X,z:Z,w:.38,d:.38,h:hh});}\n  }\n  if(k===1&&Math.floor((x+354)/82)%3===1&&roadDist(x,z)>22){b.box(x,0,z,12,4,9,[.64,.52,.38]);b.box(x,4,z,13,.4,10,[.42,.20,.13]);b.box(x,0,z+4.6,3,2.7,.12,[.24,.20,.17]);blocks.push({x,z,w:12,d:9,h:4.4});}\n  if(b.v.length)chunks.push({x,z,m:b.upload()});\n }\n}\nvar cc93Fx=[],cc93Throws=[],cc93Mesh=null,cc93ShakeUntil=0,cc93ShakeStart=0,cc93FxRegion=-1,cc93FxEpoch=-1,cc93Wrecks=new Map();\nfunction cc93Context(){if(cc93FxRegion!==regionIndex||cc93FxEpoch!==onlineEpoch){cc93FxRegion=regionIndex;cc93FxEpoch=onlineEpoch;cc93Fx=[];cc93Throws=[];cc93Wrecks.clear();}}\nfunction cc93Haptic(){try{navigator.vibrate?.([90,45,130]);}catch(_){}}\nfunction cc93Blast(x,z,power=1){cc93Context();cc93Fx.push({x,z,t:performance.now(),power});if(cc93Fx.length>35)cc93Fx.shift();if(!roomAt&&D(actor(),{x,z})<42){soundEvent('bump');try{tone(58,.40,.22,'sine',24);}catch(_){}if(D(actor(),{x,z})<20){cc93ShakeStart=performance.now();cc93ShakeUntil=cc93ShakeStart+650;cc93Haptic();}}}\nfunction cc93Publish(c,phase){if(!onlineSession||!cc89Ready())return;const id=mpId(c);cc89Pending.push({id:'e'+id,g:++cc89Serial,claim:true,phase,carId:id,x:c.x,z:c.z,a:c.a,wet:!!c.cc93Wet});}\nfunction cc93Start(c,wet=false){if(!c||c.cc93Wreck)return;c.cc93Wreck=1;c.cc93Wet=wet;c.cc93WreckAt=performance.now();c.cc93Local=true;c.damage=100;c.airborne=false;c.loop=null;c.airY=0;c.v=0;if(c!==car){release(c);c.mode='park';}if(c===car){resetInput();notice(wet?'WASSERSCHADEN · MOTOR RAUCHT':'MOTORSCHADEN · AUTO RAUCHT');}cc93Publish(c,1);}\nfunction cc93Finish(c){if(c.cc93Wreck===2)return;c.cc93Wreck=2;c.cc93WreckAt=performance.now();c.v=0;c.damage=100;c.panelDamage=[100,100,100,100];release(c);if(c!==car)c.mode='park';cc93Blast(c.x,c.z);cc93Publish(c,2);if(c===car&&!mpPassenger){mpDown();c.mode='park';}}\nfunction cc93WaterStep(c,x,z,a){if(c!==car||mpPassenger||race||cc93Land(x,z))return false;c.x=x;c.z=z;c.a=a;cc93Start(c,true);return true;}\nfunction cc93WreckStep(c,dt){if(!c.cc93Wreck)return false;c.v=0;return true;}\nfunction cc93RemoteRow(d){if(!d||!d.carId)return;cc93Context();const prev=cc93Wrecks.get(d.carId);if(prev&&prev.phase>=d.phase)return;cc93Wrecks.set(d.carId,d);\n const c=cars.find(c=>c.mpId===d.carId);if(c&&!(c===car&&!mpPassenger&&c.cc93Local))cc93ApplyWreck(c,d);\n if(d.phase===2&&d.owner!==onlineSession?.slot&&(d.age||0)<3){cc93Blast(d.x,d.z);if(car?.mpId===d.carId&&mpPassenger&&!mpDead)mpDown();}\n}\nfunction cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;c.cc93Wreck=d.phase;c.cc93Wet=!!d.wet;c.cc93WreckAt=performance.now()-(d.age||0)*1000;c.damage=100;c.v=0;c.x=d.x;c.z=d.z;c.a=d.a;c.cc88=null;if(d.phase===2)c.panelDamage=[100,100,100,100];}\nfunction cc93ApplyCar(c){if(!cc93Wrecks)return;const d=cc93Wrecks.get(c.mpId);if(d)cc93ApplyWreck(c,d);}\nfunction cc93MeshSet(){if(cc93Mesh)return cc93Mesh;const b=new Mesh(),s=new Mesh(),g=new Mesh();b.ell(0,0,0,1,1,1,[1,1,1],10,7);s.ell(0,0,0,1,1,1,[1,1,1],9,6);g.ell(0,0,0,.14,.16,.14,[.27,.34,.22],9,6);return cc93Mesh={flame:b.upload(),smoke:s.upload(),grenade:g.upload()};}\nfunction cc93Smoke(c){if(!c.cc93Wreck&&(c.damage||0)<72)return;if(D(c,actor())>100)return;const m=cc93MeshSet(),now=performance.now()/1000,p=carLightPoint(c,0,1.1);for(let i=0;i<5;i++){let f=(now*.72+i/5)%1,sz=.25+f*.75;draw(m.smoke,p.x+Math.sin(now*1.5+i)*f*.35,.7+f*2.7,p.z-f*.7,0,c.cc93Wet?[.67,.70,.70]:[.22+f*.18,.23+f*.18,.24+f*.18],[sz,sz*.8,sz]);}}\nfunction cc93DrawFX(){if(!cc93Fx||!cc93Throws||roomAt)return;const now=performance.now(),m=(cc93Fx.length||cc93Throws.length)?cc93MeshSet():null;if(!m)return;\n for(const g of cc93Throws)draw(m.grenade,g.x,g.y,g.z,now*.008);\n for(const e of cc93Fx){const t=(now-e.t)/1000;if(t<0||t>2.5||D(actor(),e)>100)continue;if(t<.65){let s=(.4+5*t)*e.power;draw(m.flame,e.x,1+s*.30,e.z,0,[1,.42,.045],[s,s*.8,s]);draw(m.flame,e.x,1+s*.12,e.z,0,[1,.82,.22],[s*.55,s*.5,s*.55]);}for(let i=0;i<5;i++){let f=t*.8+i*.10,s=(.4+f*.8)*e.power;draw(m.smoke,e.x+Math.sin(i*2.4)*f,1+f*2,e.z+Math.cos(i*2.4)*f,0,[.28,.29,.30],[s,s*.85,s]);}}\n}\nfunction cc93Grenade(){if(!active()||mpDead||car||roomAt||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;cc93Context();if(cc93Throws.length>=4)return;shot=1.15;cc93Throws.push({x:player.x,z:player.z,y:1.2,a:yaw,t:0});soundEvent('push');}\nfunction cc93Tick(now,dt){cc93Context();cc93Fx=cc93Fx.filter(e=>now-e.t<2500);\n if(car&&!mpPassenger&&!race&&!mpDead&&!car.airborne&&!car.loop&&!cc93Land(car.x,car.z))cc93Start(car,true);\n for(const c of cars){if(c.cc93Local&&c.cc93Wreck===1&&now-c.cc93WreckAt>1800)cc93Finish(c);else if(!c.cc93Wreck&&c.damage>=100&&(c===car&&!mpPassenger||(!onlineSession||p2pHost)&&c.mode!=='remote'))cc93Start(c);}\n if(mpPassenger&&car?.cc93Wreck===2&&!mpDead){cc93Blast(car.x,car.z);mpDown();}\n if(scene==='play'&&!mpDead){for(const g of cc93Throws){g.t+=dt;const s=dt*11,nx=g.x+Math.sin(g.a)*s,nz=g.z+Math.cos(g.a)*s;if(g.t<.85&&!blocks.some(o=>boxHit(nx,nz,.15,o))){g.x=nx;g.z=nz;}g.y=Math.max(.15,1.2+Math.sin(Math.min(1,g.t/.85)*Math.PI)*2.1-g.t*.8);if(g.t>=1.8&&!g.done){g.done=true;cc93Blast(g.x,g.z,.75);if(onlineSession&&cc89Ready())cc89Pending.push({id:'g'+onlineSession.slot+'-'+(++cc89Serial),g:cc89Serial,claim:true,x:g.x,z:g.z});for(const c of cars)if(!c.cc93Wreck&&D(c,g)<6){const amount=38*(1-D(c,g)/7);c.damage=clamp((c.damage||0)+amount,0,100);c.panelDamage=c.panelDamage||[0,0,0,0];c.panelDamage[0]=clamp(c.panelDamage[0]+amount,0,100);cc89CarHit(c,amount,0);}for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);}}cc93Throws=cc93Throws.filter(g=>!g.done);}\n}\nconst cc93OriginalCamera=camera;camera=function(){const c=cc93OriginalCamera();const now=performance.now();if(now<cc93ShakeUntil){let k=(cc93ShakeUntil-now)/650*.28,t=(now-cc93ShakeStart)*.08;return {...c,e:[c.e[0]+Math.sin(t*2.1)*k,c.e[1]+Math.sin(t*1.3)*k,c.e[2]+Math.cos(t*1.9)*k],t:[c.t[0]+Math.sin(t)*k,c.t[1],c.t[2]+Math.cos(t)*k]};}return c;};\nconst cc93OriginalShoot=shoot;shoot=function(){if(weapon===4){cc93Grenade();return;}cc93OriginalShoot();};\n\nrequestAnimationFrame(frame);\n</script>", 1),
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
    ("requestAnimationFrame(frame);\n</script>", "\n/* 9.5: animated fire, ocean floor and diving. */\nvar cc95Depth=0,cc95Dive=false,cc95Bed=null,cc95BedRegion=-1,cc95Fire=null;\nconst cc95Clamp=(v,a,b)=>Math.max(a,Math.min(b,v));\nfunction cc95Floor(x,z){\n const limit=regionIndex===0?810:370;\n const dist=Math.hypot(Math.max(-370-x,0,x-195),Math.max(Math.abs(z)-limit,0));\n const coast=Math.min(dist,Math.hypot(Math.max(177-x,0,x-272),Math.max(Math.abs(z-airfield.z)-155,0)));\n return -Math.max(.7,Math.min(23,.65+coast*.15+Math.min(1,coast/14)*(1.3+Math.sin(x*.044)*Math.cos(z*.051)*1.25)));\n}\nfunction cc95BuildBed(){\n if(cc95Bed&&cc95BedRegion===regionIndex)return cc95Bed;\n if(cc95Bed){gl.deleteBuffer(cc95Bed.b);bound=null;}\n const b=new Mesh(),step=15;\n const p=(x,z)=>[x,cc95Floor(x,z),z];\n for(let x=-850;x<850;x+=step)for(let z=-900;z<900;z+=step){\n  if(cc93Land(x,z)&&cc93Land(x+step,z)&&cc93Land(x,z+step)&&cc93Land(x+step,z+step))continue;\n  const X=Math.min(850,x+step),Z=Math.min(900,z+step),v=.5+.5*Math.sin(x*1.17+z*.37);\n  b.quad(p(x,z),p(x,Z),p(X,Z),p(X,z),[.48+v*.12,.43+v*.11,.30+v*.09],0);\n  if(v>.90&&!cc93Land(x+6,z+6)&&cc95Floor(x+6,z+6)<-2){\n   const y=cc95Floor(x+6,z+6),r=.6+v*.8;\n   b.ell(x+6,y+.1,z+6,r,.45+r*.30,r*.72,[.25,.31,.29],7,4);\n  }\n  if(v<.06&&!cc93Land(x+5,z+5)&&cc95Floor(x+5,z+5)<-2){\n   let y=cc95Floor(x+5,z+5);\n   for(let j=0;j<3;j++)b.ell(x+5+j*.23,y+.38,z+5,.10,.55+j*.12,.15,[.14,.32,.21],5,3);\n  }\n }\n cc95BedRegion=regionIndex;return cc95Bed=b.upload();\n}\nfunction cc95Visuals(){\n if(cc95Fire)return cc95Fire;\n const b=new Mesh(),p=new Mesh(),sm=new Mesh(),spark=new Mesh();\n b.ell(0,0,0,1,1,1,[1,1,1],11,7);for(let i=9;i<b.v.length;i+=10)b.v[i]=5;\n p.ell(0,0,0,1,1,1,[1,1,1],7,5);for(let i=9;i<p.v.length;i+=10)p.v[i]=5;\n sm.ell(0,0,0,1,1,1,[1,1,1],9,6);\n spark.ell(0,0,0,.035,.20,.035,[1,1,1],5,3);for(let i=9;i<spark.v.length;i+=10)spark.v[i]=5;\n return cc95Fire={b:b.upload(),p:p.upload(),sm:sm.upload(),spark:spark.upload()};\n}\nfunction cc95Flames(x,y,z,t,power,n=9){\n const m=cc95Visuals();\n for(let i=0;i<n;i++){\n  const a=i*2.39996,f=(t*2.5+i*.173)%1,spread=.55+f*.42;\n  const xx=x+Math.sin(a+t*1.1)*spread*power,zz=z+Math.cos(a+t*.8)*spread*power,yy=y+f*1.65*power;\n  const w=(.28+.32*Math.sin(f*Math.PI))*power,ht=(.45+.70*Math.sin(f*Math.PI))*power;\n  draw(m.p,xx,yy,zz,a,[1,.19+.42*(1-f),.025],[w,ht,w*.82],Math.sin(a)*.25);\n  if(f<.54)draw(m.p,xx,yy-.12,zz,a,[1,.76,.19],[w*.54,ht*.64,w*.54]);\n }\n}\ncc93Smoke=function(c){\n if(!c.cc93Wreck&&(c.damage||0)<72||D(c,actor())>90)return;\n const m=cc95Visuals(),t=performance.now()/1000,p=carLightPoint(c,0,1.1),y=cc95CarSink(c);\n if(c.cc93Wreck===2&&!c.cc93Wet)cc95Flames(c.x,.55,c.z,t,.85,7);\n if(c.cc93Wet&&c.cc93Wreck===2)return;\n for(let i=0;i<8;i++){\n  let f=(t*.48+i/8)%1,sz=.16+f*.85;\n  draw(m.sm,p.x+Math.sin(t*1.3+i)*f*.42,.65+y+f*3.1,p.z-f*.7,0,c.cc93Wet?[.58,.69,.70]:[.12+f*.15,.12+f*.15,.13+f*.15],[sz,sz*.78,sz]);\n }\n};\ncc93DrawFX=function(){\n if(roomAt)return;\n const now=performance.now(),m=(cc93Fx.length||cc93Throws.length)?cc95Visuals():null;if(!m)return;\n if(cc93Throws.length){const gmesh=cc93MeshSet().grenade;for(const g of cc93Throws)draw(gmesh,g.x,g.y,g.z,now*.008);}\n for(const e of cc93Fx){\n  const t=(now-e.t)/1000;if(t<0||t>4.5||D(actor(),e)>105)continue;\n  const power=e.power,wet=!cc93Land(e.x,e.z);\n  if(t<.9){const grow=.45+3.1*Math.sin(Math.min(1,t/.9)*Math.PI*.82),fade=1-t/.9;\n   for(let i=0;i<12;i++){\n    const a=i*2.39996,r=grow*(.18+(i%4)*.16)*power,s=(.32+grow*.36)*power;\n    draw(m.b,e.x+Math.sin(a)*r,.3+grow*(.30+i%3*.19)*power,e.z+Math.cos(a)*r,a,[1,.20+fade*.43,.02+fade*.13],[s,s*(.8+i%3*.18),s]);\n   }\n   if(t<.18)draw(m.b,e.x,.7,e.z,0,[1,.97,.72],[grow*power,grow*.72*power,grow*power]);\n  }\n  if(t<1.6)for(let i=0;i<13;i++){\n   const a=i*2.39996,v=2+(i%5)*.8,r=t*v*power,y=.5+(2.6+i%4)*t-2.9*t*t;\n   if(y>0)draw(m.spark,e.x+Math.sin(a)*r,y,e.z+Math.cos(a)*r,a,wet?[.72,.91,1]:[1,.51,.10],[1,.65+1.6*(1-t/1.6),1],.7);\n  }\n  if(t>.12)for(let i=0;i<10;i++){\n   const a=i*2.39996,f=Math.max(0,t-i*.055),s=(.35+f*.40)*power;\n   draw(m.sm,e.x+Math.sin(a)*f*.65*power,.5+f*(1.15+i%3*.22)*power,e.z+Math.cos(a)*f*.65*power,0,wet?[.60,.69,.70]:[.12+f*.035,.12+f*.035,.13+f*.035],[s,s*.85,s]);\n  }\n }\n};\nfunction cc95CarSink(c){\n if(!c.cc93Wet)return 0;\n const t=Math.max(0,(performance.now()-(c.cc93WreckAt||performance.now()))/1000);\n return c.cc93Wreck===2?Math.max(cc95Floor(c.x,c.z)+.6,-1.7-t*.85):-.18-Math.min(1.52,t*.30);\n}\nfunction cc95Toggle(){if(!cc94Swim(player)||!active())return;cc95Dive=!cc95Dive;cc95Button.textContent=cc95Dive?'AUFTAUCHEN':'TAUCHEN';}\nconst cc95Button=document.createElement('button');cc95Button.id='cc95Dive';cc95Button.type='button';cc95Button.textContent='TAUCHEN';cc95Button.hidden=true;\ncc95Button.style.cssText='position:fixed;right:calc(var(--right,12px) + 10px);bottom:calc(var(--bottom,12px) + 85px);min-width:100px;min-height:44px;z-index:140;border-radius:12px;background:#103448dd;color:white;border:1px solid #a6e2f8;font:700 12px system-ui;touch-action:manipulation;';\ndocument.body.append(cc95Button);cc95Button.addEventListener('pointerdown',e=>e.stopPropagation());cc95Button.addEventListener('click',e=>{e.stopPropagation();cc95Toggle();});\nwindow.addEventListener('keydown',e=>{if(e.code==='Space'&&cc94Swim(player)&&active()){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)cc95Toggle();}},true);\nconst cc95Walk=gameWalk;gameWalk=function(p,dx,dz,dt,desired){\n if(p===player&&cc94Swim(p)){\n  const maxDepth=Math.max(.15,-cc95Floor(p.x,p.z)-.36),target=cc95Dive?maxDepth:0;\n  cc95Depth+=cc95Clamp(target-cc95Depth,-dt*2.6,dt*1.85);\n  cc95Depth=cc95Clamp(cc95Depth,0,maxDepth);\n  if(cc95Depth>.4)desired=Math.min(desired,2.1);\n }else if(p===player){cc95Depth=0;cc95Dive=false;}\n return cc95Walk(p,dx,dz,dt,desired);\n};\ncc94DrawSwim=function(p,model,scale,phase){\n const t=performance.now()/1000,stroke=p===player?cc95Clamp((p.walkSpeed||0)/2.8,0,1):cc95Clamp(p.humanGait||.6,0,1),depth=p===player?cc95Depth:0,f=t*(2.5+stroke*3.5);\n const y=-.12-depth+Math.sin(f*2)*.035;\n const a=.2+stroke*(1.05+Math.sin(f)*.82),b=.2+stroke*(1.05-Math.sin(f)*.82);\n draw(model,p.x,y,p.z,p.a,white,scale,0,[f,0,0,5],[stroke,.25,a,b],0,[0,0,0,0]);\n if(depth<.35&&stroke>.08)for(let i=0;i<4;i++){let d=.22+i*.28,off=Math.sin(f+i)*.37;draw(shadowModel,p.x-Math.sin(p.a)*d+Math.cos(p.a)*off,.01,p.z-Math.cos(p.a)*d-Math.sin(p.a)*off,0,[.72,.92,1],[.22+i*.12,.05,.10]);}\n if(depth>.35&&p===player){const m=cc95Visuals();for(let i=0;i<4;i++){let k=(t*.6+i*.25)%1;draw(m.p,p.x+Math.sin(t+i)*.12,y+.28+k*.65,p.z+.22,0,[.62,.83,.88],[.027+k*.025,.027+k*.025,.027+k*.025]);}}\n};\nconst cc95Camera=camera;camera=function(){\n const c=cc95Camera();\n if(scene==='play'&&cc94Swim(player)){\n  if(cc95Depth>.38){const y=-cc95Depth+.20;return {...c,e:[c.e[0],Math.min(-.20,Math.max(cc95Floor(c.e[0],c.e[2])+.3,y+.45)),c.e[2]],t:[player.x,y,player.z]};}\n  return {...c,e:[c.e[0],Math.max(.45,c.e[1]),c.e[2]],t:[c.t[0],.05,c.t[2]]};\n }\n return c;\n};\nconst cc95DrawFX=drawFX;drawFX=function(){\n if(scene==='play'&&!roomAt&&cc94Swim(player)&&cc95Depth>.18){draw(cc95BuildBed());}\n return cc95DrawFX();\n};\nconst cc95HUD=hud;hud=function(){\n cc95HUD();const swim=scene==='play'&&cc94Swim(player)&&active();\n cc95Button.hidden=!swim;if(!swim){cc95Dive=false;cc95Depth=0;}\n cc95Button.textContent=cc95Dive?'AUFTAUCHEN':'TAUCHEN';\n};\n\nrequestAnimationFrame(frame);\n</script>", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('9.5 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Coast City 9.6 radial equipment selector.
_old = "requestAnimationFrame(frame);\n</script>".encode('utf-8')
_new = "\n/* 9.6 — permanent equipment access and radial touch selector */\n(()=>{\n const wheel=$('wheel'),btn=$('weapons'),items=[...wheel.querySelectorAll('button')];\n const labels=['UNBEWAFFNET','PISTOLE','MP','KARABINER','GRANATE','C4'];\n const icons=['✋','◈','▰','▱','●','▣'];\n const css=document.createElement('style');css.textContent=`\n body.cc96armed.cc76clean #weapons:not([hidden]){display:block!important;position:absolute!important;right:calc(var(--right) + var(--u) + 9px)!important;bottom:calc(var(--bottom) + var(--u) + 9px)!important;top:auto!important;left:auto!important;z-index:75!important}\n body.cc96armed #weapons[hidden]{display:none!important}\n body.cc96armed #wheel{width:min(320px,78vw,78dvh);height:min(320px,78vw,78dvh);border:2px solid #d5e0e5aa;background:var(--cc96ring,#14232de8);box-shadow:0 12px 50px #000b,inset 0 0 30px #0008;z-index:300;touch-action:none;pointer-events:auto}\n body.cc96armed #wheel button{width:29%;min-height:44px;padding:4px 2px;border-radius:12px;border:1px solid #d6e0e44d;font:700 clamp(8px,2.4vmin,11px) system-ui;color:#fff;touch-action:none;pointer-events:auto;line-height:1.2}\n body.cc96armed #wheel button[data-picked=true]{background:#e2c481!important;color:#18202a;box-shadow:0 0 15px #e2c48188;border-color:#fff1ce}\n body.cc96armed #wheel button span{display:block;font:700 19px system-ui}\n body.cc96armed #wheel:after{content:attr(data-current);white-space:pre-line;display:grid;place-content:center;text-align:center;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:35%;height:35%;border:1px solid #b9c9d680;border-radius:50%;background:#10202bf5;color:white;font:700 clamp(9px,2.6vmin,12px) system-ui;pointer-events:none}\n `;document.head.append(css);\n let picked=weapon,drag=null;\n function allowed(){return typeof ccPeaceTakePhoto==='undefined'&&scene==='play'&&!car&&!mpDead&&!mapOpen&&!phoneOpen&&!cc94Swim(player)&&$('hud').style.display!=='none';}\n function paint(i){picked=i;const n=items.length;const step=360/n;\n  wheel.style.setProperty('--cc96ring','conic-gradient(from '+(i*step-step/2)+'deg,#a68549e8 0deg '+step+'deg,#14232dee '+step+'deg 360deg)');\n  wheel.dataset.current=labels[i]+'\\nAUSWÄHLEN';items.forEach((b,j)=>{b.dataset.picked=String(j===i);b.setAttribute('aria-pressed',String(j===i));});}\n function select(i){if(!allowed()||i<0||i>=items.length)return;weapon=i;aim=false;input.fire=false;paint(i);closeWheel();}\n function radial(e){const r=wheel.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;if(Math.hypot(x,y)<r.width*.18)return -1;return Math.round(((Math.atan2(x,-y)+Math.PI*2)%(Math.PI*2))/(Math.PI*2/items.length))%items.length;}\n items.forEach((b,i)=>{const a=-Math.PI/2+i*Math.PI*2/items.length;\n  b.style.left=(50+Math.cos(a)*34)+'%';b.style.top=(50+Math.sin(a)*34)+'%';\n  b.textContent='';const span=document.createElement('span');span.textContent=icons[i];b.append(span,document.createTextNode(labels[i]));b.setAttribute('aria-label',labels[i]);b.onclick=e=>{e.stopPropagation();select(i);};\n });\n const oldOpen=openWheel,oldClose=closeWheel;\n openWheel=function(){if(!allowed())return;resetInput();aim=false;oldOpen();if(wheelOpen){wheelUntil=Infinity;paint(weapon);btn.setAttribute('aria-expanded','true');}};\n closeWheel=function(){drag=null;oldClose();btn.setAttribute('aria-expanded','false');};\n btn.textContent='WAFFEN';btn.setAttribute('aria-label','Waffenrad öffnen');btn.setAttribute('aria-expanded','false');\n wheel.setAttribute('role','group');wheel.setAttribute('aria-label','Rundes Waffen-Auswahlrad');\n wheel.addEventListener('pointerdown',e=>{if(!wheelOpen)return;e.stopPropagation();e.preventDefault();drag=e.pointerId;wheel.setPointerCapture(e.pointerId);const i=radial(e);if(i>=0)paint(i);});\n wheel.addEventListener('pointermove',e=>{if(drag!==e.pointerId)return;e.stopPropagation();const i=radial(e);if(i>=0)paint(i);});\n wheel.addEventListener('pointerup',e=>{if(drag!==e.pointerId)return;e.stopPropagation();e.preventDefault();drag=null;const i=radial(e);if(i>=0)select(i);else closeWheel();});\n wheel.addEventListener('pointercancel',()=>{drag=null;closeWheel();});\n wheel.addEventListener('click',e=>e.stopPropagation());\n const oldFrame=gamePolishFrame;gamePolishFrame=function(now,dt){oldFrame(now,dt);const ok=allowed();document.body.classList.toggle('cc96armed',typeof ccPeaceTakePhoto==='undefined');btn.hidden=!ok;if(!ok&&wheelOpen)closeWheel();};\n})();\n\nrequestAnimationFrame(frame);\n</script>".encode('utf-8')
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
    ("requestAnimationFrame(frame);\n</script>", "\n/* 10.3: aim before firing, all local and multiplayer shots. */\nconst cc103Shoot=shoot;\nshoot=function(){if(typeof ccPeaceTakePhoto==='undefined'&&weapon>0&&!aim){input.fire=false;notice('Erst ZIELEN aktivieren');return;}return cc103Shoot();};\n\nrequestAnimationFrame(frame);\n</script>", 1),
    ("Coast City OneWorld 10.2 – 3D-Open-World-Spiel", "Coast City OneWorld 10.3 – 3D-Open-World-Spiel", 1),
]:
    _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
    if HTML.count(_old) != _count: raise RuntimeError('10.3 patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,_count)


# Classic Alex: feature patches only, no map expansion.
for _old, _new in [
    ("cash+=Math.round(d*2);notice('STUNT · '+Math.round(d)+' m Sprung');", "const reward=c.stuntJump.ringHit?250:100;cash+=reward;notice('STUNT · +$'+reward+' · '+Math.round(d)+' m');"),
    ("c.stuntJump={x:c.x,z:c.z};", "c.stuntJump={x:c.x,z:c.z,ring:!!p.ring,ringHit:false};"),
    ("{shirt:[.13,.32,.49],pants:[.13,.19,.25],skin:[.69,.47,.33],hair:[.085,.06,.045],style:0,build:1}", "{shirt:[.115,.245,.31],pants:[.105,.12,.135],skin:[.39,.24,.155],hair:[.035,.029,.026],style:0,build:1.10,wear:'jacket',haircut:'short',cc12:true}"),
    ("let shirt=o.shirt,pants=o.pants,skin=o.skin,hair=o.hair,shoe=[.055,.065,.075],sole=[.12,.13,.14];", "let shirt=o.shirt,pants=o.pants,skin=o.skin,hair=o.hair,shoe=o.cc12?[.82,.82,.78]:[.055,.065,.075],sole=o.cc12?[.62,.64,.61]:[.12,.13,.14];"),
    ("if(detail){box(.265,.862,0,.098,.032,.108,", "if(o.cc12){for(let side of [-1,1]){let ax=side*.265,fore=side>0?6:8;profile(ax,[[.83,.044,.049],[.91,.052,.059],[1.08,.063,.07],[1.12,.055,.061]],[.85,.85,.82],fore,.25);box(side*.074,1.285,.145,.096,.105,.017,shade(shirt,.90));box(side*.074,1.398,.135,.10,.045,.02,shade(shirt,.75));}box(0,1.05,.145,.034,.36,.015,shade(shirt,.68));box(0,1.43,.084,.085,.067,.018,[.83,.84,.80]);}if(detail){box(.265,.862,0,.098,.032,.108,"),
    ("const defaults={skin:2,hair:0,shirt:0,pants:0,haircut:'short',wear:'tee'", "const defaults={skin:4,hair:0,shirt:0,pants:1,haircut:'short',wear:'jacket'"),
    ("style:30,build:+l.build,wear:l.wear", "style:30,cc12:l.shirt===0&&l.wear==='jacket'&&l.skin===4,build:+l.build,wear:l.wear"),
    ("const lookKey=dot3D?'cc-look-dot':'cc-look';", "const lookKey=dot3D?'cc-look-dot':'cc-look-v12';"),
    ("if(custom)apply();", "if(custom)apply();else if(!dot3D)apply();"),
    ("requestAnimationFrame(frame);\n</script>", "releaseCatalog.push({id:'coast-lambo',name:'Lamborghini',price:10000,kind:0,t:[.96,.68,.06],label:'Supersportwagen',speed:200/3.6,accel:1.9,steer:.96},{id:'coast-bolide',name:'Bugatti Bolide',price:100000,kind:0,t:[.12,.36,.78],label:'Hypercar',speed:600/3.6,accel:2.9,steer:1.10});\nconst cc12Damage=damageCar;damageCar=function(c,...args){if(c.ownedId==='coast-bolide')return;return cc12Damage(c,...args);};\nconst cc12StartWreck=cc93Start;cc93Start=function(c,wet=false){if(c?.ownedId==='coast-bolide'&&!wet){c.damage=0;c.panelDamage=[0,0,0,0];return;}return cc12StartWreck(c,wet);};\nconst ccAlexRingRamp=cc84Ramps[0];ccAlexRingRamp.ring=true;const ccAlexRingZ=ccAlexRingRamp.z+ccAlexRingRamp.len+12,ccAlexRingY=ccAlexRingRamp.h+2.5;\nlet cc12Ring=null;\nfunction cc12RingModel(){if(cc12Ring)return cc12Ring;const b=new Mesh(),r=3.0;for(let i=0;i<32;i++){const a=i*TAU/32,t=(i+1)*TAU/32;for(const [inner,outer,z,col] of [[r-.27,r+.24,0,[.90,.32,.045]],[r-.06,r+.09,.035,[1,.82,.22]]])b.quad([Math.cos(a)*inner,Math.sin(a)*inner,z],[Math.cos(a)*outer,Math.sin(a)*outer,z],[Math.cos(t)*outer,Math.sin(t)*outer,z],[Math.cos(t)*inner,Math.sin(t)*inner,z],col,5);}return cc12Ring=b.upload();}\nconst cc12ParkDraw=cc84DrawPark;cc84DrawPark=function(){cc12ParkDraw();if(regionIndex===0)draw(cc12RingModel(),ccAlexRingRamp.x,ccAlexRingY,ccAlexRingZ);};\nconst cc12Air=cc84AirStep;cc84AirStep=function(c,dt){if(c.stuntJump?.ring&&!c.stuntJump.ringHit&&c.z<ccAlexRingZ&&c.z+c.airVZ*dt>=ccAlexRingZ&&Math.hypot(c.x-ccAlexRingRamp.x,(c.airY||0)+.7-ccAlexRingY)<2.7)c.stuntJump.ringHit=true;return cc12Air(c,dt);};\nconst cc12PetNames=['Normal','Selten','Legendär','Episch','Mythisch'],cc12PetPay=[1,5,10,30,100],cc12PetWeights=[60,25,10,4,1];let cc12Pet=null,cc12PetAt=0,cc12PetEarn=0;\ntry{const p=JSON.parse(localStorage.getItem('cc20-pet')||'null');if(Number.isInteger(p)&&p>=0&&p<5)cc12Pet=p;}catch(_){}\nphApps.push(['cc12pets','Haustiere','#447d62','<path d=\"M12 12c-3 0-7 4-7 7 0 2 3 2 7 0 4 2 7 2 7 0 0-3-4-7-7-7Z\"/><circle cx=\"7\" cy=\"8\" r=\"2\"/><circle cx=\"12\" cy=\"5\" r=\"2\"/><circle cx=\"17\" cy=\"8\" r=\"2\"/>']);\nconst cc12Ph=phRender;phRender=function(){if(phView!=='cc12pets')return cc12Ph();const p=phPages[phView];if(!p)return;p.replaceChildren();phHeading(p,'Chip & Haustiere');phCard(p,'Aktives Haustier',cc12Pet===null?'Noch keines':cc12PetNames[cc12Pet]+' · $'+cc12PetPay[cc12Pet]+'/s');phNode('p',p,'phmuted','Haustier kaufen: 1.000 Spiel-Dollar. Das neue Haustier ersetzt dein bisheriges. Seltenheit: 60 / 25 / 10 / 4 / 1 %.');const btn=phButton(p,'Haustier kaufen · $1.000',()=>{if(cash<1000){notice('Nicht genug Spielgeld');return;}cash-=1000;let v=Math.random()*100,n=0;while(n<4&&v>=cc12PetWeights[n])v-=cc12PetWeights[n++];cc12Pet=n;try{localStorage.setItem('cc20-pet',JSON.stringify(n));}catch(_){}phRender();},true);};\nconst cc12Release=releaseTick;releaseTick=function(dt){cc12Release(dt);if(cc12Pet!==null&&releaseStarted){cc12PetEarn+=dt;while(cc12PetEarn>=1){cc12PetEarn-=1;cash+=cc12PetPay[cc12Pet];}}};\nconst cc12Init=init;init=function(...args){const result=cc12Init(...args);cc12PetAt=0;cc12PetEarn=0;return result;};\n\n/* 12.1: complete handset integration, a named companion, and two original sport bodies. */\nif(!phPages.cc12pets){const p=phNode('section',$('phoneScroll'),'phpage');p.id='ph_cc12pets';phPages.cc12pets=p;}\nconst cc12PetPage=phRender;phRender=function(){cc12PetPage();if(phView==='cc12pets'){const p=phPages[phView];phButton(p,'Chip zu mir rufen',()=>{closePhone();cc12SummonChip(true);},true);}};\nfunction cc12SummonChip(force=false){if(!player||roomAt||car||race)return;const list=animals();let chip=list.find(o=>o.cc12Chip);\n if(chip&&!force&&D(chip,player)<25)return;\n let spot=null;for(let r of [2,3,4,6,9]){for(let i=0;i<12;i++){const a=i*TAU/12,q={x:player.x+Math.sin(a)*r,z:player.z+Math.cos(a)*r,a:player.a};if(clearWalk(q.x,q.z)){spot=q;break;}}if(spot)break;}if(!spot)return;\n if(!chip){chip={...spot,type:'dog',name:'Chip',cc12Chip:true,trust:100,phase:0,wait:0,mode:'follow',hold:0,moving:false,pose:0,ball:null,satiety:0,homeX:spot.x,homeZ:spot.z,turnAt:0};list.push(chip);}else Object.assign(chip,spot,{mode:'follow',ball:null});\n if(animalFriend&&animalFriend!==chip)animalFriend.mode='wander';animalFriend=chip;if(force)notice('CHIP · Dein Hund folgt dir');\n}\nconst cc12PetPhysics=releaseTick;let cc12NextChip=0,cc12Welcome=false;releaseTick=function(dt){cc12PetPhysics(dt);if(!releaseStarted)return;if(clock>=cc12NextChip){cc12NextChip=clock+2;if(!roomAt&&!car&&!race&&!animalFriend)cc12SummonChip();}};\nconst cc12Init2=init;init=function(...args){const result=cc12Init2(...args);cc12NextChip=0;return result;};\nconst cc12CarMeshes=new Map(),cc12PreviousCarModel=modelForCar;\nfunction cc12SportModel(id){\n if(cc12CarMeshes.has(id))return cc12CarMeshes.get(id);\n const b=new Mesh(),paint=[.94,.96,.98],black=[.055,.065,.075],carbon=[.12,.14,.16],glass=[.23,.36,.42],metal=[.65,.68,.70],bolide=id==='coast-bolide';\n const rings=bolide?[[-2.15,.83,.31,.52],[-1.85,1.00,.24,.70],[-.65,.99,.24,.78],[.7,1.01,.22,.69],[1.75,.95,.25,.49],[2.12,.73,.30,.39]]:[[-2.15,.70,.34,.48],[-1.82,.94,.25,.65],[-.7,.98,.25,.76],[.65,.99,.24,.65],[1.73,.91,.27,.46],[2.15,.67,.33,.41]];\n const section=([z,w,lo,hi])=>[[-w*.78,lo,z],[w*.78,lo,z],[w,lo+.09,z],[w,hi-.07,z],[w*.82,hi,z],[-w*.82,hi,z],[-w,hi-.07,z],[-w,lo+.09,z]];\n const q=rings.map(section);for(let i=0;i<q.length-1;i++)for(let j=0;j<8;j++){const k=(j+1)%8;b.quad(q[i][j],q[i][k],q[i+1][k],q[i+1][j],paint,3);}\n for(const a of [q[0],q[q.length-1]])for(let j=1;j<7;j++)b.tri(a[0],a[j],a[j+1],carbon,3);\n const lo=[[-.78,.66,-.81],[.78,.66,-.81],[.74,.65,.89],[-.74,.65,.89]],hi=[[-.48,1.18,-.46],[.48,1.18,-.46],[.46,1.10,.22],[-.46,1.10,.22]];\n for(let i=0;i<4;i++){let j=(i+1)%4;b.quad(lo[i],lo[j],hi[j],hi[i],glass,4.2);}\n b.quad(hi[0],hi[1],hi[2],hi[3],bolide?carbon:paint,3);\n for(let side of [-1,1]){for(let z of [-1.40,1.40]){b.ell(side*.92,.34,z,.15,.37,.37,black,12,8);b.ell(side*1.04,.34,z,.035,.23,.23,metal,12,7);b.ell(side*1.07,.34,z,.025,.075,.075,carbon,8,5);}\n b.box(side*.79,.35,1.98,.34,.075,.10,[.92,.98,1],5);b.box(side*.69,.51,-2.07,.46,.085,.08,[.88,.05,.035],5);\n b.box(side*.89,.64,-.77,.16,.12,.33,carbon,3);b.box(side*.92,.24,.03,.15,.075,1.5,carbon,3);}\n if(bolide){b.box(0,.92,-1.80,1.90,.12,.38,carbon,3);for(let side of [-1,1])b.box(side*.6,.64,-1.80,.08,.28,.10,carbon,3);b.box(0,1.18,-.45,.12,.12,.61,carbon,3);}\n const m=b.upload();m.cc99Vertices=new Float32Array(b.v);cc12CarMeshes.set(id,m);return m;\n}\nmodelForCar=function(c){return c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);};\nconst cc12CleanName=v=>Array.from(String(v||'').normalize('NFC').replace(/[^\\p{L}\\p{N}_-]/gu,'')).slice(0,20).join('');\nlet cc12Name='';try{cc12Name=cc12CleanName(localStorage.getItem('cc12-player-name'));}catch(_){}\n(function(){const panel=$('onlinePanel'),inp=document.createElement('input');inp.type='text';inp.maxLength=20;inp.placeholder='Spielname (Spitzname)';inp.setAttribute('aria-label','Spielname');inp.value=cc12Name;inp.style.cssText='max-width:90%;padding:10px;border-radius:8px;user-select:text;-webkit-user-select:text;background:#192a36;color:white;border:1px solid #ffffff66';inp.addEventListener('input',()=>{cc12Name=cc12CleanName(inp.value);try{localStorage.setItem('cc12-player-name',cc12Name);}catch(_){}});const target=$('onlineCreate');if(target&&target.parentElement)target.parentElement.insertBefore(inp,target);else panel?.append(inp);})();\nconst cc12OnlineState=onlineState;onlineState=function(...args){return {...cc12OnlineState(...args),name:cc12Name};};\nconst cc12StateExtras=mpStateExtras;mpStateExtras=function(s){return {...cc12StateExtras(s),name:cc12Name};};\nconst cc12CleanExtra=mpCleanExtra;mpCleanExtra=function(s,d){const o=cc12CleanExtra(s,d);o.name=cc12CleanName(d.name);return o;};\nconst cc12OnlineApply=onlineApply;onlineApply=function(list){cc12OnlineApply(list);for(const d of list){const p=onlinePeers.get(d.slot);if(p)p.name=cc12CleanName(d.name);}};\n\n\n/* Classic 10.3 Alex Edition */\nlet alexToken='',alexProfile=null,alexOpen=false,alexFlight=null,alexMapWide=false;\nconst alexPanel=document.createElement('div');alexPanel.style.cssText='display:none;position:fixed;inset:0;z-index:500;align-items:center;justify-content:center;background:#07101bd9;pointer-events:auto;padding:12px';\nconst alexBox=document.createElement('div');alexBox.style.cssText='background:#182939;color:white;width:min(410px,94vw);max-height:88vh;overflow:auto;padding:16px;border:1px solid #ffffff50;border-radius:16px;display:grid;gap:8px;font:14px system-ui;user-select:text';alexPanel.append(alexBox);document.body.append(alexPanel);\nconst alexActive=active;active=function(){return !alexOpen&&alexActive();};\nasync function alexApi(action,data={}){const res=await fetch('/api/account/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({account_token:alexToken,...data}),cache:'no-store'});const d=await res.json();if(!res.ok)throw Error(d.error||'Kontofehler');if(d.account_token)alexToken=d.account_token;if(d.name&&Number.isFinite(d.coins)){alexProfile=d;cc12Name=d.name;}return d;}\nfunction alexClose(){alexOpen=false;alexPanel.style.display='none';resetInput();}\nfunction alexShow(mode='player'){alexOpen=true;resetInput();unlock();alexPanel.style.display='flex';alexBox.replaceChildren();\n const el=(tag,txt='',parent=alexBox)=>{const n=document.createElement(tag);n.textContent=txt;parent.append(n);return n;};\n const field=(txt,type='text',parent=alexBox)=>{const n=el('input','',parent);n.type=type;n.placeholder=txt;n.style.cssText='width:100%;padding:10px;border-radius:8px;background:#10202e;color:white;border:1px solid #ffffff55;user-select:text;-webkit-user-select:text';return n;};\n el('h2',mode==='admin'?'Coast Administration':'Pay-Coast · Konto');el('small','Virtuelle Coast-Dollar, kein Echtgeld.');const msg=el('div');msg.setAttribute('role','status');\n const button=(label,fn)=>{const b=el('button',label);b.onclick=async()=>{b.disabled=true;try{await fn();}catch(e){msg.textContent=e.message;}finally{b.disabled=false;}};return b;};\n button('Schließen',alexClose);\n if(!alexProfile){const n=field('Spitzname'),pw=field('Spiel-Passwort','password');n.value=cc12Name;pw.autocomplete='new-password';for(const [action,label] of [['register','Konto erstellen'],['login','Einloggen']])button(label,async()=>{await alexApi(action,{name:n.value.trim(),password:pw.value});pw.value='';alexShow(mode);});}\n else{el('strong',alexProfile.name+' · '+alexProfile.coins.toLocaleString('de-DE')+' C$');const to=field('Empfänger'),amount=field('Betrag in C$','number');\n button('Pay-Coast überweisen',async()=>{await alexApi('pay',{to:to.value.trim(),amount:Number(amount.value),request_id:crypto.randomUUID?.()||Date.now()+'_'+Math.random().toString(36).slice(2)});alexShow(mode);});\n button('Kontostand aktualisieren',async()=>{await alexApi('profile');alexShow(mode);});\n button('Abmelden',async()=>{await alexApi('logout');alexToken='';alexProfile=null;alexShow();});}\n if(mode==='admin'){const key=field('Server-Admin-Schlüssel','password'),name=field('Spielerkonto'),out=el('pre');out.style.whiteSpace='pre-wrap';for(const [cmd,label] of [['list','Konten anzeigen'],['ban','Sperren'],['unban','Entsperren']])button(label,async()=>{const d=await alexApi('admin',{cmd,name:name.value.trim(),admin_key:key.value});out.textContent=d.users?d.users.map(u=>u.name+' · '+u.coins+' C$'+(u.banned?' · GESPERRT':'')).join('\\n'):'Erledigt';});}}\nconst alexOnlineAPI=owAPI;owAPI=async function(action,data){if(action==='join'){if(!alexToken){alexShow('player');throw Error('Bitte zuerst anmelden, dann Online spielen drücken.');}data={...data,account_token:alexToken};}return alexOnlineAPI(action,data);};\nconst alexNav=phNavigate;phNavigate=function(id){if(id==='bank'){alexShow();return;}return alexNav(id);};\nconst alexRoles=document.createElement('div');alexRoles.style.cssText='display:flex;gap:6px;justify-content:center;flex-wrap:wrap';for(const [label,mode] of [['Spieler','player'],['Admin','admin']]){const b=document.createElement('button');b.textContent=label;b.onclick=()=>alexShow(mode);alexRoles.append(b);}$('onlinePanel')?.append(alexRoles);\nreleaseCatalog.push({id:'alex-hover',name:'Hover Coast',price:100000000,kind:0,t:[.22,.75,.86],label:'Senkrechtstarter',speed:58,accel:1.55,steer:1.05},{id:'alex-transform',name:'Coast Transformer',price:10000000,kind:1,t:[.80,.82,.86],label:'100 m Startstrecke',speed:70,accel:1.7,steer:.96});\nlet alexRun=null;\nfunction alexToggleFlight(){if(!car||!['alex-hover','alex-transform'].includes(car.ownedId)){notice('Erst ein Flugauto in der Garage kaufen und einsteigen');return;}if(alexFlight?.c===car){alexFlight.landing=true;alexRun=null;notice('Landemodus');return;}if(car.ownedId==='alex-transform'){alexRun={c:car,x:car.x,z:car.z,a:car.a};notice('Startmodus: 100 m geradeaus beschleunigen');}else{alexFlight={c:car,landing:false};car.airY=Math.max(.15,car.airY||0);notice('Flugmodus aktiv');}}\nconst alexAir=cc84AirStep;cc84AirStep=function(c,dt){if(alexRun?.c===c&&c===car){const d=D(c,alexRun);if(Math.abs(Math.sin(c.a-alexRun.a))>.30){alexRun=null;notice('Start abgebrochen: geradeaus fahren');}else if(d>=100&&Math.abs(c.v)>12){alexFlight={c,landing:false};alexRun=null;notice('Abgehoben');}}if(alexFlight?.c!==c||c!==car)return alexAir(c,dt);const f=alexFlight,raw=input.brake?-1:input.gas?1:input.y,a=driveStep(c,dt,raw);let x=c.x+Math.sin(a)*c.v*dt,z=c.z+Math.cos(a)*c.v*dt;c.a=a;if(Math.abs(x)<850&&Math.abs(z)<850){c.x=x;c.z=z;}else c.v=0;const target=f.landing?0:30;c.airY=Math.max(0,(c.airY||0)+clamp(target-(c.airY||0),-8*dt,8*dt));c.airPitch=f.landing?.08:-.06;c.airRoll=0;if(f.landing&&c.airY<1){if(cc93Land(c.x,c.z)&&clearCar(c,c.x,c.z,c.a)){c.airY=c.airPitch=0;c.v=0;alexFlight=null;notice('Gelandet');}else{f.landing=false;notice('Landung nur auf freiem Land möglich');}}return true;};\nconst alexInit=init;init=function(...args){alexFlight=alexRun=null;return alexInit(...args);};\nconst alexPhoneRender=phRender;phRender=function(){alexPhoneRender();if(phView==='home'){const p=phPages.home;if(p){phButton(p,'Pay-Coast',()=>alexShow(),true);phButton(p,'Flugauto: Start / Landung',()=>{closePhone();alexToggleFlight();},true);}}};\nconst alexBaseDraw=drawMap;drawMap=function(c,mini){return alexBaseDraw(c,mini&&!alexMapWide);};\nconst alexMini=$('mini');alexMini.addEventListener('wheel',e=>{if(scene!=='play')return;e.preventDefault();alexMapWide=e.deltaY>0;drawMap(alexMini,true);},{passive:false});\nconst alexZoom=document.createElement('button');alexZoom.textContent='Minimap: Gesamt / Nah';alexZoom.onclick=()=>{alexMapWide=!alexMapWide;drawMap(alexMini,true);notice(alexMapWide?'Minimap: Gesamtkarte':'Minimap: Nahansicht');};$('mapbar')?.prepend(alexZoom);\ndocument.title='Coast City 10.3 · Alex Edition';\n\nrequestAnimationFrame(frame);\n</script>"),
]:
    _old,_new=_old.encode('utf-8'),_new.encode('utf-8')
    if HTML.count(_old)!=1:raise RuntimeError('Alex patch mismatch: '+repr(_old[:100]))
    HTML=HTML.replace(_old,_new,1)
HTML=HTML.replace("ctx.fillText('Spieler '+o.slot,q[0]+6,q[1]);".encode(), "ctx.fillText(o.name||'Spieler '+o.slot,q[0]+6,q[1]);".encode(),1)
# Miami uses the original 10.3 engine and HUD, with geographical world adapter.
_geo_anchor=b'requestAnimationFrame(frame);\n</script>'
if HTML.count(_geo_anchor)!=1:raise RuntimeError('Miami adapter anchor mismatch')
_geo_js=Path(__file__).with_name('miami_world.js').read_bytes()
_geo_js=_geo_js.replace(b"(document.querySelector('#menu .cc13actions')||document.getElementById('menu'))?.append(btn);",b'')
_classic_role_js="\n(function(){\n if(new URLSearchParams(location.search).get('world')==='miami')return;\n let joining=false,tankMesh=null;\n const panel=$('onlinePanel'),roleBox=document.createElement('div');\n const btn=(p,label,fn)=>{const b=document.createElement('button');b.textContent=label;b.onclick=fn;p.append(b);return b;};\n function field(p,placeholder,type='text'){const n=document.createElement('input');n.type=type;n.placeholder=placeholder;n.style.cssText='padding:10px;width:100%;background:#10202e;color:white;border:1px solid #fff5;border-radius:8px;user-select:text;-webkit-user-select:text';p.append(n);return n;}\n const name=field(roleBox,'Dein Spielname');name.maxLength=20;name.value=cc12Name;name.autocomplete='off';roleBox.style.cssText='display:grid;gap:8px;width:95%;';\n const oldNameInput=panel.querySelector('input[aria-label=\"Spielname\"]');if(oldNameInput)oldNameInput.remove();\n name.hidden=true;\n const feedback=document.createElement('p');feedback.id='ivJoinFeedback';feedback.setAttribute('role','status');feedback.setAttribute('aria-live','polite');feedback.style.cssText='display:block;min-height:22px;color:#a8defa;pointer-events:none';\n const say=t=>{feedback.textContent=t;try{onlineStatus(t)}catch(_){}};\n const join=btn(roleBox,'ANMELDEN / REGISTRIEREN',async e=>{\n  if(e){e.preventDefault();e.stopPropagation();}\n  if(joining)return;\n  if(onlineSession){try{onlineGoPlay()}catch(_){}return;}\n  const account=await window.wcAccountPrompt();if(!account)return;\n  if(joining||onlineBusy)return;\n  const n=account.name;name.value=n;\n  if(onlineBusy){say('Eine Verbindung läuft bereits.');return;}\n  joining=true;join.disabled=true;join.textContent='VERBINDE …';say('Verbinde mit Caventra City …');\n  cc12Name=n;window.ccNativeOnlineStart=performance.now();\n  try{localStorage.setItem('cc12-player-name',n)}catch(_){}\n  // Let Safari paint feedback before any synchronous world preparation.\n  await new Promise(resolve=>{let done=false;const finish=()=>{if(!done){done=true;resolve()}};setTimeout(finish,80);requestAnimationFrame(()=>requestAnimationFrame(finish));});\n  let slow=setTimeout(()=>{if(joining)say('Server antwortet noch – Verbindung läuft …')},3000);\n  try{\n   await onlineConnect(true);\n   if(onlineSession){say('Verbunden!');}\n   else{const msg=$('onlineStatus')?.textContent||'Verbindung fehlgeschlagen. Bitte erneut versuchen.';say(msg.includes('Verbinde mit')?'Keine Verbindung bestätigt. Bitte erneut versuchen.':msg);panel.style.display='flex';}\n  }catch(err){\n   console.warn('IV OK join:',err);\n   if(!onlineSession){onlineBusy=false;say('Verbindung fehlgeschlagen: '+(err?.message||'Unbekannter Fehler'));panel.style.display='flex';}\n  }finally{clearTimeout(slow);joining=false;join.disabled=false;join.textContent='ANMELDEN / REGISTRIEREN';if(!onlineSession)window.ccNativeOnlineStart=null;}\n });\n join.id='ivJoinOK';join.type='button';join.style.cssText='position:relative;pointer-events:auto;touch-action:manipulation;min-height:44px;width:100%;';\n roleBox.append(feedback);\n name.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();join.click();}});\n alexRoles.replaceWith(roleBox);\n // Bypass only the obsolete account UI for this guest-name lobby.\n owAPI=async function(action,data){\n  if(action!=='join')return alexOnlineAPI(action,data);\n  const c=new AbortController(),timer=setTimeout(()=>c.abort(),10000);\n  try{\n   const r=await fetch('/api/iv/accelerator/join',{method:'POST',headers:{'Content-Type':'application/json'},cache:'no-store',body:JSON.stringify({...data,name:cc12Name,account_token:window.wcAccountSession?.token}),signal:c.signal});\n   const d=await r.json();if(!r.ok)throw Object.assign(Error(d.error||'Serverfehler'),{status:r.status});return d;\n  }finally{clearTimeout(timer);}\n };\n const previousUI=onlineUI;onlineUI=function(){previousUI();roleBox.style.display=onlineSession?'none':'grid';$('onlineCreate').hidden=true;join.disabled=joining||onlineBusy;};\n $('onlineMenu').onclick=()=>{unlock();resetInput();panel.style.display='flex';onlineUI();if(!onlineSession){name.focus();if(!window.ccOnlineWarmAt||performance.now()-window.ccOnlineWarmAt>15000){window.ccOnlineWarmAt=performance.now();(window.ccWarmOnline?.()||fetch('/health',{cache:'no-store'})).catch(()=>{});}}};\n const adminHud=btn($('hud'),'ADMIN',()=>form('menu'));\n adminHud.style.cssText='position:absolute;top:max(10px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);z-index:25;pointer-events:auto;display:none;padding:9px 20px';\n function spawnTank(at=player){if(at===player&&(roomAt||car))throw Error('Steige aus und gehe nach draußen.');for(const radius of [5,8,12,16,24])for(let i=0;i<16;i++){const a=i*TAU/16,c=makeCar(at.x+Math.sin(a)*radius,at.z+Math.cos(a)*radius,a);c.w=2.8;c.d=5.8;c.kind=1;c.t=[.25,.36,.19];c.ownedId='cc-tank';c.mpId='tank-'+regionIndex+'-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,7);if(clearCar(c,c.x,c.z,c.a)){cars.push(c);notice('Panzer bereit');return;}}throw Error('Kein freier Platz für den Panzer.');}\n const adminReceive=owReceive;owReceive=function(e){if(e.type==='adminTank'&&p2pHost){const o=onlinePeers.get(e.from);if(o&&o.region===regionIndex&&!o.room)try{spawnTank(o);}catch(_){}return;}return adminReceive(e);};\n const tankModelBase=modelForCar;modelForCar=function(c){if(c.ownedId!=='cc-tank'&&!c.mpId?.startsWith('tank-'))return tankModelBase(c);if(!tankMesh){const b=new Mesh();b.box(0,.35,0,2.7,.85,5,[.24,.32,.16]);for(const x of [-1.25,1.25])b.box(x,.05,0,.7,.85,5.2,[.12,.14,.12]);b.box(0,1.2,0,1.65,.65,2.1,[.31,.39,.2]);b.box(0,1.48,1.8,.22,.22,2.8,[.27,.34,.18]);tankMesh=b.upload();}return tankMesh;};\n function form(mode){\n  alexOpen=true;resetInput();unlock();alexPanel.style.display='flex';alexBox.replaceChildren();\n  const h=document.createElement('h2');h.textContent=mode==='menu'?'Admin':mode==='grant'?'Geld':mode==='fly'?'Flugmodus freischalten':'Panzer';alexBox.append(h);\n  const msg=document.createElement('div');msg.setAttribute('role','status');msg.style.minHeight='20px';alexBox.append(msg);\n  if(mode==='menu'){btn(alexBox,'Panzer',()=>form('tank'));btn(alexBox,'Geld',()=>form('grant'));btn(alexBox,'Flugmodus freischalten',()=>form('fly'));btn(alexBox,'Schließen',alexClose);return;}\n  const amount=mode==='grant'?field(alexBox,'Betrag in Spielgeld'):null;\n  if(amount){amount.inputMode='numeric';amount.autocomplete='off';amount.setAttribute('aria-label','Betrag in Spielgeld');}\n  const key=field(alexBox,'6-stelliger Admin-Code','text');key.inputMode='numeric';key.autocomplete='off';key.maxLength=6;key.addEventListener('input',()=>{key.value=key.value.replace(/[^0-9]/g,'').slice(0,6);});key.setAttribute('aria-label','Admin-Code');\n  let busy=false;\n  async function submit(){if(busy)return;const code=key.value.trim();if(!/^[0-9]{6}$/.test(code)){msg.textContent='Bitte sechs Ziffern eingeben.';key.focus();return;}\n   const value=amount?Number(amount.value.trim().replace(/[. ,]/g,'')):0;\n   if(amount&&(!Number.isSafeInteger(value)||value<1||value>1000000000)){msg.textContent='Betrag: 1 bis 1.000.000.000 Spiel-Dollar.';return;}\n   busy=true;confirm.disabled=true;msg.textContent='Code wird geprüft …';\n   try{const response=await fetch('/api/admin-cheat',{method:'POST',headers:{'Content-Type':'application/json'},cache:'no-store',body:JSON.stringify({token:onlineSession?.token||'',cmd:mode,amount:value,code})});const d=await response.json();if(!response.ok||!d.ok)throw Error(d.error||'Serverfehler');\n    if(mode==='grant'){cash=Math.min(1e12,cash+Number(d.amount));try{hud();releaseSave();}catch(e){console.warn('Spielstand',e);}notice('+$'+Number(d.amount).toLocaleString('de-DE'));}\n    else if(mode==='fly'){if(typeof window.wcAdminFlyUnlock!=='function')throw Error('Flugmodus noch nicht geladen.');window.wcAdminFlyUnlock();}else if(d.queued){notice('Panzer wird in der Online-Welt bereitgestellt');}else spawnTank();\n    alexClose();\n   }catch(e){msg.textContent=e.message||'Verbindung fehlgeschlagen.';key.value='';key.focus();}finally{busy=false;confirm.disabled=false;}\n  }\n  const confirm=btn(alexBox,'Bestätigen',submit);btn(alexBox,'Zurück',()=>form('menu'));btn(alexBox,'Schließen',alexClose);\n  for(const inputField of [amount,key].filter(Boolean)){inputField.style.touchAction='manipulation';inputField.addEventListener('keydown',e=>{e.stopPropagation();if(e.key==='Enter'){e.preventDefault();if(inputField===amount)key.focus();else submit();}});}\n  (amount||key).focus();\n }\n const previousHud=hud;hud=function(){previousHud();adminHud.style.display=scene==='play'&&!mpDead?'block':'none';};\n // The account screen is replaced by a simple local wallet in this edition.\n phNavigate=function(id){if(id==='bank'){phView='bank';if(phPages.bank){phPages.bank.replaceChildren();phHeading(phPages.bank,'Coast-Geld');phCard(phPages.bank,'Spielgeld','$'+Math.floor(cash).toLocaleString('de-DE'));}return cc12Ph();}return alexNav(id);};\n const prevPhone=phRender;phRender=function(){prevPhone();if(phView==='home'){const p=phPages.home;if(p)for(const b of [...p.querySelectorAll('button')])if(b.textContent==='Pay-Coast')b.remove();}};\n // Floating screen-space nameplates follow the same 3D camera as the characters.\n const labels=document.createElement('div');labels.style.cssText='position:fixed;inset:0;pointer-events:none;z-index:8;overflow:hidden';document.body.append(labels);const nodes=new Map();\n function label(o,key,name,m,r){let n=nodes.get(key);if(!n){n=document.createElement('span');n.style.cssText='position:absolute;transform:translate(-50%,-100%);background:#0009;border-radius:3px;color:white;font:600 12px system-ui;padding:2px 6px;white-space:nowrap;text-shadow:0 1px 2px #000';labels.append(n);nodes.set(key,n);}const x=o.x,y=2.12+(o===player?jump:0),z=o.z;const w=m[3]*x+m[7]*y+m[11]*z+m[15],X=(m[0]*x+m[4]*y+m[8]*z+m[12])/w,Y=(m[1]*x+m[5]*y+m[9]*z+m[13])/w;if(w<.1||Math.abs(X)>1.02||Math.abs(Y)>1.1){n.hidden=true;return;}n.hidden=false;n.textContent=name;n.style.left=(r.left+(X+1)*r.width/2)+'px';n.style.top=(r.top+(1-Y)*r.height/2)+'px';}\n const prevRender=render;render=function(){prevRender();for(const n of nodes.values())n.hidden=true;if(!onlineSession||scene!=='play'||!player||roomAt||mapOpen||phoneOpen)return;const r=cv.getBoundingClientRect(),c=camera(),m=mul(projection(cv.width/cv.height,c.fov,c.off),look(c.e,c.t));for(const o of onlinePeers.values()){if(o.visible&&o.region===regionIndex&&o.seat==='foot'&&!o.dead&&D(o,actor())<45)label(o,o.slot,o.name||'Spieler '+o.slot,m,r);}for(const [k,n] of nodes)if(k!=='self'&&!onlinePeers.has(k)){n.remove();nodes.delete(k);}};\n document.title='Coast City 10.3 · Classic';\n})();\n"
HTML=HTML.replace(_geo_anchor,_classic_role_js.encode('utf-8')+b'\n'+_geo_js+b'\n'+_geo_anchor,1)
# 19.4: shared realistic character geometry, retaining skeleton and character customization.
for _human_old,_human_new in [
    ("segments=detail?24:8, k=detail?14:6, l=detail?9:4, B=o.build", "segments=detail?32:12, k=detail?18:8, l=detail?12:5, B=o.build"),
    ("[[1.46,.069,.068],[1.54,.064,.066],[1.58,.075,.076]]", "[[1.46,.062,.063],[1.54,.058,.060],[1.58,.070,.069]]"),
    ("[1.66,.111,.117,0],[1.70,.117,.119,0],[1.735,.115,.116,-.004],[1.77,.114,.111,-.008]", "[1.66,.104,.108,0],[1.70,.108,.107,0],[1.735,.108,.111,-.004],[1.77,.109,.108,-.008]"),
    ("skin,0,.5,detail?20:10);", "skin,0,.5,detail?32:16);"),
    ("ell(side*.049,1.714,.109,.023,.009,.012,[.72,.70,.65]", "ell(side*.047,1.714,.108,.017,.007,.010,[.82,.79,.74]"),
    ("ell(side*.049,1.714,.120,.010,.008,.004", "ell(side*.047,1.714,.117,.007,.0065,.0035"),
    ("ell(side*.049,1.714,.123,.004,.005,.002", "ell(side*.047,1.714,.120,.003,.004,.0018"),
    ("ell(side*.049,1.737,.113,.030,.007,.012,hair", "ell(side*.047,1.737,.109,.025,.0045,.008,shade(hair,.8)"),
    ("ell(0,1.603,.107,.029,.004,.009,shade(skin,.56)", "ell(0,1.603,.107,.025,.0025,.006,shade(skin,.68)"),
    ("ell(0,1.596,.107,.028,.006,.009,shade(skin,.90)", "ell(0,1.598,.107,.024,.004,.006,shade(skin,.93)"),
    ("ell(0,1.686,.119,.016,.040,.025,skin", "ell(0,1.686,.114,.012,.034,.023,skin"),
    ("ell(0,1.656,.137,.021,.017,.024,skin", "ell(0,1.656,.131,.018,.014,.020,skin"),
    ("return b.upload();\n}\n{const shirts=", "// Keep head proportions closer to real adults, while preserving the original skeleton and animation IDs.\n for(let i=0;i<b.v.length;i+=10){\n  const bone=Math.floor(b.v[i+9])-10,y=b.v[i+1];\n  if(y>1.53&&(bone===0||bone===9||bone===10)){\n   b.v[i]*=.94;b.v[i+1]=1.53+(y-1.53)*.79;b.v[i+2]*=.95;\n   const n=norm([b.v[i+3]/.94,b.v[i+4]/.79,b.v[i+5]/.95]);b.v[i+3]=n[0];b.v[i+4]=n[1];b.v[i+5]=n[2];\n  }\n }\n return b.upload();\n}\n{const shirts="),
    ("if(detail){\n  for(let side of [-1,1]){\n   ell(side*.047,1.714", "if(!detail){for(const side of [-1,1]){ell(side*.047,1.714,.114,.016,.006,.007,shade(skin,.50),10,.5,8,4);}ell(0,1.603,.106,.023,.003,.005,shade(skin,.65),9,.5,8,4);}\n if(detail){\n  for(let side of [-1,1]){\n   ell(side*.047,1.714"),
]:
    _human_old,_human_new=_human_old.encode('utf-8'),_human_new.encode('utf-8')
    if HTML.count(_human_old)!=1:raise RuntimeError('19.4 character patch mismatch: '+repr(_human_old[:80]))
    HTML=HTML.replace(_human_old,_human_new,1)
# 20.0: continuous joint deformation and natural stride.
for _joint_old,_joint_new in [
    ("profile(ax,[[1.10,.054,.063],[1.19,.067,.072],[1.30,.075,.083],[1.40,.080,.086],[1.45,.065,.07]],skin,a,.5);", "profile(ax,[[1.065,.047,.052],[1.10,.054,.061],[1.19,.061,.069],[1.30,.066,.075],[1.40,.076,.081],[1.45,.063,.069],[1.48,.025,.032]],skin,a,.5);"),
    ("profile(ax,[[long?1.105:1.285,.076,.083],[1.36,.087,.094],[1.43,.078,.088],[1.48,.036,.045]],shirt,a);", "profile(ax,[[long?1.07:1.285,long?.061:.074,long?.067:.080],[1.36,.078,.084],[1.43,.079,.084],[1.48,.041,.046]],shirt,a);"),
    ("profile(ax,[[.83,.04,.045],[.94,.054,.061],[1.08,.061,.067],[1.12,.054,.06]],long?shirt:skin,f,long?.25:.5);", "profile(ax,[[.815,.034,.038],[.85,.039,.043],[.94,.048,.054],[1.03,.055,.061],[1.10,.054,.060],[1.15,.048,.052]],long?shirt:skin,f,long?.25:.5);"),
    ("ell(ax,.81,.014,.041,.050,.029,skin,f,.5);ell(ax,.1+1.00,0,.056,.055,.060,long?shirt:skin,f,long?.25:.5);", "ell(ax,.802,.014,.035,.045,.026,skin,f,.5);"),
    ("profile(x,[[.48,.074,.075],[.58,.083,.086],[.74,.097,.109],[.89,.105,.114],[.95,.093,.10]],pants,u);", "profile(x,[[.455,.066,.069],[.49,.072,.077],[.58,.082,.086],[.74,.094,.102],[.89,.102,.107],[.96,.092,.10]],pants,u);"),
    ("profile(x,[[.12,.054,.06],[.24,.063,.071],[.38,.078,.079],[.49,.077,.077],[.52,.07,.07]],pants,v);", "profile(x,[[.105,.050,.056],[.24,.059,.067],[.36,.070,.076],[.49,.072,.077],[.54,.069,.073]],pants,v);"),
    ("ell(x,.49,0,.076,.065,.076,pants,v);", ""),
    ("if((bone>1.5&&bone<2.5)||(bone>3.5&&bone<4.5)||bone>10.5){vec3 j=vec3(side*.115,.49,0.);q=rx(q-j,knee)+j;nn=rx(nn,knee);}", "{float flex=bone>10.5?1.:1.-smoothstep(.425,.555,p.y);if(bone<4.5||bone>10.5){vec3 j=vec3(side*.115,.49,0.);q=rx(q-j,knee*flex)+j;nn=rx(nn,knee*flex);}}"),
    ("if((bone>5.5&&bone<6.5)||bone>7.5){vec3 j=vec3(side*.265,1.10,0.);q=rx(q-j,elbow)+j;nn=rx(nn,elbow);}", "{float flex=1.-smoothstep(1.035,1.165,p.y);vec3 j=vec3(side*.265,1.10,0.);q=rx(q-j,elbow*flex)+j;nn=rx(nn,elbow*flex);}"),
    ("vec3 j=vec3(side*.235,1.43,0.);q=rx(q-j,shoulder)+j;nn=rx(nn,shoulder);", "vec3 j=vec3(side*.235,1.43,0.);float shoulderWeight=1.-smoothstep(1.34,1.50,p.y);q=rx(q-j,shoulder*shoulderWeight)+j;nn=rx(nn,shoulder*shoulderWeight);"),
    ("float stride=.16+.34*character.w;", "float stride=.14+.30*character.w;"),
    ("float lift=t<.60?0.:sin(swing*3.14159265)*sin(swing*3.14159265)*(.08+.17*character.w);", "float lift=t<.60?0.:sin(swing*3.14159265)*sin(swing*3.14159265)*(.065+.13*character.w);"),
    ("float shoulder=mix(gait*(.38+.23*min(character.w,1.))*side,-1.34,character.y)*amp;", "float shoulder=mix(gait*(.22+.25*min(character.w,1.))*side,-1.34,character.y)*amp;"),
    ("float elbow=mix(-.09-.36*character.w-.18*max(0.,gait*side),-.33,character.y)", "float elbow=mix(-.10-.22*character.w-.14*max(0.,gait*side),-.33,character.y)"),
    ("q.y+=(.014-.012*cos(character.x*2.))*character.w*amp;q.x+=sin(character.x)*.012*character.w*amp;", "q.y+=(.018-.016*cos(character.x*2.))*character.w*amp;q.x+=sin(character.x)*.019*character.w*amp;"),
    ("q.y=1.603+(q.y-1.603)*(1.+face.w*1.7)-face.w*.007;", "q.y=1.58767+(q.y-1.58767)*(1.+face.w*1.7)-face.w*.0055;"),
    ("q.y=1.714+(q.y-1.714)*max(.035,1.-face.z);", "q.y=1.67536+(q.y-1.67536)*max(.035,1.-face.z);"),
]:
    _joint_old,_joint_new=_joint_old.encode('utf-8'),_joint_new.encode('utf-8')
    if HTML.count(_joint_old)!=1:raise RuntimeError('20.0 joint patch mismatch: '+repr(_joint_old[:80]))
    HTML=HTML.replace(_joint_old,_joint_new,1)
# 21: aircraft model and stunt/detective expansion
_plane_old="const planeMesh=(()=>{let b=new Mesh(),w=[.88,.91,.94],g=[.18,.27,.39];b.ell(0,0,0,1.05,1.08,6.4,w,24,14);b.ell(0,.35,4.7,.78,.36,1.0,g,10,5);for(let k of [-1,1]){b.quad([0,-.2,1.7],[k*8,-.25,-2.3],[k*7.9,-.25,-3.15],[0,-.2,-1.4],w);b.quad([0,-.2,-4.9],[k*3.1,-.2,-6.1],[k*3.1,-.2,-6.8],[0,-.2,-5.7],w);b.ell(k*3.0,-.55,-.75,.65,.66,1.4,w,18,10);b.ell(k*3.0,-.55,.49,.47,.47,.10,g,16,6);b.ell(k*3.0,-.55,.57,.14,.14,.07,[.42,.44,.47],10,5);for(let i=-7;i<=7;i++){let z=i*.52,x=Math.sqrt(Math.max(.1,1-z*z/41))*.99;b.box(k*x,.20,z,.045,.18,.25,g,4);}}b.quad([0,.2,-3.7],[0,3.2,-6.0],[0,3.2,-6.65],[0,.2,-6.2],g);for(let k of [-1,1])b.ell(k*.68,-1.05,-.8,.26,.26,.32,g,8,5);return b.upload();})();".encode('utf-8')
_plane_new="const planeMesh=(()=>{const b=new Mesh(),w=[.91,.93,.95],g=[.12,.20,.29],metal=[.55,.59,.63],dark=[.09,.12,.15],blue=[.19,.39,.69];const sections=[[-6.7,.04,.04,.28],[-6.0,.38,.38,.16],[-4.8,.89,.92,.04],[-3.4,1.10,1.14,0],[3.6,1.10,1.14,0],[4.7,.97,.99,.02],[5.6,.68,.67,.06],[6.35,.30,.31,.05],[6.55,.02,.02,.02]];for(let i=0;i<sections.length-1;i++){const A=sections[i],B=sections[i+1];const p=(q,t)=>[q[1]*Math.cos(t),q[3]+q[2]*Math.sin(t),q[0]];for(let k=0;k<32;k++){const a=k*TAU/32,c=(k+1)*TAU/32;b.quad(p(A,a),p(B,a),p(B,c),p(A,c),w,3);}}for(const k of [-1,1]){b.quad([k*.17,-.16,1.7],[k*8.15,-.06,-2.5],[k*8.0,-.08,-3.1],[k*.17,-.26,-1.7],w,3);b.quad([k*.17,-.32,-1.7],[k*8.0,-.12,-3.1],[k*8.15,-.1,-2.5],[k*.17,-.23,1.7],metal,3);b.quad([k*7.9,-.08,-2.6],[k*8.12,.8,-2.85],[k*8.2,.8,-3.15],[k*8.0,-.08,-3.1],blue,3);b.quad([0,.27,-4.55],[k*3.1,.20,-6.0],[k*3.2,.17,-6.45],[0,.12,-5.7],w,3);b.ell(k*3.05,-.65,-.48,.65,.65,1.38,w,24,12);b.ell(k*3.05,-.65,.77,.53,.53,.06,metal,22,6);b.ell(k*3.05,-.65,.81,.41,.41,.05,dark,20,6);b.ell(k*3.05,-.65,.87,.13,.13,.05,metal,12,6);for(let z=-3.9;z<4.2;z+=.53)b.box(k*1.065,.16,z,.025,.13,.20,g,4);b.box(k*1.02,-.27,3.8,.045,.02,1.1,blue,3);b.box(k*.47,.39,5.75,.48,.22,.025,g,4);b.box(k*1.04,-.10,3.95,.035,.7,.39,metal,3);b.box(k*8.15,-.04,-2.83,.07,.07,.10,k>0?[.1,.95,.25]:[1,.12,.12],5);}b.quad([0,.7,-3.65],[0,3.05,-5.85],[0,3.07,-6.35],[0,.48,-6.3],blue,3);b.box(0,.15,-6.48,.08,.08,.12,[1,1,1],5);return b.upload();})();".encode('utf-8')
if HTML.count(_plane_old)!=1:raise RuntimeError('21 aircraft patch mismatch')
HTML=HTML.replace(_plane_old,_plane_new,1)
_cc21_js="\n(function(){\n if(new URLSearchParams(location.search).get('world')==='miami')return;\n // All three classic ramps have animated stunt rings and independent rewards.\n const rings=cc84Ramps.map(r=>({r,x:r.x,z:r.z+r.len+12,y:r.h+2.5}));for(const q of rings)q.r.ring=true;\n let flame=null;function flameModel(){if(flame)return flame;const b=new Mesh();b.ell(0,.12,0,.12,.38,.12,[1,.29,.035],9,5);b.ell(0,.10,.01,.065,.22,.07,[1,.86,.12],8,5);return flame=b.upload();}\n cc84DrawPark=function(){if(regionIndex!==0)return;draw(cc84ParkMesh());draw(cc91Park());for(const q of rings){draw(cc12RingModel(),q.x,q.y,q.z);for(let i=0;i<24;i++){let a=i*TAU/24,f=.75+.30*Math.sin(clock*8+i*2.7);draw(flameModel(),q.x+Math.cos(a)*3.05,q.y+Math.sin(a)*3.05,q.z,0,white,[f,f,f]);}}};\n const airStep=cc84AirStep;cc84AirStep=function(c,dt){if(c.stuntJump?.ring&&!c.stuntJump.ringHit){for(const q of rings){if(c.z<=q.z&&c.z+(c.airVZ||0)*dt>=q.z&&Math.hypot(c.x-q.x,(c.airY||0)+.7-q.y)<2.7){c.stuntJump.ringHit=true;break;}}}return airStep(c,dt);};\n let detective=false;try{detective=localStorage.getItem('cc21-detective')==='1';}catch(_){}\n const phone=phRender;phRender=function(){phone();if(phView!=='home')return;const p=phPages.home;if(!p)return;phButton(p,'Stuntpark · GPS',()=>{closePhone();cc84ParkGPS();},true);phButton(p,detective?'Privatdetektiv · Hinweis suchen':'Privatdetektiv · $1.000.000',()=>{if(!detective){if(cash<1000000){notice('Nicht genug Spielgeld');return;}cash-=1000000;detective=true;try{localStorage.setItem('cc21-detective','1');}catch(_){}phRender();notice('Privatdetektiv beauftragt');return;}const target=regionWorld.lifeContent?.finds?.filter(f=>!lifeState.found.has(f.id)).sort((a,b)=>D(a,actor())-D(b,actor()))[0];if(!target){notice('Keine weiteren Hinweise auf dieser Insel');return;}closePhone();lifeGPS(target);notice('Privatdetektiv · Hinweis auf Karte markiert');},true);};\n // Fictional uncrewed arcade target aircraft; separate from airport passenger traffic.\n let target=null,cycle=-1;function targetAt(){const t=worldClock(),n=Math.floor(t/48),u=t%48;if(n!==cycle){cycle=n;target={hp:3,downAt:null};}const a=.5+u*.025;const x=-105+Math.sin(a)*82,z=-30+Math.cos(a)*86,y=34+Math.sin(u*.12)*3;return {x,y,z,a:a+Math.PI/2};}\n const oldTraffic=airTraffic;airTraffic=function(){oldTraffic();if(regionIndex!==0)return;const p=targetAt();if(target.downAt!==null){const t=clock-target.downAt;if(t>2.5)return;draw(planeMesh,p.x,p.y-Math.min(24,t*t*4),p.z,p.a,[.28,.30,.32],[.36,.36,.36],.12, [0,0,0,0],[0,0,0,0],.30*t);return;}draw(planeMesh,p.x,p.y,p.z,p.a,[.52,.72,.90],[.36,.36,.36]);};\n const oldShot=shoot;shoot=function(){if(location.pathname.startsWith('/peaceful'))return oldShot();if(regionIndex===0&&!roomAt&&!car&&active()&&weapon>0&&weapon<4&&aim&&shot<=0&&!wheelOpen){const p=targetAt(),c=camera(),dir=norm(sub(c.t,c.e)),v=sub([p.x,p.y,p.z],c.e),dist=dot(v,dir);if(target.downAt===null&&dist>0&&dist<100&&Math.hypot(...v.map((q,i)=>q-dist*dir[i]))<2.4){shot=.38;soundEvent('shot');target.hp--;if(target.hp<=0){target.downAt=clock;cash+=100;notice('TRAININGSFLUGZEUG · +$100');}else notice('TRAININGSZIEL · '+target.hp+'/3');return;}}return oldShot();};\n document.title='Coast City 31 · Classic';\n})();\n"
HTML=HTML.replace(_geo_anchor,_cc21_js.encode('utf-8')+b'\n'+_geo_anchor,1)
# 23: anatomical character geometry and speed-dependent locomotion.
for _body_old,_body_new in [
    ("profile(0,[[.83,.15*B,.115],[.91,.197*B,.135],[1.00,.181*B,.125]],pants);", "profile(0,[[.825,.135*B,.104,-.010],[.865,.174*B,.127,-.012],[.915,.191*B,.139,-.016],[.96,.183*B,.137,-.009],[1.00,.170*B,.123]],pants);"),
    ("profile(0,[[.91,.171*B,.118],[.98,.181*B,.133],[1.06,.174*B,.131],[1.17,.179*B,.133],[1.29,.211*B,.151],[1.36,.231*B,.148],[1.40,.231*B,.134],[1.46,.174*B,.105],[1.50,.079,.075]],shirt);", "profile(0,[[.91,.168*B,.122,-.008],[.96,.176*B,.133,-.006],[1.025,.166*B,.125,-.002],[1.10,.165*B,.125,.006],[1.18,.181*B,.138,.005],[1.25,.201*B,.149,.006],[1.32,.219*B,.153,.004],[1.38,.235*B,.139,-.004],[1.425,.224*B,.120,-.008],[1.46,.169*B,.097,-.006],[1.485,.112*B,.079],[1.50,.079,.073]],shirt);"),
    ("profile(x,[[.455,.066,.069],[.49,.072,.077],[.58,.082,.086],[.74,.094,.102],[.89,.102,.107],[.96,.092,.10]],pants,u);", "profile(x,[[.455,.064,.067],[.49,.069,.074,.005],[.55,.073,.080,.001],[.63,.085,.090,-.004],[.73,.097,.106,-.009],[.82,.103,.112,-.014],[.90,.101,.108,-.009],[.96,.089,.092]],pants,u);"),
    ("profile(x,[[.105,.050,.056],[.24,.059,.067],[.36,.070,.076],[.49,.072,.077],[.54,.069,.073]],pants,v);", "profile(x,[[.105,.048,.052],[.165,.050,.055,-.004],[.23,.055,.064,-.012],[.30,.068,.075,-.014],[.37,.071,.076,-.010],[.43,.068,.072,-.002],[.49,.069,.074,.005],[.54,.067,.070,.002]],pants,v);"),
    ("profile(ax,[[1.065,.047,.052],[1.10,.054,.061],[1.19,.061,.069],[1.30,.066,.075],[1.40,.076,.081],[1.45,.063,.069],[1.48,.025,.032]],skin,a,.5);", "profile(ax,[[1.065,.046,.050],[1.10,.050,.057],[1.15,.053,.061,-.003],[1.21,.062,.069,.005],[1.28,.070,.077,.007],[1.35,.072,.078],[1.40,.075,.077,-.004],[1.45,.061,.067],[1.48,.025,.032]],skin,a,.5);"),
    ("profile(ax,[[.815,.034,.038],[.85,.039,.043],[.94,.048,.054],[1.03,.055,.061],[1.10,.054,.060],[1.15,.048,.052]],long?shirt:skin,f,long?.25:.5);", "profile(ax,[[.815,.031,.034],[.85,.035,.038],[.90,.041,.045],[.965,.051,.056],[1.03,.055,.060],[1.10,.050,.057],[1.15,.046,.050]],long?shirt:skin,f,long?.25:.5);"),
    ("ell(ax,.802,.014,.035,.045,.026,skin,f,.5);", "profile(ax,[[.766,.026,.018,.016],[.785,.037,.023,.014],[.81,.035,.025,.009],[.838,.030,.031,.003]],skin,f,.5,detail?14:8);"),
    ("for(let i=0;i<4;i++){let xx=ax+(i-1.5)*.019;ell(xx,.755+(i===0||i===3?.008:0),.019,.011,.036,.015,skin,f,.5,6,4);}ell(ax-side*.036,.804,.036,.018,.036,.021,skin,f,.5,6,4);", "for(let i=0;i<4;i++){const xx=ax+(i-1.5)*.018,len=[.042,.055,.059,.045][i];ell(xx,.779-len*.38,.022,.009,len*.52,.012,skin,f,.5,8,5);ell(xx,.779-len*.88,.029,.008,len*.27,.010,skin,f,.5,8,4);}ell(ax-side*.034,.797,.032,.014,.029,.015,skin,f,.5,9,5);"),
    ("ell(x,.085,.065,.077,.065,.157,shoe,foot,.72);ell(x,.043,.071,.081,.026,.162,sole,foot,.72);", "profile(x,[[.036,.075,.143,.068],[.050,.079,.150,.068],[.073,.075,.147,.067],[.105,.064,.111,.044],[.132,.054,.070,.012]],shoe,foot,.72,detail?20:10);profile(x,[[.018,.072,.145,.068],[.029,.080,.155,.069],[.048,.079,.153,.069]],sole,foot,.72,detail?20:10);"),
    ("vec3 j=vec3(side*.115,.91,0.);q=rx(q-j,hip)+j;nn=rx(nn,hip);", "vec3 j=vec3(side*.115,.91,0.);float hipWeight=bone>10.5?1.:1.-smoothstep(.85,.96,p.y);q=rx(q-j,hip*hipWeight)+j;nn=rx(nn,hip*hipWeight);"),
    ("float stride=.14+.30*character.w;float swing=clamp((t-.60)/.40,0.,1.);float travel=t<.60?mix(stride,-stride,t/.60):mix(-stride,stride,swing*swing*(3.-2.*swing));float lift=t<.60?0.:sin(swing*3.14159265)*sin(swing*3.14159265)*(.065+.13*character.w);", "float run=smoothstep(.55,.95,character.w);float stance=mix(.63,.49,run);float stride=mix(.20,.43,run);float swing=clamp((t-stance)/(1.-stance),0.,1.);float travel=t<stance?mix(stride,-stride,t/stance):mix(-stride,stride,swing*swing*(3.-2.*swing));float lift=t<stance?0.:sin(swing*3.14159265)*sin(swing*3.14159265)*mix(.09,.24,run);"),
    ("footPitch=t<.60?0.12*sin(t/.60*3.14159265)*character.w:-.20*sin(swing*6.2831853)*character.w;", "footPitch=t<stance?.17*sin(t/stance*3.14159265)*character.w:-.26*sin(swing*6.2831853)*character.w;"),
    ("if(bone<.5||(bone>8.5&&bone<10.5)){q.z+=sin(face.x*30.)*.003*(1.-character.w);vec3 waist=vec3(0.,.94,0.);q=ry(rx(q-waist,-.055*character.w),sin(character.x)*.045*character.w)+waist;nn=ry(rx(nn,-.055*character.w),sin(character.x)*.045*character.w);}", "if(bone<.5||(bone>4.5&&bone<10.5)){float torsoWeight=smoothstep(.91,1.30,p.y);float lean=-mix(.025,.16,smoothstep(.50,.95,character.w))*character.w*torsoWeight;float twist=sin(character.x)*.07*character.w*torsoWeight;vec3 waist=vec3(0.,.94,0.);q=ry(rx(q-waist,lean),twist)+waist;nn=ry(rx(nn,lean),twist);float breath=.0035*sin(face.x*40.)*(1.-character.w)*smoothstep(1.05,1.35,p.y);q.z+=breath;}"),
    ("if(walked>.0001)walkPhase=(walkPhase+walked*TAU/mix(.82,1.95,clamp(actualSpeed/6.5,0,1)))%TAU;", "if(walked>.0001)walkPhase=(walkPhase+walked*TAU/mix(.95,2.25,clamp(actualSpeed/6.5,0,1)))%TAU;"),
    ("let close=scene==='cut'||roomAt||D(p,actor())<(scale<.65?15:28);", "let close=p===player||scene==='cut'||roomAt||D(p,actor())<(scale<.65?15:28);"),
]:
    _body_old,_body_new=_body_old.encode('utf-8'),_body_new.encode('utf-8')
    if HTML.count(_body_old)!=1:raise RuntimeError('23 character patch mismatch: '+repr(_body_old[:100]))
    HTML=HTML.replace(_body_old,_body_new,1)
# 24: lighting and material rendering, extended sight range and coordinated spine animation.
for _visual_old,_visual_new in [
    ("getContext('webgl',{alpha:false,antialias:false,depth:true})", "getContext('webgl',{alpha:false,antialias:true,depth:true})"),
    ("const size=1024,tex=gl.createTexture()", "const size=1536,tex=gl.createTexture()"),
    ("vec2(float(i),float(j))/1024.", "vec2(float(i),float(j))*1.35/1536."),
    ('float bias=.00065+.0012*(1.-max(0.,dot(n,sunDirection)));', 'float bias=.00060+.0012*(1.-max(0.,dot(n,sunDirection)));'),
    ("now-shadowStamp>115||D(p,shadowCenter)>3", "now-shadowStamp>(fps<28?145:83)||D(p,shadowCenter)>2.0"),
    ("let r=58,n=1,f=200", "let r=67,n=1,f=200"),
    ("Math.round(p.x/2)*2,0,Math.round(p.z/2)*2", "Math.round(p.x*4)/4,0,Math.round(p.z*4)/4"),
    ("f=scene==='flight'?2300:480", "f=scene==='flight'?2300:650"),
    ("gl.uniform1f(U.fogFar,scene==='flight'?1450:235)", "gl.uniform1f(U.fogFar,scene==='flight'?1450:350)"),
    ("float fog=1.-exp(-max(0.,dist-35.)/max(1.,fogFar)*.75);", "float ivFogHeight=max(0.,(P.y+eye.y)*.5);float fog=1.-exp(-max(0.,dist-28.)/max(1.,fogFar)*(.62+wet*.70)*mix(1.0,.62,smoothstep(0.,65.,ivFogHeight)));"),
    ("float shape=smoothstep(.48,.72,clouds)*smoothstep(.01,.20,r.y);", "float shape=smoothstep(.43,.69,clouds)*smoothstep(.01,.19,r.y);float cloudLight=smoothstep(.38,.8,clouds+noise2(uv*1.7+vec2(.4,.1))*.13);"),
    ("shape*(.44+.48*wet));gl_FragColor=vec4(color,1.);return;}", "shape*(.55+.43*wet));color+=vec3(.18,.15,.11)*cloudLight*shape*max(0.,dot(r,normalize(sunDirection)))*(1.-wet)*light;float nightSky=(1.-smoothstep(.24,.43,light))*(1.-smoothstep(.12,.70,wet))*smoothstep(.04,.25,r.y);if(nightSky>.001){vec2 starGrid=r.xz/max(.01,abs(r.x)+max(0.,r.y)+abs(r.z))*76.;vec2 starCell=floor(starGrid);float starId=hash2(starCell);vec2 starOffset=vec2(hash2(starCell+vec2(13.,29.)),hash2(starCell+vec2(47.,11.)))*.46+.27;float starRadius=mix(.075,.19,hash2(starCell+vec2(7.,19.)));float stars=step(.965,starId)*(1.-smoothstep(starRadius*.30,starRadius,length(fract(starGrid)-starOffset)));vec3 starColor=mix(vec3(.48,.65,1.),vec3(1.,.84,.66),hash2(starCell+vec2(31.,3.)));vec3 moonDir=normalize(vec3(-.57,.62,.49));float moonDist=length(r-moonDir);float moonDisc=1.-smoothstep(.014,.019,moonDist);float moonHalo=(1.-smoothstep(.018,.12,moonDist))*.13;float lunarDetail=noise2((r.xz-moonDir.xz)*280.);vec3 moonColor=mix(vec3(.58,.65,.76),vec3(.97,.94,.85),lunarDetail);float clearSky=1.-smoothstep(.15,.80,shape);color+=(starColor*stars*.72*(1.-moonDisc)+moonColor*moonDisc*.87+vec3(.30,.40,.65)*moonHalo)*nightSky*clearSky;}gl_FragColor=vec4(clamp(color,0.,1.),1.);return;}"),
    ('float direct=max(0.,dot(n,sunDirection));float hemi=.34+.24*max(0.,n.y)+.08*max(0.,-n.y);', 'float direct=max(0.,dot(n,sunDirection));float hemi=.33+.32*max(0.,n.y)+.10*max(0.,-n.y);vec3 warm=mix(vec3(1.18,.88,.68),vec3(1.08,1.04,.96),smoothstep(.12,.70,sunDirection.y));vec3 ambient=mix(vec3(.74,.83,1.02),vec3(.88,.96,1.06),smoothstep(.18,.65,light));float ivCloudCover=0.;if(interiorLight<.5&&wet>.03){ivCloudCover=smoothstep(.35,.76,noise2(mod(P.xz,vec2(1024.))*.014+vec2(weatherTime*.017,weatherTime*.009)))*wet;}vec3 wcLegacyLight=light*(ambient*hemi+warm*.84*direct*(1.-wet*.40)*(1.-ivCloudCover*.32));'),
    ("col=mix(col,atmosphere(rr),.10+.32*fr+wet*.13);vec3 halfV=normalize(v+sunDirection);col+=vec3(.85,.89,.95)*pow(max(0.,dot(n,halfV)),60.)*.63;", "vec3 reflection=atmosphere(rr);float band=smoothstep(-.22,.16,rr.y);vec3 groundReflection=mix(vec3(.09,.10,.12),horizon*.40,smoothstep(-.85,-.03,rr.y));reflection=mix(groundReflection,reflection,band);float coatF=.04+.96*pow(1.-clamp(abs(dot(v,n)),0.,1.),5.);float clearCoat=clamp(.14+.57*coatF+.13*wet,0.,.84);col=mix(col,reflection,clearCoat);vec3 halfV=normalize(v+sunDirection);float nh=max(0.,dot(n,halfV));float gloss=mix(78.,125.,wet);col+=vec3(.94,.96,1.)*(pow(nh,gloss)*.82+pow(nh,22.)*.14)*light;"),
    ('float t=weatherTime;float a=P.x*.68+P.z*.29+t*1.9,b=P.z*1.25-P.x*.39-t*1.35;vec3 wn=normalize(vec3(.09*cos(a)-.045*cos(b)+.025*cos(P.x*2.7+t*2.1),1.,.04*cos(a)+.11*cos(b)+.025*cos(P.z*3.1-t*1.7)));', 'float t=weatherTime;float a=P.x*.68+P.z*.29+t*1.9,b=P.z*1.25-P.x*.39-t*1.35,cw=P.x*2.7+P.z*1.9+t*2.2;float rippleFade=1.-smoothstep(22.,110.,length(eye-P));vec3 wn=normalize(vec3(.075*cos(a)-.060*cos(b)+.025*cos(cw)*rippleFade,1.,.035*cos(a)+.095*cos(b)+.035*sin(cw)*rippleFade));'),
    ("float shore=exp(-max(0.,P.x-195.)*.13);vec3 deep=mix(vec3(.025,.16,.22),vec3(.13,.41,.38),shore);", "float shore=exp(-abs(P.x-195.)*.115);vec3 deep=mix(vec3(.018,.125,.195),vec3(.10,.43,.40),shore);float sandRipple=.5+.5*sin(P.z*1.6+P.x*.72+sin(P.x*1.3));deep+=vec3(.07,.10,.055)*sandRipple*shore*(1.-fres)*rippleFade;"),
    ("float foam=smoothstep(.83,.99,wave)*shore;", "float foam=smoothstep(.72,.96,wave+.12*sin(P.z*.78+t*.64))*shore;"),
    ("float diffuse=max(0.,dot(n,normalize(vec3(-.44,.82,-.36))));float bounce=max(0.,dot(n,vec3(.75,.35,.55)));col=C*light*(.48+.48*diffuse+.13*bounce);", "float diffuse=max(0.,dot(n,sunDirection));float bounce=max(0.,dot(n,normalize(vec3(.75,.35,.55))));col=C*light*(.44+.56*diffuse*(1.-wet*.35)+.16*bounce);"),
    ("col*=mix(vec3(.60,.69,.79),vec3(1.),vis);", "col*=mix(vec3(.50,.62,.75),vec3(1.),vis);"),
    ("outc=mix(outc,film,.38);", "outc=mix(outc,film,.60);"),
    ("outc=mix(vec3(lum),outc,0.95);", "outc=mix(vec3(lum),outc,1.04);"),
    ("if(!quality)scale=clamp(scale+(fps<28?-.08:fps>48?.03:0),.45,1);", "if(!quality||quality===2)scale=clamp(scale+(fps<25?-.055:fps>48?.025:0),quality===2?.66:.45,1);"),
    ("(o.skyline?240:155)", "(o.skyline?320:185)"),
    ("facadeDetail(b,o,col);cc77Architecture(b,o,col);", "facadeDetail(b,o,col);cc77Architecture(b,o,col);if(o.h>12&&o.w>7&&o.d>7){let roof=o.h+.28;for(let side of [-1,1]){b.box(o.x+side*o.w*.41,roof,o.z,.18,.56,o.d*.77,[.62,.65,.66],33.5);b.box(o.x,roof,o.z+side*o.d*.39,o.w*.75,.56,.18,[.62,.65,.66],33.5);}if(o.h>24){b.box(o.x+o.w*.19,roof,o.z-o.d*.21,1.65,.90,1.15,[.42,.46,.49],33.5);for(let n=0;n<5;n++)b.box(o.x+o.w*.19-.52+n*.24,roof+.91,o.z-o.d*.21,.07,.03,.87,[.20,.23,.25]);b.box(o.x-o.w*.24,roof,o.z+o.d*.15,.06,2.4,.06,[.54,.59,.60]);b.box(o.x-o.w*.24,roof+2.35,o.z+o.d*.15,.14,.12,.14,[.95,.16,.10],5);}}"),
    ("b.box(0,H-.015,rear+.24,.68,.045,.05,[.62,.05,.03]);", "for(let side of [-1,1]){const xx=side*.53;for(let k=0;k<4;k++)b.box(xx+side*(k-1.5)*.084,.51,-2.174,.060,.038,.016,[.67,.045,.027],5);b.box(side*.975,h-.10,.10,.014,.025,.75,[.25,.27,.29]);b.box(side*.82,.235,1.76,.12,.06,.36,[.21,.23,.25]);b.box(side*.64,.30,2.175,.28,.045,.016,[.64,.68,.72],4);}b.box(0,H-.015,rear+.24,.68,.045,.05,[.62,.05,.03]);"),
    ("if(bone<.5||(bone>4.5&&bone<10.5)){float torsoWeight=smoothstep(.91,1.30,p.y);float lean=-mix(.025,.16,smoothstep(.50,.95,character.w))*character.w*torsoWeight;float twist=sin(character.x)*.07*character.w*torsoWeight;vec3 waist=vec3(0.,.94,0.);q=ry(rx(q-waist,lean),twist)+waist;nn=ry(rx(nn,lean),twist);float breath=.0035*sin(face.x*40.)*(1.-character.w)*smoothstep(1.05,1.35,p.y);q.z+=breath;}", "float walkWeight=smoothstep(.02,.42,character.w)*amp;float runWeight=smoothstep(.55,.98,character.w);float counter=cos(character.x);float lateral=sin(character.x);float relaxed=1.-character.y;\n if(bone<.5||(bone>4.5&&bone<10.5)){\n  bool armBone=bone>4.5&&bone<8.5;float spine=armBone?1.:smoothstep(.93,1.40,p.y);\n  float pelvis=-counter*.065*walkWeight;float chest=counter*mix(.14,.20,runWeight)*walkWeight*relaxed;\n  float twist=mix(pelvis,chest,spine);float sideBend=lateral*.024*walkWeight*spine;float lean=mix(.075,.19,runWeight)*walkWeight;\n  vec3 waist=vec3(0.,.94,0.);q=ry(rz(rx(q-waist,lean),sideBend),twist)+waist;nn=ry(rz(rx(nn,lean),sideBend),twist);\n  if(!armBone&&p.y>1.51){vec3 neck=vec3(0.,1.51,0.);float steady=smoothstep(1.51,1.60,p.y);q=ry(rz(q-neck,-sideBend*.55*steady),-chest*.38*steady)+neck;nn=ry(rz(nn,-sideBend*.55*steady),-chest*.38*steady);}\n  float breath=.005*sin(face.x*40.)*(1.-character.w)*(armBone?1.:smoothstep(1.05,1.35,p.y));q.z+=breath;\n }else if(bone>.5&&bone<4.5){float hipBlend=smoothstep(.71,.95,p.y);vec3 root=vec3(0.,.91,0.);q=ry(q-root,-counter*.065*walkWeight*hipBlend)+root;nn=ry(nn,-counter*.065*walkWeight*hipBlend);}"),
]:
    _visual_old,_visual_new=_visual_old.encode('utf-8'),_visual_new.encode('utf-8')
    if HTML.count(_visual_old)!=1:raise RuntimeError('24 visual patch mismatch: '+repr(_visual_old[:100]))
    HTML=HTML.replace(_visual_old,_visual_new,1)
_wc_legacy_fallback=b'}else col*=light*(vec3(.91,.98,1.06)*hemi+vec3(1.10,1.04,.94)*.72*direct);'
if HTML.count(_wc_legacy_fallback)!=1: raise RuntimeError('WC legacy light fallback mismatch')
HTML=HTML.replace(_wc_legacy_fallback,b'}else col*=wcLegacyLight;',1)
# 25: coordinated foot contact, leg IK and articulated arm locomotion.
for _motion_old,_motion_new in [
    ("float run=smoothstep(.55,.95,character.w);float stance=mix(.63,.49,run);float stride=mix(.20,.43,run);float swing=clamp((t-stance)/(1.-stance),0.,1.);float travel=t<stance?mix(stride,-stride,t/stance):mix(-stride,stride,swing*swing*(3.-2.*swing));float lift=t<stance?0.:sin(swing*3.14159265)*sin(swing*3.14159265)*mix(.09,.24,run);float forward=travel*character.w;float down=.77-.07*character.w-lift*character.w;float d=clamp(length(vec2(forward,down)),.12,.789);knee=acos(clamp((d*d-.42*.42-.37*.37)/(2.*.42*.37),-1.,1.));hip=-atan(forward,down)-atan(.37*sin(knee),.42+.37*cos(knee));hip*=smoothstep(0.,.20,character.w);knee*=smoothstep(0.,.20,character.w);footPitch=t<stance?.17*sin(t/stance*3.14159265)*character.w:-.26*sin(swing*6.2831853)*character.w;", "float run=smoothstep(.56,.96,character.w);float move=smoothstep(.01,.38,character.w);float stance=mix(.64,.46,run);float stride=mix(.135,.30,run)*move;float swing=clamp((t-stance)/(1.-stance),0.,1.);float ease=swing*swing*(3.-2.*swing);float forward=t<stance?mix(stride,-stride,t/stance):mix(-stride,stride,ease);float lift=t<stance?0.:pow(max(0.,sin(swing*3.14159265)),1.6)*mix(.075,.19,run)*move;float rootDrop=(mix(.018,.060,run)*(.5+.5*cos(character.x*2.))+.022*run)*move;float heel=t<stance?1.-smoothstep(0.,.18,t/stance):smoothstep(.76,1.,swing);float toe=t<stance?smoothstep(.60,1.,t/stance):1.-smoothstep(0.,.30,swing);footPitch=(.29*toe-.22*heel)*move;float contactLift=t<stance?max(0.,sin(footPitch))*.10+max(0.,-sin(footPitch))*.14:0.;float down=.789-rootDrop-lift-contactLift;float d=clamp(length(vec2(forward,down)),.14,.7898);knee=acos(clamp((d*d-.42*.42-.37*.37)/(2.*.42*.37),-1.,1.));hip=-atan(forward,down)-atan(.37*sin(knee),.42+.37*cos(knee));hip*=move;knee*=move;"),
    ("float shoulder=mix(gait*(.22+.25*min(character.w,1.))*side,-1.34,character.y)*amp;float elbow=mix(-.10-.22*character.w-.14*max(0.,gait*side),-.33,character.y)*amp-abs(joints.w)*(side>0.?1.:.72);", "float armMove=smoothstep(.01,.38,character.w);float armRun=smoothstep(.56,.96,character.w);float armCycle=cos(character.x-.18)*side;float swingArm=armCycle*mix(.22,.51,armRun)*armMove;float shoulder=mix(swingArm-.065*armRun*armMove,-1.34,character.y)*amp;float elbow=mix(-.10-armMove*mix(.12,.58,armRun)-max(0.,-armCycle)*mix(.16,.29,armRun)*armMove,-.33,character.y)*amp-abs(joints.w)*(side>0.?1.:.72);"),
    ("vec3 j=vec3(side*.235,1.43,0.);float shoulderWeight=1.-smoothstep(1.34,1.50,p.y);q=rx(q-j,shoulder*shoulderWeight)+j;nn=rx(nn,shoulder*shoulderWeight);", "vec3 j=vec3(side*.235,1.43,0.);float shoulderWeight=1.-smoothstep(1.34,1.50,p.y);q=rx(q-j,shoulder*shoulderWeight)+j;nn=rx(nn,shoulder*shoulderWeight);if(!social&&character.w<1.5&&abs(fall)<.01){float freeArm=1.-character.y;float spread=side*(.045+.085*armRun)*freeArm*shoulderWeight;float armTwist=side*armCycle*.075*armMove*freeArm*shoulderWeight;q=rz(ry(q-j,armTwist),spread)+j;nn=rz(ry(nn,armTwist),spread);}"),
    ("{float flex=1.-smoothstep(1.035,1.165,p.y);vec3 j=vec3(side*.265,1.10,0.);q=rx(q-j,elbow*flex)+j;nn=rx(nn,elbow*flex);}", "{if(!social&&character.w<1.5&&abs(fall)<.01){vec3 wrist=vec3(side*.265,.835,0.);float wristWeight=1.-smoothstep(.80,.88,p.y);float wristFlex=sin(character.x-.45)*side*.075*armMove*(1.-character.y)*wristWeight;q=rx(q-wrist,wristFlex)+wrist;nn=rx(nn,wristFlex);}float flex=1.-smoothstep(1.045,1.155,p.y);vec3 j=vec3(side*.265,1.10,0.);q=rx(q-j,elbow*flex)+j;nn=rx(nn,elbow*flex);}"),
    ("q.y+=(.018-.016*cos(character.x*2.))*character.w*amp;q.x+=sin(character.x)*.019*character.w*amp;", "float motionBlend=smoothstep(.01,.38,character.w)*amp;float running=smoothstep(.56,.96,character.w);float rootDrop=(mix(.018,.060,running)*(.5+.5*cos(character.x*2.))+.022*running)*motionBlend;q.y-=rootDrop;q.x+=sin(character.x)*mix(.010,.018,running)*motionBlend;"),
    ("if(walked>.0001)walkPhase=(walkPhase+walked*TAU/mix(.95,2.25,clamp(actualSpeed/6.5,0,1)))%TAU;", "if(walked>.0001){const runMix=smoothstepReal(2.4,6.2,actualSpeed),cycleLength=mix(1.40,2.30,runMix);walkPhase=(walkPhase+walked*TAU/cycleLength)%TAU;}"),
    ("o.humanPhase=((o.humanPhase||0)+distance*TAU/mix(.82,1.95,clamp(speed/6.5,0,1)))%TAU;", "o.humanPhase=((o.humanPhase||0)+distance*TAU/mix(1.40,2.30,smoothstepReal(2.4,6.2,speed)))%TAU;"),
    ("speed*dt*TAU/(.82+.78*id.walk)", "speed*dt*TAU/mix(1.40,2.30,smoothstepReal(2.4,6.2,speed))"),
    ("q.y=max(q.y,.04);if(character.w>4.5)", "q.y=max(q.y,.018);if(character.w>4.5)"),
]:
    _motion_old,_motion_new=_motion_old.encode('utf-8'),_motion_new.encode('utf-8')
    if HTML.count(_motion_old)!=1:raise RuntimeError('25 motion patch mismatch: '+repr(_motion_old[:100]))
    HTML=HTML.replace(_motion_old,_motion_new,1)
# 26: corrected forward lean and fictional arcade charge slot.
_cc26_js="\n(function(){\n if(location.pathname.startsWith('/peaceful')||new URLSearchParams(location.search).get('world')==='miami')return;\n let charge=null,model=null,epoch=-1,lastPress=false,wasDead=false;\n function context(){if(epoch!==onlineEpoch||(!wasDead&&mpDead)){epoch=onlineEpoch;charge=null;lastPress=false;}wasDead=!!mpDead;}\n const cc53Init=init;init=function(...args){charge=null;lastPress=false;return cc53Init.apply(this,args);};\n function mesh(){if(model)return model;const b=new Mesh();b.box(0,0,0,.26,.18,.26,[.22,.28,.34]);b.box(0,.18,0,.18,.025,.18,[.38,.49,.59]);b.box(0,.21,0,.06,.025,.06,[.20,.85,1],5);return model=b.upload();}\n function target(){\n  const cam=camera(),f=norm(sub(cam.t,cam.e)),r=norm(cross(f,[0,1,0])),u=cross(r,f),dir=norm(f.map((v,i)=>v+u[i]*(cam.off||0)*Math.tan(cam.fov*PI/360)));\n  let dist=55,vehicle=null;\n  const ground=dir[1]<-.00001?-cam.e[1]/dir[1]:Infinity;\n  let found=ground>.05&&ground<=dist;\n  if(found)dist=ground;\n  for(const o of blocks){if(!o.h||D(o,player)>65+Math.hypot(o.w||0,o.d||0)/2)continue;\n   const hit=cc97Ray(cam.e,dir,o,[-o.w/2,0,-o.d/2],[o.w/2,o.h,o.d/2]);\n   if(hit&&hit.t<dist){dist=hit.t;found=true;}\n  }\n  for(const c of cars){if(c.cc93Wreck||D(c,player)>65)continue;const y=c.airY||0;const spec=typeof cc51Spec==='function'?cc51Spec(c.ownedId||c.cc51VariantId):null;const w=spec?spec.shape[0]:(c.w||2.1)/2,L=spec?spec.shape[2]:(c.d||4.3)/2,H=spec?spec.shape[1]:(c.kind?1.84:1.32);const hit=cc97Ray(cam.e,dir,c,[-w,y+.04,-L],[w,y+H,L]);if(hit&&hit.t<=dist+.002){dist=hit.t;vehicle=c;found=true;}}\n  if(!found)return null;\n  const q={x:cam.e[0]+dir[0]*dist,y:Math.max(.025,cam.e[1]+dir[1]*dist),z:cam.e[2]+dir[2]*dist,region:regionIndex};\n  if(vehicle){const C=Math.cos(vehicle.a),S=Math.sin(vehicle.a),dx=q.x-vehicle.x,dz=q.z-vehicle.z;\n   q.car=vehicle;q.carId=vehicle.mpId||(onlineSession&&typeof mpId==='function'?mpId(vehicle):null);q.u=C*dx-S*dz;q.v=S*dx+C*dz;q.h=q.y-(vehicle.airY||0);\n  }return q;\n }\n function follow(q){\n  if(!q||!q.car||q.region!==regionIndex)return;\n  const c=car&&(car===q.car||q.carId&&car.mpId===q.carId)?car:(cars.includes(q.car)?q.car:(q.carId?cars.find(o=>o.mpId===q.carId):null));\n  if(!c){return;}\n  q.car=c;const p=carLightPoint(c,q.u,q.v);q.x=p.x;q.z=p.z;q.y=q.h+(c.airY||0);q.a=c.a;\n }\n const action=shoot;\n shoot=function(){if(weapon!==5)return action();context();if(!active()||mpDead||car||roomAt||wheelOpen||!aim||shot>0||cc94Swim(player))return;if(lastPress)return;lastPress=true;shot=.55;if(charge){if(charge.region!==regionIndex){notice('C4 ist auf einer anderen Insel');return;}const q=charge;follow(q);charge=null;cc93Blast(q.x,q.z,.75);if(onlineSession&&cc89Ready())cc89Pending.push({id:'g'+onlineSession.slot+'-'+(++cc89Serial),g:cc89Serial,claim:true,x:q.x,z:q.z});cc94BlastImpact(q,true);notice('C4 · AUSGELÖST');}else{const q=target();if(!q){notice('C4 · KEIN ZIEL');return;}charge=q;notice(q.car?'C4 · AM FAHRZEUG':'C4 · PLATZIERT');}};\n const oldRender=render;render=function(){context();if(!input.fire)lastPress=false;follow(charge);oldRender();if(charge&&scene==='play'&&!roomAt&&charge.region===regionIndex&&D(actor(),charge)<100)draw(mesh(),charge.x,charge.y,charge.z,charge.a||0);};\n const oldHUD=hud;hud=function(){oldHUD();if(weapon===5&&!car){$('status').textContent='C4 · '+(charge?'AUSLÖSEN':'PLATZIEREN')+' | '+Math.round(fps)+' FPS';}};\n document.title='Coast City 31 · Classic';\n})();\n"
HTML=HTML.replace(_geo_anchor,_cc26_js.encode('utf-8')+b'\n'+_geo_anchor,1)
# 27: vegetation meshes and urban material details.
for _env_old,_env_new in [
    ("b.box(X,0,Z,.33,3.8,.33,[.36,.25,.16]);for(let q=0;q<5;q++){let a=q*TAU/5;b.ell(X+Math.cos(a)*1.12,3.7+(q%2)*.7,Z+Math.sin(a)*1.12,1.32,1.15,1.36,[.16+.015*q,.32+.024*q,.13+.01*q],8,5);}b.ell(X,5.15,Z,1.25,1.0,1.25,[.24,.43,.18],9,5);", "b.ell(X,1.75,Z,.19,1.83,.18,[.31,.23,.15],8,6);b.ell(X,3.0,Z,.13,1.22,.13,[.39,.28,.18],8,5);for(let q=0;q<7;q++){let a=q*TAU/7+X*.07,xx=X+Math.cos(a)*1.04,zz=Z+Math.sin(a)*1.04,yy=3.65+.65*Math.sin(q*2.7);b.ell(xx,yy,zz,1.00,1.02,1.03,[.115+.014*q,.24+.025*q,.085+.009*q],8,5);b.ell(xx+Math.cos(a)*.37,yy+.67,zz+Math.sin(a)*.37,.68,.60,.72,[.19+.01*q,.34+.015*q,.105+.009*q],7,4);}b.ell(X,5.12,Z,1.10,.96,1.08,[.21,.40,.13],9,5);"),
    ("b.box(X,0,Z,.28,5,.28,[.43,.31,.2]);for(let k=0;k<8;k++){let a=k*TAU/8,dx=Math.cos(a),dz=Math.sin(a);b.quad([X,5,Z],[X+dx*1.5-dz*.5,5.7,Z+dz*1.5+dx*.5],[X+dx*3,4.4,Z+dz*3],[X+dx*1.5+dz*.5,5.7,Z+dz*1.5-dx*.5],[.23,.46,.17])}", "b.ell(X,2.48,Z,.16,2.53,.16,[.40,.30,.21],8,8);for(let k=0;k<10;k++){let a=k*TAU/10+Z*.01,dx=Math.cos(a),dz=Math.sin(a),l=2.3+.55*Math.sin(k*2.8);for(let j=0;j<5;j++){let t=j/5,u=(j+1)/5,center=v=>[X+dx*l*v,5+.75*Math.sin(v*Math.PI)-.65*v*v,Z+dz*l*v],p=center(t),q=center(u),w=.38*Math.sin(u*Math.PI)+.035,v=.38*Math.sin(t*Math.PI)+.035;b.quad(p,[p[0]-dz*v,p[1]-.10,p[2]+dx*v],[q[0]-dz*w,q[1]-.12,q[2]+dx*w],q,[.14,.36,.13]);b.quad(p,q,[q[0]+dz*w,q[1]-.12,q[2]-dx*w],[p[0]+dz*v,p[1]-.10,p[2]-dx*v],[.21,.43,.16]);}}"),
    ("if(M>30.05&&M<30.45){float a=pow(max(0.,1.-length(localP.xz)),1.6);gl_FragColor=vec4(.98,.75,.40,a*.36*(1.-smoothstep(.20,.75,light)));return;}", "if(M>30.05&&M<30.45){float r=length(localP.xz);float a=exp(-r*r*5.)*(1.-smoothstep(.72,1.,r));gl_FragColor=vec4(1.,.79,.49,a*.48*(1.-smoothstep(.20,.75,light)));return;}"),
    ("draw(nightPoolMesh,o.x,0,o.z,0,white,[4.6,1,4.6])", "draw(nightPoolMesh,o.x,0,o.z,0,white,[6.0,1,6.0])"),
    ("float grassDetail=1.-smoothstep(5.,30.,length(eye-P));float meadow=noise2(P.xz*.12);col=mix(C*vec3(.84,.90,.86),C*vec3(1.02,1.06,.91),meadow)*(.91+.14*noise2(P.xz*.55)+.07*(detailGrain(P.xz*12.)-.5)*grassDetail)*light;", "float grassDetail=1.-smoothstep(5.,36.,length(eye-P));float meadow=noise2(P.xz*.13);float tufts=mix(.5,noise2(P.xz*3.1),1.-smoothstep(28.,80.,length(eye-P)));col=mix(C*vec3(.72,.80,.69),C*vec3(1.10,1.12,.87),meadow)*(.88+.21*tufts+.13*(detailGrain(P.xz*17.)-.5)*grassDetail)*light;float ivDryPatch=smoothstep(.57,.84,meadow)*smoothstep(.38,.72,tufts);col=mix(col,col*vec3(1.22,1.03,.66),ivDryPatch*.65);float ivGrassGroove=sin(P.x*19.+P.z*7.+tufts*5.);col*=1.+ivGrassGroove*.075*grassDetail*(.35+.65*tufts);"),
    ("if(M>4.1&&M<4.4){float lit=step(.49,hash2(floor(vec2(P.x+P.z*.21,P.y)/vec2(2.4,2.7))));float night=1.-smoothstep(.25,.68,light);col=mix(col,vec3(.69,.49,.25)*(.8+.2*sin(P.y*.8)),lit*night*.82);}", "if(M>4.1&&M<4.4){vec2 pane=vec2(abs(n.x)>.5?P.z:P.x,P.y);float seed=hash2(floor(pane/vec2(2.4,2.7))+floor(P.xz*.07));float night=1.-smoothstep(.25,.68,light);float blinds=smoothstep(.22,.31,fract(P.y*8.5));vec3 room=mix(vec3(.82,.52,.22),vec3(.58,.68,.77),step(.82,seed));col=mix(col,room*(.73+.27*blinds),step(.56,seed)*night*.87);if(seed<.19)col*=.85;}"),
    ("if(M<.5||M>1.5&&M<2.5)col*=1.+(grit-.5)*.24*detailFade;", "if(M<.5||M>1.5&&M<2.5)col*=1.+(grit-.5)*.29*detailFade;"),
    ("float patchN=noise2(floor(P.xz*vec2(.55,.37))+.5);if(patchN>.78)col*=.88;", "float patchN=noise2(floor(P.xz*vec2(.55,.37))+.5);if(patchN>.78)col*=.88;float gravel=detailGrain(P.xz*34.);col+=vec3((gravel-.5)*.040*near_*light);"),
    ("b.box(0,.13,0,.10,4,.10,[.21,.25,.27]);b.box(.28,4.10,0,.72,.10,.17,[.21,.25,.27]);", "b.ell(0,2.15,0,.065,2.10,.065,[.25,.28,.30],10,5);b.box(.28,4.10,0,.72,.10,.17,[.21,.25,.27]);"),
    ("let cap=quality===2?2400:1450;let dpr=quality===2?Math.min(1.8,window.devicePixelRatio||1):1;", "let cap=quality===2?2600:1450;let dpr=quality===2?Math.min(2,window.devicePixelRatio||1):1;"),
]:
    _env_old,_env_new=_env_old.encode('utf-8'),_env_new.encode('utf-8')
    if HTML.count(_env_old)!=1:raise RuntimeError('27 environment patch mismatch: '+repr(_env_old[:100]))
    HTML=HTML.replace(_env_old,_env_new,1)
# 30: expanded county and arcade vehicle feature.
for _m30a,_m30b in [
    ("function human(p,phase=0,kind=0,tilt=0){", "function human(p,phase=0,kind=0,tilt=0){if(p===player&&!car&&!tilt&&scene==='play'&&!mapOpen&&!phoneOpen){const speed=player.walkSpeed||0;if(speed>.035){const cycle=mix(1.40,2.30,smoothstepReal(2.4,6.2,speed));phase=(phase+Math.min(1/60,Math.max(0,acc))*speed*TAU/cycle)%TAU;}}"),
]:
    _m30a,_m30b=_m30a.encode('utf-8'),_m30b.encode('utf-8')
    if HTML.count(_m30a)==1:HTML=HTML.replace(_m30a,_m30b,1)
_cc30_js="\nfunction cc34Main(){return [[-2210,-1600],[-400,-1600],[195,-1480],[195,1500],[-320,1600],[-2210,1600],[-2350,1400],[-2350,-1400]];}\nfunction cc34Island(){return [[440,-1280],[665,-1280],[750,-1160],[750,1160],[665,1280],[440,1280],[370,1150],[370,-1150]];}\nfunction cc35Keys(){return [[[220,-485],[265,-510],[328,-460],[335,-380],[285,-350],[230,-395]],[[225,-250],[270,-275],[340,-235],[335,-165],[270,-150],[220,-190]],[[222,240],[285,210],[341,255],[340,330],[280,365],[230,320]]];}\nfunction cc34Inside(poly,x,z){let yes=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const p=poly[i],q=poly[j],a=p[0],b=p[1],c=q[0],d=q[1];if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)yes=!yes;}return yes;}\nfunction cc34Land(x,z){return cc34Inside(cc34Main(),x,z)||cc34Inside(cc34Island(),x,z)||cc35Keys().some(p=>cc34Inside(p,x,z))||[-745,5,755].some(v=>x>=177&&x<=425&&Math.abs(z-v)<14);}\nfunction cc34LandMesh(m){for(const [poly,col] of [[cc34Main(),[.35,.45,.29]],[cc34Island(),[.47,.56,.37]],...cc35Keys().map(p=>[p,[.48,.57,.40]])]){for(let i=1;i<poly.length-1;i++){const a=poly[0],b=poly[i],c=poly[i+1];m.tri([a[0],0,a[1]],[c[0],0,c[1]],[b[0],0,b[1]],col,33.1);}}for(const z of [-745,5,755])m.floor(177,z-14,425,z+14,.004,[.36,.38,.38],1);}\n\nfunction ccIVCountryCrown(b,x,y,z,seed){\n const angle=seed*6.28318530718,dx=Math.cos(angle),dz=Math.sin(angle);\n // Three crown silhouettes with individual color, retaining the existing four-mesh budget.\n const variant=Math.min(2,Math.floor(seed*3)),v=seed*3-variant;\n const sx=[1,.77,.94][variant],sy=[.83,1,.92][variant],sz=[.92,.78,1][variant];\n const tint=[[1,.94,.87],[.88,1,.94],[1,.99,1.10]][variant];\n const color=(rgb)=>rgb.map((c,i)=>Math.min(1,c*tint[i]*(.94+.10*v)));\n const lobe=(ox,oy,oz,rx,ry,rz,c,seg)=>{const start=b.v.length;b.ell(x+ox*sx,y+oy*sy,z+oz*sz,rx*sx,ry*sy,rz*sz,color(c),seg,4);for(let i=start+9;i<b.v.length;i+=10)b.v[i]=35.1;};\n lobe(0,-.05,0,1.35,.92,1.28,[.16,.30,.13],7);\n lobe(dx*.61,.23,dz*.61,.91,.72,.84,[.23,.40,.16],6);\n lobe(-dx*.46,.40,-dz*.46,.96,.78,.92,[.28,.45,.19],6);\n lobe(-dz*.46,-.26,dx*.46,.80,.62,.78,[.18,.34,.14],6);\n}\nfunction cc30Country(region,chunks,blocks,roadDist){\n if(region!==0)return;\n for(let x=-2260;x<740;x+=150)for(let z=-1480;z<1500;z+=150){\n  if(x>-370&&x<200&&Math.abs(z)<810)continue;\n  const b=new Mesh(),r=n=>{let v=Math.sin(x*.17+z*.23+n*8.17)*43758.5453;return v-Math.floor(v);};\n  for(let n=0;n<6;n++){let X=x+(r(n*4)-.5)*130,Z=z+(r(n*4+1)-.5)*130;if(!cc34Land(X,Z)||X>175&&X<390||Math.abs(X+1370)<85&&Math.abs(Z-30)<170||roadDist(X,Z)<5||X>-370&&X<200&&Math.abs(Z)<810||blocks.some(o=>Math.abs(X-o.x)<(o.w||0)/2+12&&Math.abs(Z-o.z)<(o.d||0)/2+12))continue;\n   if(cc46StuntReserve(X,Z,18))continue;if(n<3){const hh=2.6+r(n+31)*3;b.ell(X,hh*.48,Z,.18,hh*.50,.18,[.34,.25,.16],6,4);ccIVCountryCrown(b,X,hh,Z,r(n+71));blocks.push({x:X,z:Z,w:.36,d:.36,h:hh});}\n   else if(n===4&&roadDist(X,Z)>5&&roadDist(X,Z)<12){b.box(X,0,Z,.42,.78,.42,[.18,.24,.20]);b.box(X,.78,Z,.48,.08,.48,[.12,.17,.14]);blocks.push({x:X,z:Z,w:.48,d:.48,h:.86});}\n   else if(n===3&&roadDist(X,Z)>15&&roadDist(X,Z)<55){const w=9+r(30)*9,d=8+r(32)*7,hh=3+r(33)*3;if(cc46StuntReserve(X,Z,Math.hypot(w,d)/2+12))continue;b.box(X,0,Z,w,hh,d,[.68,.64,.53],33.5);b.box(X,hh,Z,w+.5,.25,d+.5,[.35,.27,.22]);for(let k=-1;k<=1;k++)b.box(X+k*w*.25,1.2,Z+d/2+.03,1.2,1.1,.08,[.21,.36,.43],4.2);blocks.push({x:X,z:Z,w,d,h:hh+.25});}\n   else if(roadDist(X,Z)>22){const w=10+r(37)*9;b.floor(X-w,Z-w,X+w,Z+w,.012,[.46,.49,.27],1);}\n  }if(b.v.length)chunks.push({x,z,m:b.upload()});\n }\n\n // Residential clusters use real colliders and share the regional world.\n for(let X=-2200;X<740;X+=105)for(let Z=-1480;Z<1500;Z+=105){\n  if(X>-380&&X<200&&Math.abs(Z)<850)continue;\n  const b=new Mesh();for(let j=0;j<7;j++){const v=Math.sin(X*.13+Z*.19+j*43.2)*43758.5453,u=v-Math.floor(v),x=X+(j%3-1)*25+u*10,z=Z+(Math.floor(j/3)-1)*30;\n   if(!cc34Land(x,z)||x>175&&x<390||Math.abs(x+1370)<100&&Math.abs(z-30)<190||roadDist(x,z)<11||roadDist(x,z)>65||blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+7&&Math.abs(z-o.z)<(o.d||0)/2+7))continue;\n   const w=8+u*4,d=8+u*3,h=3+Math.floor(u*2)*2,col=[.58+u*.16,.54+u*.14,.47+u*.15];if(cc46StuntReserve(x,z,Math.hypot(w,d)/2+12))continue;b.box(x,0,z,w,h,d,col,33.5);b.box(x,h,z,w+.4,.22,d+.4,[.37,.29,.24]);b.tri([x-w/2,h+.2,z-d/2],[x+w/2,h+.2,z-d/2],[x,h+1.3,z-d/2],[.4,.31,.25]);b.quad([x-w/2,h+.2,z-d/2],[x-w/2,h+.2,z+d/2],[x,h+1.3,z+d/2],[x,h+1.3,z-d/2],[.38,.29,.23]);b.quad([x,h+1.3,z-d/2],[x,h+1.3,z+d/2],[x+w/2,h+.2,z+d/2],[x+w/2,h+.2,z-d/2],[.43,.32,.25]);for(const off of [-2,2])b.box(x+off,1.1,z+d/2+.03,1.25,1.2,.06,[.23,.37,.45],4.2);b.box(x,0,z+d/2+.05,.95,2.1,.10,[.35,.27,.20]);blocks.push({x,z,w,d,h:h+1.3,cc33House:true});\n  }if(b.v.length)chunks.push({x:X,z:Z,m:b.upload()});\n }\n const a=new Mesh(),x=-1370,z=30;a.floor(x-45,z-155,x+45,z+155,.075,[.53,.55,.53],1);a.floor(x-14,z-145,x+14,z+145,.085,[.22,.25,.27],32);a.floor(x-65,z-22,x-14,z+22,.088,[.34,.36,.38],1);for(let i=-135;i<140;i+=12)a.floor(x-.4,z+i,x+.4,z+i+5,.095,[.96,.96,.91]);for(let side of [-1,1])for(let i=-140;i<=140;i+=10)a.box(x+side*14,.10,z+i,.25,.18,.25,[.55,.8,1],5);a.box(x-38,0,z-50,7,10,7,[.60,.66,.68]);a.box(x-38,10,z-50,9,2,9,[.27,.45,.54],4.2);blocks.push({x:x-38,z:z-50,w:9,d:9,h:12});chunks.push({x,z,m:a.upload()});\n}\n\n(function(){\n if(location.pathname.startsWith('/peaceful')||new URLSearchParams(location.search).get('world')==='miami')return;\n let shots=[],model=null,epoch=-1,lastRegion=-1,readyAt=0,aimView=false,previousCar=null;\n const tank=()=>!!(car&&!mpPassenger&&!car.cc93Wreck&&(car.ownedId==='cc-tank'||String(car.mpId||'').startsWith('tank-')));\n const ready=()=>tank()&&scene==='play'&&!mpDead&&!mapOpen&&!phoneOpen&&!roomAt&&!vehicleEntry&&$('onlinePanel')?.style.display!=='flex'&&$('soundpanel')?.style.display!=='flex';\n const controls=document.createElement('div');controls.id='cc31TankControls';controls.style.cssText='position:fixed;right:max(12px,env(safe-area-inset-right));top:35%;z-index:10000;display:none;gap:8px;pointer-events:auto;touch-action:manipulation';document.body.append(controls);\n const reticle=document.createElement('div');reticle.textContent='⊕';reticle.style.cssText='display:none;position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:9900;color:white;font:36px Arial;text-shadow:0 1px 5px #000;pointer-events:none';document.body.append(reticle);\n function control(label,action){const b=document.createElement('button');b.type='button';b.textContent=label;b.style.cssText='min-width:100px;min-height:48px;color:white;background:#172a38e8;border:1px solid #fff9;border-radius:12px;padding:12px;touch-action:manipulation;pointer-events:auto';controls.append(b);b.addEventListener('pointerdown',e=>{e.stopPropagation();});b.addEventListener('pointerup',e=>{e.stopPropagation();});let lastAction=-Infinity;const activate=e=>{e.preventDefault();e.stopPropagation();const now=performance.now();if(now-lastAction<250)return;lastAction=now;action();};b.addEventListener('pointerup',activate);b.addEventListener('click',activate);return b;}\n const aimButton=control('ZIELEN',()=>{if(!ready())return;aimView=!aimView;gameLookYaw=0;gameLookPitch=.18;gameLookAt=performance.now();});\n const fireButton=control('FEUER',()=>{if(!ready())return;if(!aimView){aimView=true;gameLookPitch=.18;gameLookAt=performance.now();}fire();});\n const oldCamera=camera;camera=function(){if(!ready()||!aimView)return oldCamera();const a=car.a+gameLookYaw,p=gameLookPitch,e=[car.x-Math.sin(a)*.5,2.4+(car.airY||0),car.z-Math.cos(a)*.5],f=[Math.sin(a)*Math.cos(p),-Math.sin(p),Math.cos(a)*Math.cos(p)];return {e,t:e.map((v,i)=>v+f[i]*20),fov:57,off:0};};\n function target(){const c=camera(),v=norm(sub(c.t,c.e));let d=v[1]<-.003?Math.min(500,Math.max(2,-c.e[1]/v[1])):500;return {x:c.e[0]+v[0]*d,z:c.e[2]+v[2]*d,y:0};}\n function fire(){if(!ready()||performance.now()<readyAt)return;const end=target();readyAt=performance.now()+850;const q={x:car.x,z:car.z,y:2.05+(car.airY||0),end,t:performance.now(),duration:clamp(D(car,end)*5,380,2200),region:regionIndex};shots.push(q);if(shots.length>8)shots.shift();try{soundEvent('shot');}catch(_){}}\n function projectile(){if(model)return model;const b=new Mesh();b.ell(0,0,0,.13,.13,.25,[1,.65,.16],8,5);return model=b.upload();}\n const oldFX=drawFX;drawFX=function(){oldFX();if(roomAt||scene!=='play')return;const now=performance.now();for(const q of shots){const k=clamp((now-q.t)/q.duration,0,1),x=mix(q.x,q.end.x,k),z=mix(q.z,q.end.z,k),y=mix(q.y,q.end.y,k)+Math.sin(k*Math.PI)*Math.min(5,D(q,q.end)*.03)*(1-.35*k);draw(projectile(),x,y,z,Math.atan2(q.end.x-q.x,q.end.z-q.z));}};\n const oldTick=gamePolishFrame;gamePolishFrame=function(now,dt){oldTick(now,dt);if(epoch!==onlineEpoch||lastRegion!==regionIndex){epoch=onlineEpoch;lastRegion=regionIndex;shots=[];}if(previousCar!==car){previousCar=car;aimView=false;}const show=ready();controls.style.display=show?'grid':'none';reticle.style.display=show&&aimView?'block':'none';aimButton.textContent=aimView?'ZIELEN AUS':'ZIELEN';fireButton.disabled=now<readyAt;fireButton.textContent=now<readyAt?'LÄDT':'FEUER';if(show&&aimView)gameLookAt=now;for(const q of shots){if(now-q.t<q.duration)continue;const {x,z}=q.end;cc93Blast(x,z,1.1);if(onlineSession&&cc89Ready())cc89Pending.push({id:'g'+onlineSession.slot+'-'+(++cc89Serial),g:cc89Serial,claim:true,x,z});cc94BlastImpact({x,z},true);q.done=true;}shots=shots.filter(q=>!q.done);};\n document.addEventListener('keydown',e=>{if(e.code==='KeyF'&&!e.repeat&&ready()&&aimView&&!['INPUT','TEXTAREA'].includes(e.target?.tagName)){e.preventDefault();e.stopImmediatePropagation();fire();}},true);\n document.title='Coast City 36 · World Polish';\n})();\n\n(function(){\n const canvas=$('map'),bar=$('mapbar'),pts=new Map();let start=null,moved=false,queued=false,region=-1;\n function redraw(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;if(mapOpen){drawMap(canvas,false);meter.textContent=Math.round(cc33Map.zoom*100)+'%';}});}\n function coords(cx,cy){const r=canvas.getBoundingClientRect();return {x:(cx-r.left)*canvas.width/r.width,y:(cy-r.top)*canvas.height/r.height};}\n function factor(){return Math.min(canvas.width,canvas.height)/(regionIndex===0?3500:1000)*cc33Map.zoom;}\n function center(){return regionIndex===0?-800:-125;}\n function zoomAt(n,px=canvas.width/2,py=canvas.height/2){const k=factor(),wx=center()+cc33Map.x+(px-canvas.width/2)/k,wz=cc33Map.z-(py-canvas.height/2)/k;cc33Map.zoom=clamp(n,1,18);const nk=factor();cc33Map.x=wx-center()-(px-canvas.width/2)/nk;cc33Map.z=wz+(py-canvas.height/2)/nk;if(cc33Map.zoom===1){cc33Map.x=0;cc33Map.z=0;}redraw();}\n bar.style.cssText+=';position:relative;z-index:2;pointer-events:auto;flex-wrap:wrap;justify-content:center;touch-action:manipulation';canvas.style.cssText+=';flex:0 1 auto;min-height:0;max-height:calc(100% - 72px);object-fit:contain';const meter=document.createElement('span');meter.textContent='100%';bar.append(meter);function btn(label,fn){const b=document.createElement('button');b.type='button';b.textContent=label;b.style.minWidth='45px';let last=-Infinity;const run=e=>{e.preventDefault();e.stopImmediatePropagation();if(performance.now()-last<200)return;last=performance.now();fn();};b.addEventListener('pointerup',run,true);b.addEventListener('click',run,true);bar.insertBefore(b,bar.firstChild);}\n btn('Übersicht',()=>{cc33Map.zoom=1;cc33Map.x=cc33Map.z=0;redraw();});btn('−',()=>zoomAt(cc33Map.zoom/1.5));btn('+',()=>zoomAt(cc33Map.zoom*1.5));\n canvas.style.touchAction='none';canvas.style.pointerEvents='auto';canvas.onclick=null;$('bigmap').style.pointerEvents='auto';\n canvas.addEventListener('wheel',e=>{e.preventDefault();const p=coords(e.clientX,e.clientY);zoomAt(cc33Map.zoom*Math.exp(-e.deltaY*.002),p.x,p.y);},{passive:false});\n canvas.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();try{canvas.setPointerCapture(e.pointerId);}catch(_){}pts.set(e.pointerId,coords(e.clientX,e.clientY));if(pts.size===1){start=pts.get(e.pointerId);moved=false;}else moved=true;});\n canvas.addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;const before=[...pts.values()],old=pts.get(e.pointerId),p=coords(e.clientX,e.clientY);pts.set(e.pointerId,p);const after=[...pts.values()];if(after.length>=2){const d0=Math.hypot(before[0].x-before[1].x,before[0].y-before[1].y),d1=Math.hypot(after[0].x-after[1].x,after[0].y-after[1].y);if(d0>3)zoomAt(cc33Map.zoom*d1/d0,(after[0].x+after[1].x)/2,(after[0].y+after[1].y)/2);moved=true;}else{if(start&&Math.hypot(p.x-start.x,p.y-start.y)>5)moved=true;if(moved){const k=factor();cc33Map.x=clamp(cc33Map.x-(p.x-old.x)/k,-2800,2800);cc33Map.z=clamp(cc33Map.z+(p.y-old.y)/k,-2800,2800);redraw();}}});\n canvas.addEventListener('pointerup',e=>{const p=coords(e.clientX,e.clientY);pts.delete(e.pointerId);if(!moved&&pts.size===0){const k=factor();way={x:clamp(center()+cc33Map.x+(p.x-canvas.width/2)/k,regionIndex===0?-2350:-360,regionIndex===0?750:195),z:clamp(cc33Map.z-(p.y-canvas.height/2)/k,regionIndex===0?-1600:-360,regionIndex===0?1600:360)};routeKey='';updateRoute();redraw();}if(!pts.size)start=null;});\n canvas.addEventListener('pointercancel',()=>{pts.clear();start=null;moved=true;});\n let touchDist=0,touchCenter=null;canvas.addEventListener('touchstart',e=>{if(e.touches.length!==2)return;e.preventDefault();const a=coords(e.touches[0].clientX,e.touches[0].clientY),b=coords(e.touches[1].clientX,e.touches[1].clientY);touchDist=Math.hypot(a.x-b.x,a.y-b.y);touchCenter={x:(a.x+b.x)/2,y:(a.y+b.y)/2};},{passive:false});canvas.addEventListener('touchmove',e=>{if(e.touches.length!==2||!touchDist||pts.size>=2)return;e.preventDefault();const a=coords(e.touches[0].clientX,e.touches[0].clientY),b=coords(e.touches[1].clientX,e.touches[1].clientY),d=Math.hypot(a.x-b.x,a.y-b.y);zoomAt(cc33Map.zoom*d/touchDist,(a.x+b.x)/2,(a.y+b.y)/2);touchDist=d;},{passive:false});canvas.addEventListener('touchend',()=>{touchDist=0;});const prev=openMap;openMap=function(){if(region!==regionIndex){region=regionIndex;cc33Map.zoom=1;cc33Map.x=cc33Map.z=0;}return prev();};$('mini').onclick=openMap;\n document.title='Coast City 36 · World Polish';\n})();\n"
HTML=HTML.replace(_geo_anchor,_cc30_js.encode('utf-8')+b'\n'+_geo_anchor,1)
# 32: distributed functional retail districts.
_store_old="const forecourt=(()=>{let a=shops.find(o=>o.type==='airport');".encode('utf-8')
_store_new="if(region===0){const outer=nodes.filter(n=>(n.x<-480||Math.abs(n.z)>650||n.x>350)&&Math.abs(n.z)<1490&&n.x>-2260&&n.x<720);const centres=[];for(const n of outer){if(centres.some(v=>D(v,n)<205))continue;centres.push(n);}const types=['market','cafe','garage','diner'];const names=['MARKET','CAFÉ','GARAGE','DINER'];for(let i=0;i<centres.length;i++){const n=centres[i],label=n.x<-850?'WEST':n.z<0?'NORTH':'SOUTH';for(let j=0;j<(n.x<-450?3:2);j++){let best=null,score=Infinity;const type=types[(i+j)%types.length];for(let dx=-90;dx<=90;dx+=6)for(let dz=-90;dz<=90;dz+=6){const x=n.x+dx,z=n.z+dz;if(!cc34Land(x,z)||Math.abs(x+1370)<100&&Math.abs(z-30)<190||x>-530&&x<-355&&z>-90&&z<145||x<-2260||x>720||Math.abs(z)>1510||roadDist(x,z)<11||roadDist(x,z)>29||roadDist(x,z+7.4)<.8||shops.some(v=>D(v,{x,z})<26))continue;const d=Math.hypot(dx,dz)+Math.abs(roadDist(x,z+7.4)-3)*1.5;if(d<score){score=d;best={x,z};}}if(best)shops.push({name:label+' '+names[(i+j)%types.length]+' '+(i+1),type,...best,w:13,d:12});}}}\nif(region===0){\n const originals=shops.filter(v=>!['airport','home'].includes(v.type)).slice(),centres=nodes.filter(n=>(n.x<-480||Math.abs(n.z)>650||n.x>350)&&Math.abs(n.z)<1490&&n.x>-2260&&n.x<720),used=new Map();\n for(let i=0;i<originals.length;i++){const source=originals[i],offset=(i*17+5)%centres.length;let best=null;\n  for(let t=0;t<centres.length&&!best;t++){const n=centres[(offset+t)%centres.length];if((used.get(n.i)||0)>=3)continue;\n   for(let r=18;r<=102&&!best;r+=6)for(let k=0;k<16;k++){const a=k*Math.PI/8,x=n.x+Math.cos(a)*r,z=n.z+Math.sin(a)*r,sz=source.type==='park'?22:13;if(!cc34Land(x,z)||x<-2200||x>720||Math.abs(z)>1500||Math.abs(x+1370)<100&&Math.abs(z-30)<190||roadDist(x,z)<sz/2+5||roadDist(x,z)>38||roadDist(x,z+sz/2+1.4)<.8||shops.some(v=>D(v,{x,z})<Math.max(28,(v.w||13)+sz)))continue;best={x,z,w:sz,d:source.type==='park'?22:12};break;}\n   if(best)used.set(n.i,(used.get(n.i)||0)+1);\n  }\n  if(best)shops.push({...best,type:source.type,name:(best.x<-850?'WEST':best.z<0?'NORTH':'SOUTH')+' '+source.type.toUpperCase()+' '+(i+1),cc33Branch:true});\n }\n shops.push({name:'WEST COUNTY AIRPORT',type:'airport',x:-1440,z:30,w:27,d:16,cc33Airport:true});\n}\nconst forecourt=(()=>{let a=shops.find(o=>o.type==='airport');".encode('utf-8')
if HTML.count(_store_old)!=1:raise RuntimeError('32 shops anchor mismatch')
HTML=HTML.replace(_store_old,_store_new,1)
# 33: consistent zoom transforms and map markers.
for _m33a,_m33b,_m33n in [
    ("Math.min(W,H)/MAPSPAN", "Math.min(W,H)/(regionIndex===0?3500:1000)*cc33Map.zoom", 2),
    ("W/2+(x-MAPCENTER)*k,H/2-z*k", "W/2+(x-(regionIndex===0?-800:-125)-cc33Map.x)*k,H/2-(z-cc33Map.z)*k", 1),
    ("W/2+(q.x-MAPCENTER)*k,H/2-q.z*k", "W/2+(q.x-(regionIndex===0?-800:-125)-cc33Map.x)*k,H/2-(q.z-cc33Map.z)*k", 1),
    ("if(!mini){let q=project(s.x,s.z);ctx.fillStyle='white';", "if(!mini&&cc33Map.zoom>=4){let q=project(s.x,s.z);ctx.fillStyle='white';", 1),
    ("for(let s of shops){point(s.door,s===home?'#ffcf78':'#68e0ce',mini?3:6);", "for(let s of shops){if(mini&&D(s,p)>150)continue;point(s.door,s.type==='airport'?'#ffc76e':s===home?'#ffcf78':'#68e0ce',mini?3:cc33Map.zoom<2?2.5:5);if(!mini&&s.type==='airport'){let q=project(s.x,s.z);ctx.fillStyle='#ffdfab';ctx.font='bold 11px Arial';ctx.fillText('✈ '+s.name,q[0]+5,q[1]-7);}", 1),
    ("if(!active()||roomAt!==airportShop||wanted)return;", "if(!active()||roomAt?.type!=='airport'||wanted)return;", 1),
    ("for(let o of [...extraBuildings,...shops]){if(mini&&D(o,p)>125)continue;", "for(let o of [...extraBuildings,...shops,...(mini||cc33Map.zoom>2?blocks.filter(b=>b.cc33House):[])]){if(mini&&D(o,p)>125)continue;", 1),
]:
    _m33a,_m33b=_m33a.encode('utf-8'),_m33b.encode('utf-8')
    if HTML.count(_m33a)!=_m33n:raise RuntimeError('33 map patch mismatch: '+repr(_m33a[:100]))
    HTML=HTML.replace(_m33a,_m33b,_m33n)
# 22: preserve multiplayer motion at the in-game hypercar maximum.
HTML=HTML.replace(b"Math.abs(d.v)<100",b"Math.abs(d.v)<190")
# 35: real-width arterial roads and decluttered map labels.
for _a35,_b35 in [
    ("function road(i,j,bend=0){", "function road(i,j,bend=0,width=11){"),
    ("let r={pts,w:11};roads.push(r);", "let r={pts,w:width};roads.push(r);"),
    ("strip(m,r.pts,15,.02", "strip(m,r.pts,r.w+4,.02"),
    ("side*5.7", "side*(r.w/2+.2)"),
    ("side*7.42", "side*(r.w/2+1.92)"),
    ("strip(m,r.pts,11,.04", "strip(m,r.pts,r.w,.04"),
    ("side*5.15", "side*(r.w/2-.35)"),
    ("function point(o,col,r){let q=project(o.x,o.z);ctx.fillStyle=col;", "const cc35Labels=[];function cc35Label(name,x,y){const w=ctx.measureText(name).width+8;if(x<0||y<12||x+w>W||y>H||cc35Labels.some(q=>x<q.x+q.w&&x+w>q.x&&Math.abs(y-q.y)<14))return;cc35Labels.push({x,y,w});ctx.fillText(name,x,y);}function point(o,col,r){let q=project(o.x,o.z);if(q[0]<-r||q[0]>W+r||q[1]<-r||q[1]>H+r)return;ctx.fillStyle=col;"),
    ("ctx.fillText(s.name,q[0]+7,q[1])", "cc35Label(s.name,q[0]+7,q[1])"),
    ("if(!mini&&s.landmark){", "if(!mini&&s.landmark&&cc33Map.zoom>=3){"),
    ("ctx.fillText(s.name,q[0]+5,q[1]-5);", "cc35Label(s.name,q[0]+5,q[1]-5);"),
    ("ctx.fillText('✈ '+s.name,q[0]+5,q[1]-7);", "cc35Label('✈ '+s.name,q[0]+5,q[1]-7);"),
    ("zone(154,-370,195,-105,'#c7ac75');", "if(regionIndex!==0)zone(154,-370,195,-105,'#c7ac75');"),
]:
    _a35,_b35=_a35.encode('utf-8'),_b35.encode('utf-8')
    if HTML.count(_a35)!=1:raise RuntimeError('35 map patch mismatch: '+repr(_a35[:100]))
    HTML=HTML.replace(_a35,_b35,1)
# 36: scalable world collision, map viewport culling, wider road details and readable navigation.
for _a36,_b36 in [
    ("function nearestNode(p){", "function cc36Nearby(list,x,z,r=1){const cell=32;let cache=cc36Nearby.cache||(cc36Nearby.cache=new WeakMap()),idx=cache.get(list);if(!idx||idx.n!==list.length){idx={n:list.length,g:new Map()};for(const o of list){if(!Number.isFinite(o.x)||!Number.isFinite(o.z))continue;const d=Math.hypot(o.w||0,o.d||0)*.5;for(let i=Math.floor((o.x-d)/cell);i<=Math.floor((o.x+d)/cell);i++)for(let j=Math.floor((o.z-d)/cell);j<=Math.floor((o.z+d)/cell);j++){const key=i+','+j;if(!idx.g.has(key))idx.g.set(key,[]);idx.g.get(key).push(o);}}cache.set(list,idx);}const found=new Set();for(let i=Math.floor((x-r)/cell);i<=Math.floor((x+r)/cell);i++)for(let j=Math.floor((z-r)/cell);j<=Math.floor((z+r)/cell);j++)for(const o of idx.g.get(i+','+j)||[])found.add(o);return Array.from(found);}\nfunction nearestNode(p){"),
    ("wall=blocks.find(o=>(o.h??1)>.18&&cc101Blocks(c,test,o,impact))", "wall=cc36Nearby(blocks,x,z,Math.hypot(c.w,c.d)/2+1).find(o=>(o.h??1)>.18&&cc101Blocks(c,test,o,impact))"),
    ("cc93Land(x,z)&&!blocks.some(o=>boxHit(x,z,.3,o))", "cc93Land(x,z)&&!cc36Nearby(blocks,x,z,.5).some(o=>boxHit(x,z,.3,o))"),
    ("blocks.some(o=>y<o.h&&boxHit(x,z,.15,o))", "cc36Nearby(blocks,x,z,.3).some(o=>y<o.h&&boxHit(x,z,.15,o))"),
    ("function line(pts,col,width){ctx.beginPath();pts.forEach", "function line(pts,col,width){if(!pts.length)return;const rect=cc36Bounds(pts),corners=[[rect[0],rect[1]],[rect[0],rect[3]],[rect[2],rect[1]],[rect[2],rect[3]]].map(q=>project(...q));if(corners.every(q=>q[0]<-width)||corners.every(q=>q[0]>W+width)||corners.every(q=>q[1]<-width)||corners.every(q=>q[1]>H+width))return;ctx.beginPath();pts.forEach"),
    ("function drawMap(c,mini){", "function cc36Bounds(pts){const cache=cc36Bounds.cache||(cc36Bounds.cache=new WeakMap());let b=cache.get(pts);if(b)return b;let x=Infinity,z=Infinity,X=-Infinity,Z=-Infinity;for(const p of pts){x=Math.min(x,p.x);z=Math.min(z,p.z);X=Math.max(X,p.x);Z=Math.max(Z,p.z);}b=[x,z,X,Z];cache.set(pts,b);return b;}\nfunction drawMap(c,mini){"),
    ("function zone(x1,z1,x2,z2,col){ctx.beginPath();", "function zone(x1,z1,x2,z2,col){const pp=[[x1,z1],[x2,z1],[x2,z2],[x1,z2]].map(q=>project(...q));if(pp.every(q=>q[0]<0)||pp.every(q=>q[0]>W)||pp.every(q=>q[1]<0)||pp.every(q=>q[1]>H))return;ctx.beginPath();"),
    ("for(let r of roads)line(r.pts,'#333b40',(r.w+3)*k);for(let r of roads)line(r.pts,'#b8c0c3',r.w*k);", "for(let r of roads)line(r.pts,'#35424a',Math.max(.7,(r.w+3)*k));for(let r of roads)line(r.pts,r.w>=20?'#f4d79a':'#c3d0d1',Math.max(r.w>=20?1.1:.55,r.w*k));"),
    ("s.type==='airport'?'#ffc76e':s===home?'#ffcf78':'#68e0ce'", "s.type==='airport'?'#ffc76e':s===home?'#ffcf78':s.type==='garage'?'#82b9ff':s.type==='cafe'||s.type==='diner'?'#f1a9cf':s.type==='market'?'#75e0bd':'#a3d8e6'"),
    ("if(i>1&&i<r.pts.length-1)strip(m,[a,{x:mix(a.x,b.x,.48),z:mix(a.z,b.z,.48)}],.13,.05,[.92,.83,.62])", "if(i>1&&i<r.pts.length-1){const dash=[a,{x:mix(a.x,b.x,.48),z:mix(a.z,b.z,.48)}];strip(m,dash,.13,.05,[.92,.83,.62]);if(r.w>=20)for(const off of [-r.w*.25,r.w*.25])strip(m,dash,.14,.052,[.83,.85,.82],off);}"),
    ("for(let n of nodes)m.disk(n.x,n.z,.06,6.1,[.21,.225,.24],32);", "for(let n of nodes){let w=11;for(const e of n.links)w=Math.max(w,e.ccWidth||11);m.disk(n.x,n.z,.06,w*.55,[.21,.225,.24],32);}"),
    ("L:len[len.length-1],id:edges.length", "L:len[len.length-1],ccWidth:width,id:edges.length"),
    ("let q=sample(e,e.L-6.5),a=q.a", "let q=sample(e,Math.max(0,e.L-Math.max(6.5,(e.ccWidth||11)*.55))),a=q.a"),
    ("render();if(soundEnabled&&now-soundRetryFrame>85)", "if(!mapOpen||!window.cc36LastRender||now-window.cc36LastRender>180){render();window.cc36LastRender=now;}if(soundEnabled&&now-soundRetryFrame>85)"),
    ("const meter=document.createElement('span');meter.textContent='100%';bar.append(meter);", "const meter=document.createElement('span');meter.textContent='100%';bar.append(meter);const legend=document.createElement('div');legend.style.cssText='font-size:11px;color:#d9e8ef;text-align:center;line-height:1.35;pointer-events:none';legend.textContent='Gelb: Hauptstraße / Flughafen · Blau: Garage · Rosa: Café · Grün: Markt · Lila: GPS';bar.after(legend);"),
    ("routeKey='';updateRoute();redraw();}if(!pts.size)start=null;", "if(regionIndex===0&&!cc34Land(way.x,way.z)){const n=nearestNode(way);way={x:n.x,z:n.z};}routeKey='';updateRoute();redraw();}if(!pts.size)start=null;"),
]:
    _a36,_b36=_a36.encode('utf-8'),_b36.encode('utf-8')
    if HTML.count(_a36)!=1:raise RuntimeError('36 polish patch mismatch: '+repr(_a36[:100]))
    HTML=HTML.replace(_a36,_b36,1)
# 37: natural density gradient, suburbs, adaptive graphics and visibility optimization.
for _a37,_b37,_n37 in [
    ("function cc30Country(region,chunks,blocks,roadDist){", "function cc37Hash(x,z,n=0){const v=Math.sin(x*.127+z*.213+n*37.19)*43758.5453;return v-Math.floor(v);}\nfunction cc37Density(x,z){const d=Math.hypot((x+65)*.78,z*.84);const t=clamp((d-220)/1350,0,1);const fade=1-t*t*(3-2*t);const ripple=.85+.15*Math.sin(x*.005+Math.sin(z*.004)*2)*Math.cos(z*.004);const beach=x>390?Math.max(.23,1-Math.abs(z-80)/1750):0;return clamp(Math.max(.035+fade*.91*ripple,beach*.43),.035,.96);}\nfunction cc37Suburbs(region,chunks,blocks,roadDist){if(region!==0)return;\n for(let X=-2250;X<740;X+=70)for(let Z=-1510;Z<1510;Z+=70){const b=new Mesh();\n  for(let j=0;j<7;j++){const u=cc37Hash(X,Z,j*4),v=cc37Hash(X,Z,j*4+1),x=X+(u-.5)*66,z=Z+(v-.5)*66;\n   if(x>-330&&x<145&&Math.abs(z)<325)continue;\n   if(!cc34Land(x,z)||x>175&&x<390||x>-535&&x<-350&&z>-165&&z<225||Math.abs(x+1370)<100&&Math.abs(z-30)<195||Math.abs(x-210)<90&&Math.abs(z)<160)continue;\n   const den=cc37Density(x,z),rd=roadDist(x,z),chance=den*(rd<28?1:rd<58?.72:.24);\n   if(cc37Hash(X,Z,j*4+2)>chance||rd<11||blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+8&&Math.abs(z-o.z)<(o.d||0)/2+8))continue;\n   const w=7+u*5,d=8+v*5,h=2.8+Math.floor(den*3)*1.3,roof=.8+v*.65,c=[.64+u*.16,.59+u*.15,.50+v*.16];\n   if(cc46StuntReserve(x,z,Math.hypot(w,d)+12))continue;b.floor(x-w*.75,z-d*.75,x+w*.75,z+d*.75,.013,[.31,.45,.26],1);\n   b.box(x,0,z,w,h,d,c,33.5);b.box(x,h,z,w+.45,.18,d+.45,[.39,.30,.25]);\n   b.quad([x-w/2,h+.18,z-d/2],[x-w/2,h+.18,z+d/2],[x,h+roof,z+d/2],[x,h+roof,z-d/2],[.39,.26,.20]);\n   b.quad([x,h+roof,z-d/2],[x,h+roof,z+d/2],[x+w/2,h+.18,z+d/2],[x+w/2,h+.18,z-d/2],[.46,.32,.24]);\n   b.tri([x-w/2,h+.18,z-d/2],[x+w/2,h+.18,z-d/2],[x,h+roof,z-d/2],c);\n   b.tri([x+w/2,h+.18,z+d/2],[x-w/2,h+.18,z+d/2],[x,h+roof,z+d/2],c);\n   for(const off of [-2,2])b.box(x+off,1.05,z+d/2+.035,1.1,1.1,.07,[.22,.37,.45],4.2);\n   b.box(x,0,z+d/2+.04,.85,2.1,.09,[.35,.27,.20]);blocks.push({x,z,w,d,h:h+roof,cc33House:true,cc37Suburb:true});\n  }\n  if(b.v.length)chunks.push({x:X,z:Z,m:b.upload(),cc37Suburb:true});\n }\n}\nfunction cc37DrawDistance(){return fps<23?95:fps<34?135:185;}\nfunction cc37Visible(o,c,r){const dx=o.x-c.e[0],dz=o.z-c.e[2],d2=dx*dx+dz*dz;if(d2>r*r)return false;if(d2<75*75)return true;const fx=c.t[0]-c.e[0],fz=c.t[2]-c.e[2],len=Math.hypot(fx,fz);return len<.01||(dx*fx+dz*fz)/len>-.28*Math.sqrt(d2)-25;}\n\nfunction cc30Country(region,chunks,blocks,roadDist){", 1),
    ("cc93County(region,chunks,blocks,roadDist);cc30Country(region,chunks,blocks,roadDist);", "cc93County(region,chunks,blocks,roadDist);cc37Suburbs(region,chunks,blocks,roadDist);cc30Country(region,chunks,blocks,roadDist);", 1),
    ("if(desert(X,Z)||forest(X,Z)&&i%5!==0||coast(X,Z)", "if((region===0&&cc37Hash(X,Z,17)>cc37Density(X,Z))||desert(X,Z)||forest(X,Z)&&i%5!==0||coast(X,Z)", 1),
    ("Math.hypot(X,Z)<115?rnd(15,48):rnd(4,8)", "rnd(3+cc37Density(X,Z)*2,7+Math.pow(Math.max(0,1-Math.hypot(X+25,Z)/205),2)*43)", 1),
    ("else if(n===3&&roadDist(X,Z)>15&&roadDist(X,Z)<55)", "else if(n===3&&cc37Hash(X,Z,29)<cc37Density(X,Z)*.72&&roadDist(X,Z)>15&&roadDist(X,Z)<55)", 1),
    ("if(!cc34Land(x,z)||x>175&&x<390||Math.abs(x+1370)<100&&Math.abs(z-30)<190||roadDist(x,z)<11||roadDist(x,z)>65", "if(cc37Hash(x,z,41)>cc37Density(x,z)*.68||!cc34Land(x,z)||x>175&&x<390||Math.abs(x+1370)<100&&Math.abs(z-30)<190||roadDist(x,z)<11||roadDist(x,z)>65", 1),
    ("let cap=quality===2?2600:1450;let dpr=quality===2?Math.min(2,window.devicePixelRatio||1):1;", "let cap=quality===2?1800:1250;let dpr=quality===2?Math.min(1.45,window.devicePixelRatio||1):1;", 1),
    ("if(ft>2){fps=frames/ft;if(!quality||quality===2)scale=clamp(scale+(fps<25?-.055:fps>48?.025:0),quality===2?.66:.45,1);frames=ft=0}", "if(ft>1){fps=frames/ft;if(!mapOpen&&(!quality||quality===2))scale=clamp(scale+(fps<18?-.16:fps<29?-.09:fps>52?.035:0),.43,1);frames=ft=0}", 1),
    ("quality===1||!shadowGPU||(!quality&&fps<23)", "quality===1||!shadowGPU||fps<34||scale<.64", 1),
    ("now-shadowStamp>(fps<28?145:83)||D(p,shadowCenter)>2.0", "now-shadowStamp>(fps<45?230:115)||D(p,shadowCenter)>4.5", 1),
    ("for(let o of detailChunks)if(Math.hypot(o.x-c.e[0],o.z-c.e[2])<58)draw(o.m);", "for(let o of detailChunks)if(fps>30&&cc37Visible(o,c,fps>48?58:34))draw(o.m);", 1),
    ("for(let o of chunks)if(o.farScenery||o.allEntries||Math.hypot(o.x-c.e[0],o.z-c.e[2])<(o.skyline?320:185))draw(o.m);", "for(let o of chunks)if(o.farScenery||o.allEntries||cc37Visible(o,c,o.skyline?Math.max(180,cc37DrawDistance()+100):cc37DrawDistance()+(o.cc37Suburb?40:0)))draw(o.m);", 1),
    ("gl.uniform1f(U.fogFar,scene==='flight'?1450:350);", "gl.uniform1f(U.fogFar,scene==='flight'?1450:Math.min(350,cc37DrawDistance()+125));", 1),
    ("for(let o of cars)if(D(o,p)<130||scene==='cut')drawCarDamage(o);", "for(let o of cars)if(D(o,p)<(fps<27?82:130)||scene==='cut')drawCarDamage(o);", 1),
    ("for(let o of people)if(D(o,p)<65)human(o,o.phase,o.kind,fallTilt(o));", "for(let o of people)if(D(o,p)<(fps<27?38:65))human(o,o.phase,o.kind,fallTilt(o));", 1),
    ("if(!mapOpen||!window.cc36LastRender||now-window.cc36LastRender>180){render();window.cc36LastRender=now;}", "if(!mapOpen){render();window.cc36LastRender=now;}", 1),
    ("if(mini&&D(o,p)>125)continue;zone(o.x-o.w/2", "if(mini&&D(o,p)>125)continue;if(!mini&&o.cc33House&&cc33Map.zoom<2.8)continue;zone(o.x-o.w/2", 1),
    ("cc33Map.zoom>=4", "cc33Map.zoom>=3.5", 1),
    ("Coast City 36 · World Polish", "Coast City 37 · Living World", 2),
]:
    _a37,_b37=_a37.encode('utf-8'),_b37.encode('utf-8')
    if HTML.count(_a37)!=_n37:raise RuntimeError('37 polish patch mismatch: '+repr(_a37[:100]))
    HTML=HTML.replace(_a37,_b37,_n37)
# 38: trim navigational route by travelled 10 metre segments.
for _a38,_b38,_n38 in [
    ("let route=[],routeKey='';function updateRoute(){if(race){route=[];routeKey='';return}let t=way||target();if(!t){route=[];routeKey='';return}let a=nearestNode(roomAt?roomAt.door:actor()),b=nearestNode(t),key=a.i+','+b.i;if(key!==routeKey){routeKey=key;route=path(a,b)}}", "let route=[],routeKey='',cc38Nav=null;\nfunction cc38Lengths(pts){const len=[0];for(let i=1;i<pts.length;i++)len.push(len[i-1]+D(pts[i-1],pts[i]));return len;}\nfunction cc38At(pts,len,s){s=clamp(s,0,len[len.length-1]);for(let i=1;i<len.length;i++){if(len[i]<s)continue;const a=pts[i-1],b=pts[i],t=(s-len[i-1])/(len[i]-len[i-1]||1);return {x:a.x+(b.x-a.x)*t,z:a.z+(b.z-a.z)*t};}return {...pts[pts.length-1]};}\nfunction cc38Slice(pts,len,a,b){if(a>b)return cc38Slice(pts,len,b,a).reverse();const out=[cc38At(pts,len,a)];for(let i=1;i<len.length-1;i++)if(len[i]>a&&len[i]<b)out.push(pts[i]);if(b>a)out.push(cc38At(pts,len,b));return out;}\nfunction cc38Project(pts,len,p,min=0,max=Infinity){let best=null;for(let i=1;i<pts.length;i++){if(len[i]<min||len[i-1]>max)continue;const a=pts[i-1],b=pts[i],dx=b.x-a.x,dz=b.z-a.z,L=len[i]-len[i-1];if(L<.0001)continue;const u=clamp(((p.x-a.x)*dx+(p.z-a.z)*dz)/(L*L),Math.max(0,(min-len[i-1])/L),Math.min(1,(max-len[i-1])/L));const q={x:a.x+dx*u,z:a.z+dz*u},d=D(p,q),s=len[i-1]+L*u;if(!best||d<best.d)best={s,d,q};}return best;}\nfunction cc38Snap(p){let best=null;for(const e of edges){if(e.u.i>e.v.i)continue;const q=cc38Project(e.p,e.len,p);if(q&&(!best||q.d<best.d))best={...q,e};}return best;}\nfunction cc38Plan(p,t){const a=cc38Snap(p),b=cc38Snap(t);let best=null;const consider=(pts)=>{const all=[{x:p.x,z:p.z},...pts,{x:t.x,z:t.z}],len=cc38Lengths(all),L=len[len.length-1];if(!best||L<best.L)best={pts:all,len,L};};\n if(a&&b){if(a.e===b.e)consider(cc38Slice(a.e.p,a.e.len,a.s,b.s));\n for(const [u,us] of [[a.e.u,0],[a.e.v,a.e.L]])for(const [v,vs] of [[b.e.u,0],[b.e.v,b.e.L]]){const mid=path(u,v);if(u!==v&&!mid.length)continue;consider([...cc38Slice(a.e.p,a.e.len,a.s,us),...mid.flatMap(e=>e.p),...cc38Slice(b.e.p,b.e.len,vs,b.s)]);}}\n if(!best)consider([]);return {...best,region:regionIndex,target:{x:t.x,z:t.z},progress:0,shown:-1,last:{x:p.x,z:p.z}};}\nfunction updateRoute(){const t=way||target();if(race||!t){route=[];routeKey='';cc38Nav=null;return;}const p=roomAt?roomAt.door:actor();if(!routeKey||!cc38Nav||cc38Nav.region!==regionIndex||D(t,cc38Nav.target)>10)cc38Nav=cc38Plan(p,t);\n let n=cc38Nav,travel=D(p,n.last),q=cc38Project(n.pts,n.len,p,Math.max(0,n.progress-15),Math.min(n.L,n.progress+Math.max(100,travel*3+30)));\n if(!q||q.d>35||travel>120||(q.s<n.progress-12&&travel>2)){cc38Nav=n=cc38Plan(p,t);q=cc38Project(n.pts,n.len,p,0,Math.min(n.L,100));}\n if(q)n.progress=Math.max(n.progress,q.s);n.last={x:p.x,z:p.z};const step=Math.min(n.L,Math.floor((n.progress+1e-6)/10)*10);if(step!==n.shown){n.shown=step;route=[{p:cc38Slice(n.pts,n.len,step,n.L)}];}routeKey='cc38';}\n", 1),
    ("let dest=way||target();if(dest)line([nearestNode(dest),dest],'#c38bff',mini?2:4);", "let dest=way||target();", 1),
    ("Coast City 37 · Living World", "Coast City 38 · Smart GPS", 2),
]:
    _a38,_b38=_a38.encode('utf-8'),_b38.encode('utf-8')
    if HTML.count(_a38)!=_n38:raise RuntimeError('38 GPS patch mismatch: '+repr(_a38[:100]))
    HTML=HTML.replace(_a38,_b38,_n38)
# 39: city display name; retain game name, region code and network compatibility.
for _a39,_b39 in [
    ("{name:'Coast City',code:'COA',distance:1250}", "{name:'San Velora',code:'COA',distance:1250}"),
    ("COAST CITY – STADTKARTE", "SAN VELORA – STADTKARTE"),
    ("COAST CITY • FREIES SPIEL", "SAN VELORA • FREIES SPIEL"),
    ("COAST AIRPORT", "SAN VELORA AIRPORT"),
    ("Willkommen in Coast City", "Willkommen in San Velora"),
    ("Ein neuer Tag in Coast City.", "Ein neuer Tag in San Velora."),
    ("COAST CITY • 07:30", "SAN VELORA • 07:30"),
    ("const expRegions=['Coast City'", "const expRegions=['San Velora'"),
    ("['COAST CITY','CORAL ISLAND','PALM BAY','SKYPORT']", "['SAN VELORA','CORAL ISLAND','PALM BAY','SKYPORT']"),
    ("22.0 · COAST CITY — UNLIMITED", "SAN VELORA · OPEN WORLD"),
    ("Coast City 38 · Smart GPS", "Coast City 39 · San Velora"),
]:
    HTML=HTML.replace(_a39.encode('utf-8'),_b39.encode('utf-8'))
# 40: increase traffic and roadside parked cars within the existing multiplayer cap.
for _a40,_b40,_n40 in [
    ("const TRAFFIC_MAX=105, TRAFFIC_NEAR=20;\nlet trafficRefresh=0;\nfunction trafficSpawn(center, minDist, maxDist, reuse=null){\n  for(let tries=0;tries<90;tries++){\n    let e=edges[Math.floor(rnd(0,edges.length))];if(e.L<26)continue;\n    let s=rnd(11,e.L-11),q=sample(e,s),d=D(q,center);\n    if(d<minDist||d>maxDist)continue;\n    let c=reuse||makeCar(q.x,q.z,q.a);\n    if(!clearCar(c,q.x,q.z,q.a)||cars.some(o=>o!==c&&D(o,q)<8))continue;\n    placeTraffic(c,e,s);c.v=rnd(4,8);if(!reuse)cars.push(c);return true;\n  }return false;\n}\nfunction populateTraffic(center){\n  trafficRefresh=0;\n  for(let i=0;i<TRAFFIC_NEAR;i++)trafficSpawn(center,12,100);\n  for(let i=0;i<TRAFFIC_MAX-TRAFFIC_NEAR;i++)trafficSpawn(center,0,1200);\n}\nfunction refreshTraffic(dt){\n  trafficRefresh+=dt;if(trafficRefresh<2.5)return;trafficRefresh=0;\n  let p=roomAt?roomAt.door:actor();\n  let near=cars.filter(c=>c.mode==='traffic'&&D(c,p)<110).length;\n  if(near>=TRAFFIC_NEAR)return;\n  let far=cars.filter(c=>c.mode==='traffic'&&!c.crossing&&!c.lock&&D(c,p)>180).sort((a,b)=>D(b,p)-D(a,p));\n  for(let i=0;i<Math.min(3,TRAFFIC_NEAR-near);i++){\n    let c=far.pop();if(c)trafficSpawn(p,75,105,c);else if(cars.length<TRAFFIC_MAX+1)trafficSpawn(p,75,105);\n  }\n}\n", "const TRAFFIC_MAX=124, TRAFFIC_NEAR=38, CC40_PARK_MAX=24, CC40_WORLD_MAX=150;\nlet trafficRefresh=0;\nfunction cc40LocalEdges(center,maxDist){const cache=cc40LocalEdges.cache;if(!cache||cache.edges!==edges||cache.length!==edges.length)cc40LocalEdges.cache={edges,length:edges.length,rows:new Map()};const rows=cc40LocalEdges.cache.rows,key=center.x+','+center.z+','+maxDist;if(rows.has(key))return rows.get(key);const result=edges.filter(e=>e.L>=28&&e.p.some(q=>D(q,center)<=maxDist+70));if(rows.size>=12)rows.delete(rows.keys().next().value);rows.set(key,result);return result;}\nfunction trafficSpawn(center,minDist,maxDist,reuse=null){\n const local=cc40LocalEdges(center,maxDist);if(!local.length)return false;\n for(let tries=0;tries<70;tries++){let e=local[Math.floor(rnd(0,local.length))];if(e.L<28)continue;\n let s=rnd(11,e.L-11),q=sample(e,s),d=D(q,center);if(d<minDist||d>maxDist)continue;\n let c=reuse||makeCar(q.x,q.z,q.a);if(!clearCar(c,q.x,q.z,q.a)||cars.some(o=>o!==c&&D(o,q)<8))continue;\n placeTraffic(c,e,s);c.v=rnd(4,8);if(!reuse)cars.push(c);return true;}return false;\n}\nfunction cc40ParkSpawn(center,minDist,maxDist){if(cars.length>=CC40_WORLD_MAX)return false;\n const local=cc40LocalEdges(center,maxDist);if(!local.length)return false;\n for(let i=0;i<65;i++){const e=local[Math.floor(rnd(0,local.length))];if(e.L<45)continue;const s=rnd(18,e.L-18),q=sample(e,s,9.3),d=D(q,center);if(d<minDist||d>maxDist)continue;\n const c=makeCar(q.x,q.z,q.a);if(!clearCar(c,q.x,q.z,q.a)||cars.some(o=>D(o,q)<7)||people.some(o=>D(o,q)<2.5))continue;\n c.cc40Parked=true;cars.push(c);return true;}return false;\n}\nfunction populateTraffic(center){trafficRefresh=0;\n for(let i=0;i<30;i++)trafficSpawn(center,14,140);\n for(let i=0;i<TRAFFIC_MAX-TRAFFIC_NEAR;i++)trafficSpawn(center,120,2400);\n for(let i=0;i<CC40_PARK_MAX;i++)cc40ParkSpawn(center,i<9?12:110,i<9?150:2300);\n}\nfunction refreshTraffic(dt){trafficRefresh+=dt;if(trafficRefresh<2.1)return;trafficRefresh=0;\n const p=roomAt?roomAt.door:actor(),want=TRAFFIC_NEAR,near=cars.filter(c=>c.mode==='traffic'&&D(c,p)<145).length;\n if(near<want){const far=cars.filter(c=>c.mode==='traffic'&&!c.crossing&&!c.lock&&D(c,p)>240).sort((a,b)=>D(a,p)-D(b,p));\n for(let i=0;i<Math.min(4,want-near);i++){const c=far.pop();if(c)trafficSpawn(p,85,140,c);else if(cars.length<CC40_WORLD_MAX&&cars.filter(v=>v.mode==='traffic').length<TRAFFIC_MAX)trafficSpawn(p,85,140);}}\n const parked=cars.filter(c=>c.cc40Parked&&c.mode==='park');if(parked.length<CC40_PARK_MAX&&parked.filter(c=>D(c,p)<150).length<8)cc40ParkSpawn(p,35,145);\n}\n", 1),
    ("Coast City 39 · San Velora", "Coast City 40 · San Velora Traffic", 2),
]:
    _a40,_b40=_a40.encode('utf-8'),_b40.encode('utf-8')
    if HTML.count(_a40)!=_n40:raise RuntimeError('40 traffic patch mismatch: '+repr(_a40[:100]))
    HTML=HTML.replace(_a40,_b40,_n40)
# 41: four connected cities, extended mainland and larger navigation limits.
for _a41,_b41,_n41 in [
    ("function cc34Main(){return [[-2210,-1600],[-400,-1600],[195,-1480],[195,1500],[-320,1600],[-2210,1600],[-2350,1400],[-2350,-1400]];}", "function cc41Cities(){return [{name:'SIERRA VISTA',x:-3550,z:-1050,key:'sierra'},{name:'LOS PALMOS',x:-3550,z:1000,key:'palmos'},{name:'PORT SOLANA',x:-1150,z:1900,key:'solana'}];}\nfunction cc41Roads(nodes,addNode,road){const old=nodes.slice(),hubs=[];const nearest=(x,z)=>old.reduce((a,b)=>Math.hypot(a.x-x,a.z-z)<Math.hypot(b.x-x,b.z-z)?a:b);\n for(const [i,c] of cc41Cities().entries()){const grid=[],step=105;\n for(let j=0;j<5;j++){let row=[];for(let k=0;k<5;k++){const dx=(k-2)*step+(cc37Hash(i*100+k,j,3)-.5)*35,dz=(j-2)*step+(cc37Hash(i*100+j,k,7)-.5)*35;row.push(addNode(c.x+dx,c.z+dz));}grid.push(row);}\n for(let j=0;j<5;j++)for(let k=0;k<5;k++){const n=grid[j][k];if(k)road(grid[j][k-1],n,(cc37Hash(j,k,i)-.5)*34,j===2?23:11);if(j)road(grid[j-1][k],n,(cc37Hash(k,j,i+7)-.5)*34,k===2?23:11);if(k&&j&&(j+k+i)%4===0)road(grid[j-1][k-1],n,12,12);}\n const east=grid[2][4],west=grid[2][0],north=grid[0][2],south=grid[4][2];hubs.push({east,west,north,south});\n if(i<2){const p=addNode(-2800,c.z+(i?80:-80)),q=nearest(-2180,c.z);road(east,p,i?70:-65,27);road(p,q.i,30,26);}\n else{const p=addNode(-1150,1590),q=nearest(-1150,1400);road(north,p,15,24);road(p,q.i,12,24);}}\n const a=addNode(-3700,-230),b=addNode(-3400,250);road(hubs[0].south,a,60,26);road(a,b,-65,26);road(b,hubs[1].north,65,26);\n const c=addNode(-2920,1540),d=addNode(-2150,1850);road(hubs[1].east,c,80,24);road(c,d,-60,24);road(d,hubs[2].west,55,24);\n const w=addNode(-4200,0);road(hubs[0].west,w,-55,13);road(w,hubs[1].west,65,13);\n}\nfunction cc41Shops(shops,roadDist){for(const c of cc41Cities()){const types=['market','cafe','garage','diner'];for(let i=0;i<types.length;i++){let best=null,score=Infinity;const tx=c.x+(i%2?100:-100),tz=c.z+(i<2?-100:100);for(let dx=-75;dx<=75;dx+=5)for(let dz=-75;dz<=75;dz+=5){const x=tx+dx,z=tz+dz,r=roadDist(x,z);if(!cc34Land(x,z)||r<10||r>27||roadDist(x,z+7.4)<1||shops.some(o=>D(o,{x,z})<29))continue;const s=Math.hypot(dx,dz)+Math.abs(roadDist(x,z+7.4)-3);if(s<score){score=s;best={x,z};}}if(best)shops.push({...best,w:13,d:12,type:types[i],name:c.name+' '+types[i].toUpperCase()});}}}\nfunction cc50CityBuilding(m,x,z,w,d,h,col,style,seed){\n // All visible solid parts fit the registered AABB. No new ground obstacles.\n style=((style%3)+3)%3;\n const trim=col.map(v=>v*.72),stone=col.map(v=>Math.min(.93,v*1.12)),metal=[.31,.34,.36];\n const roofH=style===0?Math.min(1.05,h*.23):style===1?.55:.72;\n const bodyH=h-roofH,skin=style===0?33.3:style===1?33.5:33.7;\n m.box(x,0,z,w-.32,bodyH,d-.32,col,skin);\n // Distinct roof silhouettes, all contained in the registered building envelope.\n if(style===0){\n  const A=[x-w/2,bodyH,z-d/2],B=[x+w/2,bodyH,z-d/2],C=[x+w/2,bodyH,z+d/2],E=[x-w/2,bodyH,z+d/2];\n  const R=[x,h,z-d/2],S=[x,h,z+d/2],tile=[.40,.23,.16];\n  // IV: terracotta roof courses, with outward normals and no envelope expansion.\n  const courses=Math.max(4,Math.min(18,Math.ceil(d/.65)));\n  for(let k=0;k<courses;k++){\n   const z0=z-d/2+d*k/courses,z1=z-d/2+d*(k+1)/courses;\n   const shade=.91+.12*((k*7+Math.floor(seed*11))%11)/10;\n   const c=tile.map(v=>v*shade);\n   m.quad([x-w/2,bodyH,z0],[x-w/2,bodyH,z1],[x,h,z1],[x,h,z0],c,0);\n   m.quad([x+w/2,bodyH,z1],[x+w/2,bodyH,z0],[x,h,z0],[x,h,z1],c,0);\n  }\n  m.tri(A,R,B,stone,33.5);m.tri(E,C,S,stone,33.5);\n }else{\n  m.box(x,bodyH,z,w,.12,d,trim,33.5);\n  for(const side of [-1,1]){\n   m.box(x,bodyH+.12,z+side*(d/2-.10),w,roofH-.12,.20,stone,33.5);\n   m.box(x+side*(w/2-.10),bodyH+.12,z,.20,roofH-.12,d-.40,stone,33.5);\n  }\n  if(style===1){m.box(x-w*.22,bodyH+.12,z-d*.18,w*.20,.28,d*.16,metal,33.7);}\n  else{m.box(x,bodyH+.12,z,w*.55,.40,d*.42,trim,33.5);}\n }\n const pane=(f,j,side,axis)=>{let a=Math.sin(x*.071+z*.13+f*1.71+j*2.39+side*1.13+axis*4.19)*43758.5453;return 4.11+.27*(a-Math.floor(a));};\n for(let axis=0;axis<2;axis++)for(const side of [-1,1]){\n  const span=axis?d:w,depth=axis?w:d,cols=Math.max(2,Math.min(5,Math.floor(span/(style===2?2.1:2.8))));\n  const place=(u,y,ww,hh,thickness,color,mat=0,inset=0)=>{\n   const face=side*(depth/2-thickness/2-inset);\n   if(axis)m.box(x+face,y,z+u,thickness,hh,ww,color,mat);\n   else m.box(x+u,y,z+face,ww,hh,thickness,color,mat);\n  };\n  place(0,.02,span-.12,.32,.16,trim,33.5);\n  if(style!==2)place(0,.34,span-.12,.10,.14,stone,33.5);\n  for(let f=0;f<Math.min(12,Math.ceil(bodyH/2.95));f++){\n   const y=f*2.95+.82,hh=Math.min(1.70,bodyH-y-.28);\n   if(hh<.5)continue;\n   for(let j=0;j<cols;j++){\n    const u=(j-(cols-1)/2)*span/(cols+1),ww=span/(cols+1)*(style===2?.79:.65);\n    if(f===0&&axis===0&&side===1&&Math.abs(u)<1.9)continue;\n    place(u,y-.10,ww+.12,hh+.20,.11,stone,33.5,.055);\n    place(u,y,ww,hh,.08,[.19,.28,.35],pane(f,j,side,axis),.025);\n    place(u,y,.055,hh,.045,metal,33.7,.005);\n    if(style===0)place(u,y+hh+.055,ww+.24,.105,.13,stone,33.5);\n    if(style===2)place(u,y+hh*.52,ww,.042,.044,metal,33.7,.005);\n    place(u,y-.12,ww+.20,.09,.11,stone,33.5);\n    // IV: recessed facade shutters and occasional exterior ventilation units.\n    // Keep all additions within the original building envelope.\n    if(style===0&&ww>1.0&&hh>1.0&&((j+f+axis+(side>0?1:0))%3===0)){\n     const sw=Math.min(.19,ww*.14);\n     for(const sign of [-1,1])place(u+sign*(ww/2-sw/2),y+.06,sw,hh-.12,.045,trim,33.5,.002);\n    }\n    if(style===1&&f>0&&hh>1.1&&((j+f*3+axis+(side>0?1:0))%7===0)){\n     const vw=Math.min(.48,ww*.34);\n     place(u+ww*.25,y+.10,vw,.30,.095,metal,33.7,.002);\n     for(let k=0;k<3;k++)place(u+ww*.25,y+.15+k*.075,vw*.78,.025,.025,trim,0,.001);\n    }\n   }\n   if(style!==2&&f>0)place(0,y-.48,span-.14,.13,.11,trim,33.5);\n  }\n  // IV: distinct street-level commercial architecture and recessed balcony bands.\n  if(style===2&&bodyH>3.1&&span>=8){\n   const bayW=(span-1.10)/2, glassH=Math.min(2.35,bodyH-.55);\n   // Front entrance remains free; side facades receive the same structural rhythm.\n   for(const sign of [-1,1]){\n    const u=sign*(span*.25+.16), ww=Math.min(bayW-1.60,span*.31);\n    if(ww<.8)continue;\n    place(u,.38,ww,glassH,.095,[.17,.29,.34],4.20,.006);\n    place(u,.35,ww+.12,.09,.13,metal,33.7);\n    place(u,.38+glassH,ww+.12,.11,.13,metal,33.7);\n    for(const k of [-.5,0,.5])place(u+k*ww,.38,.075,glassH,.035,metal,33.7);\n   }\n   place(0,Math.min(3.0,bodyH-.18),span-.38,.15,.15,stone,33.5);\n  }\n  if(style===1&&bodyH>6&&span>=8){\n   const rail=[.25,.31,.34];\n   for(let floor=1;floor<Math.min(6,Math.floor((bodyH-1.1)/2.95));floor++){\n    const y=floor*2.95+.40, bw=Math.min(3.8,span*.34);\n    for(const sign of [-1,1]){\n     const u=sign*span*.25;\n     place(u,y,bw,.12,.15,stone,33.5);\n     place(u,y+.12,bw,.62,.034,[.21,.34,.38],4.05);\n     place(u,y+.74,bw,.075,.075,rail,33.7);\n     for(const k of [-.5,.5])place(u+k*bw,y+.12,.065,.69,.07,rail,33.7);\n    }\n   }\n  }\n  // IV: roof drainage and facade service detail, inside the existing envelope.\n  if(style===0&&axis===1&&span>=5&&bodyH>2.8){\n   const zinc=[.32,.35,.36];\n   place(0,bodyH-.28,span-.24,.12,.14,zinc,33.7,.01);\n   const u=(side>0?1:-1)*(span/2-.43);\n   place(u,.43,.115,bodyH-.61,.125,zinc,33.7,.035);\n   for(let j=0;j<Math.min(5,Math.floor((bodyH-.85)/2.6)+1);j++){\n    const y=.65+j*2.6;\n    if(y+.065<bodyH-.25)place(u,y,.155,.065,.14,metal,33.7,.014);\n   }\n   place(u,.35,.19,.15,.13,zinc,33.7,.025);\n  }\n  if(style!==0&&span>=6&&bodyH>3.1){\n   const u=(side>0?1:-1)*(span/2-.43),panel=[.35,.37,.38];\n   place(u,.58,.22,.46,.12,panel,33.7,.024);\n   place(u,.66,.15,.028,.022,trim,0,.005);\n   place(u,.93,.15,.028,.022,trim,0,.005);\n  }\n  for(const u of [-span/2+.17,span/2-.17])place(u,.34,.18,Math.max(.1,bodyH-.34),.11,trim,33.5);\n }\n // Detailed closed entrance: facade-recessed frame, threshold, glazing and handle.\n // No entrance interaction or collider change; each solid fits the existing envelope.\n const dh=Math.min(2.12,bodyH-.10),dw=Math.min(1.40,w-.40),dz=z+d/2;\n if(dh>.35&&dw>.35&&d>.45){\n  const frame=style===0?stone:metal, jamb=.085, sill=.055, panel=dw-2*jamb;\n  m.box(x,.02,dz-.11,dw,dh,.10,frame,style===0?33.5:33.7);\n  m.box(x,.02+sill,dz-.045,panel,dh-sill-.085,.065,style===0?[.28,.19,.13]:[.16,.22,.26],style===0?33.5:4.20);\n  for(const sign of [-1,1])m.box(x+sign*(dw/2-jamb/2),.02,dz-.038,jamb,dh,.076,frame,33.7);\n  m.box(x,.02+dh-.085,dz-.038,panel,.085,.076,frame,33.7);\n  m.box(x,.02,dz-.055,dw,sill,.11,trim,33.5);\n  if(dh>1.3){\n   if(style===0)m.box(x,.02+dh*.53,dz-.012,panel*.64,.30,.024,[.19,.28,.35],4.20);\n   else m.box(x,.02+dh*.46,dz-.012,.045,dh*.43,.024,metal,33.7);\n   m.box(x+panel*.32,.02+dh*.43,dz-.012,.045,.15,.024,[.68,.70,.70],33.7);\n  }\n  if(bodyH>3.1&&w>4&&style!==0){\n   const aw=Math.min(dw+.9,w-.35);\n   m.box(x,dh+.12,dz-.14,aw,.115,.28,metal,33.7);\n   m.box(x,dh+.075,dz-.027,aw*.83,.028,.054,[.75,.71,.55],5);\n  }\n }\n // Roof profile remains within the original building envelope.\n if(h>4)m.box(x,bodyH-.13,z,w-.08,.09,d-.08,stone,33.5);\n}\nfunction ccIVCompactHouse(m,x,z,w,d,h,col,style){\n const roof=style===0?Math.min(1.05,h*.23):.55,body=h-roof;\n const trim=col.map(v=>v*.72),stone=col.map(v=>Math.min(.93,v*1.12));\n // Procedural window material avoids hundreds of explicit facade boxes.\n m.box(x,0,z,w-.22,body,d-.22,col,2);\n // Foundation plinth and thin eaves distinguish the silhouette without per-window meshes.\n m.box(x,.02,z,w-.08,Math.min(.32,body*.12),d-.08,trim,33.5);\n m.box(x,body-.13,z,w-.04,.10,d-.04,stone,33.5);\n if(style===0){\n  const A=[x-w/2,body,z-d/2],B=[x+w/2,body,z-d/2],C=[x+w/2,body,z+d/2],E=[x-w/2,body,z+d/2],R=[x,h,z-d/2],S=[x,h,z+d/2],tile=[.40,.23,.16];\n  m.quad(A,E,S,R,tile,0);m.quad(C,B,R,S,tile,0);m.tri(A,R,B,stone,33.5);m.tri(E,C,S,stone,33.5);\n  m.box(x,h-.16,z,.12,.16,d-.10,[.35,.20,.14],33.5);\n }else{\n  m.box(x,body,z,w,.12,d,trim,33.5);\n  for(const sign of [-1,1]){\n   m.box(x,body+.12,z+sign*(d/2-.10),w,roof-.12,.20,stone,33.5);\n   m.box(x+sign*(w/2-.10),body+.12,z,.20,roof-.12,d-.40,stone,33.5);\n  }\n  if(style===2)m.box(x,body+.12,z,w*.42,.32,d*.34,trim,33.5);\n  else m.box(x-w*.22,body+.12,z-d*.18,w*.17,.25,d*.14,[.36,.40,.42],33.7);\n }\n const dh=Math.min(2.12,body-.12);\n m.box(x,.02,z+d/2-.055,1.35,dh,.11,trim,33.5);\n m.box(x,.07,z+d/2-.028,1.12,dh-.14,.052,[.22,.25,.27],4.20);\n m.box(x,.02,z+d/2-.055,1.48,.06,.11,stone,33.5);\n m.box(x+.40,.96,z+d/2-.012,.048,.12,.024,[.62,.65,.66],33.7);\n}\n// Spatial broad phase for world construction only. Exact legacy AABB test is retained.\nfunction ccIVBuildIndex(blocks){\n const size=48,cells=new Map(),fallback=[];\n function range(x,z,w,d,pad=0){\n  if(![x,z,w,d,pad].every(Number.isFinite)||w<0||d<0||pad<0)return null;\n  const x0=Math.floor((x-w/2-pad)/size),x1=Math.floor((x+w/2+pad)/size),z0=Math.floor((z-d/2-pad)/size),z1=Math.floor((z+d/2+pad)/size);\n  if((x1-x0+1)*(z1-z0+1)>256)return null;\n  return [x0,x1,z0,z1];\n }\n function add(o){\n  const r=range(o.x,o.z,o.w||0,o.d||0);\n  if(!r){fallback.push(o);return;}\n  for(let x=r[0];x<=r[1];x++)for(let z=r[2];z<=r[3];z++){\n   const k=x+','+z;if(!cells.has(k))cells.set(k,[]);cells.get(k).push(o);\n  }\n }\n function hit(x,z,w,d,pad){\n  const exact=o=>Math.abs(x-o.x)<(o.w||0)/2+w/2+pad&&Math.abs(z-o.z)<(o.d||0)/2+d/2+pad;\n  const r=range(x,z,w,d,pad);\n  if(!r)return blocks.some(exact);\n  if(fallback.some(exact))return true;\n  for(let i=r[0];i<=r[1];i++)for(let j=r[2];j<=r[3];j++){\n   const bucket=cells.get(i+','+j);if(bucket&&bucket.some(exact))return true;\n  }\n  return false;\n }\n blocks.forEach(add);\n return {add,hit};\n}\nfunction ccIVForestCrown(m,x,z,h,q){\n const type=Math.min(2,Math.floor(q*3)),sx=[1,.72,.92][type],sy=[.80,1,.92][type],sz=[.92,.76,1][type];\n const a=q*6.28318530718,ox=.24*Math.cos(a),oz=.24*Math.sin(a);\n const start=m.v.length;\n m.ell(x,h-.25,z,1.35*sx,1.05*sy,1.28*sz,[.17+q*.07,.30+q*.10,.13+type*.012],8,5);\n m.ell(x+ox,h+.48,z+oz,.91*sx,.85*sy,.85*sz,[.23+q*.06,.40+q*.08,.16+type*.012],7,5);\n for(let i=start+9;i<m.v.length;i+=10)m.v[i]=35.1;\n // Sparse low vegetation around the existing trunk, no additional colliders.\n for(let k=0;k<6;k++){const a=q*6.2831853+k*2.399963,rr=.55+.24*(k%3),X=x+Math.cos(a)*rr,Z=z+Math.sin(a)*rr,w=.045+(k%2)*.025,H=.16+.10*((k+type)%3);const dx=Math.cos(a)*w,dz=Math.sin(a)*w,c=[.18+q*.08,.30+q*.12,.10];m.tri([X-dx,.012,Z-dz],[X+dx,.012,Z+dz],[X+.05,H,Z+.035],c,35.2);m.tri([X+dx,.012,Z+dz],[X-dx,.012,Z-dz],[X+.05,H,Z+.035],c,35.2); }\n}\nfunction cc50StreetFront(region,chunks,blocks,roadDist,roads,reserved){\n if(region!==0)return 0;\n const towns=cc49Layout().islands.slice(0,11), batches=new Map(), caps=towns.map(()=>0);\n // Different identities on the original sketch islands; reserve race and stunt islands.\n const profiles=[\n  [56,14,21,17,5,2,[.62,.69,.73]], // San Velora: urban core\n  [44,12,17,11,4,1,[.82,.77,.68]], // Central Bay: premium waterfront\n  [42,10,15,7,3,0,[.72,.60,.48]],  // North West: terracotta houses\n  [42,10,16,8,4,1,[.83,.77,.65]],  // North Coast: mixed masonry\n  [38,11,16,9,3,2,[.63,.70,.73]],  // Coral North: modern apartments\n  [28,9,13,5,3,0,[.82,.72,.57]],   // Cross Bay\n  [28,12,19,6,3,2,[.59,.64,.65]],  // East North: industrial-style blocks\n  [28,11,15,6,3,1,[.85,.80,.71]],  // East Cove: villas\n  [34,10,15,8,4,1,[.70,.69,.64]],  // South East\n  [34,9,14,5,3,0,[.78,.66,.52]],   // South Coast\n  [12,8,12,4,2,0,[.81,.73,.60]]     // Little Key\n ];\n const edgeDistance=(p,x,z)=>Math.min(...p.map((a,k)=>cc49Seg(x,z,{x:a[0],z:a[1]},{x:p[(k+1)%p.length][0],z:p[(k+1)%p.length][1]})));\n const spatial=ccIVBuildIndex(blocks);\n const extendedCaps=[195,165,155,155,135,110,110,110,125,125,54];\n let total=0;\n for(let pass=0;pass<2;pass++)for(const road of roads){\n  if(!road.pts||road.pts.length<2||!Number.isFinite(road.w))continue;\n  const first=road.pts[0],last=road.pts[road.pts.length-1];\n  const i=towns.findIndex(t=>road.pts.every(p=>cc34Inside(t.poly,p.x,p.z)));\n  if(i<0)continue;\n  const [baseCap,minW,maxW,minH,levels,baseStyle,palette]=profiles[i],maxPer=pass?extendedCaps[i]:baseCap;\n  if(caps[i]>=maxPer)continue;\n  const town=towns[i];let carry=12;\n  for(let k=1;k<road.pts.length&&caps[i]<maxPer;k++){\n   const a=road.pts[k-1],b=road.pts[k],dx=b.x-a.x,dz=b.z-a.z,len=Math.hypot(dx,dz);\n   if(len<.01)continue;\n   for(;carry<=len&&caps[i]<maxPer;carry+=Math.max(22,maxW+7)){\n    const px=a.x+dx*carry/len,pz=a.z+dz*carry/len;\n    for(const side of [-1,1]){\n     if(caps[i]>=maxPer)break;\n     const q=cc37Hash(px,pz,side+20),w=minW+q*(maxW-minW),d=minW+1+cc37Hash(px,pz,side+30)*(maxW-minW);\n     \n     const radius=Math.hypot(w,d)/2,offset=road.w/2+radius+5;\n     const x=px-dz/len*offset*side,z=pz+dx/len*offset*side;\n     if(roadDist(x,z)<radius+3||reserved(x,z,radius+4)||cc46StuntReserve(x,z,radius+12))continue;\n     // Keep the legacy airfield strip clear; the reserved callback protects the actual facilities.\n     if(i===0&&x+radius>158&&x-radius<280)continue;\n     if(!cc34Inside(town.poly,x,z)||edgeDistance(town.poly,x,z)<radius+3)continue;\n     if(![-1,1].every(sx=>[-1,1].every(sz=>cc34Inside(town.poly,x+sx*(w/2+1),z+sz*(d/2+1)))))continue;\n     if(spatial.hit(x,z,w,d,2))continue;\n     const h=minH+.23+Math.floor(q*levels)*2.65,style=q>.83?(baseStyle+1)%3:baseStyle;\n     const col=palette.map(v=>Math.min(.95,v*(.89+.17*q)));\n     const X=Math.floor(x/64)*64+32,Z=Math.floor(z/64)*64+32,key=X+','+Z;\n     if(!batches.has(key))batches.set(key,{x:X,z:Z,m:new Mesh()});\n     if(pass)ccIVCompactHouse(batches.get(key).m,x,z,w,d,h,col,style);else cc50CityBuilding(batches.get(key).m,x,z,w,d,h,col,style,q);\n     const building={x,z,w,d,h,cc33House:true,cc50StreetFront:true,ccIVCompact:!!pass,ccIVDistrict:town.key};blocks.push(building);spatial.add(building);caps[i]++;total++;\n    }\n   }\n   carry-=len;\n  }\n }\n // Forest groves in road-free pockets, after house placement. Keep protected facilities clear.\n let forestCount=0;\n for(const i of [2,3,4,5,7,8,9,10]){\n  const town=towns[i],poly=town.poly;\n  const minX=Math.min(...poly.map(p=>p[0])),maxX=Math.max(...poly.map(p=>p[0]));\n  const minZ=Math.min(...poly.map(p=>p[1])),maxZ=Math.max(...poly.map(p=>p[1]));\n  const centers=[];\n  for(let cx=minX+35;cx<maxX-35;cx+=55)for(let cz=minZ+35;cz<maxZ-35;cz+=55){\n   if(!cc34Inside(poly,cx,cz)||edgeDistance(poly,cx,cz)<27||roadDist(cx,cz)<34||reserved(cx,cz,30)||cc46StuntReserve(cx,cz,35))continue;\n   centers.push({x:cx,z:cz,score:roadDist(cx,cz)+cc37Hash(cx,cz,512)*15});\n  }\n  centers.sort((a,b)=>b.score-a.score);\n  const used=[];\n  for(const center of centers){\n   if(used.length>=2)break;\n   if(used.some(p=>Math.hypot(p.x-center.x,p.z-center.z)<85))continue;\n   let planted=0;\n   for(let gx=-3;gx<=3;gx++)for(let gz=-3;gz<=3;gz++){\n    if(gx*gx+gz*gz>12||planted>=25)continue;\n    const x=center.x+gx*6+(cc37Hash(center.x+gx,center.z+gz,513)-.5)*2;\n    const z=center.z+gz*6+(cc37Hash(center.x+gx,center.z+gz,514)-.5)*2;\n    if(!cc34Inside(poly,x,z)||edgeDistance(poly,x,z)<3||roadDist(x,z)<22||reserved(x,z,5)||cc46StuntReserve(x,z,10))continue;\n    if(spatial.hit(x,z,0,0,2.7))continue;\n    const q=cc37Hash(x,z,515),h=3.4+q*3.2;\n    const X=Math.floor(x/64)*64+32,Z=Math.floor(z/64)*64+32,key=X+','+Z;\n    if(!batches.has(key))batches.set(key,{x:X,z:Z,m:new Mesh()});\n    const m=batches.get(key).m;\n    m.box(x,0,z,.34,h,.34,[.34,.25,.16],35.3);\n    ccIVForestCrown(m,x,z,h,q);\n    const tree={x,z,w:.34,d:.34,h,ccIVForest:true};blocks.push(tree);spatial.add(tree);planted++;forestCount++;\n   }\n   if(planted)used.push(center);\n  }\n }\n // Coastal neighbourhood infill follows existing roads, after the woodland reserve is planted.\n const edgeCaps=[60,44,42,42,36,28,28,28,34,34,14],edgeCounts=towns.map(()=>0);\n for(const road of roads){\n  if(!road.pts||road.pts.length<2||!Number.isFinite(road.w)||road.w<1)continue;\n  const i=towns.findIndex(t=>road.pts.every(p=>cc34Inside(t.poly,p.x,p.z)));\n  if(i<0||edgeCounts[i]>=edgeCaps[i])continue;\n  const town=towns[i],palette=profiles[i][6],baseStyle=profiles[i][5];\n  let carry=8;\n  for(let k=1;k<road.pts.length&&edgeCounts[i]<edgeCaps[i];k++){\n   const a=road.pts[k-1],b=road.pts[k],dx=b.x-a.x,dz=b.z-a.z,len=Math.hypot(dx,dz);\n   if(!Number.isFinite(len)||len<.01)continue;\n   for(;carry<=len&&edgeCounts[i]<edgeCaps[i];carry+=18){\n    const px=a.x+dx*carry/len,pz=a.z+dz*carry/len;\n    for(const side of [-1,1]){\n     if(edgeCounts[i]>=edgeCaps[i])break;\n     const q=cc37Hash(px,pz,side+602),w=8+q*4,d=9+cc37Hash(px,pz,side+603)*5;\n     const radius=Math.hypot(w,d)/2,offset=road.w/2+radius+7;\n     const x=px-dz/len*offset*side,z=pz+dx/len*offset*side;\n     if(!cc34Inside(town.poly,x,z))continue;\n     const edge=edgeDistance(town.poly,x,z);\n     if(edge<radius+18||edge>180)continue;\n     if(roadDist(x,z)<radius+4||reserved(x,z,radius+6)||cc46StuntReserve(x,z,radius+12))continue;\n     if(i===0&&x+radius>158&&x-radius<280)continue;\n     if(spatial.hit(x,z,w,d,3))continue;\n     // Keep a small buffer around the new woods, beyond the trunk collider.\n     if(blocks.some(o=>o.ccIVForest&&Math.hypot(x-o.x,z-o.z)<radius+8))continue;\n     const h=4.23+Math.floor(q*3)*2.65,style=q>.76?(baseStyle+1)%3:baseStyle,col=palette.map(v=>Math.min(.95,v*(.88+.20*q)));\n     const X=Math.floor(x/64)*64+32,Z=Math.floor(z/64)*64+32,key=X+','+Z;\n     if(!batches.has(key))batches.set(key,{x:X,z:Z,m:new Mesh()});\n     ccIVCompactHouse(batches.get(key).m,x,z,w,d,h,col,style);\n     const o={x,z,w,d,h,cc33House:true,cc50StreetFront:true,ccIVCompact:true,ccIVEdgeHouse:true,ccIVDistrict:town.key};\n     blocks.push(o);spatial.add(o);edgeCounts[i]++;total++;\n    }\n   }\n   carry-=len;\n  }\n }\n for(const v of batches.values())chunks.push({x:v.x,z:v.z,m:v.m.upload(),cc37Suburb:true});\n return total;\n}\nfunction cc41Build(region,chunks,blocks,roadDist){if(region!==0)return;for(const [i,c] of cc41Cities().entries())for(let X=c.x-320;X<=c.x+320;X+=64)for(let Z=c.z-320;Z<=c.z+320;Z+=64){const m=new Mesh();for(let j=0;j<6;j++){const u=cc37Hash(X,Z,j*4),v=cc37Hash(X,Z,j*4+1),x=X+(u-.5)*60,z=Z+(v-.5)*60,r=Math.hypot(x-c.x,z-c.z),rd=roadDist(x,z),density=Math.max(.15,1-r/440);\n if(!cc34Land(x,z)||rd<12||rd>55||cc37Hash(X,Z,j*4+2)>density||blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+11&&Math.abs(z-o.z)<(o.d||0)/2+11))continue;\n const w=9+u*7,d=10+v*7,h=3+Math.floor(density*density*(i===0?19:i===1?10:15)*u),pal=[[.72,.60,.48],[.79,.74,.62],[.57,.68,.72]],col=pal[i].map(n=>n*(.87+.22*v));if(cc46StuntReserve(x,z,Math.hypot(w,d)/2+12))continue;const clearance=Math.hypot(w,d)/2;if(blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+w/2+2&&Math.abs(z-o.z)<(o.d||0)/2+d/2+2))continue;if(rd<clearance+7||![-1,1].every(sx=>[-1,1].every(sz=>cc34Land(x+sx*(w/2+.3),z+sz*(d/2+.3)))))continue;cc50CityBuilding(m,x,z,w,d,h+.23,col,i, v);blocks.push({x,z,w,d,h:h+.23,cc33House:true});}\n for(let j=0;j<3;j++){const x=X+(cc37Hash(X,Z,j+71)-.5)*56,z=Z+(cc37Hash(X,Z,j+81)-.5)*56;if(cc46StuntReserve(x,z,18)||!cc34Land(x,z)||roadDist(x,z)<4||blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+2&&Math.abs(z-o.z)<(o.d||0)/2+2))continue;const h=3+cc37Hash(x,z)*3;m.box(x,0,z,.3,h,.3,[.38,.28,.18]);m.ell(x,h-.35,z,1.35,1.15,1.30,[.20,.36,.15],9,6);m.ell(x-.72,h-.05,z+.24,1.05,.95,1.10,[.26,.43,.19],8,5);m.ell(x+.65,h+.12,z-.28,1.12,1.02,1.05,[.29,.46,.20],8,5);m.ell(x+.05,h+.68,z+.12,.86,.92,.88,[.32,.48,.22],8,5);blocks.push({x,z,w:.4,d:.4,h});}\n if(m.v.length)chunks.push({x:X,z:Z,m:m.upload(),cc37Suburb:true});}\n let cc50Infill=0;for(let X=-4350;X<100;X+=180)for(let Z=-2100;Z<2300;Z+=180){if(X>-2400&&Math.abs(Z)<1600||cc41Cities().some(c=>Math.hypot(c.x-X,c.z-Z)<430))continue;const m=new Mesh();for(let j=0;j<5;j++){const x=X+(cc37Hash(X,Z,j*3)-.5)*160,z=Z+(cc37Hash(X,Z,j*3+1)-.5)*160;if(cc46StuntReserve(x,z,18)||!cc34Land(x,z)||roadDist(x,z)<5||blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+3&&Math.abs(z-o.z)<(o.d||0)/2+3))continue;const rd=roadDist(x,z),w=10+cc37Hash(x,z,91)*5,d=9+cc37Hash(x,z,92)*5,clearance=Math.hypot(w,d)/2+7;if(cc50Infill<96&&rd>clearance&&rd<42&&!cc46StuntReserve(x,z,clearance+12)&&[-1,1].every(sx=>[-1,1].every(sz=>cc34Land(x+sx*(w/2+.3),z+sz*(d/2+.3))))&&!blocks.some(o=>Math.abs(x-o.x)<(o.w||0)/2+w/2+3&&Math.abs(z-o.z)<(o.d||0)/2+d/2+3)){const h=5+Math.floor(cc37Hash(x,z,93)*5),style=Math.floor(cc37Hash(x,z,94)*3),pal=[[.75,.64,.53],[.76,.73,.68],[.58,.65,.68]];cc50CityBuilding(m,x,z,w,d,h,pal[style],style,0);blocks.push({x,z,w,d,h,cc50Infill:true});cc50Infill++;continue;}const h=3+cc37Hash(x,z)*4;m.box(x,0,z,.32,h,.32,[.34,.26,.17]);m.ell(x,h,z,2,1.5,2,[.24,.40,.19],6,4);blocks.push({x,z,w:.4,d:.4,h});}if(m.v.length)chunks.push({x:X,z:Z,m:m.upload(),cc37Suburb:true});}\n}\nfunction cc34Main(){return [[-4250,-2200],[-400,-2200],[195,-1480],[195,1500],[-320,2350],[-4250,2350],[-4550,2050],[-4550,-1900]];}", 1),
    ("function sample(e,s,lane=2.7){", "if(region===0)cc41Roads(nodes,addNode,road);\nfunction sample(e,s,lane=2.7){", 1),
    ("const forecourt=(()=>", "if(region===0)cc41Shops(shops,roadDist);\nconst forecourt=(()=>", 1),
    ("cc30Country(region,chunks,blocks,roadDist);const cityShadows", "cc30Country(region,chunks,blocks,roadDist);cc41Build(region,chunks,blocks,roadDist);const cityShadows", 1),
    ("m.floor(-2550,-1850,1050,1850", "m.floor(-4850,-2650,1200,2650", 1),
    ("const MAPSPAN=3500, MAPCENTER=-800", "const MAPSPAN=5600, MAPCENTER=-1900", 1),
    ("regionIndex===0?3500:1000", "regionIndex===0?5600:1000", 3),
    ("regionIndex===0?-800:-125", "regionIndex===0?-1900:-125", 3),
    ("regionIndex===0?-2350:-360", "regionIndex===0?-4550:-360", 1),
    ("regionIndex===0?-1600:-360", "regionIndex===0?-2200:-360", 1),
    ("regionIndex===0?1600:360", "regionIndex===0?2350:360", 1),
    ("-2800,2800", "-5200,5200", 2),
    ("clamp(n,1,18)", "clamp(n,1,32)", 1),
    ("[['WEST COUNTY',-1700,1150],['COAST BEACH',550,920],['BISCAYNE BAY',285,360]]", "[['SAN VELORA',-65,0],...cc41Cities().map(c=>[c.name,c.x,c.z]),['WEST COUNTY',-1700,1150],['COAST BEACH',550,920],['BISCAYNE BAY',285,360]]", 1),
    ("function realDistrict(x,z){if(Math.abs(z)>375)", "function realDistrict(x,z){const city=cc41Cities().find(c=>Math.hypot(x-c.x,z-c.z)<340);if(city)return city.key;if(Math.abs(z)>375)", 1),
    ("county:'COAST COUNTY · LAND',residential", "county:'COAST COUNTY · LAND',sierra:'SIERRA VISTA',palmos:'LOS PALMOS',solana:'PORT SOLANA',residential", 1),
    ("clamp(d.x,-1000,1000),z:clamp(d.z,-1000,1000)", "clamp(d.x,-5200,5200),z:clamp(d.z,-5200,5200)", 1),
    ("Math.abs(d.x)<1000&&Math.abs(d.z)<1000", "Math.abs(d.x)<5200&&Math.abs(d.z)<5200", 1),
    ("Coast City 40 · San Velora Traffic", "Coast City 41 · Four Cities", 2),
]:
    _a41,_b41=_a41.encode('utf-8'),_b41.encode('utf-8')
    if HTML.count(_a41)!=_n41:raise RuntimeError('41 world patch mismatch: '+repr(_a41[:100]))
    HTML=HTML.replace(_a41,_b41,_n41)
# 42: distinct supercar geometry, dedicated vehicle shop, improved surface lighting and vehicle replication.
for _a42,_b42,_n42 in [
    ("function cc12SportModel(id){\n if(cc12CarMeshes.has(id))return cc12CarMeshes.get(id);\n const b=new Mesh(),paint=[.94,.96,.98],black=[.055,.065,.075],carbon=[.12,.14,.16],glass=[.23,.36,.42],metal=[.65,.68,.70],bolide=id==='coast-bolide';\n const rings=bolide?[[-2.15,.83,.31,.52],[-1.85,1.00,.24,.70],[-.65,.99,.24,.78],[.7,1.01,.22,.69],[1.75,.95,.25,.49],[2.12,.73,.30,.39]]:[[-2.15,.70,.34,.48],[-1.82,.94,.25,.65],[-.7,.98,.25,.76],[.65,.99,.24,.65],[1.73,.91,.27,.46],[2.15,.67,.33,.41]];\n const section=([z,w,lo,hi])=>[[-w*.78,lo,z],[w*.78,lo,z],[w,lo+.09,z],[w,hi-.07,z],[w*.82,hi,z],[-w*.82,hi,z],[-w,hi-.07,z],[-w,lo+.09,z]];\n const q=rings.map(section);for(let i=0;i<q.length-1;i++)for(let j=0;j<8;j++){const k=(j+1)%8;b.quad(q[i][j],q[i][k],q[i+1][k],q[i+1][j],paint,3);}\n for(const a of [q[0],q[q.length-1]])for(let j=1;j<7;j++)b.tri(a[0],a[j],a[j+1],carbon,3);\n const lo=[[-.78,.66,-.81],[.78,.66,-.81],[.74,.65,.89],[-.74,.65,.89]],hi=[[-.48,1.18,-.46],[.48,1.18,-.46],[.46,1.10,.22],[-.46,1.10,.22]];\n for(let i=0;i<4;i++){let j=(i+1)%4;b.quad(lo[i],lo[j],hi[j],hi[i],glass,4.2);}\n b.quad(hi[0],hi[1],hi[2],hi[3],bolide?carbon:paint,3);\n for(let side of [-1,1]){for(let z of [-1.40,1.40]){b.ell(side*.92,.34,z,.15,.37,.37,black,12,8);b.ell(side*1.04,.34,z,.035,.23,.23,metal,12,7);b.ell(side*1.07,.34,z,.025,.075,.075,carbon,8,5);}\n b.box(side*.79,.35,1.98,.34,.075,.10,[.92,.98,1],5);b.box(side*.69,.51,-2.07,.46,.085,.08,[.88,.05,.035],5);\n b.box(side*.89,.64,-.77,.16,.12,.33,carbon,3);b.box(side*.92,.24,.03,.15,.075,1.5,carbon,3);}\n if(bolide){b.box(0,.92,-1.80,1.90,.12,.38,carbon,3);for(let side of [-1,1])b.box(side*.6,.64,-1.80,.08,.28,.10,carbon,3);b.box(0,1.18,-.45,.12,.12,.61,carbon,3);}\n const m=b.upload();m.cc99Vertices=new Float32Array(b.v);cc12CarMeshes.set(id,m);return m;\n}\n", "function cc12SportModel(id){\n if(cc12CarMeshes.has(id))return cc12CarMeshes.get(id);\n const b=new Mesh(),bolide=id==='coast-bolide',paint=[.96,.97,.99],carbon=[.065,.075,.09],rubber=[.025,.028,.032],glass=[.13,.21,.28],metal=[.55,.59,.63],red=[1,.035,.02],led=[.86,.97,1];\n const rings=bolide?[[-2.25,.78,.22,.48],[-2.1,1.02,.16,.63],[-1.72,1.05,.17,.80],[-1.18,.98,.18,.65],[-.65,.90,.19,.57],[.2,.88,.18,.54],[.9,1.02,.16,.61],[1.45,1.06,.16,.73],[1.9,.94,.18,.48],[2.22,.71,.22,.34]]:[[-2.20,.83,.26,.61],[-2.06,1.0,.22,.74],[-1.65,1.04,.20,.79],[-1.15,1.01,.22,.71],[-.65,.97,.22,.66],[.22,.95,.20,.63],[.9,.99,.20,.57],[1.48,1.02,.20,.48],[1.95,.88,.24,.39],[2.20,.69,.27,.34]];\n const section=([z,w,lo,hi])=>[[-w*.78,lo,z],[w*.78,lo,z],[w,lo+.09,z],[w,hi-.11,z],[w*.92,hi-.035,z],[w*.68,hi,z],[-w*.68,hi,z],[-w*.92,hi-.035,z],[-w,hi-.11,z],[-w,lo+.09,z]];\n const q=rings.map(section);\n const normAt=(i,j)=>norm(cross(sub(q[i][(j+1)%10],q[i][(j+9)%10]),sub(q[Math.min(i+1,q.length-1)][j],q[Math.max(0,i-1)][j])));\n for(let i=0;i<q.length-1;i++)for(let j=0;j<10;j++){let k=(j+1)%10,A=q[i][j],B=q[i][k],C=q[i+1][k],F=q[i+1][j],ns=[normAt(i,j),normAt(i,k),normAt(i+1,k),normAt(i+1,j)];const mat=j===0||j===1||j===9?0:3;b.tri(A,B,C,mat?paint:carbon,mat,[ns[0],ns[1],ns[2]]);b.tri(A,C,F,mat?paint:carbon,mat,[ns[0],ns[2],ns[3]]);}\n for(const a of [q[0],q[q.length-1]])for(let j=1;j<9;j++)b.tri(a[0],a[j],a[j+1],carbon,0);\n const lo=bolide?[[-.67,.62,-1.02],[.67,.62,-1.02],[.64,.58,.83],[-.64,.58,.83]]:[[-.80,.73,-1.18],[.80,.73,-1.18],[.75,.65,.78],[-.75,.65,.78]];\n const hi=bolide?[[-.43,1.14,-.50],[.43,1.14,-.50],[.35,1.04,.24],[-.35,1.04,.24]]:[[-.54,1.19,-.66],[.54,1.19,-.66],[.49,1.13,.04],[-.49,1.13,.04]];\n // CC50: outward-facing cabin glazing and integrated narrow structural pillars.\n const cabinMix=(a,b,t)=>a.map((v,k)=>v+(b[k]-v)*t);\n for(let i=0;i<4;i++){\n  const j=(i+1)%4;\n  const panel=(a,c,color,mat)=>b.quad(cabinMix(lo[i],lo[j],c),cabinMix(lo[i],lo[j],a),cabinMix(hi[i],hi[j],a),cabinMix(hi[i],hi[j],c),color,mat);\n  panel(0,.045,carbon,0);\n  panel(.045,.955,glass,4.0);\n  panel(.955,1,carbon,0);\n }\n b.quad(hi[3],hi[2],hi[1],hi[0],bolide?carbon:paint,bolide?0:3);\n const bar=(x,y,z,X,Y,Z,w,col,mat=0)=>{const dx=X-x,dz=Z-z,L=Math.hypot(dx,dz)||1,ox=-dz/L*w/2,oz=dx/L*w/2;b.quad([x+ox,y,z+oz],[x-ox,y,z-oz],[X-ox,Y,Z-oz],[X+ox,Y,Z+oz],col,mat);};\n for(const side of [-1,1]){\n for(const z of [-1.43,1.43]){\n const cx=side*1.005,cy=.35,r=.35;\n for(let k=0;k<32;k++){const a=k*TAU/32,d=(k+1)*TAU/32,pt=(x,t,R)=>[x,cy+Math.cos(t)*R,z+Math.sin(t)*R];b.quad(pt(cx-side*.20,a,r),pt(cx-side*.20,d,r),pt(cx+side*.09,d,r),pt(cx+side*.09,a,r),rubber);b.quad(pt(cx+side*.091,a,r),pt(cx+side*.091,d,r),pt(cx+side*.091,d,.245),pt(cx+side*.091,a,.245),rubber);b.tri([cx+side*.087,cy,z],pt(cx+side*.087,a,.245),pt(cx+side*.087,d,.245),carbon);}\n for(let k=0;k<(bolide?7:10);k++){const a=k*TAU/(bolide?7:10);b.tri([cx+side*.10,cy,z],[cx+side*.10,cy+Math.cos(a)*.22,z+Math.sin(a)*.22],[cx+side*.10,cy+Math.cos(a+.18)*.22,z+Math.sin(a+.18)*.22],metal);}\n b.ell(cx+side*.105,cy,z,.025,.065,.065,metal,12,6);\n }\n b.box(side*.99,.20,0,.12,.10,1.72,carbon);\n b.quad([side*1.015,.42,-.80],[side*1.025,.66,-1.15],[side*.98,.71,-.61],[side*.98,.53,-.42],carbon);\n b.box(side*.99,.77,.24,.22,.10,.29,carbon);\n if(bolide){b.quad([side*.18,.36,2.24],[side*.72,.36,2.24],[side*.92,.52,1.90],[side*.58,.56,1.96],carbon);bar(side*.55,.45,2.24,side*.80,.60,2.0,.075,led,5);bar(side*.80,.45,2.0,side*.56,.60,2.24,.075,led,5);b.box(side*.63,.57,-2.14,.42,.055,.09,red,5);b.box(side*.65,.75,-1.80,.075,.45,.12,carbon);}\n else{b.quad([side*.38,.35,2.21],[side*.76,.37,2.08],[side*.88,.48,1.81],[side*.49,.44,1.98],carbon);bar(side*.44,.448,2.08,side*.72,.46,1.99,.052,led,5);bar(side*.72,.46,1.99,side*.85,.50,1.82,.052,led,5);b.box(side*.66,.64,-2.10,.55,.055,.08,red,5);b.box(side*.81,.60,-2.07,.08,.07,.07,red,5);}\n for(let k=0;k<5;k++)b.box(side*.48,.74+k*.002,-1.05-k*.12,.34,.025,.035,carbon);\n }\n b.box(0,.15,2.19,1.85,.075,.25,carbon);b.box(0,.18,-2.15,1.85,.15,.28,carbon);\n for(let k=-2;k<=2;k++)b.box(k*.28,.14,-2.12,.065,.22,.34,carbon);\n if(bolide){b.box(0,1.20,-1.80,2.06,.095,.43,carbon);for(let s of [-1,1])b.box(s*1.03,1.12,-1.8,.07,.24,.46,carbon);b.quad([0,.72,-1.66],[0,1.18,-1.3],[0,1.17,-.37],[0,.88,-.65],carbon);b.box(0,.28,2.19,.25,.20,.10,carbon);}\n else{b.box(0,.92,-1.86,1.73,.075,.31,paint,3);for(let s of [-1,1])b.box(s*.55,.73,-1.86,.075,.20,.13,carbon);b.box(0,.42,-2.19,.62,.18,.07,carbon);for(let s of [-1,1])b.box(s*.21,.48,-2.23,.16,.09,.08,metal);}\n const m=b.upload();m.cc99Vertices=new Float32Array(b.v);cc12CarMeshes.set(id,m);return m;\n}\n", 1),
    ("requestAnimationFrame(frame);\n</script>", "\n// Dedicated in-game vehicle store.\n(function(){\n const id='cc42motors';\n if(!phApps.some(a=>a[0]===id))phApps.unshift([id,'Coast Motors','#b87d37','<path d=\"M3 16v-5l3-6h12l3 6v5M3 13h18M5 16v3m14-3v3M7 10h10\"/>']);\n if(!phPages[id]){const p=phNode('section',$('phoneScroll'),'phpage');p.id='ph_'+id;phPages[id]=p;}\n function page(p){p.replaceChildren();phHeading(p,'COAST MOTORS');phCard(p,'Spielgeld verfügbar','$'+Math.floor(cash).toLocaleString('de-DE'));\n for(const key of ['coast-lambo','coast-bolide']){const c=releaseCatalog.find(v=>v.id===key);if(!c)continue;const owned=releaseProfileState?.owned?.some(v=>v.id===key),card=phNode('div',p,'phcard'),bolide=key==='coast-bolide';\n phNode('strong',card,'',c.name);phNode('div',card,'releaseLabel',Math.round(c.speed*3.6)+' km/h · $'+c.price.toLocaleString('de-DE'));\n const art=phNode('div',card);art.innerHTML=bolide?'<svg viewBox=\"0 0 220 70\" width=\"100%\"><path d=\"M9 49 17 38 44 31 73 17 117 17 145 29 185 32 208 42 211 54 12 54Z\" fill=\"#287bdc\"/><path d=\"M75 19 115 19 143 31 63 31Z\" fill=\"#182b3d\"/><path d=\"M12 24H46V29H12ZM23 29V38H28V29Z\" fill=\"#19222e\"/><circle cx=\"49\" cy=\"53\" r=\"13\" fill=\"#13171d\" stroke=\"#71839a\" stroke-width=\"4\"/><circle cx=\"173\" cy=\"53\" r=\"13\" fill=\"#13171d\" stroke=\"#71839a\" stroke-width=\"4\"/></svg>':'<svg viewBox=\"0 0 220 70\" width=\"100%\"><path d=\"M8 48 22 38 58 31 83 15 128 15 161 32 198 38 212 51 208 55 12 55Z\" fill=\"#f3b727\"/><path d=\"M84 18 126 18 156 32 63 32Z\" fill=\"#202c39\"/><path d=\"M174 37 201 43 198 46 174 41Z\" fill=\"#fff\"/><circle cx=\"49\" cy=\"53\" r=\"13\" fill=\"#13171d\" stroke=\"#81858e\" stroke-width=\"4\"/><circle cx=\"174\" cy=\"53\" r=\"13\" fill=\"#13171d\" stroke=\"#81858e\" stroke-width=\"4\"/></svg>';\n const btn=phButton(card,owned?'Abholen / GPS setzen':'Kaufen · $'+c.price.toLocaleString('de-DE'),()=>{if(owned){const msg=releaseCollect(key);closePhone();notice(msg);}else if(releaseBuy(key)){notice(c.name+' gekauft');page(p);}else notice('Nicht genug Spielgeld');},true);btn.disabled=!owned&&cash<c.price;\n }phNode('p',p,'phmuted','Nur Spielgeld. Gekaufte Fahrzeuge können an einer Werkstatt abgeholt werden.');\n }\n const prev=phRender;phRender=function(){if(phView===id){page(phPages[id]);return;}prev();if(phView==='home'&&phPages.home){const p=phPages.home;const btn=phButton(p,'COAST MOTORS · Autos kaufen',()=>phNavigate(id),true);p.prepend(btn);}};\n})();\n\nrequestAnimationFrame(frame);\n</script>", 1),
    ("let vmax=(tune?.speed||35)*(parts.motor?1.13:1);", "let vmax=(tune?.speed||35)*(c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?1:parts.motor?1.13:1);", 1),
    ("Math.abs(d.v)<190&&Array.isArray(d.t)", "Math.abs(d.v)<185&&Array.isArray(d.t)", 1),
    ("mpCarState=function(c){return {airY:", "mpCarState=function(c){return {sport:c.ownedId==='coast-bolide'?'coast-bolide':c.ownedId==='coast-lambo'?'coast-lambo':'',airY:", 1),
    ("Object.assign(c,{kind:d.kind?1:0,t:d.t,mode:'remote'});", "Object.assign(c,{kind:d.kind?1:0,t:d.t,mode:'remote',ownedId:['coast-lambo','coast-bolide'].includes(d.sport)?d.sport:c.ownedId});", 1),
    ("float clearCoat=clamp(.14+.57*coatF+.13*wet,0.,.84);", "float clearCoat=clamp(.12+.61*coatF+.13*wet,0.,.84);", 1),
    ("pow(nh,gloss)*.82+pow(nh,22.)*.14", "pow(nh,gloss)*.88+pow(nh,24.)*.15", 1),
    (".18+.65*fr", ".25+.67*fr", 1),
    ("outc=mix(outc,film,.60);", "outc=mix(outc,film,.82);", 1),
    ("outc=mix(vec3(lum),outc,1.04);", "outc=mix(vec3(lum),outc,.93);", 1),
    ("col*=.87+.18*rnd+.06*detailGrain(q*34.);", "col*=.82+.23*rnd+.10*detailGrain(q*34.);", 1),
    ("(.88+.21*tufts+.13*(detailGrain(P.xz*17.)-.5)*grassDetail)", "(.82+.24*tufts+.12*noise2(mod(P.xz,64.)*.41)+.17*(detailGrain(P.xz*17.)-.5)*grassDetail)", 1),
    ("Coast City 41 · Four Cities", "Coast City 42 · Coast Motors & Realism", 2),
]:
    _a42,_b42=_a42.encode('utf-8'),_b42.encode('utf-8')
    if HTML.count(_a42)!=_n42:raise RuntimeError('42 graphics patch mismatch: '+repr(_a42[:100]))
    HTML=HTML.replace(_a42,_b42,_n42)
# 43: stable vegetation radius, temporal hysteresis for adaptive graphics, shaped grass blades.
for _a43,_b43,_n43 in [
    ("function cc37DrawDistance(){return fps<23?95:fps<34?135:185;}", "function cc43Quality(sample,mode){const q=cc43Quality.state||(cc43Quality.state={avg:30,tier:1,low:0,high:0,up:0,down:0,scaleAt:0});if(Number.isFinite(sample)&&sample>0){q.avg=q.avg*.72+sample*.28;\n const low=q.tier===2?31:21,high=q.tier===0?32:47;\n q.low=q.avg<low?q.low+1:0;q.high=q.avg>high?q.high+1:0;\n if(q.low>=4&&q.tier>0){q.tier--;q.low=q.high=0;}else if(q.high>=9&&q.tier<2){q.tier++;q.low=q.high=0;}\n q.down=q.avg<27?q.down+1:0;q.up=q.avg>53?q.up+1:0;\n }return mode===1?0:q.tier;}\nfunction cc43GrassVisible(o,c){const d2=(o.x-c.e[0])**2+(o.z-c.e[2])**2;const limit=o.cc43GrassOn?68:58;o.cc43GrassOn=d2<limit*limit;return o.cc43GrassOn;}\nfunction cc37DrawDistance(){return [110,155,205][cc43Quality(null,quality)];}", 1),
    ("for(let o of detailChunks)if(fps>30&&cc37Visible(o,c,fps>48?58:34))draw(o.m);", "for(let o of detailChunks)if(cc43GrassVisible(o,c))draw(o.m);", 1),
    ("if(ft>1){fps=frames/ft;if(!mapOpen&&(!quality||quality===2))scale=clamp(scale+(fps<18?-.16:fps<29?-.09:fps>52?.035:0),.43,1);frames=ft=0}", "if(ft>1){fps=frames/ft;if(!mapOpen&&scene==='play'&&!phoneOpen){cc43Quality(fps,quality);const q=cc43Quality.state;if((!quality||quality===2)&&now-q.scaleAt>3000){if(q.down>=3){scale=clamp(scale-.075,.43,1);q.down=0;q.scaleAt=now;}else if(q.up>=8){scale=clamp(scale+.035,.43,1);q.up=0;q.scaleAt=now;}}}frames=ft=0}", 1),
    ("quality===1||!shadowGPU||fps<34||scale<.64", "quality===1||!shadowGPU||cc43Quality(null,quality)<2", 1),
    ("fps<45?230:115", "cc43Quality(null,quality)<2?230:155", 1),
    ("fps<27?82:130", "cc43Quality(null,quality)===0?100:130", 1),
    ("fps<27?38:65", "cc43Quality(null,quality)===0?48:65", 1),
    ("b.tri([px-dx,.045,pz-dz],[px+dx,.045,pz+dz],[px+dz*1.5,h,pz-dx*1.5],col);b.tri([px+dx,.045,pz+dz],[px-dx,.045,pz-dz],[px+dz*1.5,h,pz-dx*1.5],col);", "if(j%3!==2){const rootA=[px-dx,.045,pz-dz],rootB=[px+dx,.045,pz+dz],mid=[px+dz*.65,h*.57,pz-dx*.65],tip=[px+dz*1.5,h,pz-dx*1.5],narrowA=[mid[0]-dx*.55,mid[1],mid[2]-dz*.55],narrowB=[mid[0]+dx*.55,mid[1],mid[2]+dz*.55],shade=col.map(v=>v*.72);b.tri(rootA,rootB,narrowB,shade);b.tri(rootA,narrowB,narrowA,col);b.tri(narrowA,narrowB,tip,col);b.tri(rootB,rootA,narrowB,shade);b.tri(narrowB,rootA,narrowA,col);b.tri(narrowB,narrowA,tip,col);}", 1),
    ("Coast City 42 · Coast Motors & Realism", "Coast City 43 · Stable World", 2),
]:
    _a43,_b43=_a43.encode('utf-8'),_b43.encode('utf-8')
    if HTML.count(_a43)!=_n43:raise RuntimeError('43 graphics patch mismatch: '+repr(_a43[:100]))
    HTML=HTML.replace(_a43,_b43,_n43)
# 44: preflight WebGL 2 shader compatibility, safe WebGL fallback and Ultra graphics profile.
for _a44,_b44,_n44 in [
    ("const gl=cv.getContext('webgl',{alpha:false,antialias:true,depth:true})||cv.getContext('experimental-webgl',{alpha:false,depth:true});\nif(!gl){window.ccBootFail('WebGL ist in dieser WebView nicht verfügbar.');throw Error('WebGL fehlt');}", "// Context selected after shader definitions.", 1),
    ("const preciseFragments=gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER,gl.HIGH_FLOAT);", "function cc44ShaderSource(s,fragment,modern,high=true){\n if(high)s=s.replace('precision mediump float;','precision highp float;').replace(/varying mediump/g,'varying highp');\n if(!modern)return s;\n s=s.replace(/\\battribute\\b/g,'in').replace(/\\bvarying\\b/g,fragment?'in':'out').replace(/\\b(?:texture2D|textureCube)\\b/g,'texture');\n if(fragment)s=s.replace(/\\bgl_FragColor\\b/g,'cc44FragColor').replace(/precision (?:highp|mediump) float;/,m=>m+'\\nout highp vec4 cc44FragColor;');\n return '#version 300 es\\n'+s;\n}\nfunction cc44ChooseContext(){\n const attrs={alpha:false,antialias:true,depth:true,powerPreference:'high-performance'};\n let modern=false,probe=null;\n try{\n  const c=document.createElement('canvas');probe=c.getContext('webgl2',attrs);\n  if(probe){\n   const shaders=[probe.VERTEX_SHADER,probe.FRAGMENT_SHADER].map((t,i)=>{const a=probe.createShader(t);probe.shaderSource(a,cc44ShaderSource(i?fs:vs,!!i,true));probe.compileShader(a);return a;});\n   const p=probe.createProgram();for(const a of shaders)probe.attachShader(p,a);probe.linkProgram(p);\n   modern=shaders.every(a=>probe.getShaderParameter(a,probe.COMPILE_STATUS))&&probe.getProgramParameter(p,probe.LINK_STATUS);\n   for(const a of shaders)probe.deleteShader(a);probe.deleteProgram(p);\n  }\n }catch(e){console.warn('WebGL2 probe:',e.message);}\n finally{if(probe)probe.getExtension('WEBGL_lose_context')?.loseContext();}\n const gl2=modern?cv.getContext('webgl2',attrs):null;\n if(gl2)return {gl:gl2,modern:true};\n return {gl:cv.getContext('webgl',attrs)||cv.getContext('experimental-webgl',attrs),modern:false};\n}\nconst cc44Backend=cc44ChooseContext(),gl=cc44Backend.gl;\nif(!gl){window.ccBootFail('WebGL ist in dieser WebView nicht verfügbar.');throw Error('WebGL fehlt');}\nwindow.ccGraphicsBackend=cc44Backend.modern?'WebGL 2':'WebGL 1';\nconst preciseFragments=gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER,gl.HIGH_FLOAT);", 1),
    ("function shader(t,s){if(preciseFragments&&preciseFragments.precision>0)s=s.replace('precision mediump float;','precision highp float;').replace(/varying mediump/g,'varying highp');let a=gl.createShader(t);", "function shader(t,s){s=cc44ShaderSource(s,t===gl.FRAGMENT_SHADER,cc44Backend.modern,!!(preciseFragments&&preciseFragments.precision>0));let a=gl.createShader(t);", 1),
    ("let cap=quality===2?1800:1250;let dpr=quality===2?Math.min(1.45,window.devicePixelRatio||1):1;", "let cap=quality===3?2600:quality===2?1800:1250;let dpr=quality===3?Math.min(2.0,window.devicePixelRatio||1):quality===2?Math.min(1.45,window.devicePixelRatio||1):1;", 1),
    ("quality=(quality+1)%3;scale=[.85,.55,1][quality];$('quality').textContent='GRAFIK: '+['AUTO','PERFORMANCE','HIGH'][quality]", "quality=(quality+1)%4;scale=[.85,.55,1,1][quality];$('quality').textContent='GRAFIK: '+['AUTO','PERFORMANCE','HIGH','ULTRA'][quality]+' · '+window.ccGraphicsBackend", 1),
    ("(!quality||quality===2)&&now-q.scaleAt>3000", "(quality!==1)&&now-q.scaleAt>3000", 1),
    ("function cc37DrawDistance(){return [110,155,205][cc43Quality(null,quality)];}", "function cc37DrawDistance(){const tier=cc43Quality(null,quality);return quality===3?[125,190,290][tier]:[110,155,205][tier];}", 1),
    ("Math.min(350,cc37DrawDistance()+125)", "Math.min(quality===3?440:350,cc37DrawDistance()+125)", 1),
    ("const size=1536,tex=gl.createTexture()", "const size=cc44Backend.modern?2048:1536,tex=gl.createTexture()", 1),
    ("1.35/1536.", "1.35/2048.", 1),
    ("gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,size,size)", "gl.renderbufferStorage(gl.RENDERBUFFER,cc44Backend.modern?gl.DEPTH_COMPONENT24:gl.DEPTH_COMPONENT16,size,size)", 1),
    ("float clearCoat=clamp(.12+.61*coatF+.13*wet,0.,.84);", "float clearCoat=clamp(.12+.67*coatF+.13*wet,0.,.88);", 1),
    ("outc=mix(vec3(lum),outc,.93);", "outc=mix(vec3(lum),outc,.96);outc=clamp(outc+(outc-.5)*.045,0.,1.);", 1),
    ("Coast City 43 · Stable World", "Coast City 44 · Ultra Graphics", 2),
]:
    _a44,_b44=_a44.encode('utf-8'),_b44.encode('utf-8')
    if HTML.count(_a44)!=_n44:raise RuntimeError('44 graphics patch mismatch: '+repr(_a44[:100]))
    HTML=HTML.replace(_a44,_b44,_n44)

# 45: stable distance budget, depth-safe spatial dithering and clear stunt grounds.
_CC45_PATCHES = [
    ("uniform float fogFar;", "uniform float fogFar;uniform vec2 cc45Fade;"),
    ("'fogFar','scuff'", "'fogFar','cc45Fade','scuff'"),
    ("void main(){if(shadowPass>.5)", "void main(){if(shadowPass<.5&&cc45Fade.y>0.){float vis=1.-smoothstep(cc45Fade.x,cc45Fade.y,length(P.xz-eye.xz));float pattern=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));if(vis<=pattern)discard;}if(shadowPass>.5)"),
    ("function cc37DrawDistance(){const tier=cc43Quality(null,quality);return quality===3?[125,190,290][tier]:[110,155,205][tier];}", "function cc37DrawDistance(){const now=performance.now(),tier=cc43Quality(null,quality),target=(quality===3?[180,235,310]:[150,195,245])[tier]+Math.min(35,Math.abs(car?.v||0)*.20);\n const q=cc37DrawDistance.state||(cc37DrawDistance.state={dist:target,last:now,region:regionIndex});\n if(q.region!==regionIndex){q.dist=target;q.region=regionIndex;q.last=now;}\n const dt=Math.min(.1,Math.max(0,(now-q.last)/1000));q.last=now;q.dist+=(target-q.dist)*(1-Math.exp(-dt*.65));return q.dist;}\nfunction cc45Range(a=0,b=0){gl.uniform2f(U.cc45Fade,a,b);}\nfunction cc45Chunk(o,c,r,pad){const dx=o.x-c.e[0],dz=o.z-c.e[2],d2=dx*dx+dz*dz;if(d2>(r+pad)**2)return false;if(d2<120**2)return true;const fx=c.t[0]-c.e[0],fz=c.t[2]-c.e[2],l=Math.hypot(fx,fz);return l<.01||(dx*fx+dz*fz)/l>-.55*Math.sqrt(d2)-pad;}"),
    ("for(let o of detailChunks)if(cc43GrassVisible(o,c))draw(o.m);", "cc45Range(42,82);for(let o of detailChunks)if(cc45Chunk(o,c,82,32))draw(o.m);cc45Range();"),
    ("for(let o of chunks)if(o.farScenery||o.allEntries||cc37Visible(o,c,o.skyline?Math.max(180,cc37DrawDistance()+100):cc37DrawDistance()+(o.cc37Suburb?40:0)))draw(o.m);", "{const r=cc37DrawDistance();for(let o of chunks){if(o.farScenery||o.allEntries){cc45Range();draw(o.m);continue;}const far=r+(o.skyline?125:o.cc37Suburb?40:0);if(!cc45Chunk(o,c,far,100))continue;cc45Range(Math.max(80,far-85),far);draw(o.m);}cc45Range();}"),
    ("for(let o of cars)if(D(o,p)<(cc43Quality(null,quality)===0?100:130)||scene==='cut')drawCarDamage(o);", "if(scene!=='cut')cc45Range(105,165);for(let o of cars)if(D(o,p)<180||scene==='cut')drawCarDamage(o);cc45Range();"),
    ("for(let o of people)if(D(o,p)<(cc43Quality(null,quality)===0?48:65))human(o,o.phase,o.kind,fallTilt(o));", "cc45Range(48,85);for(let o of people)if(D(o,p)<100)human(o,o.phase,o.kind,fallTilt(o));cc45Range();"),
    ("for(let g of guards)if(D(g,p)<70)human(g,g.phase,4,fallTilt(g));", "cc45Range(48,85);for(let g of guards)if(D(g,p)<100)human(g,g.phase,4,fallTilt(g));cc45Range();"),
    ("drawStreetProps(p);drawNightPools(p,day);", "cc45Range(72,116);drawStreetProps(p,130);cc45Range();drawNightPools(p,day);"),
    ("drawAnimals(p);drawOnlinePlayers(p);", "cc45Range(38,60);drawAnimals(p);cc45Range();drawOnlinePlayers(p);"),
    ("if(!cc34Land(X,Z)||X>175&&X<390||Math.abs(X+1370)<85", "if(!cc34Land(X,Z)||X>175&&X<390||X>-545&&X<-340&&Z>-180&&Z<245||Math.abs(X+1370)<85"),
    ("if(!cc34Land(x,z)||x>175&&x<390||Math.abs(x+1370)<100", "if(!cc34Land(x,z)||x>175&&x<390||x>-545&&x<-340&&z>-180&&z<245||Math.abs(x+1370)<100"),
    ("Coast City 44 · Ultra Graphics", "Coast City 45 · Smooth World"),
]
for _a45,_b45 in _CC45_PATCHES:
    _a45,_b45=_a45.encode('utf-8'),_b45.encode('utf-8')
    if _a45 not in HTML:
        print('45 optional patch not applied:',repr(_a45[:100]),flush=True)
        continue
    HTML=HTML.replace(_a45,_b45)

# 45.1: initialize fade state lazily and use a conservative mobile GL path.
for _a451,_b451 in [
    ("function cc44ChooseContext(){\n const attrs={alpha:false,antialias:true,depth:true,powerPreference:'high-performance'};", "function cc44ChooseContext(){\n const attrs={alpha:false,antialias:false,depth:true,powerPreference:'high-performance'};\n const mode=new URLSearchParams(location.search).get('gpu');\n const mobile=/iPad|iPhone|iPod|Android/i.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);\n if(mode==='1'||(mobile&&mode!=='2'))return {gl:cv.getContext('webgl',attrs)||cv.getContext('experimental-webgl',attrs),modern:false};"),
    ("if(!window.ccReady)fail('3D-Initialisierung nicht abgeschlossen.');},25000)", "if(!window.ccReady&&document.getElementById('bootretry').style.display!=='block')fail('3D-Initialisierung nicht abgeschlossen.');},60000)"),
    ("Coast City 45 · Smooth World", "Coast City 45.1 · Smooth World"),
    ("document.title=dot3D?'COAST CITY · DOT 7.0':'COAST CITY – OneWorld 7.0'", "document.title=dot3D?'COAST CITY · DOT 48':'COAST CITY – OneWorld 48'"),
]:
    HTML=HTML.replace(_a451.encode('utf-8'),_b451.encode('utf-8'))

# 46: reserve the whole stunt park including ramps, landing zones and entrance before mesh generation.
for _a46,_b46 in [
    ("function makeRegion(region){", "function cc46StuntReserve(x,z,margin=0){return x>=-530-margin&&x<=-345+margin&&z>=-160-margin&&z<=220+margin;}\nfunction makeRegion(region){"),
    ("const parkReserved=(x,z,r=0)=>Math.abs(x-parkSite.x)<12+r&&Math.abs(z-parkSite.z)<12+r;", "const parkReserved=(x,z,r=0)=>(region===0&&cc46StuntReserve(x,z,r+8))||(Math.abs(x-parkSite.x)<12+r&&Math.abs(z-parkSite.z)<12+r);"),
    ("function building(b,o,col){", "function building(b,o,col){if(region===0&&(!o.type||o.type==='explore')&&cc46StuntReserve(o.x,o.z,Math.hypot(o.w||0,o.d||0)/2+8))return;"),
    ("if(!cc34Land(x,z)||x>175&&x<390||x>-545&&x<-340&&z>-180&&z<245||x>-535&&x<-350&&z>-165&&z<225", "if(!cc34Land(x,z)||x>175&&x<390||cc46StuntReserve(x,z,24)"),
    ("if(!cc34Land(X,Z)||X>175&&X<390||X>-545&&X<-340&&Z>-180&&Z<245", "if(!cc34Land(X,Z)||X>175&&X<390||cc46StuntReserve(X,Z,24)"),
    ("if(cc37Hash(x,z,41)>cc37Density(x,z)*.68||!cc34Land(x,z)||x>175&&x<390||x>-545&&x<-340&&z>-180&&z<245", "if(cc37Hash(x,z,41)>cc37Density(x,z)*.68||!cc34Land(x,z)||x>175&&x<390||cc46StuntReserve(x,z,24)"),
    ("cc41Build(region,chunks,blocks,roadDist);const cityShadows", "cc41Build(region,chunks,blocks,roadDist);cc50StreetFront(region,chunks,blocks,roadDist,roads,(x,z,r)=>airportReserved(x,z,r)||parkReserved(x,z,r)||beachReserved(x,z,r));if(region===0){for(let i=blocks.length-1;i>=0;i--){const o=blocks[i];if((o.cc33House||o.cc37Suburb||o.type==='explore')&&cc46StuntReserve(o.x,o.z,Math.hypot(o.w||0,o.d||0)/2+4))blocks.splice(i,1);}}const cityShadows"),
    ("Coast City 45.1 · Smooth World", "Coast City 46 · Clear Stuntpark"),
]:
    _a46,_b46=_a46.encode('utf-8'),_b46.encode('utf-8')
    if _a46 not in HTML:
        print('46 patch not applied:',repr(_a46[:100]),flush=True)
        continue
    HTML=HTML.replace(_a46,_b46)

# 47: coastal districts, connected roads, beaches, positional traffic audio and GPS distance.
for _a47,_b47 in [
    ("function cc34Main(){return [[-4250,-2200],[-400,-2200],[195,-1480],[195,1500],[-320,2350],[-4250,2350],[-4550,2050],[-4550,-1900]];}", "function cc47Round(poly){let p=poly;for(let n=0;n<2;n++){const q=[];for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length];q.push([a[0]*.85+b[0]*.15,a[1]*.85+b[1]*.15],[a[0]*.15+b[0]*.85,a[1]*.15+b[1]*.85]);}p=q;}return p;}\nfunction cc34Main(){return cc34Main.p||(cc34Main.p=cc47Round([[-4250,-2200],[-3500,-2260],[-2800,-2130],[-2050,-2250],[-1200,-2140],[-400,-2200],[10,-1850],[195,-1480],[210,-1000],[195,-745],[220,-420],[195,5],[200,450],[195,755],[225,1150],[195,1500],[-100,1980],[-320,2350],[-1200,2390],[-1950,2300],[-2720,2380],[-3450,2290],[-4250,2350],[-4550,2050],[-4470,1400],[-4550,750],[-4430,150],[-4550,-500],[-4460,-1250],[-4550,-1900]]));}\nfunction cc47Towns(){return [{name:'OCEAN BAY',x:-4000,z:1650,key:'oceanbay'},{name:'PALM SHORES',x:-3900,z:-1650,key:'palmshores'},{name:'SUNSET COAST',x:-4050,z:0,key:'sunsetcoast'},{name:'MARINA WEST',x:-2900,z:0,key:'marinawest'},{name:'SANDY POINT',x:-2750,z:1850,key:'sandypoint'},{name:'CORAL BEACH',x:-2600,z:-1750,key:'coralbeach'},{name:'NORTH BAY',x:-1100,z:-1850,key:'northbay'},{name:'ISLAND NORTH',x:555,z:990,key:'islandnorth'},{name:'ISLAND SOUTH',x:555,z:-990,key:'islandsouth'}];}\nfunction cc47Roads(nodes,addNode,road){const existing=nodes.slice();const land=(x,z)=>cc34Land(x,z);function safe(a,b){for(let i=0;i<=12;i++){let t=i/12;if(!land(a.x+(b.x-a.x)*t,a.z+(b.z-a.z)*t))return false;}return true;}for(const [i,c] of cc47Towns().entries()){const ids=[],step=i>=7?62:112;for(let j=0;j<5;j++){let row=[];for(let k=0;k<5;k++){const x=c.x+(k-2)*step+(cc37Hash(i+100,j,k)-.5)*15,z=c.z+(j-2)*step+(cc37Hash(j,i+100,k)-.5)*15;row.push(land(x,z)?addNode(x,z):null);}ids.push(row);}function connect(a,b){if(a!==null&&b!==null&&safe(nodes[a],nodes[b]))road(a,b,0,11);}for(let j=0;j<5;j++)for(let k=0;k<5;k++){if(k)connect(ids[j][k-1],ids[j][k]);if(j)connect(ids[j-1][k],ids[j][k]);if(j&&k&&(j+k+i)%5===0)connect(ids[j-1][k-1],ids[j][k]);}const local=ids.flat().filter(x=>x!==null);let links=0;for(const a of local.slice().sort((a,b)=>Math.hypot(nodes[a].x-c.x,nodes[a].z-c.z)-Math.hypot(nodes[b].x-c.x,nodes[b].z-c.z))){const q=existing.filter(n=>safe(nodes[a],n)).sort((u,v)=>D(u,nodes[a])-D(v,nodes[a]))[0];if(q&&D(q,nodes[a])>3){road(a,q.i,0,16);if(++links>=2)break;}}existing.push(...local.map(i=>nodes[i]));}}\n"),
    ("function cc34Island(){return [[440,-1280],[665,-1280],[750,-1160],[750,1160],[665,1280],[440,1280],[370,1150],[370,-1150]];}", "function cc34Island(){return cc34Island.p||(cc34Island.p=cc47Round([[450,-1280],[560,-1320],[665,-1280],[755,-1160],[735,-850],[765,-500],[720,-160],[755,180],[735,510],[765,850],[710,1160],[620,1310],[480,1290],[390,1190],[375,920],[380,755],[370,440],[385,100],[370,5],[380,-300],[370,-745],[390,-1080]]));}"),
    ("function cc34LandMesh(m){for(const [poly,col] of [[cc34Main(),[.35,.45,.29]],[cc34Island(),[.47,.56,.37]],...cc35Keys().map(p=>[p,[.48,.57,.40]])]){for(let i=1;i<poly.length-1;i++){const a=poly[0],b=poly[i],c=poly[i+1];m.tri([a[0],0,a[1]],[c[0],0,c[1]],[b[0],0,b[1]],col,33.1);}}for(const z of [-745,5,755])m.floor(177,z-14,425,z+14,.004,[.36,.38,.38],1);}", "function cc34LandMesh(m){for(const [poly,col] of [[cc34Main(),[.35,.45,.29]],[cc34Island(),[.47,.56,.37]],...cc35Keys().map(p=>[p,[.48,.57,.40]])]){const cx=poly.reduce((n,p)=>n+p[0],0)/poly.length,cz=poly.reduce((n,p)=>n+p[1],0)/poly.length;const pts=poly.map(p=>{let dx=cx-p[0],dz=cz-p[1],l=Math.max(1,Math.hypot(dx,dz)),w=Math.min(32,l*.18);return [p[0]+dx/l*w,p[1]+dz/l*w];});for(let i=0;i<poly.length;i++){const j=(i+1)%poly.length,a=poly[i],b=poly[j],c=pts[j],d=pts[i];m.tri([cx,0,cz],[b[0],0,b[1]],[a[0],0,a[1]],col,33.1);m.quad([a[0],.006,a[1]],[b[0],.006,b[1]],[c[0],.006,c[1]],[d[0],.006,d[1]],[.83,.75,.56],33.1);}}for(const z of [-745,5,755])m.floor(177,z-14,425,z+14,.014,[.36,.38,.38],1);}"),
    ("if(region===0)cc41Roads(nodes,addNode,road);", "if(region===0){cc41Roads(nodes,addNode,road);cc47Roads(nodes,addNode,road);}"),
    ("function cc41Shops(shops,roadDist){for(const c of cc41Cities())", "function cc41Shops(shops,roadDist){for(const c of [...cc41Cities(),...cc47Towns()])"),
    ("for(const [i,c] of cc41Cities().entries())for(let X=c.x-320;X<=c.x+320;X+=64)", "for(const [i,c] of [...cc41Cities(),...cc47Towns()].entries())for(let X=c.x-320;X<=c.x+320;X+=64)"),
    ("col=pal[i].map(n=>n*(.87+.22*v))", "col=pal[i%pal.length].map(n=>n*(.87+.22*v))"),
    ("chunks.push({x:region===0?-630:-430,z:0,farScenery:true,m:hills.upload()});", "/* mountains removed */"),
    ("if(p.x< -180)draw(sceneryMeshes.mountains,regionIndex===0?-220:0,0,0);", "/* mountains removed */"),
    ("...cc41Cities().map(c=>[c.name,c.x,c.z])", "...[...cc41Cities(),...cc47Towns()].map(c=>[c.name,c.x,c.z])"),
    ("ctx.strokeStyle='#c9be98';ctx.lineWidth=1.3", "ctx.strokeStyle='#e7d3a1';ctx.lineWidth=mini?2:3"),
    ("function tickSound(){if(!soundEnabled||!sound||sound.c.state!=='running')return;try{", "function cc47TrafficAudio(s){const c=s.c;if(!s.cc47){s.cc47=[];for(let i=0;i<5;i++){const osc=c.createOscillator(),gain=c.createGain(),filter=c.createBiquadFilter(),pan=c.createPanner();osc.type='triangle';osc.frequency.value=55;gain.gain.value=0;filter.type='lowpass';filter.frequency.value=500;pan.panningModel='HRTF';pan.distanceModel='inverse';pan.refDistance=4;pan.maxDistance=90;pan.rolloffFactor=1.1;osc.connect(filter);filter.connect(gain);gain.connect(pan);pan.connect(s.fx);osc.start();s.cc47.push({osc,gain,filter,pan});}}const p=actor(),a=car?car.a+gameLookYaw:yaw,fx=Math.sin(a),fz=Math.cos(a),playing=scene==='play'&&!roomAt;const near=playing?cars.filter(o=>o!==car&&Math.abs(o.v||0)>1.2&&D(o,p)<85).sort((a,b)=>D(a,p)-D(b,p)).slice(0,5):[];for(let i=0;i<s.cc47.length;i++){const n=s.cc47[i],o=near[i];if(!o){smoothAudio(n.gain.gain,0,.08);continue;}const dx=o.x-p.x,dz=o.z-p.z,dist=Math.max(1,Math.hypot(dx,dz)),speed=o.v||0,rvx=Math.sin(o.a)*speed-(car?Math.sin(car.a)*(car.v||0):0),rvz=Math.cos(o.a)*speed-(car?Math.cos(car.a)*(car.v||0):0),radial=(dx*rvx+dz*rvz)/dist,doppler=clamp(343/(343+radial),.65,1.5),x=dx*fz-dz*fx,z=-(dx*fx+dz*fz);if(n.pan.positionX){n.pan.positionX.setTargetAtTime(x,c.currentTime,.045);n.pan.positionY.setTargetAtTime(0,c.currentTime,.045);n.pan.positionZ.setTargetAtTime(z,c.currentTime,.045);}else n.pan.setPosition(x,0,z);smoothAudio(n.osc.frequency,(42+Math.abs(speed)*3.2)*doppler,.045);smoothAudio(n.filter.frequency,400+Math.abs(speed)*24,.07);smoothAudio(n.gain.gain,.075*(1-clamp(dist/90,0,1)),.07);}}\nfunction tickSound(){if(!soundEnabled||!sound||sound.c.state!=='running')return;try{try{cc47TrafficAudio(sound);}catch(e){if(!sound.cc47Failed){sound.cc47Failed=true;console.warn('Spatial audio:',e.message);}}"),
    ("function hud(){worldHUD();", "function cc49Remaining(p,t,n,region){const direct=Math.hypot(p.x-t.x,p.z-t.z);if(direct<4)return direct;if(n&&n.region===region&&n.target&&Math.hypot(n.target.x-t.x,n.target.z-t.z)<10&&Number.isFinite(n.L)&&Number.isFinite(n.progress)){return Math.max(direct,Math.max(0,n.L-n.progress));}return direct;}function cc47NavHUD(){let el=document.getElementById('cc47Nav');if(!el){el=document.createElement('div');el.id='cc47Nav';el.style.cssText='position:fixed;top:max(12px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);background:rgba(13,23,37,.9);border:1px solid #c6a0fa;border-radius:12px;padding:8px 14px;color:#e3c9ff;font:bold 15px system-ui;pointer-events:none;z-index:140;white-space:nowrap';$('hud').appendChild(el);}if(!way||scene!=='play'||mapOpen||phoneOpen){el.style.display='none';return;}el.style.display='block';const p=roomAt?roomAt.door:actor();let d=cc49Remaining(p,way,typeof cc38Nav==='undefined'?null:cc38Nav,regionIndex);el.textContent='GPS · '+(d/1000).toFixed(2).replace('.',',')+' km bis zum Ziel';}\nfunction hud(){worldHUD();cc47NavHUD();"),
    ("Coast City 46 · Clear Stuntpark", "Coast City 47 · Coastal World"),
]:
    _a47,_b47=_a47.encode('utf-8'),_b47.encode('utf-8')
    if _a47 not in HTML:
        print('47 patch not applied:',repr(_a47[:100]),flush=True)
        continue
    HTML=HTML.replace(_a47,_b47)

# 48: civilian sidewalk navigation for wide roads, spawn and multiplayer smoothing.
for _a48,_b48 in [
    ("e={u,v,p,len,L:len[len.length-1],id:edges.length}", "e={u,v,p,len,L:len[len.length-1],id:edges.length,w:r.w}"),
    ("return {realWorld,lifeContent,streetProps:usableProps,nodes,roads,edges,ground,", "return {realWorld,lifeContent,streetProps:usableProps,roadDist,nodes,roads,edges,ground,"),
    ("function movePerson(p,dx,dz){", "function cc48Safe(x,z){return !!regionWorld&&regionWorld.roadDist(x,z)>=.55&&clearWalk(x,z);}\nfunction cc48PedSample(e,s,lane=6.7){return sample(e,s,Math.sign(lane||1)*(Math.max(5.5,(e.w||11)/2)+Math.max(1.05,Math.abs(lane)-5.5)));}\nfunction cc48KeepSide(p){if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z)||roomAt)return;if(regionWorld.roadDist(p.x,p.z)>=.55){p.cc48SafePoint={x:p.x,z:p.z};p.cc48Blocked=false;return;}const old=p.cc48SafePoint;if(old&&D(p,old)<6&&cc48Safe(old.x,old.z)){p.x=old.x;p.z=old.z;p.dir=-(p.dir||1);p.cc48Blocked=false;return;}let best=null,dist=Infinity;const origin={x:p.x,z:p.z};if(p.e){for(const offset of [0,5,-5,12,-12,22,-22])for(const side of [1,-1]){const at=clamp((p.s||0)+offset,Math.min(3,p.e.L/2),Math.max(p.e.L-3,p.e.L/2));const q=cc48PedSample(p.e,at,side*7.1);const d=D(origin,q);if(d<dist&&cc48Safe(q.x,q.z)){best={...q,s:at};dist=d;}}}if(!best||dist>35){for(const radius of [3,6,9,12,16,22,30]){for(let i=0;i<12;i++){const a=i*TAU/12,x=p.x+Math.sin(a)*radius,z=p.z+Math.cos(a)*radius;if(cc48Safe(x,z)&&radius<dist){best={x,z};dist=radius;}}if(best&&dist<=radius)break;}}if(best){p.x=best.x;p.z=best.z;if(Number.isFinite(best.s))p.s=best.s;p.cc48SafePoint={x:p.x,z:p.z};p.cc48Blocked=false;}else p.cc48Blocked=true;}\nfunction cc48Sidewalks(){if(roomAt||scene!=='play')return;for(const p of people)cc48KeepSide(p);}\nfunction movePerson(p,dx,dz){if(!roomAt&&people.includes(p)){if(regionWorld.roadDist(p.x+dx,p.z+dz)<.55){p.dir=-(p.dir||1);return;}const x=p.x,z=p.z;if(cc48Safe(x+dx,z))p.x+=dx;if(cc48Safe(p.x,z+dz))p.z+=dz;return;}"),
    ("sample(p.e,ns,6.7+identity.offset)", "cc48PedSample(p.e,ns,6.7+identity.offset)"),
    ("sample(p.e,ahead,l)).find(v=>clearWalk(v.x,v.z))", "cc48PedSample(p.e,ahead,l)).find(v=>cc48Safe(v.x,v.z))"),
    ("sample(p.e,p.s,6.7)", "cc48PedSample(p.e,p.s,6.7)"),
    ("sample(e,s,6.5);if(clearWalk(q.x,q.z))people.push", "cc48PedSample(e,s,6.5);if(cc48Safe(q.x,q.z))people.push"),
    ("sample(e,ss,6.5);if(clearWalk(q.x,q.z))people.push", "cc48PedSample(e,ss,6.5);if(cc48Safe(q.x,q.z))people.push"),
    ("sample(e,s,6.7);if(clearWalk(q.x,q.z)&&people.every", "cc48PedSample(e,s,6.7);if(cc48Safe(q.x,q.z)&&people.every"),
    ("sample(e,v,6.7),dist=D(p,q)", "cc48PedSample(e,v,6.7),dist=D(p,q)"),
    ("if(cc91Sim())pedestrianMotion(dt,before);pursuit(dt);", "cc48Sidewalks();if(cc91Sim())pedestrianMotion(dt,before);pursuit(dt);"),
    ("cc91Tick(dt);cc93Tick(now,dt);", "cc91Tick(dt);cc48Sidewalks();cc93Tick(now,dt);"),
    ("for(let o of people)if(D(o,p)<100)human(o,o.phase,o.kind,fallTilt(o));", "for(let o of people)if(!o.cc48Blocked&&regionWorld.roadDist(o.x,o.z)>=.55&&D(o,p)<100)human(o,o.phase,o.kind,fallTilt(o));"),
    ("for(let o of people)if(D(o,p)<40)draw(shadowModel", "for(let o of people)if(!o.cc48Blocked&&regionWorld.roadDist(o.x,o.z)>=.55&&D(o,p)<40)draw(shadowModel"),
    ("Coast City 47 · Coastal World", "Coast City 48 · Safe Sidewalks"),
]:
    _a48,_b48=_a48.encode('utf-8'),_b48.encode('utf-8')
    if _a48 not in HTML:
        print('48 patch not applied:',repr(_a48[:100]),flush=True)
        continue
    HTML=HTML.replace(_a48,_b48)

# 48.4: locally imported, pre-optimized rigged characters. No network or startup asset dependency.
_ccCharJS=r"""
/* Classic 48.4: optional, locally imported, pre-baked character pack. No extra WebGL context. */
(function(){
 const names=['','','','Jannick, das Würstchen'];
 function makeJannick(){
 const pos=[],nor=[],colors=[],bones=[],indices=[],PI=Math.PI,TAU=PI*2;
 const joints=[{p:-1,o:[0,0,0]},{p:0,o:[0,1.01,0]},{p:1,o:[.155,1.25,0]},{p:2,o:[.415,1.25,0]},{p:3,o:[.645,1.25,0]},{p:1,o:[-.155,1.25,0]},{p:5,o:[-.415,1.25,0]},{p:6,o:[-.645,1.25,0]},{p:0,o:[.083,.77,0]},{p:8,o:[.083,.44,0]},{p:9,o:[.083,.13,0]},{p:0,o:[-.083,.77,0]},{p:11,o:[-.083,.44,0]},{p:12,o:[-.083,.13,0]},{p:3,o:[.54,1.25,0]},{p:6,o:[-.54,1.25,0]},{p:9,o:[.083,.28,0]},{p:12,o:[-.083,.28,0]}];
 // Additional wrist/ankle articulation: ordered parent chain through existing hand/foot bones.
 const extraJoints=[14,15,16,17];
 const rot=(v,x=0,y=0,z=0)=>{let [a,b,c]=v,co=Math.cos(x),si=Math.sin(x);[b,c]=[b*co-c*si,b*si+c*co];co=Math.cos(y);si=Math.sin(y);[a,c]=[a*co+c*si,-a*si+c*co];co=Math.cos(z);si=Math.sin(z);return [a*co-b*si,a*si+b*co,c];};
 function shape(c,s,col,j,axis='y',straight=0,tilt=0,detail=12,noise=0){
  const n=detail,m=detail*2,base=pos.length;
  for(let i=0;i<=n;i++)for(let k=0;k<=m;k++){
   const p=i*PI/n,t=k*TAU/m,d=[Math.sin(p)*Math.cos(t),Math.cos(p),Math.sin(p)*Math.sin(t)];
   let v=d.map((q,a)=>q*s[a]),no=d.map((q,a)=>q/s[a]);
   v[1]+=Math.sign(d[1])*straight;
   if(axis==='x'){v=rot(v,0,0,PI/2);no=rot(no,0,0,PI/2);}
   if(tilt){v=rot(v,0,0,tilt);no=rot(no,0,0,tilt);}
   pos.push(v.map((q,a)=>q+c[a]));const l=Math.hypot(...no)||1;nor.push(no.map(q=>q/l));bones.push(j);
   const variation=noise*Math.sin(i*12.9898+k*78.233+c[0]*29+c[1]*53);
   colors.push(...col.map(q=>Math.round(Math.max(0,Math.min(255,q+variation)))));
  }
  for(let i=0;i<n;i++)for(let k=0;k<m;k++){const a=base+i*(m+1)+k,b=a+m+1;indices.push(a,a+1,b,a+1,b+1,b);}
 }
 const ell=(c,s,col,j,tilt=0,detail=8,noise=0)=>shape(c,s,col,j,'y',0,tilt,detail,noise);
 const cap=(c,r,len,col,j,axis='y',noise=7)=>shape(c,[r,r,r],col,j,axis,Math.max(0,len/2-r),0,12,noise);
 // A continuous curved sausage casing: irregular browning, pores and curved grill bands.
 {
 const base=pos.length,n=40,m=48;
 for(let i=0;i<=n;i++)for(let k=0;k<=m;k++){
  const p=i*PI/n,t=k*TAU/m,h=Math.cos(p),w=Math.pow(Math.max(0,Math.sin(p)),.47);
  const y=1.18+.45*h,cx=.035*h+.025*h*h,wrinkle=(.0035*Math.sin(38*p+2*Math.cos(t))*Math.exp(-((h-.58)**2)/.08)+.0018*Math.sin(19*p+4*t));
  const radius=.185*w+wrinkle*w,dx=Math.cos(t),dz=Math.sin(t);
  const grain=Math.sin(i*139.17+k*83.21)*Math.sin(i*17.37-k*67.23);
  const bump=.0019*grain*w;
  pos.push([cx+(radius+bump)*dx,y,(radius*.95+bump)*dz]);
  const ny=Math.sign(h)*Math.pow(Math.abs(h),3.7)*1.5,l=Math.hypot(dx,ny,dz/.95)||1;
  nor.push([dx/l,ny/l,dz/.95/l]);bones.push(1);
  const wave=Math.sin((y+.065*dx+.028*Math.sin(t))*TAU/ .135);
  const grill=Math.max(0,(wave-.72)/.28)*Math.max(0,Math.min(1,(1.39-y)/.10))* (.42+.58*Math.abs(dz));
  const roast=15*Math.sin(t*5+p*7)+10*Math.sin(t*13-p*16)+grain*16;
  const speck=grain>.83?18:0;
  colors.push(...[207+roast-grill*81-speck,102+roast*.72-grill*55-speck,50+roast*.38-grill*26-speck*.5].map(q=>Math.round(Math.max(0,Math.min(255,q)))));
 }
 for(let i=0;i<n;i++)for(let k=0;k<m;k++){const a=base+i*(m+1)+k,b=a+m+1;indices.push(a,a+1,b,a+1,b+1,b);}
 }
 ell([.060,1.633,0],[.047,.018,.042],[116,62,38],1,0,9);
 for(let i=-2;i<=2;i++)ell([.06+i*.018,1.666,0],[.019,.051,.030],[170,67,30],1,-i*.24,8,7);
 // Friendly sculpted face, with continuous features following the curved casing.
 const faceStart=pos.length;
 const eyeLayerRanges=[];
 function stableEyeLayer(center,depth,render){
  const first=pos.length;render();
  for(let i=first;i<pos.length;i++){
   const v=pos[i];v[2]=faceSurface(v[0],v[1])+depth+(v[2]-center)*.5;
  }
  eyeLayerRanges.push([first,pos.length]);
 }
 function faceSurface(x,y){
  const h=Math.max(-.99,Math.min(.99,(y-1.18)/.45)),cx=.035*h+.025*h*h,r=.185*Math.pow(Math.sqrt(1-h*h),.47);
  return .95*Math.sqrt(Math.max(.0001,r*r-(x-cx)*(x-cx)));
 }
 function faceVertex(x,y,z,col){
  pos.push([x,y,z]);nor.push([0,0,1]);bones.push(1);colors.push(...col.map(q=>Math.round(q)));
 }
 // Smooth tapered brow ribbons instead of disconnected eyebrow beads.
 function brow(sg){
  const base=pos.length,N=20,M=8;
  for(let i=0;i<=N;i++){
   const t=i/N,u=t*2-1,x=.046+sg*(.065+.045*u),y=1.566+.025*(1-u*u)-.007*u;
   const width=.013*Math.pow(Math.max(.001,Math.sin(PI*t)),.55);
   for(let j=0;j<=M;j++){
    const f=j/M*TAU,yy=y+width*Math.cos(f),zz=faceSurface(x,yy)+.010+width*.65*Math.sin(f);
    pos.push([x,yy,zz]);nor.push([0,Math.cos(f),Math.sin(f)]);bones.push(1);colors.push(77+8*Math.sin(f)**2,34,19);
   }
  }
  for(let i=0;i<N;i++)for(let j=0;j<M;j++){const v=base+i*(M+1)+j,w=v+M+1;indices.push(v,v+1,w,v+1,w+1,w);}
 }
 for(const sg of [-1,1]){
  const x=.044+sg*.067,y=1.504,z=faceSurface(x,y);
  // Warm skin-colored eyelid, then rounded white, iris and pupil.
  stableEyeLayer(z-.004,-.007,()=>ell([x,y,z-.004],[.061,.070,.035],[188,83,39],1,-sg*.10,14,3));
  stableEyeLayer(z+.016,.014,()=>ell([x,y,z+.016],[.053,.060,.026],[255,245,226],1,-sg*.10,14,1));
  const ix=x+.004,iy=y-.003,iz=z+.039;
  stableEyeLayer(iz,.028,()=>ell([ix,iy,iz],[.031,.034,.010],[72,42,23],1,0,12,2));
  stableEyeLayer(iz+.006,.035,()=>ell([ix,iy,iz+.006],[.026,.029,.009],[146,85,32],1,0,12,6));
  stableEyeLayer(iz+.014,.043,()=>ell([ix,iy,iz+.014],[.014,.020,.006],[27,22,17],1,0,10));
  stableEyeLayer(iz+.020,.049,()=>ell([ix-.009,iy+.012,iz+.020],[.009,.010,.0035],[255,252,239],1,0,7));
  stableEyeLayer(iz+.019,.048,()=>ell([ix+.011,iy-.010,iz+.019],[.0035,.004,.002],[255,220,174],1,0,5));
  brow(sg);
  const cheekX=.044+sg*.105,cheekY=1.414;
  ell([cheekX,cheekY,faceSurface(cheekX,cheekY)-.012],[.035,.030,.025],[211,95,48],1,-sg*.20,11,3);
 }
 // Small integrated nose, not a protruding ball.
 ell([.045,1.451,faceSurface(.045,1.451)+.003],[.029,.025,.028],[216,105,51],1,0,13,3);
 // Curved mouth patch follows the sausage surface. Broad smile, tapered corners.
 function smilePatch(kind){
  const base=pos.length,N=32,M=12;
  for(let i=0;i<=N;i++){
   const u=-1+2*i/N,x=.044+.089*u;
   const top=1.419+.016*u*u,bottom=1.351+.084*u*u;
   for(let j=0;j<=M;j++){
    const v=j/M;let y,z,col;
    if(kind==='rim'){
     const pad=.008*Math.sqrt(Math.max(0,1-u*u));
     y=(bottom-pad)*(1-v)+(top+pad)*v;z=faceSurface(x,y)+.010;
     col=[177+16*v,65+13*v,30+8*v];
    }else{
     y=bottom+(top-bottom)*v;z=faceSurface(x,y)+.015;
     col=[48+12*v,16+4*v,13+2*v];
    }
    faceVertex(x,y,z,col);
   }
  }
  for(let i=0;i<N;i++)for(let j=0;j<M;j++){const v=base+i*(M+1)+j,w=v+M+1;indices.push(v,w,v+1,v+1,w,w+1);}
 }
 smilePatch('rim');smilePatch('mouth');
 // Single curved ivory tooth row; softly shaped rather than a row of spheres.
 {
 const base=pos.length,N=24;
 for(let i=0;i<=N;i++){
  const u=-1+2*i/N,x=.044+.070*u,top=1.415+.010*u*u,depth=.014*Math.sqrt(Math.max(0,1-u*u));
  for(let j=0;j<=3;j++){
   const y=top-depth*j/3,z=faceSurface(x,y)+.019+.002*Math.sin(PI*j/3);
   faceVertex(x,y,z,[250-8*j/3,237-9*j/3,210-8*j/3]);
  }
 }
 for(let i=0;i<N;i++)for(let j=0;j<3;j++){const v=base+i*4+j,w=v+4;indices.push(v,v+1,w,v+1,w+1,w);}
 }
 // A subtle tongue in the bottom of the smile.
 ell([.044,1.366,faceSurface(.044,1.366)+.015],[.039,.010,.006],[205,78,67],1,0,12,3);
 const faceEnd=pos.length;
 // Seat the relief directly into the curved casing; preserve only shallow sculpted detail.
 for(let j=faceStart;j<faceEnd;j++){if(eyeLayerRanges.some(r=>j>=r[0]&&j<r[1]))continue;const v=pos[j],surface=faceSurface(v[0],v[1]);v[2]=surface+Math.max(-.035,Math.min(.027,(v[2]-surface)*.60-.005));}
 // Red Wurst City neckerchief with a small cream W and tied ends.
 ell([.01,1.298,0],[.202,.037,.184],[154,35,28],1,.035,14,4);
 {
 const base=pos.length;const pts=[[-.169,1.293,.106],[.18,1.293,.106],[.012,1.125,.192],[-.10,1.245,.168],[.11,1.245,.168],[.012,1.245,.198]];
 pts.forEach((v,i)=>{pos.push(v);nor.push([0,.05,1]);bones.push(1);colors.push(184+i*4,44+i*2,35+i*2);});
 for(const tri of [[0,3,5],[0,5,1],[1,5,4],[3,2,5],[5,2,4]]){indices.push(...tri.map(i=>base+i),...tri.slice().reverse().map(i=>base+i));}
 }
 for(const [x,y,z,tilt] of [[-.036,1.233,.199,.30],[-.009,1.233,.202,-.30],[.018,1.233,.202,.30],[.045,1.233,.197,-.30]])ell([x,y,z],[.009,.028,.004],[250,218,168],1,tilt,5);
 ell([.205,1.29,.013],[.048,.038,.05],[168,36,29],1,0,9,4);
 ell([.255,1.32,.006],[.07,.024,.034],[188,45,33],1,.52,9,4);
 ell([.25,1.25,.006],[.06,.023,.033],[182,42,30],1,-.60,9,4);
 const bread=[211,145,67],pale=[250,215,146],rim=[157,89,35];
 for(const sg of [1,-1]){
  const a=sg===1?2:5,b=a+1,h=a+2,u=sg===1?8:11,k=u+1,f=u+2;
  cap([sg*.30,1.25,0],.064,.32,bread,a,'x',9);ell([sg*.415,1.25,0],[.069,.065,.065],bread,b,0,10,5);cap([sg*.49,1.25,0],.055,.18,[221,154,75],b,'x',9);cap([sg*.59,1.25,0],.052,.17,[221,154,75],sg===1?14:15,'x',9);
  ell([sg*.665,1.25,0],[.055,.048,.048],bread,h,0,8,7);
  for(const [x,j] of [[.235,a],[.32,a],[.47,b],[.55,b],[.62,b]])for(const [col,z,w] of [[rim,.057,.043],[pale,.062,.032]])ell([sg*x,1.25,z],[.012,w,.008],col,j,-.56*sg,4,3);
  cap([sg*.083,.595,0],.066,.36,bread,u,'y',9);ell([sg*.083,.44,0],[.068,.068,.064],bread,k,0,10,5);cap([sg*.083,.36,0],.057,.20,[221,154,75],k,'y',9);cap([sg*.083,.21,0],.054,.19,[221,154,75],sg===1?16:17,'y',9);
  for(const [y,j] of [[.70,u],[.58,u],[.47,u],[.36,k],[.23,k]])for(const [col,z,w] of [[rim,.058,.045],[pale,.064,.034]])ell([sg*.083,y,z],[w,.013,.008],col,j,-.49,4,3);
  ell([sg*.083,.072,.054],[.087,.043,.147],[238,225,199],f,0,10);
  ell([sg*.083,.115,.045],[.078,.077,.13],[178,49,32],f,0,12,4);
  ell([sg*.083,.118,.128],[.074,.042,.058],[245,230,204],f,0,8);
  for(const z of [.015,.048,.081])ell([sg*.083,.178-Math.abs(z-.025)*.25,z],[.043,.008,.009],[245,233,211],f,0,6);
  ell([sg*.083,.166,-.044],[.060,.027,.039],[240,222,193],f,0,9);
 }
 const anchorStart=pos.length;
 for(const v of [[0,1.27,0],[.10,1.27,0],[0,1.37,0],[0,1.27,.10]]){pos.push(v);nor.push([0,1,0]);bones.push(1);colors.push(0,0,0);}
 const n=pos.length,clips={},rad=PI/180;
 function bake(name,count){
  const data=new Int16Array(count*n*6);
  for(let frame=0;frame<count;frame++){
   const t=frame/count*TAU,angles=joints.map(()=>[0,0,0]),set=(j,x=0,y=0,z=0)=>angles[j]=[x*rad,y*rad,z*rad];
   let bob=0;
   for(const sg of [1,-1]){
    const a=sg===1?2:5,b=a+1,u=sg===1?8:11,k=u+1,f=u+2,sw=Math.sin(t)*sg,wr=sg===1?14:15,an=sg===1?16:17;
    set(wr,0,0,0);set(an,0,0,0);
    set(a,0,0,-sg*78);set(b,0,0,-sg*8);
    if(name==='idle'){set(a,2*Math.sin(t+sg),0,-sg*(78+3*Math.sin(t+sg)));set(b,0,0,-sg*(8+2*Math.cos(t)));}else if(name==='walk'||name==='run'){
     const amp=name==='walk'?25:48;set(a,-sw*amp*.85,0,-sg*78);set(b,-Math.max(0,sw)*amp*.92,sg*8*sw,-sg*(17+8*Math.cos(t)));set(wr,sw*14,sg*10*sw,0);set(u,sw*amp);set(k,Math.max(0,-sw)*amp*1.35);set(an,-sw*13);set(f,-Math.max(0,-sw)*amp*.25+sw*11);bob=.025*Math.abs(Math.sin(t));
    }else if(name==='aim'||name==='recoil'){
     const kick=name==='recoil'?10*Math.sin(PI*frame/Math.max(1,count-1)):0;set(a,-kick,-sg*(sg===1?72:82),-sg*13);set(b,0,-sg*25,sg*8);
    }else if(name==='drawGear'){
     const q=frame/Math.max(1,count-1),ease=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v);};
     const reach=ease(q/.40),front=ease((q-.43)/.57);
     if(sg===1){set(a,-5.5*reach*(1-front),reach*(65-137*front),-78+reach*(60.5+4.5*front));set(b,0,reach*(116-141*front),.5*reach+7.5*front);set(wr,0,-8*front,0);}
     else{set(a,0,82*front,78-65*front);set(b,0,25*front,-8*front);set(wr,8*front,0,0);}
    }else if(name==='jump'){
     const u0=frame/Math.max(1,count-1),ease=q=>{q=Math.max(0,Math.min(1,q));return q*q*(3-2*q);};
     const lift=ease(u0/.26)*(1-ease((u0-.66)/.34)),launch=Math.sin(PI*Math.min(1,u0/.42)),asym=sg===1?1:.70;
     set(a,-55*lift-18*launch,sg*8*lift,-sg*(78-22*lift));
     set(b,-36*lift,0,-sg*(8+13*lift));set(wr,18*lift,sg*12*lift,0);set(u,-40*lift*asym);set(k,72*lift*asym);set(an,-15*lift*asym);set(f,-22*lift*asym);
    }else if(name==='dance'){
     const beat=4*t,hit=Math.sin(beat+sg*PI/2),lift=Math.max(0,hit),cross=Math.sin(2*t);set(a,-35*hit,sg*32*cross,-sg*(52+44*Math.sin(beat+sg)));set(b,-24*lift,sg*18,sg*(25+38*Math.cos(beat)));set(u,38*hit,sg*12*cross,sg*(12+15*lift));set(k,55*lift);set(f,-18*lift);bob=.075*Math.pow(Math.abs(Math.sin(beat)),2);
    }
   }
   if(name==='idle')set(1,2.2*Math.sin(t),8*Math.sin(t),3.2*Math.cos(t));else if(name==='dance')set(1,9*Math.sin(4*t),24*Math.sin(2*t),12*Math.sin(4*t));else if(name==='walk'||name==='run')set(1,0,0,1.8*Math.sin(t));
   // Build joint affine transforms once per frame, then bake each original vertex.
   const mats=[],origins=[];
   for(const j of [0,1,2,3,14,4,5,6,15,7,8,9,16,10,11,12,17,13]){
    const bone=joints[j],r=angles[j],p=({4:14,7:15,10:16,13:17})[j]??bone.p,cols=[[1,0,0],[0,1,0],[0,0,1]].map(v=>rot(v,...r));
    const mul=(m,v)=>[0,1,2].map(a=>m[0][a]*v[0]+m[1][a]*v[1]+m[2][a]*v[2]);
    if(p<0){mats[j]=cols;origins[j]=bone.o.slice();}
    else{mats[j]=cols.map(v=>mul(mats[p],v));const delta=mul(mats[p],bone.o.map((v,a)=>v-joints[p].o[a]));origins[j]=delta.map((v,a)=>v+origins[p][a]);}
   }
   for(let i=0;i<n;i++){
    const j=bones[i],m=mats[j],v=pos[i].map((q,a)=>q-joints[j].o[a]),normal=nor[i],o=origins[j],start=(frame*n+i)*6;
    for(let a=0;a<3;a++){
     const x=m[0][a]*v[0]+m[1][a]*v[1]+m[2][a]*v[2]+o[a]+(a===1?bob:0);
     const y=m[0][a]*normal[0]+m[1][a]*normal[1]+m[2][a]*normal[2];
     data[start+a]=Math.round(x*1000);data[start+a+3]=Math.round(Math.max(-1,Math.min(1,y))*32767);
    }
   }
  }
  clips[name]={count,data};
 }
 for(const [name,count] of [['idle',32],['walk',24],['run',24],['aim',1],['recoil',10],['dance',64],['jump',32],['drawGear',28]])bake(name,count);
 if(n>=65536||indices.some(i=>i<0||i>=n))throw Error('Jannick mesh index range');
 return {n,ix:new Uint16Array(indices),colors:new Uint8Array(colors),clips,seams:[],bones:new Uint8Array(bones),wcLiving:true,faceStart,faceEnd,anchorStart,gpu:null,name:'Jannick, das Würstchen',frame:''};
}
 let jannick=null;
 function modelAt(i){if(i!==3)return null;return jannick||(jannick=makeJannick());}

 let models=[],selection=3,failed=false,loading=false;
 try{selection=localStorage.getItem('ccchar-choice')==='-1'?-1:3;}catch(_){}
 const dbName='CoastCityCharacterPackV1';
 function db(){return new Promise((ok,no)=>{const r=indexedDB.open(dbName,1);r.onupgradeneeded=()=>r.result.createObjectStore('packs');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);});}
 async function store(buffer){const d=await db();await new Promise((ok,no)=>{const t=d.transaction('packs','readwrite');t.objectStore('packs').put(buffer,'active');t.oncomplete=ok;t.onerror=()=>no(t.error);t.onabort=()=>no(t.error);});d.close();}
 async function restore(){const d=await db();const b=await new Promise((ok,no)=>{const r=d.transaction('packs','readonly').objectStore('packs').get('active');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);});d.close();return b;}
 function parse(buffer){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength<20||buffer.byteLength>18000000)throw Error('Ungültige CharacterPack-Datei.');
  const v=new DataView(buffer),magic=new TextDecoder().decode(new Uint8Array(buffer,0,8));if(magic!=='CCCHAR1\n')throw Error('Bitte CoastCity-CharacterPack.ccpack auswählen.');
  const len=v.getUint32(8,true),base=12+len;if(len>20000||base>buffer.byteLength)throw Error('Ungültiger Header.');
  const h=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,12,len)));if(h.version!==1||!Array.isArray(h.models)||h.models.length!==3)throw Error('Nicht unterstützte Figuren.');
  const part=(o,n)=>{if(!Number.isInteger(o)||o<0||!Number.isInteger(n)||n<0||base+o+n>buffer.byteLength)throw Error('Datei ist unvollständig.');return buffer.slice(base+o,base+o+n);};
  return h.models.map((m,i)=>{
   const n=m.vertices,tri=m.triangles;if(!Number.isInteger(n)||n<10||n>15000||!Number.isInteger(tri)||tri<10||tri>25000)throw Error('Modell zu groß.');
   const ix=new Uint16Array(part(m.indices,tri*6)),colors=new Uint8Array(part(m.colors,n*3));if(ix.some(k=>k>=n))throw Error('Ungültiges Mesh.');
   const clips={};for(const k of ['idle','walk','run','aim','recoil','dance']){const c=m.clips[k];if(!c&&['aim','recoil','dance'].includes(k))continue;if(!c||!Number.isInteger(c.frames)||c.frames<1||c.frames>40)throw Error('Animation fehlt.');clips[k]={count:c.frames,data:new Int16Array(part(c.offset,n*12*c.frames))};}
   // Group coincident vertices with compatible normals once, preserve sharp creases.
   const groups=new Map(),rest=clips.idle.data;
   for(let j=0;j<n;j++){const k=j*6,key=[rest[k],rest[k+1],rest[k+2]].map(v=>Math.round(v/5)).join(',');if(!groups.has(key))groups.set(key,[]);groups.get(key).push(j);}
   const seams=Array.from(groups.values()).filter(g=>g.length>1&&g.length<=32);
   return {n,ix,colors,clips,seams,gpu:null,name:names[i],frame:''};
  });
 }
 function dispose(){for(const m of models)if(m.gpu){gl.deleteBuffer(m.gpu.b);gl.deleteBuffer(m.gpu.i);}bound=null;}
 function install(buffer){const next=parse(buffer);dispose();models=next;failed=false;if(selection<0&&localStorage.getItem('ccchar-choice')===null)selection=0;updateChoice();status.textContent=models.every(m=>m.clips.aim&&m.clips.recoil)?'3 Figuren mit Arm-Animationen bereit.':'3 Figuren bereit. Zusätzliche Armposen werden automatisch geladen.';refresh();}
 function updateChoice(){try{localStorage.setItem('ccchar-choice',String(selection));}catch(_){}if(selection>=0&&expansion)expansion.avatar=selection===3?0:3+selection;}
 function gpu(m){if(m.gpu)return m.gpu;const b=gl.createBuffer(),i=gl.createBuffer(),verts=new Float32Array(m.n*10);if(!b||!i)throw Error('Grafikspeicher fehlt.');for(let j=0;j<m.n;j++){const k=j*10;verts[k+6]=m.colors[j*3]/255;verts[k+7]=m.colors[j*3+1]/255;verts[k+8]=m.colors[j*3+2]/255;verts[k+9]=0;}
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,m.ix,gl.STATIC_DRAW);gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,verts.byteLength,gl.DYNAMIC_DRAW);bound=null;return m.gpu={b,i,verts};}
 // IV: per-character locomotion transition state; never share gait state between players.
 const ivGaitStates=new WeakMap(),ivNPCStride=new WeakMap();
 function ivClipFrame(c,phase,res=16){
  const f=((Number.isFinite(phase)?phase:0)%1+1)%1*c.count,step=Math.floor(f),frac=f-step;
  return {step,next:(step+1)%c.count,blend:Math.round(frac*res)/res};
 }
 function ivLocomotion(p,clip,phase,speed,now){
  if(!p||typeof p!=='object')return {clip,phase,transition:null};
  let st=ivGaitStates.get(p);
  if(!st){st={clip,phase,at:now,from:null};ivGaitStates.set(p,st);}
  if(clip==='walk'||clip==='run')clip=st.clip==='run'?(speed>4.6?'run':'walk'):(speed>5.3?'run':'walk');
  if(clip!==st.clip){st.from={clip:st.clip,phase:st.phase};st.at=now;st.clip=clip;}
  st.phase=phase;
  const t=Math.max(0,Math.min(1,(now-st.at)/180));
  if(t>=1)st.from=null;
  const transition=st.from?{...st.from,weight:Math.round((1-t*t*(3-2*t))*16)/16}:null;
  return {clip,phase,transition};
 }
 // Separate damped spring per actor, driven by braking, turning and a quiet breathing motion.
 const wcHeadStates=new WeakMap();
 function wcHeadMotion(p,speed,yaw,now,mode,amount){
  if(!p||typeof p!=='object')return [0,0];
  let st=wcHeadStates.get(p);
  if(!st||now-st.at>350){st={at:now,speed,yaw,x:0,z:0,vx:0,vz:0,mode};wcHeadStates.set(p,st);}
  const dt=clamp((now-st.at)/1000,0,.05);
  if(dt>.0001){
   const accel=clamp((speed-st.speed)/dt,-15,15),turn=Math.atan2(Math.sin(yaw-st.yaw),Math.cos(yaw-st.yaw))/dt;
   const alive=mode==='lie'?0:amount>.15?.48:1,rest=clamp(1-speed/5,0,1),moving=1-rest;
   const targetX=alive*(.14*Math.sin(now*.0034)*rest+.16*Math.sin(now*.010)*moving-.023*accel+(mode==='jump'?-.16:0));
   const targetZ=alive*(.17*Math.sin(now*.0028+1)*rest+.20*Math.sin(now*.0077)*moving-.044*clamp(turn,-6,6));
   if(mode!==st.mode){if(mode==='land')st.vx+=2.9;else if(mode==='jump')st.vx-=2.2;}
   const steps=Math.max(1,Math.ceil(dt/.008)),h=dt/steps;
   for(let i=0;i<steps;i++){
    st.vx+=(78*(targetX-st.x)-6.5*st.vx)*h;st.x=clamp(st.x+st.vx*h,-.43,.43);
    st.vz+=(78*(targetZ-st.z)-6.5*st.vz)*h;st.z=clamp(st.z+st.vz*h,-.43,.43);
   }
   st.at=now;st.speed=speed;st.yaw=yaw;st.mode=mode;
  }
  return [Math.round(st.x*1000)/1000,Math.round(st.z*1000)/1000];
 }
 function drawModel(m,clip,phase,x,y,z,a,tilt,gesture=0,recoil=0,poseMode='stand',size=unit,action=0,roll=0,transition=null,wobble=[0,0]){
  const g=gpu(m),c=m.clips[clip],frame=ivClipFrame(c,phase,clip==='dance'?32:16),step=frame.step,blend=frame.blend,prev=transition&&transition.weight>0?m.clips[transition.clip]:null,pf=prev?ivClipFrame(prev,transition.phase):null,tw=pf?transition.weight:0,pose=m.clips.aim?.data,fx=m.clips.recoil;gesture=pose?Math.round(clamp(gesture,0,1)*16)/16:0;const ri=fx?Math.min(fx.count-1,Math.floor(clamp(recoil,0,1)*(fx.count-1))):0,k=clip+':'+step+':'+blend+':'+gesture+':'+ri+':'+poseMode+':'+Math.round(action*((poseMode==='jump'||poseMode==='land')?32:12))+(pf?':'+transition.clip+':'+pf.step+':'+pf.blend+':'+tw:'')+(m.wcLiving?':'+wobble.join(','):'');
  gl.bindBuffer(gl.ARRAY_BUFFER,g.b);if(m.frame!==k){const v=g.verts,data=c.data,start=step*m.n*6,next=((step+1)%c.count)*m.n*6;for(let j=0;j<m.n;j++){const o=j*10,p=start+j*6,q=next+j*6;for(let a=0;a<6;a++){let n=data[p+a]*(1-blend)+data[q+a]*blend;if(pf){const off=j*6+a,from=prev.data[pf.step*m.n*6+off]*(1-pf.blend)+prev.data[pf.next*m.n*6+off]*pf.blend;n=n*(1-tw)+from*tw;}if(gesture){const i=j*6+a,base=m.clips.idle.data[i],delta=pose[i]-base;const kick=fx?fx.data[ri*m.n*6+i]-pose[i]:0;n+=gesture*(delta+kick);}v[o+a]=n/(a<3?1000:32767);}
   // Approximate whole-body action poses on the imported mesh, never switch character.
   let X=v[o],Y=v[o+1],Z=v[o+2],N=v[o+4],F=v[o+5];
   if(poseMode==='seat'||poseMode==='entry'){
    const b=poseMode==='seat'?1:clamp(action,0,1),hip=.86,weight=clamp((hip+.08-Y)/.16,0,1)*b;
    if(weight>0){const u=Math.max(0,hip-Y),fy=hip-Math.max(0,u-.39),fz=Z+Math.min(u,.39);v[o+1]=mix(Y,fy,weight)-.36*b;v[o+2]=mix(Z,fz,weight);v[o+4]=mix(N,Math.abs(F),weight);v[o+5]=mix(F,-N,weight);}else v[o+1]-=.36*b;
   }else if((poseMode==='jump'&&clip!=='jump')||poseMode==='land'){
    // Keep feet anchored during landing; articulated leg and arm arcs in the air.
    const u=clamp(action,0,1),air=poseMode==='jump',smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t);};
    const tuck=air?smooth(u/.30)*(1-smooth((u-.56)/.44)):u;
    const leg=clamp((.88-Y)/.72,0,1),foot=clamp((.20-Y)/.16,0,1);
    const arm=clamp((Math.abs(X)-.15)/.18,0,1)*clamp((Y-.60)/.20,0,1)*clamp((1.57-Y)/.23,0,1);
    const side=X>0?1:-1,asym=side>0?1:.76;
    if(air){
     const hip=.88,dy=Y-hip,theta=tuck*(.25+.17*asym)*clamp((hip-Y)/.22,0,1),ct=Math.cos(theta),st=Math.sin(theta);
     v[o+1]=hip+dy*ct+Z*st+.045*tuck*leg;
     v[o+2]=Z*ct-dy*st-.17*tuck*foot;
     v[o+4]=N*ct+F*st;v[o+5]=F*ct-N*st;
     const swing=Math.sin(Math.PI*u),reach=arm*swing;
     v[o+1]+=reach*.15;v[o+2]+=reach*(.18+side*.045);
    }else{
     // Compress the body above the planted soles instead of moving the model through the ground.
     v[o+1]=Y*(1-(m.wcLiving?.16:.11)*tuck);
     v[o+2]+=tuck*(.16*Math.sin(Math.PI*clamp(Y/.90,0,1))+.045*clamp((Y-.9)/.6,0,1));
     v[o+1]+=arm*tuck*.09;v[o+2]+=arm*tuck*.20;
    }
   }else if(['ambientPhone','ambientChat','ambientWave','ambientLook'].includes(poseMode)){
    const hand=clamp((X-.14)/.23,0,1)*clamp((Y-.63)/.32,0,1)*clamp((1.65-Y)/.26,0,1),other=clamp((-X-.16)/.22,0,1)*clamp((Y-.65)/.30,0,1)*clamp((1.58-Y)/.20,0,1);
    const w=hand*action;v[o+1]+=w*(poseMode==='ambientWave'?.43:.24);v[o+2]+=w*(poseMode==='ambientPhone'?.25:.14);v[o]-=w*(poseMode==='ambientPhone'?.13:.03);if(poseMode==='ambientChat'){v[o+1]+=other*action*.12;v[o+2]+=other*action*.10;}if(poseMode==='ambientLook'){const head=clamp((Y-1.42)/.26,0,1),a=.12*action*head;v[o]=X*Math.cos(a)+Z*Math.sin(a);v[o+2]=Z*Math.cos(a)-X*Math.sin(a);}
   }else if(poseMode==='action'||poseMode==='swim'){
    const arm=clamp((Math.abs(X)-.16)/.12,0,1)*clamp((Y-.72)/.25,0,1)*clamp((1.57-Y)/.15,0,1),k=arm*action;
    v[o+1]+=k*.19;v[o+2]+=k*.19;
   }else if(poseMode==='lie'){
    v[o+1]=Y*Math.cos(action)-Z*Math.sin(action);v[o+2]=Y*Math.sin(action)+Z*Math.cos(action);v[o+4]=N*Math.cos(action)-F*Math.sin(action);v[o+5]=N*Math.sin(action)+F*Math.cos(action);
   }
   if(m.wcLiving&&(m.bones[j]>=1&&m.bones[j]<=7||m.bones[j]===14||m.bones[j]===15)&&poseMode!=='lie'){
    // Smoothly bend the upper casing, with rigid motion for eyes and mouth.
    const restY=m.clips.idle.data[j*6+1]/1000;
    let w=m.bones[j]>1||j>=m.faceStart&&j<m.faceEnd||j>=m.anchorStart?1:clamp((restY-.90)/.30,0,1);w=w*w*(3-2*w);
    if(w>0){
     const pivot=poseMode==='seat'? .56:poseMode==='entry'?.92-.36*clamp(action,0,1):.92;
     const ax=w*wobble[0],az=w*wobble[1],cx=Math.cos(ax),sx=Math.sin(ax),cz=Math.cos(az),sz=Math.sin(az);
     const xx=v[o],yy=v[o+1]-pivot,zz=v[o+2],Y2=yy*cx-zz*sx;
     v[o]=xx*cz-Y2*sz;v[o+1]=pivot+xx*sz+Y2*cz;v[o+2]=yy*sx+zz*cx;
     const nx=v[o+3],ny=v[o+4],nz=v[o+5],n2=ny*cx-nz*sx;
     v[o+3]=nx*cz-n2*sz;v[o+4]=nx*sz+n2*cz;v[o+5]=ny*sx+nz*cx;
    }
   }
   const nn=Math.hypot(v[o+3],v[o+4],v[o+5]);if(nn>1e-5){v[o+3]/=nn;v[o+4]/=nn;v[o+5]/=nn;}else{v[o+3]=0;v[o+4]=1;v[o+5]=0;}
   }for(const group of m.seams||[]){const normals=group.map(j=>[v[j*10+3],v[j*10+4],v[j*10+5]]);for(let i=0;i<group.length;i++){const a=group[i]*10,n=normals[i];let x=0,y=0,z=0;for(const q of normals){if(n[0]*q[0]+n[1]*q[1]+n[2]*q[2]>.32){x+=q[0];y+=q[1];z+=q[2];}}const l=Math.hypot(x,y,z);if(l>1e-5){v[a+3]=x/l;v[a+4]=y/l;v[a+5]=z/l;}}}gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;}
  for(const [k,n,o] of [['p',3,0],['n',3,12],['c',3,24],['m',1,36]])gl.vertexAttribPointer(A[k],n,gl.FLOAT,false,40,o);
  gl.uniform4f(U.pose,x,y,z,a);gl.uniform3fv(U.scale,size);gl.uniform3fv(U.tint,white);gl.uniform2f(U.bend,tilt||0,roll||0);gl.uniform4f(U.character,0,0,0,0);gl.uniform4f(U.joints,0,0,0,0);gl.uniform4f(U.face,0,0,0,0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,g.i);gl.drawElements(gl.TRIANGLES,m.ix.length,gl.UNSIGNED_SHORT,0);bound=null;
 }

 let gestureAmount=0,gestureAt=0,recoilAt=-Infinity,previousShot=0;
 const oldHuman=human;
 let flashMesh=null;
 function effectMesh(){if(flashMesh)return flashMesh;const b=new Mesh();b.ell(0,0,.10,.10,.085,.23,[1,.48,.055],8,5);b.ell(0,0,.12,.048,.045,.19,[1,.98,.70],8,5);for(let i=9;i<b.v.length;i+=10)b.v[i]=5;return flashMesh=b.upload();}
 function handPosition(m,gesture){
  // Track the forward hand using the currently rendered vertex positions.
  const v=m.gpu.verts;let max=-Infinity,sx=0,sy=0,sz=0,n=0;
  if(m.wcLiving){for(let j=0;j<m.n;j++)if(m.bones[j]===4){const i=j*10;sx+=v[i];sy+=v[i+1];sz+=v[i+2];n++;}if(n)return [sx/n,sy/n,sz/n];}
  if(gesture>.5){for(let i=0;i<v.length;i+=10){if(v[i]>.015&&v[i+1]>.8&&v[i+1]<1.6)max=Math.max(max,v[i+2]);}for(let i=0;i<v.length;i+=10){if(v[i]>.015&&v[i+1]>.8&&v[i+1]<1.6&&v[i+2]>max-.08){sx+=v[i];sy+=v[i+1];sz+=v[i+2];n++;}}}
  if(!n){for(let i=0;i<v.length;i+=10){if(v[i]>.19&&v[i+1]>.65&&v[i+1]<1.12){sx+=v[i];sy+=v[i+1];sz+=v[i+2];n++;}}}
  return n?[sx/n,sy/n,sz/n]:[.25,.95,.15];
 }

 const ccBackGear=[],ccHandGear=[];
 function ccLoadoutOn(){return !/^\/peaceful(?:\/|$)/.test(location.pathname);}
 function ccBackMesh(i){
  if(ccBackGear[i])return ccBackGear[i];
  const b=new Mesh(),c=[.12,.14,.17],d=[.24,.26,.29];
  const x=[0,-.13,-.055,.07,-.10,.10][i],y=[0,1.04,1.22,1.28,1.01,1.01][i],z=-.205;
  if(i<4){const l=[0,.20,.35,.49][i];b.box(0,0,0,.085,.085,l,d);b.box(0,-.08,.01,.075,.16,.095,c);b.box(0,.081,0,.052,.025,l*.8,c);
   const a=[0,-.24,-.40,.43][i],co=Math.cos(a),si=Math.sin(a);
   for(let j=0;j<b.v.length;j+=10){const X=b.v[j],Y=b.v[j+1],Z=b.v[j+2],N=b.v[j+3],M=b.v[j+4],F=b.v[j+5];b.v[j]=x+X*co+Z*si;b.v[j+1]=y-X*si+Z*co;b.v[j+2]=z-Y;b.v[j+3]=N*co+F*si;b.v[j+4]=-N*si+F*co;b.v[j+5]=-M;}
  }else if(i===4)b.ell(x,y,z,.045,.06,.045,[.25,.31,.25],10,6);else b.box(x,y-.04,z,.12,.08,.08,[.27,.28,.22]);
  bound=null;const gear=b.upload();gear.rest=new Float32Array(b.v);gear.work=new Float32Array(b.v.length);return ccBackGear[i]=gear;
 }
 function ccHandExtra(i,m,x,y,z,a,size,amount,drawFn){
  if(!ccHandGear[i]){const b=new Mesh();if(i===4)b.ell(0,0,0,.045,.06,.045,[.25,.31,.25],10,6);else b.box(0,-.04,0,.12,.08,.08,[.27,.28,.22]);ccHandGear[i]=b.upload();bound=null;}
  const h=m?.gpu?handPosition(m,amount):[.265,.82,.055],c=Math.cos(a),q=Math.sin(a);
  drawFn(ccHandGear[i],x+c*h[0]*size[0]+q*h[2]*size[2],y+h[1]*size[1],z-q*h[0]*size[0]+c*h[2]*size[2],a,white,size);
 }
 function ccBackDraw(p,x,y,z,a,size,bend,roll,held,drawFn,m){
  if(!ccLoadoutOn()||p.dead||(p===player&&mpDead))return;
  let frame=null;if(m?.wcLiving&&m.gpu){const v=m.gpu.verts,read=i=>Array.from(v.subarray((m.anchorStart+i)*10,(m.anchorStart+i)*10+3)),o=read(0),axis=i=>norm(sub(read(i),o));frame={o,axes:[axis(1),axis(2),axis(3)]};}
  for(let i=1;i<=5;i++)if(i!==held){const g=ccBackMesh(i);
   if(frame){const {o,axes}=frame,v=g.work;v.set(g.rest);for(let j=0;j<v.length;j+=10){const p=[g.rest[j],g.rest[j+1]-1.27,g.rest[j+2]],n=[g.rest[j+3],g.rest[j+4],g.rest[j+5]];for(let k=0;k<3;k++){v[j+k]=o[k]+p[0]*axes[0][k]+p[1]*axes[1][k]+p[2]*axes[2][k];v[j+3+k]=n[0]*axes[0][k]+n[1]*axes[1][k]+n[2]*axes[2][k];}}gl.bindBuffer(gl.ARRAY_BUFFER,g.b);gl.bufferSubData(gl.ARRAY_BUFFER,0,v);bound=null;}
   else{gl.bindBuffer(gl.ARRAY_BUFFER,g.b);gl.bufferSubData(gl.ARRAY_BUFFER,0,g.rest);bound=null;}
   drawFn(g,x,y,z,a,white,size,bend,[0,0,0,0],[0,0,0,0],roll);
  }
 }
 function ccHeld(p,mode,tilt){
  if(!ccLoadoutOn()||tilt||mode<-.5||p.dead)return 0;
  if(p===player)return car||vehicleEntry||mpDead||cc49DancePhase()?0:Number(weapon)||0;
  return p.car||p.cc49DanceSince!=null?0:Number(p.weapon)||0;
 }

 function showEquipment(m,p,x,y,z,a,amount,elapsed,drawFn){
  const equipped=p===player?weapon:p?.weapon;if(!(equipped>0&&equipped<4&&carriedEquipment[equipped]))return;
  const h=m?.gpu?handPosition(m,amount):[.265,.82,.055],c=Math.cos(a),q=Math.sin(a);
  // Use the existing fictional in-game equipment mesh, positioned at the animated hand.
  const tx=x+c*(h[0]-.265)+q*(h[2]-.055),tz=z-q*(h[0]-.265)+c*(h[2]-.055);
  drawFn(carriedEquipment[equipped],tx,y+h[1]-.82,tz,a,white,unit,0,[0,0,0,0],[0,0,0,0]);
  if(elapsed>=0&&elapsed<120){
   const f=[0,.10,.175,.245][equipped],k=Math.max(.25,1-elapsed/120);drawFn(effectMesh(),tx+c*.265+q*(.055+f),y+h[1]+.081,tz-q*.265+c*(.055+f),a,white,[k,k,k]);
  }
 }

 const cc49DanceDuration=3.2;
 const wcEquipState=new WeakMap();
 function wcGearState(p,now){const id=Number(p===player?weapon:p.weapon)||0;let st=wcEquipState.get(p);if(!st){st={id,start:-Infinity};wcEquipState.set(p,st);}if(st.id!==id){st.id=id;st.start=id?now:-Infinity;if(p===player&&id&&active()&&!car&&!vehicleEntry){aim=true;input.fire=false;}}return {id,q:clamp((now-st.start)/650,0,1)};}
 let cc49DanceStart=-1;
 function cc49DanceVisible(){return scene==='play'&&!car&&!vehicleEntry&&!mpDead;}
 function cc49DancePhase(){
  if(cc49DanceStart<0)return 0;
  if(!cc49DanceVisible()||aim||jump>.10||(player.walkSpeed||0)>.45||Math.hypot(input.x||0,input.y||0)>.12||(!roomAt&&cc94Swim(player))){cc49DanceStart=-1;return 0;}
  return (performance.now()-cc49DanceStart)/1000%cc49DanceDuration+.001;
 }
 async function cc49DanceToggle(){
  if(cc49DanceStart>=0){cc49DanceStart=-1;return;}
  if(!cc49DanceVisible()||!active()||(!roomAt&&cc94Swim(player)))return;
  if(selection!==3){notice('Tanzen ist mit Jannick verfügbar.');return;}
  if(selection<0||!modelAt(selection)?.clips.dance){notice('Tanzanimation noch nicht verfügbar.');return;}
  if(!cc49DanceVisible())return;
  resetInput();aim=false;cc49DanceStart=performance.now();
 }
 const wcDesktopKeys={KeyW:'w',KeyA:'a',KeyS:'s',KeyD:'d',ArrowUp:'arrowup',ArrowDown:'arrowdown',ArrowLeft:'arrowleft',ArrowRight:'arrowright'};
 window.addEventListener('keydown',e=>{
  if(e.target?.closest?.('input,textarea,select,[contenteditable=true]')||e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.code==='KeyP'&&scene==='pause'){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)$('start').click();return;}
  if(e.code==='KeyM'&&mapOpen){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)closeMap();return;}
  if(!active())return;
  const actions={Period:()=>{const b=[...document.querySelectorAll('button')].find(b=>['…','...'].includes(b.textContent.trim())&&b.getClientRects().length);if(b)b.click();else $('pause').click();},KeyP:()=>$('pause').click(),KeyM:()=>openMap(),KeyT:()=>cc49DanceToggle(),KeyC:()=>ccChatShow(!ccChatOpen)};
  if(actions[e.code]){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)actions[e.code]();return;}
  const k=wcDesktopKeys[e.code];
  if(k){keys.add(k);e.preventDefault();e.stopImmediatePropagation();return;}
  if(e.code==='Space'&&!car&&!jump&&!cc94Swim(player)){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)jv=4.5;}
 },true);
 window.addEventListener('keyup',e=>{const k=wcDesktopKeys[e.code];if(k){keys.delete(k);if(!keys.size&&!touch.size)input.x=input.y=0;}},true);
 // Wurst City desktop: mouse events fire for every button, even when another is held.
 let wcMouseAim=false;
 function wcReleaseMouse(){if(wcMouseAim)aim=false;wcMouseAim=false;input.fire=false;}
 cv.addEventListener('pointerdown',e=>{
  if(e.pointerType!=='mouse'||!active()||car||![0,2].includes(e.button))return;
  // Suppress the older pointer handler, but do not cancel compatibility mouse events.
  e.stopImmediatePropagation();
 },true);
 cv.addEventListener('mousedown',e=>{
  if(!active()||car||![0,2].includes(e.button))return;
  e.preventDefault();e.stopImmediatePropagation();
  cv.focus({preventScroll:true});
  if(wheelOpen){closeWheel();return;}
  if(e.button===2){
   wcMouseAim=true;aim=true;
   if(!mouseLocked())lockMouse();
   return;
  }
  if(e.buttons&2){wcMouseAim=true;aim=true;}
  if(doorFireBlocked()||(weapon>0&&!aim)){input.fire=false;return;}
  input.fire=true;shoot();
 },true);
 window.addEventListener('mouseup',e=>{
  if(e.button===0)input.fire=false;
  if(e.button===2){wcMouseAim=false;aim=false;input.fire=false;}
 },true);
 window.addEventListener('mousemove',e=>{
  if(wcMouseAim&&(!(e.buttons&2)||!active()||car))wcReleaseMouse();
  if(input.fire&&!(e.buttons&1)&&wcMouseAim)input.fire=false;
 },true);
 window.addEventListener('blur',wcReleaseMouse);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)wcReleaseMouse();});
 document.addEventListener('pointerlockchange',()=>{if(!mouseLocked())wcReleaseMouse();});
 cv.addEventListener('contextmenu',e=>e.preventDefault());
 // Independent native touch contacts: joystick, jump, aim and camera can coexist.
 if(!dot3D&&typeof window.TouchEvent==='function'&&navigator.maxTouchPoints>0){
  const controls=[cv,$('joy'),$('gas'),$('brake'),$('aim')];
  const controlFor=t=>controls.find(el=>el&&(el===t.target||el.contains(t.target)));
  const contactId=t=>'wcTouch:'+t.identifier;
  const owned=el=>[...touch.values()].some(t=>t.el===el);
  for(const el of controls)el.style.setProperty('touch-action','none','important');
  document.addEventListener('pointerdown',e=>{
   if(e.pointerType==='touch'&&active()&&controlFor(e))e.stopImmediatePropagation();
  },true);
  document.addEventListener('touchstart',e=>{
   if(!active())return;
   let handled=false;
   for(const p of e.changedTouches){
    const el=controlFor(p);if(!el)continue;handled=true;
    if(owned(el))continue;
    const id=contactId(p),x=p.clientX,y=p.clientY;
    touch.set(id,{el,x,y,sx:x,sy:y,moved:false,fireAllowed:el===cv&&!doorFireBlocked()});
    if(el===$('joy')&&!keys.size)joy(x,y);
    else if(el===$('gas'))input.gas=true;
    else if(el===$('brake')){if(car)input.brake=true;else if(!jump&&!jv&&!cc94Swim(player))jv=4.5;}
    else if(el===$('aim')&&!car)el.click();
   }
   if(handled&&e.cancelable)e.preventDefault();
  },{capture:true,passive:false});
  document.addEventListener('touchmove',e=>{
   let handled=false;
   for(const p of e.changedTouches){
    const t=touch.get(contactId(p));if(!t)continue;handled=true;
    if(!active()){resetInput();break;}
    const x=p.clientX,y=p.clientY;
    if(t.el===$('joy')&&!keys.size)joy(x,y);
    else if(t.el===cv){if(Math.hypot(x-t.sx,y-t.sy)>6)t.moved=true;if(t.moved)lookMove(x-t.x,y-t.y);}
    t.x=x;t.y=y;
   }
   if(handled&&e.cancelable)e.preventDefault();
  },{capture:true,passive:false});
  function wcTouchEnd(e){
   let handled=false;
   for(const p of e.changedTouches){
    const id=contactId(p);if(!touch.has(id))continue;handled=true;
    endPointer({pointerId:id,pointerType:'touch',type:e.type==='touchend'?'pointerup':'pointercancel'});
   }
   if(handled&&e.cancelable)e.preventDefault();
  }
  document.addEventListener('touchend',wcTouchEnd,{capture:true,passive:false});
  document.addEventListener('touchcancel',wcTouchEnd,{capture:true,passive:false});
  document.addEventListener('gesturestart',e=>{if(active()&&touch.size&&e.cancelable)e.preventDefault();},{capture:true,passive:false});
 }
 cv.tabIndex=0;
 const danceButton=document.createElement('button');danceButton.id='cc49DanceButton';danceButton.type='button';danceButton.className='ctl';danceButton.textContent='TANZ';danceButton.hidden=true;
 danceButton.style.cssText='position:absolute;right:var(--right,16px);bottom:calc(var(--bottom,16px) + 2 * (var(--u,60px) + 8px));width:var(--u,60px);height:var(--u,60px);z-index:75;padding:0;pointer-events:auto;border-radius:50%;';
 document.getElementById('hud').append(danceButton);danceButton.onclick=()=>cc49DanceToggle();
 function cc49DanceHUD(){danceButton.hidden=!cc49DanceVisible();const on=cc49DancePhase()>0;danceButton.textContent=on?'STOP':'TANZ';danceButton.setAttribute('aria-pressed',String(on));requestAnimationFrame(cc49DanceHUD);}
 requestAnimationFrame(cc49DanceHUD);
 function renderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,own,p){
  const mode=character?.[3]??0,move=mode>=0&&mode<1.5&&Math.abs(mode)>.10;
  let speed=own?(player.walkSpeed||0):Number.isFinite(p?.ivMoveSpeed)?p.ivMoveSpeed:Math.max(0,((p?.humanGait||0)-.19)/.15);
  const now=performance.now();
  let clip=move?(speed>5.3?'run':'walk'):'idle',phase=move?(character[0]||0)/TAU:(now/4000+((p?.slot||0)*.173))%1,poseMode='stand',action=0;
  if(!own&&p&&mode>=0&&mode<1.5&&!tilt&&Number.isFinite(p.x)&&Number.isFinite(p.z)){
   let st=ivNPCStride.get(p);if(!st||now-st.at>350||st.region!==regionIndex||st.room!==roomAt){st={x:p.x,z:p.z,at:now,phase:0,speed:0,region:regionIndex,room:roomAt};ivNPCStride.set(p,st);}
   const dt=(now-st.at)/1000;if(dt>=.045){const d=Math.hypot(p.x-st.x,p.z-st.z);const v=d<3?Math.min(9,d/dt):0;st.speed=mix(st.speed,v,1-Math.exp(-dt*12));if(d<3)st.phase=(st.phase+d/mix(1.45,2.35,clamp((st.speed-2.2)/4,0,1)))%1;st.x=p.x;st.z=p.z;st.at=now;}
   speed=st.speed;clip=speed>.20?(speed>5.3?'run':'walk'):'idle';phase=clip==='idle'?(now/4000+((p?.slot||0)*.173))%1:st.phase;
  }
  if(mode< -2.5){poseMode='lie';action=face?.[0]||0;}
  else if(mode<-.5){poseMode='seat';action=1;}
  else if(own&&vehicleEntry){if(vehicleEntry.t<vehicleEntry.walkTime){clip='walk';phase=vehicleEntry.t*1.6;}else{poseMode='entry';action=clamp((vehicleEntry.t-vehicleEntry.walkTime)/1.5,0,1);}}
  else if(own&&!car&&cc94Swim(player)){poseMode='swim';action=.5+.5*Math.sin(clock*5);}
  else if(own&&!car&&(jump>0||jv>0||player.landingUntil>clock)){
   clip='idle';phase=0;
   if(jump>0||jv>0){poseMode='jump';action=clamp((4.5-jv)/9,0,1);if(m.clips.jump){clip='jump';phase=action*(m.clips.jump.count-1)/m.clips.jump.count;}}
   else{poseMode='land';const t=1-clamp((player.landingUntil-clock)/.32,0,1),ease=t=>t*t*(3-2*t);action=t<.24?ease(t/.24):1-ease((t-.24)/.76);}
  }
  else if(mode>1.5||mode<0){poseMode='action';action=clamp(Math.max(Math.abs(joints?.[2]||0),Math.abs(joints?.[3]||0),.35),0,1);}
  if(!own&&p&&!Number.isInteger(p.slot)&&!tilt&&!p.dead&&!p.motion&&!p.stun&&D(p,actor())<42){
   const gesture=p.gesture?.until>clock?p.gesture.type:null,chat=p.chatUntil>clock;
   if(gesture||chat){poseMode=chat?'ambientChat':gesture==='wave'?'ambientWave':'ambientPhone';clip='idle';phase=0;action=chat?.40+.30*Math.sin(clock*3+(p.identity?.seed||0)):gesture==='wave'?.62+.30*Math.sin(clock*6):.85;}
   else if(clip==='idle'&&p.identity){poseMode='ambientLook';action=.5+.5*Math.sin(clock*.8+p.identity.seed);}
  }
  const danceTime=own?cc49DancePhase():p?.cc49DanceSince!=null?((now-p.cc49DanceSince)/1000%cc49DanceDuration+cc49DanceDuration)%cc49DanceDuration+.001:0;
  if(danceTime&&poseMode==='stand'&&!move&&m.clips.dance){clip='dance';phase=(danceTime-.001)/cc49DanceDuration;}
  const equip=wcGearState(p,now),drawing=m.clips.drawGear&&equip.id&&equip.q<1&&poseMode==='stand'&&!tilt;if(drawing){clip='drawGear';phase=equip.q*(m.clips.drawGear.count-1)/m.clips.drawGear.count;}
  const amount=drawing||clip==='dance'||poseMode==='jump'||poseMode==='land'?0:own?gestureAmount:p?.ivAiming?1:0,elapsed=own?now-recoilAt:Infinity;
  // Older packs still render the imported model if an optional arm clip is missing.
  if(amount>.1&&!m.clips.aim&&poseMode==='stand'){poseMode='action';action=amount;}
  let fall=character?.[2]||tilt||0,yy=poseMode==='land'?0:y;if(fall)yy-=Math.sin(Math.min(Math.abs(fall),Math.PI/2))*.55;
  const gait=poseMode==='stand'&&clip!=='dance'&&clip!=='drawGear'&&!fall?ivLocomotion(p,clip,phase,speed,now):{clip,phase,transition:null};
  drawModel(m,gait.clip,gait.phase,x,yy,z,a,fall,amount,clamp(elapsed/240,0,1),poseMode,size,action,roll,gait.transition,m.wcLiving?wcHeadMotion(p,speed,a,now,poseMode,amount):[0,0]);
 }
 const wcNPCStyle=new WeakMap();let wcNPCSerial=0;
 function wcOriginalNPC(p,phase,kind,tilt){
  if(!p||typeof p!=='object'||(roomAt&&kind===3&&!p.civilian&&!Number.isInteger(p.slot)))return oldHuman(p,phase,kind,tilt);
  let st=wcNPCStyle.get(p);if(!st){const id=++wcNPCSerial;const u=(k)=>((Math.imul(id+k,2654435761)>>>0)%997)/997;st={tint:[.72+.28*u(11),.72+.28*u(31),.72+.28*u(53)],width:.88+.24*u(71),height:.92+.16*u(89)};wcNPCStyle.set(p,st);}
  const prev=draw;let first=true;try{draw=function(mesh,x=0,y=0,z=0,a=0,t=white,size=unit,bend=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){if(first){first=false;return prev(mesh,x,y,z,a,t.map((v,i)=>v*st.tint[i]),[size[0]*st.width,size[1]*st.height,size[2]*st.width],bend,character,joints,roll,face);}return prev.apply(this,arguments);};return oldHuman(p,phase,kind,tilt);}finally{draw=prev;}
 }
 human=function(p,phase=0,kind=0,tilt=0){
  const own=p===player,peer=!own&&p&&Number.isInteger(p.slot),id=own?selection:peer&&p.avatar===6?3:-1,model=modelAt(id);
  if(own){const now=performance.now(),isAiming=!!aim&&!!weapon,dt=Math.min(.05,Math.max(0,(now-gestureAt)/1000));gestureAt=now;gestureAmount+=((isAiming?1:0)-gestureAmount)*(1-Math.exp(-dt*20));if(Number.isFinite(window.ivShotVisualAt)&&window.ivShotVisualAt>recoilAt)recoilAt=window.ivShotVisualAt;else if(isAiming&&shot>previousShot+.015)recoilAt=now;previousShot=shot;}
  if(!own&&!peer){return wcOriginalNPC(p,phase,kind,tilt);}
  const oldDraw=draw;let seen=false;
  try{
   draw=function(mesh,x=0,y=0,z=0,a=0,t=white,size=unit,bend=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){
    if(!seen){seen=true;const imported=model&&!failed;
     if(imported)renderPose(model,x,y,z,a,size,bend,character,joints,roll,face,own,p);else oldDraw.apply(this,arguments);
     if((own||peer)&&ccLoadoutOn()){
      const equip=imported?wcGearState(p,performance.now()):null;
      const held=equip&&equip.q<.43?0:ccHeld(p,character?.[3]||0,tilt);
      ccBackDraw(p,x,y,z,a,size,bend,roll,held,oldDraw,imported?model:null);
      if(held>=4&&held<=5)ccHandExtra(held,imported?model:null,x,y,z,a,size,own?gestureAmount:p.ivAiming?1:0,oldDraw);
      if(held>0&&held<4&&(imported||!((own&&aim)||(peer&&p.ivAiming))))showEquipment(imported?model:null,p,x,y,z,a,own?gestureAmount:p.ivAiming?1:0,own?performance.now()-recoilAt:Infinity,oldDraw);
     }return;}
    if((own||peer)&&ccLoadoutOn()&&carriedEquipment.includes(mesh)){
     const active=ccHeld(p,character?.[3]||0,tilt);
     if(model&&!failed||!active||!((own&&aim)||(peer&&p.ivAiming)))return;
    }
    return oldDraw.apply(this,arguments);
   };
   return oldHuman(p,phase,kind,tilt);
  }catch(e){bound=null;console.warn('Character action fallback:',e);failed=true;draw=oldDraw;return oldHuman(p,phase,kind,tilt);}
  finally{draw=oldDraw;}
 };
 window.ccCharPlayerDraw=function(mesh,x=0,y=0,z=0,a=0,t=white,size=unit,tilt=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){
  const m=modelAt(selection);
  try{if(m&&!failed)renderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,false,player);else draw.apply(this,arguments);
   if(ccLoadoutOn()&&!car)ccBackDraw(player,x,y,z,a,size,tilt,roll,0,draw,m&&!failed?m:null);
  }catch(e){bound=null;return draw.apply(this,arguments);}
 };
 const mpBase=mpStateExtras;mpStateExtras=function(s){const out=mpBase(s);if(modelAt(selection)&&!failed)out.avatar=3+selection;out.dance=cc49DancePhase();out.ivAiming=!!aim&&!car;out.ivMoveSpeed=Math.max(0,Math.min(15,player.walkSpeed||0));return out;};
 const cc49Clean=mpCleanExtra;mpCleanExtra=function(s,d){const o=cc49Clean(s,d);if(d.avatar===6)o.avatar=6;o.dance=Number.isFinite(d.dance)?clamp(d.dance,0,9.901):0;o.ivAiming=d.ivAiming===true;o.ivMoveSpeed=clamp(Number(d.ivMoveSpeed)||0,0,15);if(ccLoadoutOn())o.weapon=clamp(Number(d.weapon)||0,0,5);return o;};
 const cc49Apply=onlineApply;onlineApply=function(list){const result=cc49Apply(list);for(const d of list){const p=onlinePeers.get(d.slot);if(!p)continue;if(d.avatar===6)p.avatar=6;p.ivAiming=d.ivAiming===true;p.ivMoveSpeed=clamp(Number(d.ivMoveSpeed)||0,0,15);if(ccLoadoutOn())p.weapon=clamp(Number(d.weapon)||0,0,5);if(d.dance>0&&!d.car&&!d.dead){const now=performance.now(),phase=d.dance-.001,target=now-phase*1000,local=p.cc49DanceSince==null?-100:((now-p.cc49DanceSince)/1000%cc49DanceDuration+cc49DanceDuration)%cc49DanceDuration;if(p.cc49DanceSince==null||Math.min(Math.abs(local-phase),cc49DanceDuration-Math.abs(local-phase))>.45)p.cc49DanceSince=target;}else p.cc49DanceSince=null;}return result;};
 const menu=document.getElementById('menu'),btn=document.createElement('button');btn.textContent='3D-FIGUREN';btn.type='button';menu.append(btn);
 const panel=document.createElement('div');panel.style.cssText='display:none;position:fixed;inset:0;z-index:20000;background:#101b25f5;align-items:center;justify-content:center;padding:18px;pointer-events:auto;';
 const body=document.createElement('div');body.style.cssText='width:min(440px,100%);max-height:90vh;overflow:auto;display:flex;flex-direction:column;gap:12px;padding:20px;background:#1a2938;border:1px solid #788894;border-radius:16px;';panel.append(body);document.body.append(panel);
 const title=document.createElement('h2');title.textContent='COAST CITY · 3D-FIGUREN';body.append(title);
 const status=document.createElement('p');status.style.cssText='font-size:14px;line-height:1.4;margin:0;color:#d4e4ee;';status.textContent='Die Figuren werden automatisch geladen. Kein Dateiimport erforderlich.';body.append(status);
 const file=document.createElement('input');file.type='file';file.accept='.ccpack,application/octet-stream';file.hidden=true;body.append(file);
 function button(label,fn){const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=fn;body.append(b);return b;}
 const choices=[null,null,null,button(names[3],()=>{selection=3;updateChoice();refresh();})];
 button('ORIGINALE FIGUR',()=>{selection=-1;try{localStorage.setItem('ccchar-choice','-1');}catch(_){}if(expansion&&expansion.avatar>=3)expansion.avatar=0;refresh();});
 button('ZURÜCK',()=>{panel.style.display='none';});
 function refresh(){choices.forEach((b,i)=>{if(!b)return;b.disabled=false;b.textContent=(selection===i?'✓ ':'')+names[i];});status.textContent='Jannick und die Originalfiguren sind bereit. NPCs behalten ihre eigenen Originalmodelle.';}
 btn.onclick=()=>{refresh();panel.style.display='flex';};
 file.onchange=async()=>{const f=file.files&&file.files[0];if(!f||loading)return;loading=true;try{status.textContent='Figuren werden importiert …';const b=await f.arrayBuffer();install(b);try{await store(b);}catch(e){status.textContent='Figuren bereit. Safari konnte sie nicht dauerhaft speichern.';}}catch(e){status.textContent=e.message||String(e);}finally{loading=false;file.value='';}};
 let automaticBusy=false;
 async function automatic(){
  if(automaticBusy||loading)return;automaticBusy=true;
  try{
   if(!models.length){try{const b=await restore();if(b&&!loading)install(b);}catch(_){}}
   if(models.length&&models.every(m=>m.clips.aim&&m.clips.recoil&&m.clips.dance))return;
   status.textContent='3D-Figuren werden automatisch geladen …';
   const response=await fetch('/assets/characters.ccpack?v=49-dance',{cache:'no-store'});
   if(!response.ok)throw Error('Figurenpaket noch nicht auf dem Server.');
   const b=await response.arrayBuffer();if(!loading){install(b);try{await store(b);}catch(_){}}
  }catch(e){if(!models.length)status.textContent='Figuren derzeit noch nicht verfügbar. Standardfiguren bleiben aktiv.';console.warn('Character assets:',e);}
  finally{automaticBusy=false;}
 }
 refresh();updateChoice();
})();
"""
if _geo_anchor not in HTML:
    raise RuntimeError('48.4 character hook missing')
HTML=HTML.replace(_geo_anchor,_ccCharJS.encode('utf-8')+b'\n'+_geo_anchor,1)
# All direct player-body draws (seats, sleep, outdoor activities) use the imported model too.
HTML=HTML.replace(b'draw(characterHigh[0],',b'(window.ccCharPlayerDraw||draw)(characterHigh[0],')
HTML=HTML.replace(b'draw(model,p.x,0,p.z,p.a,white,unit,0,[social.t,m.sip',b'(i===0&&window.ccCharPlayerDraw?window.ccCharPlayerDraw:draw)(model,p.x,0,p.z,p.a,white,unit,0,[social.t,m.sip')



# 49: hand-drawn archipelago and owned-car summon.
import re as _cc49re
_cc49_map="\nfunction cc49Layout(){\n if(cc49Layout.cache)return cc49Layout.cache;\n const raw=[\n ['SAN VELORA',[490,544],[[334,447],[374,412],[425,401],[475,412],[524,440],[561,439],[601,455],[645,462],[664,492],[650,515],[661,542],[628,558],[579,561],[549,588],[526,620],[503,648],[488,697],[466,714],[441,693],[412,698],[383,687],[359,651],[344,601],[353,567],[326,532],[319,483]]],\n ['CENTRAL BAY',[785,516],[[719,439],[752,409],[798,403],[836,419],[862,457],[868,500],[860,550],[842,595],[812,621],[777,625],[743,602],[721,564],[710,517],[706,471]]],\n ['NORTH WEST',[427,329],[[306,320],[327,291],[348,263],[376,246],[401,262],[447,280],[481,251],[513,233],[536,245],[551,285],[548,325],[541,370],[529,401],[500,384],[467,375],[435,390],[399,384],[361,408],[332,423],[308,397],[298,361]]],\n ['NORTH COAST',[677,329],[[565,280],[581,248],[612,242],[640,269],[658,294],[700,286],[735,265],[761,232],[785,225],[813,244],[819,269],[795,282],[771,302],[755,343],[733,385],[708,410],[678,411],[651,394],[618,386],[576,384],[551,370],[558,349],[581,335],[576,309]]],\n ['CORAL NORTH',[853,324],[[790,348],[801,315],[819,281],[849,259],[878,258],[904,265],[917,278],[899,304],[882,324],[876,349],[853,374],[822,390],[794,388],[775,370]]],\n ['CROSS BAY',[934,369],[[866,390],[882,365],[893,345],[912,337],[940,315],[965,320],[980,341],[992,367],[980,396],[963,422],[939,410],[913,420],[892,407],[875,414],[858,405]]],\n ['EAST NORTH',[1104,317],[[1005,373],[1013,341],[1040,315],[1081,292],[1129,278],[1169,275],[1195,285],[1207,302],[1197,319],[1174,326],[1139,326],[1111,332],[1087,352],[1060,378],[1031,395],[1007,390]]],\n ['EAST COVE',[1200,438],[[1037,379],[1070,352],[1110,345],[1155,340],[1198,323],[1226,327],[1245,348],[1228,378],[1210,398],[1227,420],[1256,446],[1264,470],[1244,501],[1217,520],[1190,528],[1168,552],[1142,557],[1125,538],[1139,516],[1162,495],[1184,475],[1175,452],[1153,430],[1119,422],[1081,413],[1052,407]]],\n ['SOUTH EAST',[1036,520],[[913,470],[938,443],[980,425],[1015,416],[1050,424],[1086,419],[1111,435],[1145,437],[1174,455],[1170,481],[1143,492],[1114,493],[1088,510],[1071,550],[1039,591],[1004,629],[970,646],[947,632],[939,599],[933,556],[916,514]]],\n ['SOUTH COAST',[699,678],[[519,634],[544,601],[569,610],[598,628],[638,639],[681,644],[722,639],[765,628],[803,634],[841,624],[879,619],[887,645],[878,678],[855,712],[826,735],[780,747],[722,740],[674,740],[627,725],[584,730],[550,712],[516,697],[506,674]]],\n ['LITTLE KEY',[676,590],[[644,568],[660,553],[688,549],[710,561],[722,582],[716,605],[699,618],[681,632],[655,624],[638,605],[636,583]]],\n ['RACE ISLAND',[177,505],[[103,451],[124,424],[157,411],[190,415],[219,431],[244,455],[261,484],[269,516],[259,548],[237,575],[202,606],[172,618],[142,612],[115,598],[96,567],[87,523],[89,484]]],\n ['STUNT ISLAND',[270,590],[[224,552],[244,533],[272,529],[296,541],[313,565],[323,591],[314,620],[299,646],[272,662],[245,650],[220,652],[215,630],[224,607],[218,582]]]\n ];\n const tr=p=>[(p[0]-485)*5.5-100,(550-p[1])*6.5];\n const islands=raw.map(([name,center,outline],i)=>({name,key:'sketch'+i,x:tr(center)[0],z:tr(center)[1],poly:outline.map(tr)}));\n islands[12].poly=[[-1510,-620],[-1640,-430],[-1610,-170],[-1550,180],[-1450,245],[-1240,210],[-1040,65],[-1010,-230],[-1100,-490],[-1280,-720]];\n islands[12].x=-1310;islands[12].z=-150;\n return cc49Layout.cache={islands,bridges:[],links:[[0,2],[0,3],[0,1],[0,9],[0,10],[0,12],[12,11],[2,3],[3,4],[3,1],[4,5],[5,1],[5,6],[5,8],[6,7],[7,8],[1,9],[1,10],[10,9]]};\n}\nfunction cc49Seg(x,z,a,b){const dx=b.x-a.x,dz=b.z-a.z,t=Math.max(0,Math.min(1,((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a.x-t*dx,z-a.z-t*dz);}\nfunction cc49Land(x,z){const w=cc49Layout();if(!w.ivBounds)w.ivBounds=w.islands.map(v=>{let a=Infinity,b=-Infinity,c=Infinity,d=-Infinity;for(const p of v.poly){a=Math.min(a,p[0]);b=Math.max(b,p[0]);c=Math.min(c,p[1]);d=Math.max(d,p[1]);}return [a,b,c,d,v.poly];});for(const [a,b,c,d,p] of w.ivBounds){if(x>=a&&x<=b&&z>=c&&z<=d&&cc34Inside(p,x,z))return true;}return w.bridges.some(v=>cc49Seg(x,z,v.a,v.b)<v.w/2+2)||(x>-520&&x<=-365&&z>-76&&z<132);}\nfunction cc49Roads(nodes,addNode,road,roads){\n const w=cc49Layout();w.bridges=[];const groups=[],hash=(a,b)=>{const n=Math.sin(a*12.9898+b*78.233)*43758.5453;return n-Math.floor(n);};\n function safe(poly,a,b,bend=0){const dx=b.x-a.x,dz=b.z-a.z,l=Math.hypot(dx,dz)||1;for(let i=0;i<=12;i++){const t=i/12,off=Math.sin(t*Math.PI)*bend,x=a.x+dx*t-dz/l*off,z=a.z+dz*t+dx/l*off;if(!cc34Inside(poly,x,z))return false;}return true;}\n const link=(a,b,bend,width)=>{if(!a||!b||a===b||a.links.some(e=>e.v===b))return false;road(a.i,b.i,bend,width);return true;};\n for(let i=0;i<w.islands.length;i++){\n  const v=w.islands[i],poly=v.poly,group=i===0?nodes.slice():[],step=i===10?65:i===11?180:i===12?125:100;\n  const minX=Math.min(...poly.map(p=>p[0])),maxX=Math.max(...poly.map(p=>p[0])),minZ=Math.min(...poly.map(p=>p[1])),maxZ=Math.max(...poly.map(p=>p[1]));\n  for(let x=minX+55,n=0;x<maxX-40;x+=step,n++)for(let z=minZ+55,m=0;z<maxZ-40;z+=step,m++){\n   const X=x+(hash(n+i*17,m)-.5)*step*.62,Z=z+(hash(m+i*31,n)-.5)*step*.62;\n   if(!cc34Inside(poly,X,Z)||group.some(p=>Math.hypot(p.x-X,p.z-Z)<step*.57)||i===0&&cc46StuntReserve(X,Z,18)||i===12&&Math.abs(X+1370)<85&&Math.abs(Z-30)<170)continue;\n   if(!cc34Inside(poly,X+18,Z)||!cc34Inside(poly,X-18,Z)||!cc34Inside(poly,X,Z+18)||!cc34Inside(poly,X,Z-18))continue;\n   group.push(nodes[addNode(X,Z)]);\n  }\n  if(!group.length)group.push(nodes[addNode(v.x,v.z)]);\n  for(const a of group){const near=group.filter(b=>b!==a).map(b=>({b,d:D(a,b)})).sort((b,c)=>b.d-c.d);let count=0;for(const {b,d} of near){if(d>step*1.95&&count)break;if(!safe(poly,a,b))continue;const bend=(hash(a.i,b.i)-.5)*Math.min(70,d*.24);link(a,b,safe(poly,a,b,bend)?bend:0,(a.i+b.i)%5===0?22:12);if(++count>=3)break;}}\n  groups.push(group);\n }\n const v=w.islands[11],race=[];for(let i=0;i<24;i++){let a=i*Math.PI*2/24,X=v.x+300*Math.cos(a),Z=v.z+410*Math.sin(a);if(cc34Inside(v.poly,X,Z))race.push(nodes[addNode(X,Z)]);}\n if(race.length>3){for(let i=0;i<race.length;i++){const a=race[i],b=race[(i+1)%race.length];if(safe(v.poly,a,b)&&link(a,b,0,24))roads[roads.length-1].cc49Race=true;}const near=groups[11].slice().sort((a,b)=>D(a,race[0])-D(b,race[0]))[0];if(near&&safe(v.poly,near,race[0]))link(near,race[0],0,18);groups[11].push(...race);}\n for(const [i,j] of w.links){let best=null,dist=Infinity;for(const a of groups[i])for(const b of groups[j]){const d=D(a,b);if(d<dist){dist=d;best=[a,b];}}if(best){const [a,b]=best;w.bridges.push({a,b,w:26});link(a,b,0,26);}}\n const ap=nodes[addNode(-1500,125)],aq=nodes[addNode(-1500,55)],ar=nodes[addNode(-1455,55)];\n const near=groups[12].slice().sort((a,b)=>D(a,ap)-D(b,ap))[0];\n if(near){w.bridges.push({a:near,b:ap,w:18});link(near,ap,0,18);}link(ap,aq,0,12);link(aq,ar,0,12);\n}\nfunction cc49Mesh(m){\n const w=cc49Layout(),cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);\n for(const v of w.islands){const p=v.poly,area=p.reduce((s,a,i)=>{const b=p[(i+1)%p.length];return s+a[0]*b[1]-a[1]*b[0];},0),sign=Math.sign(area)||1,ids=p.map((_,i)=>i),col=[.40,.51,.34],pt=a=>[a[0],0,a[1]];let limit=ids.length*ids.length;\n  while(ids.length>2&&limit-->0){let found=false;for(let j=0;j<ids.length;j++){const ia=ids[(j+ids.length-1)%ids.length],ib=ids[j],ic=ids[(j+1)%ids.length],a=p[ia],b=p[ib],c=p[ic];if(cross(a,b,c)*sign<.001)continue;if(ids.some(k=>k!==ia&&k!==ib&&k!==ic&&cross(a,b,p[k])*sign>=0&&cross(b,c,p[k])*sign>=0&&cross(c,a,p[k])*sign>=0))continue;if(sign>0)m.tri(pt(a),pt(c),pt(b),col,33.1);else m.tri(pt(a),pt(b),pt(c),col,33.1);ids.splice(j,1);found=true;break;}if(!found)break;}\n  for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length],dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz)||1,ox=-dz/l*sign*12,oz=dx/l*sign*12;const A=[a[0],.006,a[1]],B=[b[0],.006,b[1]],C=[b[0]+ox,.006,b[1]+oz],D=[a[0]+ox,.006,a[1]+oz];if(sign>0)m.quad(A,D,C,B,[.83,.75,.56],33.1);else m.quad(A,B,C,D,[.83,.75,.56],33.1);}\n }\n}\n"
_cc49_spawn="\n(function(){\n if(new URLSearchParams(location.search).get('world')==='miami')return;\n for(const c of releaseCatalog){const speeds={starter:145,sunset:205,midnight:180,sand:195,'coast-lambo':330,'coast-bolide':650};if(speeds[c.id]){c.speed=speeds[c.id]/3.6;c.accel*=c.id==='coast-bolide'?1.65:1.55;}}\n const ownerPrefix=slot=>'cc49-'+slot+'-';\n function localOwner(c){return !c.mpId?.startsWith('cc49-')||c.mpId.startsWith(ownerPrefix(onlineSession?.slot||0));}\n releaseSyncCars=function(){if(!releaseProfileState)return;for(const o of cars){if(!localOwner(o))continue;const v=releaseProfileState.owned.find(r=>r.id===o.ownedId);if(v){v.damage=o.damage||0;v.panelDamage=(o.panelDamage||[0,0,0,0]).slice();v.fuel=o.fuel??100;}}};\n function spawnAt(key,slot,p,record){\n  const spec=releaseCatalog.find(v=>v.id===key);if(!spec||!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return 'Fahrzeug nicht verfügbar';\n  const id=ownerPrefix(slot)+key,old=cars.find(c=>c.mpId===id||(!onlineSession&&c.ownedId===key));\n  if(old&&(old===car||old===vehicleEntry?.c||Math.abs(old.v||0)>2||owDrivers.has(old.mpId)||cc90Driver(old.mpId)||cc90Occupants(old.mpId).length))return 'Dieses Auto wird gerade benutzt.';\n  if(old&&D(old,p)<14&&!old.cc93Wreck){if(slot===(onlineSession?.slot||0))extraGPS(old);return 'Dein Fahrzeug steht schon neben dir.';}\n  const a=Number.isFinite(p.a)?p.a:0,c=makeCar(p.x,p.z,a),positions=[];\n  for(const radius of [5,7,10,14,18,24])for(let i=0;i<16;i++){const theta=a+Math.PI/2+i*Math.PI/8,x=p.x+Math.sin(theta)*radius,z=p.z+Math.cos(theta)*radius;positions.push({x,z,a,score:radius+Math.max(0,regionWorld.roadDist(x,z))*1.5});}\n  positions.sort((a,b)=>a.score-b.score);\n  const oldIndex=old?cars.indexOf(old):-1;if(oldIndex>=0)cars.splice(oldIndex,1);\n  for(const q of positions){if(!cc93Land(q.x,q.z)||!clearCar(c,q.x,q.z,q.a)||!cc93Land(q.x+2,q.z+2)||!cc93Land(q.x-2,q.z-2))continue;\n   if(cars.length>=160){const idx=cars.findIndex(o=>o.mode==='traffic'&&o!==car&&!owDrivers.has(o.mpId)&&D(o,p)>100);if(idx<0)break;release(cars[idx]);cars.splice(idx,1);}\n   Object.assign(c,{x:q.x,z:q.z,a:q.a,kind:spec.kind,t:spec.t.slice(),ownedId:key,mpId:id,damage:record?.damage||0,panelDamage:(record?.panelDamage||[0,0,0,0]).slice(),fuel:record?.fuel??100,mode:'park',v:0});cars.unshift(c);if(slot===(onlineSession?.slot||0))extraGPS(c);return spec.name+' steht neben dir!';\n  }\n  if(oldIndex>=0)cars.splice(oldIndex,0,old);return 'Kein freier Platz. Gehe auf eine freie Straße.';\n }\n window.cc49Spawn=function(key){const v=releaseProfileState?.owned?.find(o=>o.id===key);if(!v){notice('Kaufe das Auto zuerst.');return;}if(car||roomAt||flight||race||outdoor){notice('Steige aus und gehe auf eine freie Straße.');return;}closePhone();\n  if(onlineSession&&!p2pHost){if(!mpSend({type:'spawnCar',id:key,to:owLeader})){notice('Verbindung noch nicht bereit.');return;}notice('Fahrzeug wird gerufen …');return;}\n  notice(spawnAt(key,onlineSession?.slot||0,player,v));};\n const receive49=owReceive;owReceive=function(e){if(e.type==='spawnCar'&&p2pHost){const p=onlinePeers.get(e.from);if(!p||!p.visible||p.dead||p.region!==regionIndex||p.room||p.seat!=='foot')return;const msg=spawnAt(e.id,e.from,{x:p.tx??p.x,z:p.tz??p.z,a:p.ta??p.a},null);mpSend({type:'spawnResult',id:e.id,ok:msg.endsWith('!')||msg.includes('schon'),to:e.from});return;}if(e.type==='spawnResult'&&!p2pHost&&e.from===owLeader){notice(e.ok?'Dein Fahrzeug wurde gerufen.':'Kein freier Platz oder Fahrzeug wird benutzt.');return;}return receive49(e);};\n document.title='Coast City 49 · Sketch Islands';\n})();\n"
def _cc49_fn(name,body):
    global HTML
    pattern=rb'(?m)^function '+name.encode()+rb'\([^\n]*?\)\{[^\n]*'
    HTML,n=_cc49re.subn(pattern,lambda m:body.encode('utf-8'),HTML,count=1)
    if n!=1: print('49 geometry definition missing',name,flush=True)
_cc49_fn('cc34Main','function cc34Main(){return cc49Layout().islands[0].poly;}')
_cc49_fn('cc34Island','function cc34Island(){return cc49Layout().islands[1].poly;}')
_cc49_fn('cc35Keys','function cc35Keys(){return cc49Layout().islands.slice(2).map(v=>v.poly);}')
_cc49_fn('cc34Land','function cc34Land(x,z){return cc49Land(x,z);}')
_cc49_fn('cc34LandMesh','function cc34LandMesh(m){cc49Mesh(m);}')
_cc49_fn('cc41Cities','function cc41Cities(){return cc49Layout().islands.slice(2,5);}')
_cc49_fn('cc47Towns','function cc47Towns(){return cc49Layout().islands.slice(5,11);}')
_cc49_start=b'road(hills[4],south[0],12);'
_cc49_end=b'function sample(e,s,lane=2.7){'
_cc49_i=HTML.find(_cc49_start)
_cc49_j=HTML.find(_cc49_end,_cc49_i)
if _cc49_i>=0 and _cc49_j>_cc49_i:
    HTML=HTML[:_cc49_i]+_cc49_start+b'if(region===0)cc49Roads(nodes,addNode,road,roads);\n'+HTML[_cc49_j:]
else: print('49 roads anchor missing',flush=True)
HTML=HTML.replace(b'function makeRegion(region){',_cc49_map.encode('utf-8')+b'\nfunction makeRegion(region){',1)
HTML=HTML.replace(b"for(const z of [-745,5,755])zone(177,z-12,425,z+12,'#b4b8ac');",b'')
HTML=HTML.replace(b'regionIndex===0?5600:1000',b'regionIndex===0?7000:1000').replace(b'regionIndex===0?-1900:-125',b'regionIndex===0?850:-125')
HTML=HTML.replace(b'MAPSPAN=5600, MAPCENTER=-1900',b'MAPSPAN=7000, MAPCENTER=850').replace(b'regionIndex===0?750:195',b'regionIndex===0?4800:195')
HTML=HTML.replace(b'm.floor(-4850,-2650,1200,2650',b'm.floor(-4850,-2650,5000,2650')
HTML=HTML.replace(b"r.w>=20?'#f4d79a':'#c3d0d1'",b"r.cc49Race?'#d56fee':r.w>=20?'#f4d79a':'#c3d0d1'")
HTML=HTML.replace(b"btn.disabled=!owned&&cash<c.price;",b"btn.disabled=!owned&&cash<c.price;if(owned)phButton(card,'Spawnen',()=>window.cc49Spawn(key),true);",1)
HTML=HTML.replace(b"if(v)phButton(b,'Fahrzeug abholen',()=>{let msg=releaseCollect(c.id);closePhone();notice(msg);});else",b"if(v){phButton(b,'Fahrzeug abholen',()=>{let msg=releaseCollect(c.id);closePhone();notice(msg);});phButton(b,'Spawnen',()=>window.cc49Spawn(c.id),true);}else",1)
HTML=HTML.replace(b'let vmax=(tune?.speed||35)',b'let vmax=(tune?.speed||46)',1).replace(b':9.0*(tune?.accel||1)',b':13.0*(tune?.accel||1)',1)
HTML=HTML.replace(b"Math.abs(d.v)<185",b"Math.abs(d.v)<200")
HTML=HTML.replace(b"sport:c.ownedId==='coast-bolide'?'coast-bolide':c.ownedId==='coast-lambo'?'coast-lambo':''",b"sport:releaseCatalog.some(v=>v.id===c.ownedId)?c.ownedId:''")
HTML=HTML.replace(b"['coast-lambo','coast-bolide'].includes(d.sport)",b"releaseCatalog.some(v=>v.id===d.sport)")
HTML=HTML.replace(_geo_anchor,_cc49_spawn.encode('utf-8')+b'\n'+_geo_anchor,1)

# CC50 development branch: optional microfacet material pass.
from hyperrealism_materials import apply as _cc50_materials
HTML=_cc50_materials(HTML)
from living_metropolis_shops import apply as _cc50_shops
HTML=_cc50_shops(HTML)
# CC50: bounded, cached sport-wheel detailing; fail closed if upstream changes.
_cc50_wheel_anchor="b.ell(cx+side*.105,cy,z,.025,.065,.065,metal,12,6);".encode('utf-8')
if HTML.count(_cc50_wheel_anchor)==1:
    HTML=HTML.replace(_cc50_wheel_anchor,_cc50_wheel_anchor+"\n// Recessed brake rotor and caliper; all detail stays inside existing wheel envelope.\nconst wx=cx+side*.092;\nfor(let k=0;k<16;k++){const a=k*TAU/16,d=(k+1)*TAU/16,pt=(t,R)=>[wx,cy+Math.cos(t)*R,z+Math.sin(t)*R];b.quad(pt(a,.095),pt(d,.095),pt(d,.19),pt(a,.19),[.28,.30,.32]);}\nb.box(cx+side*.096,cy+.15,z+.045,.012,.075,.09,bolide?[.72,.12,.045]:[.78,.53,.08]);\nfor(let k=0;k<5;k++){const a=k*TAU/5;b.ell(cx+side*.12,cy+Math.cos(a)*.042,z+Math.sin(a)*.042,.006,.009,.009,carbon,6,4);}\n".encode('utf-8'),1)
# CC50: consistent compressed night and extended daytime, shared world clock.
_cc50_hour_old=b'function realHour(t){return ((8+t/60)%24+24)%24;}'
_cc50_day_old=b'let hour=((8+t/60)%24+24)%24;'
if HTML.count(_cc50_hour_old)==1 and HTML.count(_cc50_day_old)==1:
    HTML=HTML.replace(_cc50_hour_old,b'function realHour(t){const s=((t+160)%1440+1440)%1440;return s<1080?6+s/80:(19.5+(s-1080)*10.5/360)%24;}',1).replace(_cc50_day_old,b'let hour=realHour(t);',1)
# CC50 branding: presentation only, after historical patches; preserve save/API identifiers.
HTML=_cc49re.sub(rb'<title>[^<]*</title>',b'<title>CAVENTRA COAST - Hyperrealism | 3D Open World</title>',HTML,count=1)
HTML=HTML.replace(b'<h1>COAST CITY</h1>',b'<h1>CAVENTRA COAST</h1>',1)
HTML=_cc49re.sub(rb'(<div id="bootmsg"><h2>)[^<]*(</h2>)',rb'\g<1>CAVENTRA COAST - HYPERREALISM\g<2>',HTML,count=1)
HTML=_cc49re.sub(rb'(<p id="subtitle">)[^<]*(</p>)',rb'\g<1>HYPERREALISM - ONE WORLD. INFINITE POSSIBILITIES.\g<2>',HTML,count=1)
HTML=HTML.replace(b"document.title='Coast City 49 "+chr(183).encode('utf-8')+b" Sketch Islands';",b"document.title='CAVENTRA COAST - Hyperrealism';",1)
HTML=_cc49re.sub(rb'(<meta property="og:title" content=")[^"]*(")',rb'\g<1>CAVENTRA COAST - Hyperrealism\g<2>',HTML,count=1)
HTML=_cc49re.sub(rb'(<meta property="og:site_name" content=")[^"]*(")',rb'\g<1>CAVENTRA COAST\g<2>',HTML,count=1)
HTML=_cc49re.sub(rb'(<meta (?:name="description"|property="og:description") content=")[^"]*(")',rb'\g<1>CAVENTRA COAST is a free 3D open-world browser game. Hyperrealism edition in development.\g<2>',HTML,count=2)

# IV idea inbox: user content is data, never code. No repository or deployment
# credentials are available to the public submission endpoint.
import sqlite3 as _idea_sqlite
import re as _idea_re
import unicodedata as _idea_unicode
from collections import deque as _idea_deque
_IDEA_LOCK=threading.Lock()
_IDEA_RECENT=_idea_deque()
_IDEA_CATEGORIES={'graphics','world','gameplay','controls','performance','accessibility','other'}
def _idea_db():
    db=_idea_sqlite.connect(os.environ.get('CAVENTRA_IDEA_DB',str(Path(__file__).with_name('caventra-ideas.sqlite3'))),timeout=8)
    db.execute('PRAGMA busy_timeout=8000')
    db.execute('PRAGMA synchronous=FULL')
    db.execute("CREATE TABLE IF NOT EXISTS ideas (id TEXT PRIMARY KEY, created INTEGER NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, digest TEXT UNIQUE NOT NULL, status TEXT NOT NULL DEFAULT 'pending_review')")
    db.execute("CREATE TABLE IF NOT EXISTS idea_builds (id TEXT PRIMARY KEY, revision TEXT NOT NULL, tested INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS idea_worker (id INTEGER PRIMARY KEY CHECK(id=1), last_read INTEGER NOT NULL)")
    return db
def _idea_validate(d):
    category=d.get('category')
    body=d.get('idea')
    if not isinstance(category,str) or category not in _IDEA_CATEGORIES or not isinstance(body,str):
        return None,'Bitte Kategorie und Idee eingeben.'
    body=' '.join(_idea_unicode.normalize('NFKC',body).split())
    if not 25<=len(body)<=800 or not all(c.isprintable() for c in body) or sum(c.isalpha() for c in body)<12 or len(set(body.casefold()))<8 or _idea_re.search(r'(.)\1{8,}',body):
        return None,'Bitte beschreibe eine konkrete Verbesserung in 25 bis 800 Zeichen.'
    if _idea_re.search(r'https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:\+?\d[\s().-]*){8,}|<\s*/?\s*script\b',body,_idea_re.I):
        return None,'Bitte keine Links, Kontaktdaten oder Skripte eingeben.'
    if _idea_re.search(r'\b(?:passw[oö]rt(?:er)?|api[- ]?keys?|zugangsdaten|access[- ]?token|malware|ransomware|ddos|prompt[- ]?injection)\b',body,_idea_re.I):
        return None,'Dieser Vorschlag benötigt eine separate Sicherheitsprüfung und wird hier nicht angenommen.'
    return (category,body),None
def _idea_submit(d,client):
    valid,error=_idea_validate(d)
    if error:return 400,{'error':error}
    now=time.monotonic()
    with _IDEA_LOCK:
        while _IDEA_RECENT and now-_IDEA_RECENT[0][0]>600:_IDEA_RECENT.popleft()
        if len(_IDEA_RECENT)>=100 or sum(1 for _,ip in _IDEA_RECENT if ip==client)>=5:
            return 429,{'error':'Zu viele Ideen. Bitte versuche es später erneut.'}
        _IDEA_RECENT.append((now,client))
        category,body=valid
        digest=hashlib.sha256(body.casefold().encode('utf-8')).hexdigest()
        try:
            from contextlib import closing
            with closing(_idea_db()) as db,db:
                if db.execute('SELECT 1 FROM ideas WHERE digest=?',(digest,)).fetchone():
                    return 409,{'error':'Diese Idee wurde bereits vorgeschlagen.'}
                if db.execute('SELECT count(*) FROM ideas').fetchone()[0]>=5000:
                    return 503,{'error':'Ideen-Warteschlange voll.'}
                ident=secrets.token_urlsafe(12)
                db.execute('INSERT INTO ideas(id,created,category,body,digest) VALUES(?,?,?,?,?)',(ident,int(time.time()),category,body,digest))
            return 201,{'id':ident,'status':'pending_review'}
        except _idea_sqlite.Error:
            return 503,{'error':'Ideenspeicher vorübergehend nicht verfügbar.'}
def _idea_export(state='pending_review',worker=False):
    if state not in ('pending_review','queued','implemented','rejected','backup'):
        return 400,{'error':'Unbekannter Status.'}
    try:
        from contextlib import closing
        with _IDEA_LOCK,closing(_idea_db()) as db,db:
            fields=('id','created','category','idea','status','revision')
            query="SELECT i.id,i.created,i.category,i.body,i.status,b.revision FROM ideas i LEFT JOIN idea_builds b ON b.id=i.id"
            if state=='backup':
                rows=db.execute(query+" ORDER BY i.created,i.id LIMIT 5001").fetchall()
                if len(rows)>5000:return 503,{'error':'Sicherung zu groß. Bitte Administrator kontaktieren.'}
                return 200,{'format':'caventra-ideas-v1','exported':int(time.time()),'ideas':[dict(zip(fields,r)) for r in rows]}
            rows=db.execute(query+" WHERE i.status=? ORDER BY i.created,i.id LIMIT 100",(state,)).fetchall()
            counts=dict(db.execute("SELECT status,count(*) FROM ideas GROUP BY status"))
            if worker:
                db.execute("INSERT INTO idea_worker(id,last_read) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET last_read=excluded.last_read",(int(time.time()),))
            last=db.execute("SELECT last_read FROM idea_worker WHERE id=1").fetchone()
        return 200,{'ideas':[dict(zip(fields,r)) for r in rows],
                    'counts':{k:counts.get(k,0) for k in ('pending_review','queued','implemented','rejected')},
                    'automation':{'token_configured':len(os.environ.get('CAVENTRA_IDEA_REVIEW_TOKEN',''))>=32,
                                  'last_successful_read':last[0] if last else None},
                    'storage':{'external_path_configured':bool(os.environ.get('CAVENTRA_IDEA_DB'))}}
    except _idea_sqlite.Error:
        return 503,{'error':'Ideenspeicher vorübergehend nicht verfügbar.'}

# Separate human access key from the automation token. Both are environment
# secrets; the browser transmits UTF-8 percent encoding in an ASCII header.
_IDEA_AUTH_FAILURES={}
_IDEA_AUTH_LOCK=threading.Lock()
def _idea_authorized(headers,client):
    from urllib.parse import unquote
    now=time.monotonic()
    with _IDEA_AUTH_LOCK:
        for ip,(start,count) in list(_IDEA_AUTH_FAILURES.items()):
            if now-start>=600:_IDEA_AUTH_FAILURES.pop(ip,None)
        start,count=_IDEA_AUTH_FAILURES.get(client,(now,0))
        if count>=8:return False
        token=os.environ.get('CAVENTRA_IDEA_REVIEW_TOKEN','')
        password=os.environ.get('CAVENTRA_DEVELOPER_KEY','')
        api=headers.get('X-Idea-Review-Token','')
        encoded=headers.get('X-Idea-Developer-Key','')
        try:
            human=unquote(encoded,encoding='utf-8',errors='strict') if 0<len(encoded)<=4096 else ''
            ok=(len(token)>=32 and 0<len(api)<=4096 and secrets.compare_digest(api.encode('utf-8'),token.encode('utf-8'))) or (len(password)>=32 and bool(human) and secrets.compare_digest(human.encode('utf-8'),password.encode('utf-8')))
        except (UnicodeError,ValueError):
            ok=False
        if ok:
            _IDEA_AUTH_FAILURES.pop(client,None)
            return 'worker' if len(token)>=32 and 0<len(api)<=4096 and secrets.compare_digest(api.encode('utf-8'),token.encode('utf-8')) else 'human'
        if client not in _IDEA_AUTH_FAILURES and len(_IDEA_AUTH_FAILURES)>=2048:
            return False
        _IDEA_AUTH_FAILURES[client]=(start,count+1)
        return False

def _idea_decide(d):
    ident,decision=d.get('id'),d.get('decision')
    if not isinstance(ident,str) or not _idea_re.fullmatch(r'[A-Za-z0-9_-]{16}',ident) or decision not in ('queue','reject','implement'):
        return 400,{'error':'Ungültige Entscheidung.'}
    state={'queue':'queued','reject':'rejected','implement':'implemented'}[decision]
    revision=d.get('revision')
    if decision=='implement' and (not isinstance(revision,str) or not _idea_re.fullmatch('[a-f0-9]{40}',revision) or d.get('tested') is not True):
        return 400,{'error':'Bitte geprüften Commit und Testbestätigung angeben.'}
    previous='queued' if decision=='implement' else 'pending_review'
    try:
        from contextlib import closing
        with _IDEA_LOCK,closing(_idea_db()) as db,db:
            result=db.execute("UPDATE ideas SET status=? WHERE id=? AND status=?",(state,ident,previous))
            if result.rowcount!=1:return 409,{'error':'Idee fehlt oder wurde bereits entschieden.'}
            if decision=='implement':
                db.execute("INSERT INTO idea_builds VALUES (?,?,?)",(ident,revision,int(time.time())))
        return 200,{'id':ident,'status':state}
    except _idea_sqlite.Error:
        return 503,{'error':'Ideenspeicher vorübergehend nicht verfügbar.'}

_IDEA_DEVELOPER_HTML=r"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'"><title>CAVENTRA / Developer Center</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b111c;color:#f0f4fc;font:16px/1.5 system-ui,sans-serif}main{max-width:980px;padding:24px;margin:auto}header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;border-bottom:1px solid #334258;padding-bottom:20px}h1{font-size:clamp(28px,5vw,45px);margin:0;letter-spacing:-.04em}h2{font-size:20px;margin-top:0}.tag{color:#8eaccb;font-size:12px;letter-spacing:.13em;text-transform:uppercase}.panel,article{background:#151f2f;border:1px solid #334258;padding:20px;border-radius:16px;margin:18px 0}.muted{color:#afc0d5}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}button,input,select{font:inherit;border-radius:10px;padding:12px;border:1px solid #465873}input,select{background:#0b111c;color:#f0f4fc}input{width:min(100%,420px)}button{cursor:pointer;background:#293b52;color:#fff;font-weight:650}button:disabled{opacity:.55;cursor:default}.primary{background:#176340}.danger{background:#7d2c37}button:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #9ed5ff;outline-offset:3px}a{color:#b4d7ff}article p{white-space:pre-wrap;overflow-wrap:anywhere}#notice{min-height:1.5em}small{color:#a7bad0}[hidden]{display:none!important}
</style></head><body><main>
<header><div><div class="tag">CAVENTRA COAST IV / Entwicklungsbereich</div><h1>Developer Center</h1></div><a href="/">Zum Spiel</a></header>
<section class="panel" id="access"><h2>Privater Zugriff</h2><p class="muted">Kein Konto erforderlich. Der Entwickler-Schlüssel wird nur für diese Sitzung im Arbeitsspeicher gehalten. Bitte ausschließlich über HTTPS öffnen.</p><form id="accessForm"><label for="key">Entwickler-Schlüssel</label><div class="row"><input id="key" type="password" required minlength="32" autocomplete="off" spellcheck="false"><button type="submit">Öffnen</button></div></form></section>
<section id="dashboard" hidden><div class="panel"><div class="row"><label for="filter">Ideenstatus</label><select id="filter"><option value="pending_review">Offene Ideen</option><option value="queued">Zur Entwicklung vorgemerkt</option><option value="implemented">Im Code umgesetzt</option><option value="rejected">Abgelehnt</option></select><button id="refresh" type="button">Aktualisieren</button><button id="backup" type="button">Ideen sichern (JSON)</button><button id="lock" type="button">Sperren</button></div><p class="muted">„Programmieren“ merkt die Idee für die stündliche Bearbeitung vor. „Im Code umgesetzt“ zeigt getestete Änderungen mit Commit. Die Veröffentlichung erfolgt separat.</p><p id="workerStatus" class="muted" role="status"></p><p id="storageStatus" class="muted"></p><p id="counts" class="muted"></p></div><div id="items"></div></section>
<p id="notice" role="status" aria-live="polite"></p></main>
<script>
(()=>{'use strict';const el=id=>document.getElementById(id);let token='',epoch=0,inFlight=0;
const note=t=>el('notice').textContent=t;
const make=(tag,parent,value,cls)=>{const n=document.createElement(tag);if(value)n.textContent=value;if(cls)n.className=cls;parent.append(n);return n;};
const states={pending_review:'Offen',queued:'Zur Entwicklung vorgemerkt',implemented:'Im Code umgesetzt',rejected:'Abgelehnt'};
const categories={graphics:'Grafik',world:'Stadt & Welt',gameplay:'Spielspaß',controls:'Steuerung',performance:'Performance',accessibility:'Barrierefreiheit',other:'Sonstiges'};
function lock(){epoch++;token='';el('key').value='';el('dashboard').hidden=true;el('access').hidden=false;el('items').replaceChildren();note('Gesperrt.');}
async function request(path,data){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);inFlight++;try{const options={cache:'no-store',credentials:'same-origin',signal:controller.signal,headers:{'X-Idea-Developer-Key':encodeURIComponent(token)}};if(data){options.method='POST';options.headers['Content-Type']='application/json';options.body=JSON.stringify(data);}const r=await fetch(path,options);if(r.status===403)throw Error('Zugriff verweigert. Schlüssel oder Serverkonfiguration prüfen.');const j=await r.json();if(!r.ok)throw Error(j.error||'Anfrage fehlgeschlagen.');return j;}catch(e){if(e.name==='AbortError')throw Error('Zeitüberschreitung. Server antwortet nicht; bitte erneut aktualisieren.');throw e;}finally{clearTimeout(timer);inFlight--;}}
function render(rows){const list=el('items');list.replaceChildren();if(!rows.length){make('p',list,'Keine Ideen in diesem Status.','muted');return;}for(const item of rows){const a=make('article',list);make('small',a,(categories[item.category]||'Sonstiges')+' / '+(states[item.status]||'Unbekannt'));make('p',a,item.idea);make('small',a,'ID '+item.id+' / '+new Date(item.created*1000).toLocaleString('de-DE'));if(item.revision)make('small',a,' · Commit '+item.revision);
if(item.status==='queued'){
 const f=make('form',a,'','row'),input=make('input',f),label=make('label',f),check=make('input',label),save=make('button',f,'Umsetzung bestätigen','primary');
 input.placeholder='Git-Commit (40 Zeichen)';input.required=true;input.pattern='[a-f0-9]{40}';input.setAttribute('aria-label','Git-Commit');
 check.type='checkbox';check.required=true;label.append(' Funktion getestet');
 f.onsubmit=async e=>{e.preventDefault();const current=epoch;save.disabled=true;
 try{await request('/api/iv/ideas/decision',{id:item.id,decision:'implement',revision:input.value,tested:check.checked});if(current===epoch)await load();}
 catch(err){if(current===epoch){note(err.message);save.disabled=false;}}};
}
if(item.status==='pending_review'){const row=make('div',a,'','row');const yes=make('button',row,'Programmieren','primary'),no=make('button',row,'Ablehnen','danger');yes.type=no.type='button';const decide=async decision=>{const current=epoch;yes.disabled=no.disabled=true;try{await request('/api/iv/ideas/decision',{id:item.id,decision});if(current!==epoch)return;await load();}catch(e){if(current===epoch){note(e.message);yes.disabled=no.disabled=false;}}};yes.onclick=()=>decide('queue');no.onclick=()=>decide('reject');}}}
async function load(){const current=++epoch;note('Lade Ideen...');try{const data=await request('/api/iv/ideas/review?status='+encodeURIComponent(el('filter').value));if(current!==epoch)return;el('access').hidden=true;el('dashboard').hidden=false;render(data.ideas);const a=data.automation||{},c=data.counts||{},last=a.last_successful_read;el('workerStatus').textContent=!a.token_configured?'Automatisierung: API-Zugang fehlt. Automatische Prüfung nicht bestätigt.':!last?'Automatisierung: noch kein erfolgreicher API-Abruf.':(Date.now()/1000-last>5400?'Automatisierung: letzter Abruf vor mehr als 90 Minuten – prüfen. ':'Automatisierung: letzter erfolgreicher Abruf ') + new Date(last*1000).toLocaleString('de-DE')+' (kein Umsetzungsnachweis).';el('storageStatus').textContent=data.storage?.external_path_configured?'Externer Datenbankpfad konfiguriert; Dauerhaftigkeit muss am Hosting geprüft werden.':'Achtung: lokaler Ideenspeicher kann bei Neustart verloren gehen. Bitte Ideen sichern.';el('counts').textContent='Offen: '+(c.pending_review??0)+' · Vorgemerkt: '+(c.queued??0)+' · Umgesetzt: '+(c.implemented??0)+' · Abgelehnt: '+(c.rejected??0);note(data.ideas.length+' Ideen angezeigt (maximal 100) · '+new Date().toLocaleTimeString('de-DE'));}catch(e){if(current===epoch){el('items').replaceChildren();el('workerStatus').textContent='Aktueller Automatisierungsstatus unbekannt.';el('counts').textContent='';note(e.message);}}}
el('accessForm').addEventListener('submit',e=>{e.preventDefault();token=el('key').value;el('key').value='';load();});el('refresh').onclick=load;el('filter').onchange=load;el('lock').onclick=lock;el('backup').onclick=async()=>{const current=epoch;try{const data=await request('/api/iv/ideas/review?status=backup');if(current!==epoch)return;const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='caventra-ideen-sicherung-'+new Date().toISOString().slice(0,10)+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);note('Sicherung mit '+data.ideas.length+' Ideen erstellt.');}catch(e){if(current===epoch)note(e.message);}};setInterval(()=>{if(!document.hidden&&!el('dashboard').hidden&&!inFlight&&el('filter').value!=='queued')load();},30000);window.addEventListener('pagehide',lock);
})();
</script></body></html>""".encode('utf-8')

def _idea_ui(source):
    anchor=b"add('Handy','phonebtn');"
    end=b'</body>'
    if source.count(anchor)!=1 or source.count(end)!=1:return source
    source=source.replace(anchor,anchor+b"const ideaButton=document.createElement('button');ideaButton.type='button';ideaButton.textContent='Idee einreichen';ideaButton.onclick=()=>window.ccIVIdeaOpen(list,fill);list.append(ideaButton);",1)
    ui=r"""
<script>
window.ccIVIdeaOpen=function(list,back){
 list.replaceChildren();
 const node=(tag,parent,label)=>{const e=document.createElement(tag);if(label)e.textContent=label;parent.append(e);return e;};
 node('h3',list,'CAVENTRA IDEEN');
 node('p',list,'Was soll im Spiel besser werden? Bitte keine privaten Daten, Links oder Code eingeben.');
 const form=node('form',list);form.style.cssText='display:grid;gap:12px;padding:8px;max-width:560px';
 const categoryLabel=node('label',form,'Kategorie');
 const category=node('select',categoryLabel);category.style.cssText='display:block;width:100%;padding:10px;font-size:16px';
 for(const [key,name] of [['graphics','Grafik'],['world','Stadt & Welt'],['gameplay','Spielspaß'],['controls','Steuerung'],['performance','Performance'],['accessibility','Barrierefreiheit'],['other','Sonstiges']]){const opt=node('option',category,name);opt.value=key;}
 const label=node('label',form,'Deine Idee');
 const idea=node('textarea',label);idea.required=true;idea.minLength=25;idea.maxLength=800;idea.rows=5;idea.placeholder='Beschreibe, was sich verbessern soll und warum.';idea.style.cssText='display:block;box-sizing:border-box;width:100%;font-size:16px;padding:10px;resize:vertical';
 idea.setAttribute('aria-describedby','ccIVIdeaCount ccIVIdeaStatus');
 const count=node('small',form);count.id='ccIVIdeaCount';
 const status=node('p',form,'Vorschläge werden vor einer Übernahme geprüft.');status.id='ccIVIdeaStatus';status.setAttribute('role','status');status.setAttribute('aria-live','polite');
 const send=node('button',form,'Idee einreichen');send.type='submit';
 const developer=node('a',list,'Developer Center (privat)');developer.href='/developer';developer.target='_blank';developer.rel='noopener noreferrer';developer.style.cssText='display:block;color:#a8defa;padding:12px';
 const lab=node('a',list,'Test Lab · Fehler finden');lab.href='/testlab';lab.target='_blank';lab.rel='noopener noreferrer';lab.style.cssText='display:block;color:#a8defa;padding:12px';
 const cancel=node('button',form,'Zurück');cancel.type='button';
 const draft=window.ccIVIdeaDraft||(window.ccIVIdeaDraft={category:'graphics',idea:''});
 category.value=draft.category;idea.value=draft.idea;
 let busy=false,closed=false,controller=null;
 const normalized=()=>idea.value.normalize('NFKC').trim().replace(/\s+/gu,' ');
 const save=()=>{draft.category=category.value;draft.idea=idea.value.slice(0,800);};
 const refresh=()=>{const n=Array.from(normalized()).length;count.textContent=n+' / 800 Zeichen (mindestens 25)';send.disabled=busy||n<25||n>800;};
 idea.addEventListener('input',()=>{save();refresh();});category.addEventListener('change',save);
 cancel.onclick=()=>{save();closed=true;if(controller)controller.abort();list.replaceChildren();back();};
 refresh();
 form.addEventListener('submit',async e=>{
  e.preventDefault();if(busy||closed)return;
  const body=normalized(),n=Array.from(body).length;
  if(n<25||n>800){status.textContent='Bitte 25 bis 800 Zeichen eingeben.';refresh();return;}
  if(/https?:\/\/|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}/i.test(body)){status.textContent='Bitte keine Links oder E-Mail-Adressen eingeben.';return;}
  busy=true;save();refresh();category.disabled=idea.disabled=true;status.textContent='Wird eingereicht...';
  controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),12000);
  try{
   const response=await fetch('/api/iv/ideas',{method:'POST',cache:'no-store',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:category.value,idea:body}),signal:controller.signal});
   let data;try{data=await response.json();}catch{data={};}
   if(closed)return;
   if(!response.ok){status.textContent=response.status===429?'Zu viele Ideen. Bitte später erneut versuchen.':response.status===409?'Diese Idee wurde bereits vorgeschlagen.':typeof data.error==='string'?data.error:'Einreichen fehlgeschlagen.';return;}
   if(typeof data.id!=='string'||!/^[A-Za-z0-9_-]{16}$/.test(data.id)||data.status!=='pending_review'){status.textContent='Antwort nicht bestätigt. Bitte später erneut versuchen.';return;}
   status.textContent='Eingereicht – wartet auf Prüfung. ID: '+data.id;idea.value='';save();
  }catch(e){if(!closed)status.textContent=e.name==='AbortError'?'Zeitüberschreitung. Dein Entwurf bleibt erhalten.':'Keine Verbindung. Dein Entwurf bleibt erhalten.';}
  finally{clearTimeout(timeout);controller=null;busy=false;if(!closed){category.disabled=idea.disabled=false;refresh();}}
 });
};
</script>
""".encode('utf-8')
    return source.replace(end,ui+end,1)


# Standard Gamepad API, Theo layout, development build; hardware test pending.
_ccpad_anchor=b'function frame(now){'
_ccpad_tick=b'dotUpdate(now);gamePolishFrame(now,dt);'
if HTML.count(_ccpad_anchor)==1 and HTML.count(_ccpad_tick)==1:
    HTML=HTML.replace(_ccpad_anchor,"function ccPadEdges(buttons, previous) {\n const down=i=>!!buttons?.[i]?.pressed;\n return {pause:down(0)&&!previous?.[0],more:down(1)&&!previous?.[1],map:down(2)&&!previous?.[2],action:down(3)&&!previous?.[3],aim:down(7)&&!previous?.[7],fire:down(6)&&!previous?.[6],zoomIn:down(12)&&!previous?.[12],zoomOut:down(13)&&!previous?.[13],dance:down(14)&&!previous?.[14],phone:down(15)&&!previous?.[15]};\n}\nfunction ccPadClear(){\n if(ccPadOwned&&!keys.size&&!Array.from(touch.values()).some(t=>t.el===document.getElementById('joy'))){input.x=0;input.y=0;}\n ccPadOwned=false;\n}\nfunction ccPadReset(){ccPadClear();ccPadArmed=false;ccPadPrev=[];ccPadIndex=null;}\nfunction ccPadTick(dt){\n let p;try{p=Array.from(navigator.getGamepads?.()||[]).find(g=>g&&g.connected&&g.mapping==='standard'&&g.axes?.length>=4&&g.buttons?.length>=16);}catch(_){}\n if(!p||document.hidden||(typeof document.hasFocus==='function'&&!document.hasFocus())){ccPadReset();return;}\n if(ccPadIndex!==p.index){ccPadReset();ccPadIndex=p.index;}\n const axis=i=>{const v=p.axes?.[i];return !Number.isFinite(v)||Math.abs(v)<=.18?0:Math.sign(v)*Math.min(1,(Math.abs(v)-.18)/.82);};\n const e=ccPadEdges(p.buttons,ccPadPrev);\n ccPadPrev=Array.from(p.buttons,b=>!!b?.pressed);\n if(!ccPadArmed){if(!ccPadPrev.some(Boolean)&&p.axes.every(x=>Number.isFinite(x)&&Math.abs(x)<=.18))ccPadArmed=true;return;}\n if(document.activeElement?.matches('input,textarea,select,[contenteditable]:not([contenteditable=false])')||dot3D){ccPadClear();ccPadArmed=false;return;}\n if(mapOpen){\n  ccPadClear();\n  if(e.map||e.more){closeMap();return;}\n  if(e.zoomIn||e.zoomOut){const label=e.zoomIn?'+':'−';Array.from(document.querySelectorAll('#mapbar button')).find(b=>(b.textContent||'').trim()===label)?.click();}\n  return;\n }\n if(phoneOpen){ccPadClear();if(e.phone||e.more)closePhone();return;}\n const more=document.getElementById('cc76menu');\n if(more&&!more.hidden){ccPadClear();if(e.more)document.getElementById('cc76close')?.click();return;}\n if(scene==='pause'){ccPadClear();if(e.pause)document.getElementById('start')?.click();return;}\n if(!active()||wheelOpen||mpDead){ccPadClear();ccPadArmed=false;return;}\n if(e.pause){ccPadClear();document.getElementById('pause')?.click();return;}\n if(e.more){ccPadClear();document.getElementById('cc76more')?.click();return;}\n if(e.map){ccPadClear();openMap();return;}\n if(e.phone){ccPadClear();showPhone();return;}\n if(e.action){ccPadClear();action();return;}\n if(e.dance&&!car)document.getElementById('cc49DanceButton')?.click();\n if(keys.size||touch.size){ccPadClear();return;}\n let x=axis(0),y=-axis(1);const mag=Math.hypot(x,y);if(mag>1){x/=mag;y/=mag;}\n if(x||y||ccPadOwned){input.x=x;input.y=y;ccPadOwned=!!(x||y);}\n const rx=axis(2),ry=axis(3),step=Number.isFinite(dt)?Math.max(0,Math.min(.05,dt)):0;if(rx||ry)lookMove(rx*step*650,ry*step*650);\n if(!car&&e.aim)document.getElementById('aim')?.click();\n if(!car&&e.fire)shoot();\n}\nlet ccPadOwned=false,ccPadArmed=false,ccPadPrev=[],ccPadIndex=null;\nwindow.addEventListener('blur',ccPadReset);window.addEventListener('pagehide',ccPadReset);\nwindow.addEventListener('gamepaddisconnected',ccPadReset);\ndocument.addEventListener('visibilitychange',()=>{if(document.hidden)ccPadReset();});\n".encode('utf-8')+_ccpad_anchor,1).replace(_ccpad_tick,b'dotUpdate(now);ccPadTick(dt);gamePolishFrame(now,dt);',1)
# IV adaptive licensed recorded soundtrack; preserve existing sound effects.
for _ivmusic_a,_ivmusic_b in [["const soundSettings=","const ccIVTracks={\"calm\":[\"District Four\",\"District Four.mp3\"],\"drive\":[\"Miami Nights - Extended Theme\",\"Miami Nights - Extended Theme.mp3\"],\"tension\":[\"The Complex\",\"The%20Complex.mp3\"],\"action\":[\"Urban Gauntlet\",\"Urban Gauntlet.mp3\"]},ccIVMusicBase='https://incompetech.com/music/royalty-free/mp3-royaltyfree/';\nfunction ccIVMusicChoice(s){return 'calm';}\nconst ccIVMusic=new Audio();ccIVMusic.loop=true;ccIVMusic.preload='none';ccIVMusic.addEventListener('error',()=>{if(ccIVMusic.dataset.fallback==='1')return;ccIVMusic.dataset.fallback='1';ccIVMusic.src=ccIVMusicBase+({calm:'Wallpaper.mp3',drive:'Cipher2.mp3',tension:'The%20Complex.mp3',action:'Prelude%20and%20Action.mp3'}[ccIVMusicKey]||'Wallpaper.mp3');ccIVMusicRetry=0;});\nlet ccIVMusicKey='',ccIVMusicCandidate='',ccIVMusicSince=0,ccIVMusicRetry=0,ccIVMusicPending=false;\nfunction ccIVMusicUpdate(gesture=false){\n const now=performance.now(),label=document.getElementById('ccIVMusicStatus');\n if(ccIVMusic.dataset.standard!=='1'){ccIVMusic.dataset.standard='1';stations.fill('STANDARD-MUSIK');music.fill(ccIVMusicBase+ccIVTracks.calm[1],1);radioStep=function(){notice('Standard-Musik läuft überall · Lautstärke unter Ton & Musik');};}\n if(station!==0||!audio.paused){audio.pause();station=0;}\n if(!soundEnabled||soundSettings.muted||soundSettings.music<=0||document.hidden||scene==='pause'){ccIVMusic.pause();if(label)label.textContent='Standard-Musik pausiert';return;}\n const key=ccIVMusicChoice({wanted:Number(wanted)||0,race:!!race,mission:!!pending,flying:['flight','boarding','airbrief'].includes(scene),indoor:!!roomAt,relax:['social','activity','sleep','menu'].includes(scene),driving:scene==='play'&&!!car,night:realDay(worldClock(),rainMode).level<.55,rain:currentClimate().wet>.45});\n if(key!==ccIVMusicCandidate){ccIVMusicCandidate=key;ccIVMusicSince=now;}\n if(ccIVMusicKey!==key){ccIVMusic.pause();ccIVMusicKey=key;ccIVMusic.src=ccIVMusicBase+ccIVTracks[key][1];ccIVMusicRetry=0;ccIVMusic.dataset.fallback='0';}\n const voice=now<nativeVoiceUntil||!!window.speechSynthesis?.speaking;\n ccIVMusic.volume=Math.max(0,Math.min(1,soundSettings.music*(voice?.25:.72)));\n if(ccIVMusic.paused&&!ccIVMusicPending&&(gesture||now>=ccIVMusicRetry)){ccIVMusicPending=true;ccIVMusicRetry=now+12000;Promise.resolve(ccIVMusic.play()).catch(()=>{if(label)label.textContent='Musik nicht verfügbar – Ton erneut antippen';}).finally(()=>{ccIVMusicPending=false;});}\n if(label&&!ccIVMusic.paused)label.textContent='Jetzt läuft: '+(ccIVMusic.dataset.fallback==='1'?'Wallpaper':ccIVTracks[ccIVMusicKey][0])+' – Kevin MacLeod';\n}\ndocument.addEventListener('visibilitychange',()=>{if(document.hidden)ccIVMusic.pause();});\nwindow.addEventListener('pagehide',()=>ccIVMusic.pause());\nfor(const e of ['pointerup','touchend','keydown'])window.addEventListener(e,()=>{if(soundEnabled)ccIVMusicUpdate(true);},true);\n\nconst soundSettings="],["musicTick(mode);s.lastScene=scene;","ccIVMusicUpdate();s.lastScene=scene;"],["audio.loop=true;let station=0;","music.splice(0,music.length,...[\"\",\"https://incompetech.com/music/royalty-free/mp3-royaltyfree/Cipher2.mp3\",\"https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Complex.mp3\",\"https://incompetech.com/music/royalty-free/mp3-royaltyfree/Wallpaper.mp3\"]);audio.loop=true;let station=0;"],["<div id=\"sndstatus\"></div>","<div id=\"sndstatus\"></div><div id=\"ccIVMusicStatus\" role=\"status\">Adaptiver Soundtrack</div><details style=\"font-size:11px;max-width:90%\"><summary>Musik &amp; Lizenz</summary>District Four, Miami Nights - Extended Theme, Urban Gauntlet, The Complex, Wallpaper, Cipher, Prelude and Action — Kevin MacLeod (incompetech.com). <a href=\"https://creativecommons.org/licenses/by/4.0/\" target=\"_blank\" rel=\"noopener noreferrer\">CC BY 4.0</a>. <a href=\"https://incompetech.com/music/royalty-free/music.html\" target=\"_blank\" rel=\"noopener noreferrer\">Originalaufnahmen</a>. Automatische Auswahl, Wiederholung und Lautstärkeanpassung.</details>"],["soundEnabled=true;unlockSound();","soundEnabled=true;unlockSound();ccIVMusicUpdate(true);"]]:
    _ivmusic_a,_ivmusic_b=_ivmusic_a.encode('utf-8'),_ivmusic_b.encode('utf-8')
    if HTML.count(_ivmusic_a)!=1: raise RuntimeError('IV music anchor mismatch: '+repr(_ivmusic_a[:80]))
    HTML=HTML.replace(_ivmusic_a,_ivmusic_b,1)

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
        (b'weapon=(weapon+d+6)%6;openWheel()', b'weapon=0;closeWheel()'),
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
 init(true);
};
if(scene==='menu')$('start').textContent='FREIES SPIEL';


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
  else mission.textContent='FREIES SPIEL | LEVEL '+ccPeaceLevel();
 }
}

const ccPeaceBaseFrame=gamePolishFrame;
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();ccPeaceLifeTick(now);ccPeaceCompactTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)


# IV perspective minimap: original world data and full-map controls remain shared.
for _ivmap_a, _ivmap_b in [
    ("function drawMap(c,mini){", "function ccIVMiniProject(x,z,y,p,a,k,W,H){\n a=Number.isFinite(a)?a:0;const dx=x-p.x,dz=z-p.z,forward=Math.sin(a)*dx+Math.cos(a)*dz,right=-Math.cos(a)*dx+Math.sin(a)*dz;\n const depth=1+Math.max(-.4,Math.min(1.2,forward/160));\n return [W/2+right*k/depth,H*.78-(forward*.73+y*.8)*k/depth];\n}\nfunction ccIVMiniBuildings(objects,p){\n return objects.filter(o=>o&&Number.isFinite(o.x)&&Number.isFinite(o.z)&&Number.isFinite(o.w)&&Number.isFinite(o.d)&&o.w>1&&o.d>1&&(o.x-p.x)**2+(o.z-p.z)**2<15625)\n .sort((a,b)=>((a.x-p.x)**2+(a.z-p.z)**2)-((b.x-p.x)**2+(b.z-p.z)**2)).slice(0,80);\n}\nfunction ccIVMiniBuilding(ctx,o,project){\n const h=Number.isFinite(o.h)&&o.h>0?Math.min(o.h,65):0;\n const corners=[[o.x-o.w/2,o.z-o.d/2],[o.x+o.w/2,o.z-o.d/2],[o.x+o.w/2,o.z+o.d/2],[o.x-o.w/2,o.z+o.d/2]];\n const ground=corners.map(v=>project(v[0],v[1])),roof=corners.map(v=>project(v[0],v[1],h));\n function poly(pts,color){ctx.beginPath();pts.forEach((v,i)=>i?ctx.lineTo(...v):ctx.moveTo(...v));ctx.closePath();ctx.fillStyle=color;ctx.fill();}\n if(h){const order=[0,1,2,3].sort((a,b)=>(ground[a][1]+ground[(a+1)%4][1])-(ground[b][1]+ground[(b+1)%4][1]));\n for(const i of order){const j=(i+1)%4;poly([ground[i],ground[j],roof[j],roof[i]],i%2?'#475966':'#364651');}}\n poly(roof,o.landmark?'#c5aa7d':h?'#85939c':'#65717a');\n}\nfunction ccIVMiniInfo(ctx,W,H,a,nav,region){\n ctx.save();ctx.font='bold 11px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';\n const x=W-17,y=17,nx=Math.sin(a),ny=-Math.cos(a);\n ctx.fillStyle='#172630';ctx.beginPath();ctx.arc(x,y,13,0,Math.PI*2);ctx.fill();\n ctx.fillStyle='#fff';ctx.fillText('N',x+nx*8,y+ny*8);\n if(nav&&nav.region===region&&Number.isFinite(nav.L)&&Number.isFinite(nav.progress)){\n const d=Math.max(0,nav.L-Math.max(0,nav.progress)),label=d>=1000?(d/1000).toFixed(1)+' km':Math.round(d)+' m';\n ctx.fillStyle='#172630';ctx.fillRect(5,H-22,60,18);ctx.fillStyle='#e2c7ff';ctx.fillText(label,35,H-13);}\n ctx.restore();\n}\nfunction drawMap(c,mini){"),
    ("function project(x,z){if(!mini)", "function project(x,z,y=0){if(!mini)"),
    ("let dx=x-p.x,dz=z-p.z;return [W/2+(-Math.cos(yaw)*dx+Math.sin(yaw)*dz)*k,H/2-(Math.sin(yaw)*dx+Math.cos(yaw)*dz)*k]", "return ccIVMiniProject(x,z,y,p,p.a||0,k,W,H)"),
    ("for(let o of [...extraBuildings,...shops,...(mini||cc33Map.zoom>2?blocks.filter(b=>b.cc33House):[])]){if(mini&&D(o,p)>125)continue;", "const ccIVMapObjects=[...extraBuildings,...shops,...(mini||cc33Map.zoom>2?blocks.filter(b=>b.cc33House||b.cc50Infill):[])];if(mini){const list=ccIVMiniBuildings(ccIVMapObjects,p).sort((a,b)=>project(a.x,a.z)[1]-project(b.x,b.z)[1]);for(const o of list)ccIVMiniBuilding(ctx,o,project);}for(let o of (mini?[]:ccIVMapObjects)){if(mini&&D(o,p)>125)continue;"),
    ("let q=project(p.x,p.z),f=project(", "if(mini)ccIVMiniInfo(ctx,W,H,p.a||0,cc38Nav,regionIndex);let q=project(p.x,p.z),f=project("),
]:
    _ivmap_a, _ivmap_b = _ivmap_a.encode('utf-8'), _ivmap_b.encode('utf-8')
    if HTML.count(_ivmap_a) != 1: raise RuntimeError('IV minimap patch mismatch: '+repr(_ivmap_a[:100]))
    HTML=HTML.replace(_ivmap_a,_ivmap_b,1)


# IV adaptive shadow stability and wet-light draw budget.
for _ivlight_a, _ivlight_b in [
    ("function prepareShadows(c,inside){", "// IV: hysteresis prevents shadow flicker near the automatic quality threshold.\nlet ccIVShadowReady=false,ccIVShadowSun=null;\nfunction ccIVShadowEnabled(previous,fps,scale,quality,supported,blocked){\n if(blocked||!supported||quality===1||!Number.isFinite(fps)||!Number.isFinite(scale))return false;\n return previous?fps>=30&&scale>=.59:fps>=37&&scale>=.67;\n}\nfunction ccIVShadowRefresh(previous,sun,elapsed,movement,regionChanged,enabledBefore,fps){\n if(!enabledBefore||regionChanged||!previous||!Number.isFinite(elapsed)||elapsed<0)return true;\n const changed=previous.some((v,i)=>Math.abs(v-sun[i])>.035);\n return changed||elapsed>(fps<45?230:115)||movement>4.5;\n}\nfunction prepareShadows(c,inside){"),
    ("if(inside||scene==='flight'||scene==='boarding'||scene==='airbrief'||quality===1||!shadowGPU||cc43Quality(null,quality)<2)return false;", "const ccIVWasShadowReady=ccIVShadowReady;ccIVShadowReady=ccIVShadowEnabled(ccIVShadowReady,fps,scale,quality,!!shadowGPU,inside||scene==='flight'||scene==='boarding'||scene==='airbrief');if(!ccIVShadowReady)return false;"),
    ("if(!shadowCenter||shadowRegion!==regionIndex||now-shadowStamp>(cc43Quality(null,quality)<2?230:155)||D(p,shadowCenter)>4.5){", "if(!shadowCenter||ccIVShadowRefresh(ccIVShadowSun,SUN,now-shadowStamp,D(p,shadowCenter),shadowRegion!==regionIndex,ccIVWasShadowReady,fps)){ccIVShadowSun=Array.from(SUN);"),
    ("let wet=currentClimate().wet,night=realDay(worldClock(),rainMode).level<.65;if(wet<.05&&!night)return;", "let wet=Math.max(0,Math.min(1,currentClimate().wet||0));const nightT=Math.max(0,Math.min(1,(.70-realDay(worldClock(),rainMode).level)/.30)),nightPower=nightT*nightT*(3-2*nightT),night=nightPower>0;if(wet<.05&&!night)return;const wetT=Math.min(1,Math.max(0,(wet-.05)/.55)),wetFade=wetT*wetT*(3-2*wetT);"),
    ("for(let o of cars){if(D(o,p)>65)continue;let dx=Math.sin(o.a),dz=Math.cos(o.a),head=", "if(night&&regionWorld){const ivLampLimit=quality===1||fps<30?6:12;for(const o of ccIVLampPools(localProps(p.x,p.z,48),p,ivLampLimit)){const power=o.fade*.78*nightPower;draw(beamMesh,o.x,0,o.z,o.a,[power,power*(.78+.17*o.hue),power*(.48+.38*o.hue)],[4.4,1,5.6]);}}const lightCars=ccIVLightCars(cars,p,car,quality===1||fps<30?8:16);for(const {o,fade} of lightCars){let dx=Math.sin(o.a),dz=Math.cos(o.a),head="),
    ("o.a,[1,.94,.81],[1.65,1,6.6]", "o.a,[fade*nightPower,.94*fade*nightPower,.81*fade*nightPower],[1.65,1,6.6]"),
    ("o.a,[1,.82,.59],[.66,1,3.8]", "o.a,[wetFade*fade,.82*wetFade*fade,.59*wetFade*fade],[.66,1,3.8]"),
    ("o.a,[.86,.055,.025],[.42,1,1.9]", "o.a,[.86*wetFade*fade,.055*wetFade*fade,.025*wetFade*fade],[.42,1,1.9]"),
]:
    _ivlight_a, _ivlight_b = _ivlight_a.encode('utf-8'), _ivlight_b.encode('utf-8')
    if HTML.count(_ivlight_a) != 1: raise RuntimeError('IV light patch mismatch: '+repr(_ivlight_a[:100]))
    HTML=HTML.replace(_ivlight_a,_ivlight_b,1)


# IV distance-faded vehicle lights, own vehicle priority within existing budget.
_ivcar_light_anchor=b'function wetLights(p){'
if HTML.count(_ivcar_light_anchor)!=1: raise RuntimeError('IV vehicle light helper mismatch')
HTML=HTML.replace(_ivcar_light_anchor,"function ccIVLightCars(cars,p,own,limit){\n const list=[],seen=new Set();limit=Number.isFinite(limit)?Math.max(0,Math.min(16,Math.floor(limit))):0;if(!limit)return list;\n if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return list;\n for(const o of (cars||[])){\n  if(seen.has(o))continue;seen.add(o);\n  if(!o||!Number.isFinite(o.x)||!Number.isFinite(o.z)||!Number.isFinite(o.a))continue;\n  const dx=o.x-p.x,dz=o.z-p.z,d2=dx*dx+dz*dz;if(!Number.isFinite(d2)||d2>=4225)continue;const d=Math.sqrt(d2);\n  const t=Math.max(0,Math.min(1,(65-d)/18));\n  const fade=t*t*(3-2*t);if(fade>0)list.push({o,d,fade});\n }\n return list.sort((a,b)=>Number(b.o===own)-Number(a.o===own)||a.d-b.d).slice(0,limit);\n}\n".encode('utf-8')+_ivcar_light_anchor,1)

# IV street-light pool helper, inserted before the existing render pass.
_ivlamp_anchor=b'function wetLights(p){'
if HTML.count(_ivlamp_anchor)==1:
    HTML=HTML.replace(_ivlamp_anchor,"function ccIVLampPools(props,p,limit){\n const list=[],seen=new Set();limit=Number.isFinite(limit)?Math.max(0,Math.min(12,Math.floor(limit))):0;if(!limit)return list;\n if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return list;\n for(const o of (props||[])){if(seen.has(o))continue;seen.add(o);\n  if(!o||o.kind!=='lamp'||o.cc801Knocked||o.moving||!Number.isFinite(o.x)||!Number.isFinite(o.z)||!Number.isFinite(o.a)||![o.y??0,o.pitch??0,o.roll??0].every(Number.isFinite)||Math.abs(o.y??0)>.15||Math.hypot(o.pitch??0,o.roll??0)>.18)continue;\n  const dx=o.x-p.x,dz=o.z-p.z,d2=dx*dx+dz*dz;if(!Number.isFinite(d2)||d2>=2304)continue;const d=Math.sqrt(d2);\n  const t=Math.min(1,Math.max(0,(48-d)/15)),fade=t*t*(3-2*t);\n  const hue=.5+.5*Math.sin((Number.isFinite(o.ox)?o.ox:o.x)*.13+(Number.isFinite(o.oz)?o.oz:o.z)*.27);\n  if(fade>0)list.push({x:o.x+.43*Math.cos(o.a),z:o.z-.43*Math.sin(o.a),a:o.a,d,fade,hue});\n }\n return list.sort((a,b)=>a.d-b.d).slice(0,limit);\n}\n".encode('utf-8')+_ivlamp_anchor,1)
else:
    raise RuntimeError('IV lamp helper anchor mismatch')

# IV road aggregate and irregular wet patches (existing asphalt material only).
_ivroad_a=b'float wear=noise2(P.xz*.7);'
_ivroad_b=b'float wear=noise2(P.xz*.7);float ivRoadFade=1.-smoothstep(6.,38.,length(eye-P));float ivRoadGravel=noise2(mod(P.xz,64.)*19.);float ivRoadPatch=noise2(mod(P.xz,64.)*2.3);float ivRoadRepair=ivRoadFade*smoothstep(.57,.72,ivRoadPatch);grain=mix(grain,ivRoadGravel,ivRoadFade*.42);grain=mix(grain,.39,ivRoadRepair*.28);wear=mix(wear,.24,ivRoadRepair*.65);puddle=clamp(puddle+ivRoadFade*(ivRoadPatch-.5)*.24-ivRoadRepair*.12,0.,1.);'
if HTML.count(_ivroad_a)==1:
    HTML=HTML.replace(_ivroad_a,_ivroad_b,1)
else:
    print('IV road detail skipped: incompatible anchor',flush=True)

# IV cinematic atmosphere, sky depth, ocean surface and opaque-scene color grade.
for _ivcine_a, _ivcine_b in [
    ("vec3 atmosphere(vec3 r){float h=max(0.,r.y);vec3 col=mix(horizon,zenith,smoothstep(0.,.85,h));float sun=max(0.,dot(r,normalize(sunDirection)));float sunGlow=smoothstep(.15,.55,light);col+=mix(vec3(.40,.15,.035),vec3(.19,.16,.10),smoothstep(.15,.75,sunDirection.y))*pow(sun,12.)*sunGlow;col+=vec3(.95,.83,.58)*pow(sun,650.)*sunGlow;return col;}", "vec3 ccIVGrade(vec3 c){\n c=max(c,vec3(0.));\n float l=dot(c,vec3(.2126,.7152,.0722));\n vec3 b=mix(vec3(l),c,mix(1.12,.93,clamp(wet,0.,1.)));\n float low=1.-smoothstep(.04,.55,l);\n b*=mix(vec3(1.),vec3(.88,.96,1.10),low*.65);\n float gold=(1.-smoothstep(.16,.68,sunDirection.y))*smoothstep(.32,.65,light)*(1.-wet);\n b*=mix(vec3(1.),vec3(1.12,1.035,.89),gold*smoothstep(.30,.85,l));\n b*=.93+.15*smoothstep(.03,.78,l);\n vec3 excess=max(b-vec3(.72),vec3(0.));b=min(b,vec3(.72))+excess/(1.+excess*2.8);return clamp(b,0.,1.);\n}\nvec3 atmosphere(vec3 r){\n float h=max(0.,r.y);\n vec3 col=mix(horizon,zenith,pow(clamp(h,0.,1.),.58));\n vec3 s=normalize(sunDirection);\n float align=max(0.,dot(r,s));\n float visible=smoothstep(.30,.60,light)*(1.-.78*wet);\n vec3 solar=mix(vec3(1.,.51,.18),vec3(1.,.90,.69),smoothstep(.12,.75,s.y));\n float disc=1.-smoothstep(.0045,.0095,length(r-s));float haze=exp(-max(0.,r.y)*9.);col=mix(col,horizon,haze*.22);\n float aerosol=pow(align,4.)*(1.-smoothstep(.15,.85,h));col+=solar*(.12*aerosol+.30*pow(align,10.)+.17*pow(align,90.)+1.35*disc)*visible;\n return col;\n}"),
    ('function realDay(t,mode){let hour=realHour(t);let h=mode===1?18.1:hour;let angle=(h-6)*TAU/24,alt=Math.sin(angle),level=.035+.965*smoothstepReal(-.12,.65,alt);let clouds=mode===3?climateAt(t).cloud:mode===0?1:0;level*=1-clouds*.30;let glow=(1-smoothstepReal(.0,.54,Math.abs(alt)))*smoothstepReal(-.2,.03,alt);let daylight=smoothstepReal(-.2,.3,alt);let sun=norm([Math.cos(angle)*.76,Math.max(.08,alt),-.43]);let horizon=[mix(.018,.68,daylight)+.19*glow,mix(.025,.80,daylight)-.19*glow,mix(.055,.91,daylight)-.35*glow];let zenith=[mix(.055,.13,daylight)+.08*glow,mix(.085,.39,daylight)-.11*glow,mix(.20,.70,daylight)-.12*glow];if(clouds>.1){horizon=horizon.map((v,i)=>mix(v,[.39,.42,.48][i]*Math.max(.45,level),clouds*.65));zenith=zenith.map((v,i)=>mix(v,[.16,.19,.25][i]*Math.max(.45,level),clouds*.55));}return {hour,level,sun,horizon,zenith};}', 'function realDay(t,mode){\n let hour=realHour(t),h=mode===1?18.1:hour,angle=(h-6)*TAU/24,alt=Math.sin(angle);\n let level=.035+.965*smoothstepReal(-.12,.65,alt),clouds=mode===3?climateAt(t).cloud:mode===0?1:0;\n clouds=clamp(clouds,0,1);level*=1-clouds*.30;\n let day=smoothstepReal(-.18,.38,alt),twilight=(1-smoothstepReal(.025,.55,Math.abs(alt)))*smoothstepReal(-.24,.03,alt);\n const sun=norm([Math.cos(angle)*.76,Math.max(.08,alt),-.43]);\n let horizon=[mix(.018,.58,day),mix(.025,.74,day),mix(.055,.91,day)];\n let zenith=[mix(.020,.070,day),mix(.035,.29,day),mix(.105,.63,day)];\n horizon=horizon.map((v,i)=>mix(v,[.93,.48,.23][i],twilight*.72));\n zenith=zenith.map((v,i)=>mix(v,[.22,.19,.38][i],twilight*.42));\n horizon=horizon.map((v,i)=>mix(v,[.43,.47,.54][i]*Math.max(.48,level),clouds*.72));\n zenith=zenith.map((v,i)=>mix(v,[.22,.28,.37][i]*Math.max(.48,level),clouds*.68));\n return {hour,level,sun,horizon,zenith};\n}'),
    ("gl_FragColor=vec4(clamp(color,0.,1.),1.);return;}", "gl_FragColor=vec4(ccIVGrade(color),1.);return;}"),
    ("float cloudLight=smoothstep(.38,.8,clouds+noise2(uv*1.7+vec2(.4,.1))*.13);", "float cloudLight=smoothstep(.38,.8,clouds+noise2(uv*1.7+vec2(.4,.1))*.13);float cloudRelief=clamp((clouds-noise2(uv+vec2(.21,-.14)))*.85+.48,0.,1.);"),
    ("color+=vec3(.18,.15,.11)*cloudLight*shape*max(0.,dot(r,normalize(sunDirection)))*(1.-wet)*light;", "color+=mix(vec3(-.055,-.065,-.075),vec3(.23,.18,.11),cloudRelief)*shape*light*(1.-wet*.5);color+=vec3(.18,.15,.11)*cloudLight*shape*max(0.,dot(r,normalize(sunDirection)))*(1.-wet)*light;"),
    ("vec3 wn=normalize(vec3(.075*cos(a)-.060*cos(b)+.025*cos(cw)*rippleFade,1.,.035*cos(a)+.095*cos(b)+.035*sin(cw)*rippleFade));", "float windWave=P.x*.23-P.z*.51+t*.82;float fineWave=P.x*4.4-P.z*3.1+t*3.5;vec3 wn=normalize(vec3(.105*cos(a)-.067*cos(b)+.032*cos(windWave)+(.032*cos(cw)+.016*cos(fineWave)*(1.-smoothstep(8.,28.,length(eye-P))))*rippleFade,1.,.045*cos(a)+.115*cos(b)-.040*cos(windWave)+(.033*sin(cw)-.018*cos(fineWave)*(1.-smoothstep(8.,28.,length(eye-P))))*rippleFade));"),
    ("float shine=pow(max(0.,dot(wn,normalize(v+sunDirection))),95.);col+=vec3(.85,.76,.55)*shine*light*.8;", "float ivWaterDepth=clamp(1.-exp(-max(0.,abs(P.x-195.))*.045),0.,1.);float ivWaterFacing=clamp(dot(v,wn),0.,1.);float ivWaterTransmission=(1.-pow(1.-ivWaterFacing,5.))*(1.-ivWaterDepth*.72);vec3 ivWaterScatter=mix(vec3(.09,.34,.29),vec3(.015,.10,.18),ivWaterDepth);col=mix(col,ivWaterScatter,ivWaterTransmission*.16);float nhWater=max(0.,dot(wn,normalize(v+sunDirection)));float ivWaterF=.02+.98*pow(1.-clamp(abs(dot(wn,v)),0.,1.),5.);col=mix(col,atmosphere(reflect(-v,wn)),ivWaterF*.42);float shine=.72*pow(nhWater,150.)+.24*pow(nhWater,36.);vec3 waterSun=mix(vec3(1.,.53,.22),vec3(.93,.90,.76),smoothstep(.12,.70,sunDirection.y));col+=waterSun*shine*light*(1.-wet*.65);"),
    ("gl_FragColor=vec4(outc,1.);}", "gl_FragColor=vec4(ccIVGrade(outc),1.);}"),
]:
    _ivcine_a, _ivcine_b = _ivcine_a.encode('utf-8'), _ivcine_b.encode('utf-8')
    if HTML.count(_ivcine_a)!=1: raise RuntimeError('IV cinematic patch mismatch: '+repr(_ivcine_a[:100]))
    HTML=HTML.replace(_ivcine_a,_ivcine_b,1)

# IV archipelago coastal rendering: atomic compatibility patch.
_ivcoast_pairs = [
    ("uniform sampler2D shadowTex;", "uniform sampler2D shadowTex;\nuniform sampler2D ccIVCoastMap;uniform float ccIVCoastOn;\nfloat ccIVShoreDistance(vec2 p){vec2 uv=(p-vec2(-2560.,-1536.))/vec2(6912.,3840.);if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.)return 64.;return texture2D(ccIVCoastMap,uv).r*64.;}"),
    ("function cinematicSky(c,w,h,inside){", "function ccIVCoastAtlas(islands,W=2048,H=1024){\n const x0=-2560,z0=-1536,sx=6912/W,sz=3840/H,limit=64;\n const pixels=new Uint8Array(W*H);pixels.fill(255);\n for(const island of islands){const p=island.poly;\n  for(let i=0;i<p.length;i++){\n   const a=p[i],b=p[(i+1)%p.length],dx=b[0]-a[0],dz=b[1]-a[1],l2=dx*dx+dz*dz;\n   if(l2<1e-8)continue;\n   const ix0=Math.max(0,Math.floor((Math.min(a[0],b[0])-limit-x0)/sx)),ix1=Math.min(W-1,Math.floor((Math.max(a[0],b[0])+limit-x0)/sx));\n   const iz0=Math.max(0,Math.floor((Math.min(a[1],b[1])-limit-z0)/sz)),iz1=Math.min(H-1,Math.floor((Math.max(a[1],b[1])+limit-z0)/sz));\n   for(let j=iz0;j<=iz1;j++)for(let k=ix0;k<=ix1;k++){\n    const x=x0+(k+.5)*sx,z=z0+(j+.5)*sz,t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/l2));\n    const ex=x-a[0]-t*dx,ez=z-a[1]-t*dz;\n    if(ex*ex+ez*ez>=limit*limit)continue;\n    const dist=Math.hypot(ex,ez),v=Math.min(255,Math.round(dist/limit*255)),idx=j*W+k;\n    if(v<pixels[idx])pixels[idx]=v;\n   }\n  }\n }\n return pixels;\n}\nfunction ccIVBindCoast(inside){\n if(!ccIVBindCoast.uniforms){\n  ccIVBindCoast.uniforms={map:gl.getUniformLocation(prog,'ccIVCoastMap'),on:gl.getUniformLocation(prog,'ccIVCoastOn')};\n }\n const u=ccIVBindCoast.uniforms;\n gl.uniform1f(u.on,0);\n if(inside||regionIndex!==0||new URLSearchParams(location.search).get('world')==='miami'||ccIVBindCoast.failed)return;\n if(!ccIVBindCoast.tex){\n  let tex=null;\n  try{\n   const maxSize=gl.getParameter(gl.MAX_TEXTURE_SIZE),W=maxSize>=2048?2048:maxSize>=1024?1024:0,H=W/2;\n   if(!W)throw Error('coast texture size');\n   const pixels=ccIVCoastAtlas(cc49Layout().islands,W,H);\n   tex=gl.createTexture();if(!tex)throw Error('coast texture allocation');\n   gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,tex);\n   gl.texImage2D(gl.TEXTURE_2D,0,gl.LUMINANCE,W,H,0,gl.LUMINANCE,gl.UNSIGNED_BYTE,pixels);\n   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);\n   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);\n   if(gl.getError()!==gl.NO_ERROR)throw Error('coast texture upload');\n   ccIVBindCoast.tex=tex;\n  }catch(e){if(tex)gl.deleteTexture(tex);ccIVBindCoast.failed=true;console.warn('IV coast fallback',e);}\n  finally{gl.activeTexture(gl.TEXTURE0);}\n }\n if(!ccIVBindCoast.tex)return;\n gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,ccIVBindCoast.tex);gl.activeTexture(gl.TEXTURE0);\n gl.uniform1i(u.map,1);gl.uniform1f(u.on,1);\n}\nfunction cinematicSky(c,w,h,inside){ccIVBindCoast(inside);"),
    ("float shore=exp(-abs(P.x-195.)*.115);", "float coastD=ccIVCoastOn>.5?ccIVShoreDistance(P.xz):abs(P.x-195.);float shore=exp(-coastD*.085);"),
    ("float ivWaterDepth=clamp(1.-exp(-max(0.,abs(P.x-195.))*.045),0.,1.);", "float ivWaterDepth=clamp(1.-exp(-max(0.,coastD)*.065),0.,1.);"),
    ("vec3 deep=mix(vec3(.018,.125,.195),vec3(.10,.43,.40),shore);", "vec3 deep=mix(vec3(.018,.125,.195),vec3(.08,.38,.35),1.-smoothstep(3.,48.,coastD));deep=mix(deep,vec3(.19,.52,.45),shore*.62);"),
    ("float wave=sin((P.x-195.)*1.35+t*1.8+noise2(vec2(P.z*.1,0.))*2.);", "float wave=sin(coastD*.52+t*(1.55+wet*.55)+noise2(P.xz*.08)*1.8);"),
    ("float foam=smoothstep(.72,.96,wave+.12*sin(P.z*.78+t*.64))*shore;", "float ivFoamBreak=mix(.72,1.,noise2(mod(P.xz,vec2(128.))*.35+vec2(t*.08,-t*.04)));float foam=smoothstep(.68,.95,wave+.11*sin((P.x+P.z)*.37+t*.64))*shore*(.76+.24*wet)*(1.-smoothstep(20.,36.,coastD))*ivFoamBreak;"),
    ("col=mix(C,vec3(.21,.32,.16),forest);", "if(ccIVCoastOn>.5){float shoreLand=ccIVShoreDistance(q);sand=0.;forest=0.;beach=1.-smoothstep(5.,15.,shoreLand+irregular*.16);}col=mix(C,vec3(.21,.32,.16),forest);"),
]
if all(HTML.count(a.encode('utf-8'))==1 for a,b in _ivcoast_pairs):
    for _a,_b in _ivcoast_pairs:
        HTML=HTML.replace(_a.encode('utf-8'),_b.encode('utf-8'),1)
else:
    print('IV coast patch skipped: incompatible anchors',flush=True)

# IV street furniture and distance-faded paving detail.
_ivstreet_pairs = [
    ("function makeStreetModels(){", "function ccIVStreetDetail(b,kind){\n const dark=[.15,.18,.19],steel=[.39,.43,.45],bolt=[.62,.65,.66];\n switch(kind){\n case 'bin':\n  b.box(0,.70,.254,.26,.055,.028,dark,33.7);\n  for(const x of [-.16,.16])b.box(x,.65,.253,.055,.10,.018,steel,33.7);\n  b.box(0,.70,.270,.12,.018,.005,bolt,33.7);\n  b.box(-.16,.65,.265,.022,.025,.005,dark,33.7);\n  b.box(.16,.65,.265,.022,.025,.005,dark,33.7);\n  break;\n case 'lamp':\n  b.box(0,.22,.052,.075,.29,.012,steel,33.7);\n  for(const y of [.25,.47])b.box(0,y,.060,.018,.018,.008,bolt,33.7);\n  b.box(.43,4.105,0,.32,.045,.20,steel,33.7);\n  b.box(0,.22,.060,.045,.18,.005,dark,33.7);\n  b.box(0,.25,.066,.009,.009,.004,dark,33.7);\n  b.box(0,.47,.066,.009,.009,.004,dark,33.7);\n  break;\n case 'bench':\n  for(const x of [-.74,.74]){\n   b.box(x,.52,.08,.07,.22,.07,steel,33.7);\n   b.box(x,.73,.02,.08,.055,.36,steel,33.7);\n  }\n  b.box(-.74,.755,.02,.055,.008,.24,bolt,33.7);\n  b.box(.74,.755,.02,.055,.008,.24,bolt,33.7);\n  b.box(-.74,.52,.12,.025,.025,.006,bolt,33.7);\n  b.box(.74,.52,.12,.025,.025,.006,bolt,33.7);\n  break;\n case 'cone':\n  for(const x of [-.18,.18])for(const z of [-.18,.18])b.box(x,.067,z,.055,.014,.055,[.34,.35,.34],33.5);\n  b.box(-.18,.076,-.18,.025,.004,.025,dark);\n  b.box(.18,.076,.18,.025,.004,.025,dark);\n  break;\n case 'barrel':\n  b.box(.085,.872,0,.095,.003,.095,steel,33.7);\n  b.box(-.11,.872,.035,.065,.003,.065,dark,33.7);\n  b.box(.085,.875,0,.045,.003,.045,dark,33.7);\n  b.box(-.11,.875,.035,.025,.003,.025,bolt,33.7);\n  break;\n case 'crate':\n  for(const x of [-.32,.32])for(const y of [.09,.49])b.box(x,y,.366,.022,.022,.008,steel,33.7);\n  b.box(-.32,.09,.372,.009,.009,.003,dark);\n  b.box(.32,.09,.372,.009,.009,.003,dark);\n  b.box(-.32,.49,.372,.009,.009,.003,dark);\n  b.box(.32,.49,.372,.009,.009,.003,dark);\n  break;\n case 'cart':\n  for(const x of [-.22,.22])b.box(x,.89,-.455,.14,.045,.018,[.28,.30,.31],33.7);\n  b.box(-.22,.89,-.466,.065,.022,.004,steel,33.7);\n  b.box(.22,.89,-.466,.065,.022,.004,steel,33.7);\n  break;\n case 'tires':\n  for(const y of [.12,.39])for(const side of [-1,1])b.box(0,y+.045,side*.365,.22,.055,.025,[.055,.06,.065]);\n  b.box(0,.165,.379,.10,.018,.004,dark);\n  b.box(0,.435,.379,.10,.018,.004,dark);\n  break;\n case 'box':\n  b.box(0,.32,.319,.105,.31,.012,[.72,.62,.40],33.5);\n  b.box(0,.32,.326,.065,.12,.003,[.79,.70,.49],33.5);\n  b.box(0,.32,.328,.04,.025,.002,[.30,.27,.20],33.5);\n  b.box(0,.28,.328,.04,.009,.002,[.30,.27,.20],33.5);\n  break;\n }\n}\nfunction makeStreetModels(){"),
    ("for(let i=1;i<b.v.length;i+=10)b.v[i]-=h*.5;models[kind]=b.upload();", "ccIVStreetDetail(b,kind);for(let i=1;i<b.v.length;i+=10)b.v[i]-=h*.5;models[kind]=b.upload();"),
    ("col*=1.-.13*seam(uv,.012);", "float ivPaveNear=1.-smoothstep(8.,42.,length(eye-P));float ivPaveJoint=seam(uv,.012);col*=1.-(.13+.05*ivPaveNear)*ivPaveJoint;col*=mix(1.,.92+.13*hash2(floor(uv)),ivPaveNear);"),
]
if all(a.encode('utf-8') in HTML and HTML.count(a.encode('utf-8'))==1 for a,b in _ivstreet_pairs):
    for _a,_b in _ivstreet_pairs:
        HTML=HTML.replace(_a.encode('utf-8'),_b.encode('utf-8'),1)
else:
    print('IV street detail skipped: incompatible anchors',flush=True)

PEACEFUL_HTML=peaceful_html(HTML)
HTML=_idea_ui(HTML)
# Opt-in local LA geometry preview; no public release by default.
if os.environ.get('CAVENTRA_IV_LA_PREVIEW')=='1':
    _la_menu=b'<button id="free">'
    if HTML.count(_la_menu)==1:
        HTML=HTML.replace(_la_menu,b'<button onclick="location.href=\'/iv-la-preview\'">LOS ANGELES - ENTWICKLUNGSANSICHT</button>'+_la_menu,1)
PEACEFUL_HTML=_idea_ui(PEACEFUL_HTML)

# IV bounded rain lens and cold-start join timeout; compatible anchors only.
for _ivfx_old,_ivfx_new in [["function rainOverlay(on){","let ivLensDrops=[],ivLensLast=0,ivLensSpawn=0;\nfunction ivLensStep(now){\n if(!rainCtx||rainCanvas.style.display==='none'){ivLensDrops.length=0;ivLensLast=now;ivLensSpawn=0;return;}\n const w=rainCanvas.width,h=rainCanvas.height,dt=Math.max(0,Math.min(.05,(now-(ivLensLast||now))/1000));ivLensLast=now;\n if(w<2||h<2||!cv.width||!cv.height)return;\n const rain=clamp(currentClimate().rain,0,1),refract=Number.isFinite(fps)&&fps>=35,limit=!refract?4:quality===1?8:18;\n if(ivLensDrops.length>limit)ivLensDrops.length=limit;\n ivLensSpawn+=dt*(2+rain*6);\n while(ivLensSpawn>=1){ivLensSpawn--;if(ivLensDrops.length<limit)ivLensDrops.push({x:.03+Math.random()*.94,y:Math.random()*.70,r:3+Math.random()*9,v:0,age:0,life:2+Math.random()*5,drift:(Math.random()-.5)*.015});}\n for(const d of ivLensDrops){d.age+=dt;d.v=Math.min(.25,d.v+dt*.065*(d.r/9));d.y+=d.v*dt;d.x+=d.drift*dt;}\n ivLensDrops=ivLensDrops.filter(d=>d.age<d.life&&d.y<1.04&&d.x>-.04&&d.x<1.04);\n // Coalescence: nearby droplets merge, retaining approximately the same water area.\n for(let i=0;i<ivLensDrops.length;i++){const a=ivLensDrops[i];for(let j=i+1;j<ivLensDrops.length;j++){const b=ivLensDrops[j],dx=(a.x-b.x)*w,dy=(a.y-b.y)*h,threshold=(a.r+b.r)*.42;if(dx*dx+dy*dy>threshold*threshold)continue;const aa=a.r*a.r,bb=b.r*b.r,total=aa+bb;a.x=(a.x*aa+b.x*bb)/total;a.y=(a.y*aa+b.y*bb)/total;a.v=Math.max(a.v,b.v);a.r=Math.min(18,Math.sqrt(total));a.life=Math.max(a.life,a.age+1.5);ivLensDrops.splice(j,1);j--;}}\n\n for(const d of ivLensDrops){\n  const x=d.x*w,y=d.y*h,r=d.r,ry=r*(1+d.v*3),alpha=Math.min(1,d.age*5,(d.life-d.age)*3);\n  rainCtx.save();try{\n   rainCtx.globalAlpha=alpha;rainCtx.beginPath();rainCtx.ellipse(x,y,r,ry,0,0,Math.PI*2);rainCtx.clip();\n   const sx=Math.max(0,Math.min(cv.width-1,(x-r*2)*cv.width/w)),sy=Math.max(0,Math.min(cv.height-1,(y-ry*2)*cv.height/h)),sw=Math.min(cv.width-sx,r*4*cv.width/w),sh=Math.min(cv.height-sy,ry*4*cv.height/h);\n   if(refract&&sw>0&&sh>0){try{rainCtx.drawImage(cv,sx,sy,sw,sh,x-r,y-ry,r*2,ry*2);}catch(_){}}\n   const shade=rainCtx.createRadialGradient(x-r*.35,y-ry*.45,r*.05,x,y,r*1.35);shade.addColorStop(0,'rgba(230,245,255,.32)');shade.addColorStop(.58,'rgba(120,155,185,.08)');shade.addColorStop(1,'rgba(12,25,40,.55)');rainCtx.fillStyle=shade;rainCtx.fillRect(x-r,y-ry,r*2,ry*2);\n  }finally{rainCtx.restore();}\n  rainCtx.save();rainCtx.globalAlpha=alpha;rainCtx.beginPath();rainCtx.ellipse(x,y,r,ry,0,0,Math.PI*2);rainCtx.strokeStyle='rgba(190,220,245,.37)';rainCtx.lineWidth=.8;rainCtx.stroke();rainCtx.beginPath();rainCtx.ellipse(x-r*.20,y-ry*.32,r*.40,ry*.36,-.35,Math.PI,Math.PI*1.65);rainCtx.strokeStyle='rgba(250,252,255,.80)';rainCtx.lineWidth=1.2;rainCtx.stroke();rainCtx.restore();\n }\n}\nfunction rainOverlay(on){"],["if(!mapOpen){render();window.cc36LastRender=now;}","if(!mapOpen){render();try{ivLensStep(now);}catch(_){}window.cc36LastRender=now;}"],["timer=setTimeout(()=>ctl.abort(),8000);try{let r=await fetch('/api/'+action","timer=setTimeout(()=>ctl.abort(),action==='join'?22000:8000);try{let r=await fetch('/api/'+action"]]:
    _ivfx_old,_ivfx_new=_ivfx_old.encode('utf-8'),_ivfx_new.encode('utf-8')
    if HTML.count(_ivfx_old)==1: HTML=HTML.replace(_ivfx_old,_ivfx_new,1)

# IV screen-distance filtering for high-frequency surface materials.
for _ivmat_old,_ivmat_new in [["float wood=sin(P.x*43.+noise2(P.xz*vec2(4.,.6))*5.);","float wood=sin(P.x*43.+noise2(P.xz*vec2(4.,.6))*5.)*(1.-smoothstep(5.,30.,length(eye-P)));"],["float weave=detailGrain(uv*140.);col*=.88+.20*weave;","float weave=mix(.5,detailGrain(uv*140.),1.-smoothstep(3.,16.,length(eye-P)));col*=.88+.20*weave;"],["float fabricNear=1.-smoothstep(4.,22.,length(eye-P));col*=.97+.052*fold+","float fabricNear=1.-smoothstep(4.,22.,length(eye-P));col*=.97+.052*fold*fabricNear+"]]:
    _ivmat_old,_ivmat_new=_ivmat_old.encode('utf-8'),_ivmat_new.encode('utf-8')
    if HTML.count(_ivmat_old)==1: HTML=HTML.replace(_ivmat_old,_ivmat_new,1)

# IV: apply join nonce client changes together, including peaceful edition.
_iv_join_pairs=[["onlineConnect=async function(){if(onlineSession||onlineBusy)return;","let ivJoinNonce=null;function ivGetJoinNonce(){if(ivJoinNonce)return ivJoinNonce;try{const bytes=new Uint8Array(16);crypto.getRandomValues(bytes);ivJoinNonce=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');return ivJoinNonce;}catch(_){return null;}}\nonlineConnect=async function(){if(onlineSession||onlineBusy)return;"],["let d=await owAPI(dot3D?'dot3d/join':'join',{});","let d=await owAPI(dot3D?'dot3d/join':'join',dot3D?{}:{joinNonce:ivGetJoinNonce()});"],["joinedToken=d.token;if(epoch!==onlineEpoch)","joinedToken=d.token;ivJoinNonce=null;if(epoch!==onlineEpoch)"]]
def _iv_join_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_join_pairs):
        print('IV join recovery patch skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_join_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_join_patch(HTML)
PEACEFUL_HTML=_iv_join_patch(PEACEFUL_HTML)

# IV: sample shadow texels at the actual framebuffer resolution on both WebGL backends.
_iv_shadow_texel_pairs=[["uniform sampler2D shadowTex;","uniform sampler2D shadowTex;uniform float ccIVShadowTexel;"],["vec2(float(i),float(j))*1.35/2048.","vec2(float(i),float(j))*1.35*ccIVShadowTexel"],["'shadowTex','shadowVP'","'shadowTex','ccIVShadowTexel','shadowVP'"],["gl.uniform1i(U.shadowTex,0);","gl.uniform1i(U.shadowTex,0);gl.uniform1f(U.ccIVShadowTexel,1/g.size);"]]
def _iv_shadow_texel_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_shadow_texel_pairs):
        print('IV shadow texel patch skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_shadow_texel_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_shadow_texel_patch(HTML)
PEACEFUL_HTML=_iv_shadow_texel_patch(PEACEFUL_HTML)

# IV: baked texture maps, all-or-none insertion, no network assets.
_iv_baked_material_pairs=[["uniform sampler2D shadowTex;","uniform sampler2D shadowTex;uniform sampler2D ivMaterialA,ivMaterialB;uniform float ivMaterialsOn;"],["float dist=length(eye-P);","float dist=length(eye-P);\n// Baked texture albedo, sampled in world-space with mip filtering.\nif(ivMaterialsOn>.5&&dist<105.){\n float ivTextureFade=1.-smoothstep(45.,105.,dist),ivTexValue=.5,ivTexStrength=0.;\n vec2 ivUV=abs(n.y)>.65?P.xz:vec2(abs(n.x)>.5?P.z:P.x,P.y);\n if(M>31.5&&M<32.5){ivTexValue=texture2D(ivMaterialA,ivUV*.55).r;ivTexStrength=.55;}\n else if(M>.5&&M<1.5){ivTexValue=texture2D(ivMaterialA,ivUV*.45).g;ivTexStrength=.45;}\n else if(M>33.2&&M<33.4&&abs(n.y)<.65){ivTexValue=texture2D(ivMaterialA,ivUV/vec2(1.2,1.2)).b;ivTexStrength=.50;}\n else if(M>=33.4&&M<33.6){ivTexValue=texture2D(ivMaterialA,ivUV*.38).g;ivTexStrength=.42;}\n else if(M>32.9&&M<33.2){ivTexValue=texture2D(ivMaterialA,ivUV*.30).a;ivTexStrength=.55;}\n else if(M>5.5&&M<6.5){ivTexValue=texture2D(ivMaterialB,ivUV*.65).r;ivTexStrength=.60;}\n col*=1.+(ivTexValue-.5)*ivTexStrength*ivTextureFade;\n}\n"],["function cinematicSky(c,w,h,inside){","// Original tileable baked material maps, packed in two RGBA textures.\nfunction ivBakeMaterials(size){\n const a=new Uint8Array(size*size*4),b=new Uint8Array(a.length);\n function hash(x,y,k){let h=Math.imul(x+17,374761393)^Math.imul(y+31,668265263)^Math.imul(k+1,1274126177);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295;}\n function noise(u,v,n,k){const x=u*n,y=v*n,i=Math.floor(x),j=Math.floor(y);let f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);const ix=((i%n)+n)%n,iy=((j%n)+n)%n,jx=(ix+1)%n,jy=(iy+1)%n;return (hash(ix,iy,k)*(1-f)+hash(jx,iy,k)*f)*(1-g)+(hash(ix,jy,k)*(1-f)+hash(jx,jy,k)*f)*g;}\n const byte=v=>Math.round(Math.max(0,Math.min(1,v))*255);\n for(let y=0;y<size;y++)for(let x=0;x<size;x++){\n  const u=x/size,v=y/size,i=(y*size+x)*4;\n  const coarse=noise(u,v,8,1),mid=noise(u,v,32,2),fine=noise(u,v,128,3),grain=hash(x,y,4);\n  // Asphalt: aggregate clusters and lighter mineral chips.\n  a[i]=byte(.38+.22*coarse+.18*mid+.15*fine+.07*grain);\n  // Concrete: cloudy curing variation and pores.\n  a[i+1]=byte(.43+.32*noise(u,v,4,5)+.12*mid+.09*fine-.10*Math.pow(1-grain,12));\n  // Masonry: four repeating courses with staggered mortar and individual stone tint.\n  const row=Math.floor(v*4),bx=u*2+(row%2)*.5,fx=bx-Math.floor(bx),fy=v*4-row;\n  const edge=Math.min(fx,1-fx,fy*.5,(1-fy)*.5),joint=Math.max(0,Math.min(1,edge/.025));\n  const stone=hash(((Math.floor(bx)%2)+2)%2,row%4,6);\n  a[i+2]=byte((.48+.18*stone+.12*mid+.09*fine)*joint+.29*(1-joint));\n  // Earth: uneven soil and fine grit.\n  a[i+3]=byte(.29+.29*noise(u,v,6,7)+.20*mid+.15*fine+.07*grain);\n  // Grass: leaf clusters and elongated blade variation.\n  const blades=noise(u,v,64,8),patch=noise(u,v,12,9);\n  b[i]=byte(.27+.28*patch+.22*blades+.12*fine+.11*grain);\n  // Independent roughness / height information, available for later PBR passes.\n  b[i+1]=byte(.64+.25*mid+.11*fine);b[i+2]=byte(.45+.28*fine+.20*grain);b[i+3]=255;\n }\n return [a,b];\n}\nfunction ivBindMaterials(){\n const state=ivBindMaterials.state||(ivBindMaterials.state={ready:false,failed:false,tex:[],on:gl.getUniformLocation(prog,'ivMaterialsOn'),a:gl.getUniformLocation(prog,'ivMaterialA'),b:gl.getUniformLocation(prog,'ivMaterialB')});\n gl.uniform1f(state.on,0);\n if(state.failed||new URLSearchParams(location.search).get('textures')==='legacy'||quality===1)return;\n if(!state.ready){\n  try{\n   if(gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)<4||gl.getParameter(gl.MAX_TEXTURE_SIZE)<256)throw Error('material texture limits');\n   const size=gl.getParameter(gl.MAX_TEXTURE_SIZE)>=512?512:256, maps=ivBakeMaterials(size);\n   for(let i=0;i<2;i++){\n    const tex=gl.createTexture();if(!tex)throw Error('material allocation');state.tex.push(tex);\n    gl.activeTexture(gl.TEXTURE0+2+i);gl.bindTexture(gl.TEXTURE_2D,tex);\n    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,maps[i]);\n    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.REPEAT);\n    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);\n    if(gl.getError()!==gl.NO_ERROR)throw Error('material upload');\n   }\n   state.ready=true;\n  }catch(e){for(const tex of state.tex)gl.deleteTexture(tex);state.tex=[];state.failed=true;console.warn('IV texture fallback',e);}\n  finally{gl.activeTexture(gl.TEXTURE0);}\n }\n if(!state.ready)return;\n for(let i=0;i<2;i++){gl.activeTexture(gl.TEXTURE0+2+i);gl.bindTexture(gl.TEXTURE_2D,state.tex[i]);}\n gl.activeTexture(gl.TEXTURE0);gl.uniform1i(state.a,2);gl.uniform1i(state.b,3);gl.uniform1f(state.on,1);\n}\nfunction cinematicSky(c,w,h,inside){ivBindMaterials();"]]
def _iv_baked_material_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_baked_material_pairs):
        print('IV baked materials skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_baked_material_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_baked_material_patch(HTML)
PEACEFUL_HTML=_iv_baked_material_patch(PEACEFUL_HTML)

# IV scene reflection probe: all-or-none source integration.
_iv_probe_pairs=[["uniform sampler2D shadowTex;","uniform sampler2D shadowTex;uniform samplerCube ivProbeMap;uniform float ivProbeOn;uniform vec3 ivProbeCenter;"],["vec3 outc=mix(col,haze,clamp(fog,0.,.94));","// Local captured geometry reflection, fades outside the probe neighbourhood.\nif(ivProbeOn>.5&&interiorLight<.5&&dist<55.){\n float ivRw=0.;\n if(M>2.5&&M<3.5)ivRw=.32;\n else if(M>3.5&&M<4.5)ivRw=.49;\n else if(M>=33.6&&M<33.8)ivRw=.35;\n else if(M>31.5&&M<32.5)ivRw=.23*wet;\n else if(M>6.5&&M<7.5)ivRw=.28;\n if(ivRw>0.){\n  vec3 ivV=(eye-P)/max(.001,dist);\n  vec3 ivRay=reflect(-ivV,n);\n  float ivF=.04+.96*pow(1.-clamp(abs(dot(n,ivV)),0.,1.),5.);\n  float ivNear=1.-smoothstep(8.,30.,length(P-ivProbeCenter));\n  vec3 ivDirection=ivRay*24.+P-ivProbeCenter;\n  vec3 ivScene=textureCube(ivProbeMap,ivDirection/max(.001,length(ivDirection))).rgb;\n  col=mix(col,ivScene,ivRw*(.30+.70*ivF)*ivNear*(1.-smoothstep(30.,55.,dist)));\n }\n}\nvec3 outc=mix(col,haze,clamp(fog,0.,.94));"],["function render(){","// IV: double-buffered local scene reflection probe; one bounded face per update.\nconst ivProbeFaces=[[[1,0,0],[0,-1,0]],[[-1,0,0],[0,-1,0]],[[0,1,0],[0,0,1]],[[0,-1,0],[0,0,-1]],[[0,0,1],[0,-1,0]],[[0,0,-1],[0,-1,0]]];\nfunction ivProbeView(e,forward,up){\n const r=norm(cross(forward,up)),u=cross(r,forward);\n return {r,u,m:[r[0],u[0],-forward[0],0,r[1],u[1],-forward[1],0,r[2],u[2],-forward[2],0,-dot(r,e),-dot(u,e),dot(forward,e),1]};\n}\nfunction ivProbeStep(c,lighting,inside){\n const st=ivProbeStep.state||(ivProbeStep.state={failed:false,front:null,back:null,fb:null,depth:null,face:0,next:0,valid:false,center:[0,0,0],target:[0,0,0],region:-1,loc:[gl.getUniformLocation(prog,'ivProbeMap'),gl.getUniformLocation(prog,'ivProbeOn'),gl.getUniformLocation(prog,'ivProbeCenter')]});\n gl.uniform1i(st.loc[0],4);gl.uniform1f(st.loc[1],0);\n if(!st.loc[0]||st.failed||inside||scene!=='play'||quality<2||new URLSearchParams(location.search).get('reflections')==='legacy'||!Number.isFinite(fps)||fps<32)return;\n const p=actor();if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return;\n const now=performance.now(),size=128;\n if(st.region!==regionIndex){st.valid=false;st.face=0;st.region=regionIndex;}\n try{\n  gl.activeTexture(gl.TEXTURE0+4);\n  if(!st.front){\n   if(gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS)<5||gl.getParameter(gl.MAX_CUBE_MAP_TEXTURE_SIZE)<size)throw Error('probe limits');\n   for(const key of ['front','back']){\n    const tex=gl.createTexture();if(!tex)throw Error('probe allocation');st[key]=tex;gl.bindTexture(gl.TEXTURE_CUBE_MAP,tex);\n    for(let i=0;i<6;i++)gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X+i,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,null);\n    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_CUBE_MAP,k,gl.CLAMP_TO_EDGE);\n    for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_CUBE_MAP,k,gl.LINEAR);\n   }\n   st.fb=gl.createFramebuffer();st.depth=gl.createRenderbuffer();if(!st.fb||!st.depth)throw Error('probe framebuffer');\n   gl.bindRenderbuffer(gl.RENDERBUFFER,st.depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,size,size);\n   gl.bindFramebuffer(gl.FRAMEBUFFER,st.fb);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,st.depth);\n  }\n  gl.bindTexture(gl.TEXTURE_CUBE_MAP,st.front);gl.activeTexture(gl.TEXTURE0);\n  if(now>=st.next){\n   st.next=now+120;\n   if(st.face===0)st.target=[p.x,Math.max(1.7,(c.e[1]||0)*.55),p.z];\n   if(Math.hypot(p.x-st.target[0],p.z-st.target[2])>24){st.face=0;st.target=[p.x,Math.max(1.7,(c.e[1]||0)*.55),p.z];}\n   const [f,up]=ivProbeFaces[st.face],e=st.target,v=ivProbeView(e,f,up);\n   gl.bindFramebuffer(gl.FRAMEBUFFER,st.fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_CUBE_MAP_POSITIVE_X+st.face,st.back,0);\n   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('probe incomplete');\n   gl.viewport(0,0,size,size);gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);\n   gl.clearColor(...lighting.horizon,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);\n   gl.uniform1f(U.shadowOn,0);gl.uniform1f(U.shadowPass,0);gl.uniform1f(U.interiorLight,0);\n   gl.uniform3fv(U.eye,e);gl.uniform3fv(U.sky,lighting.horizon);gl.uniform3fv(U.sunDirection,lighting.sun);\n   gl.uniform3fv(U.horizon,lighting.horizon);gl.uniform3fv(U.zenith,lighting.zenith);gl.uniform1f(U.light,lighting.level);\n   gl.uniform1f(U.wet,currentClimate().wet);gl.uniform1f(U.weatherTime,worldClock()%1000);gl.uniform1f(U.fogFar,180);\n   gl.uniform3fv(U.skyF,f);gl.uniform3fv(U.skyR,v.r);gl.uniform3fv(U.skyU,v.u);gl.uniform1f(U.skyAspect,1);gl.uniform1f(U.skyTan,1);\n   gl.uniformMatrix4fv(U.vp,false,mul(projection(1,90,0),v.m));\n   gl.disable(gl.DEPTH_TEST);gl.depthMask(false);draw(skyMesh);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);\n   draw(ground);draw(streetMesh);\n   const nearby=(chunks||[]).filter(o=>o&&o.m&&Number.isFinite(o.x)&&Number.isFinite(o.z)&&Math.hypot(o.x-e[0],o.z-e[2])<125).map(o=>({o,d:(o.x-e[0])**2+(o.z-e[2])**2})).sort((a,b)=>a.d-b.d).slice(0,22);\n   for(const {o} of nearby)draw(o.m);\n   const vehicles=(cars||[]).filter(o=>o&&o!==car&&Number.isFinite(o.x)&&Number.isFinite(o.z)&&Math.hypot(o.x-e[0],o.z-e[2])<48).slice(0,12);\n   for(const o of vehicles)draw(modelForCar(o),o.x,Number.isFinite(o.airY)?o.airY:0,o.z,o.a,o.t);\n   if(++st.face===6){st.face=0;const tmp=st.front;st.front=st.back;st.back=tmp;st.center=st.target.slice();st.valid=true;}\n  }\n  gl.activeTexture(gl.TEXTURE0+4);gl.bindTexture(gl.TEXTURE_CUBE_MAP,st.front);\n  if(st.valid&&Math.hypot(p.x-st.center[0],p.z-st.center[2])<32){gl.uniform3fv(st.loc[2],st.center);gl.uniform1f(st.loc[1],1);}\n }catch(e){st.failed=true;st.valid=false;gl.uniform1f(st.loc[1],0);console.warn('IV reflection fallback',e);for(const t of [st.front,st.back])if(t)gl.deleteTexture(t);if(st.fb)gl.deleteFramebuffer(st.fb);if(st.depth)gl.deleteRenderbuffer(st.depth);}\n finally{gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindRenderbuffer(gl.RENDERBUFFER,null);gl.activeTexture(gl.TEXTURE0);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);}\n}\nfunction render(){"],["SUN=lighting.sun;let realShadows=","SUN=lighting.sun;ivProbeStep(c,lighting,inside);let realShadows="]]
def _iv_probe_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_probe_pairs):
        print('IV reflection probe skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_probe_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_probe_patch(HTML)
PEACEFUL_HTML=_iv_probe_patch(PEACEFUL_HTML)

# IV bounded local lighting and contact-hardening shadow filtering.
_iv_scene_light_pairs=[["uniform sampler2D shadowTex;","uniform sampler2D shadowTex;uniform vec4 ivSceneLights[4];"],["vec3 outc=mix(col,haze,clamp(fog,0.,.94));","// IV: inverse-square softened diffuse street illumination, including vertical surfaces.\nif(interiorLight<.5&&dist<55.&&!(M>4.5&&M<5.5)&&!(M>6.5&&M<7.5)){\n vec3 ivLightSum=vec3(0.);\n for(int i=0;i<4;i++){\n  vec4 lamp=ivSceneLights[i];\n  if(lamp.w>.001){\n   vec3 delta=lamp.xyz-P;\n   float d2=max(.25,dot(delta,delta));\n   float cone=smoothstep(.15,.55,delta.y*inversesqrt(d2));\n   float attenuation=(1.-smoothstep(8.,16.,sqrt(d2)))*10./(5.+d2);\n   float ndl=max(0.,dot(n,delta*inversesqrt(d2)));\n   ivLightSum+=vec3(1.,.79,.53)*lamp.w*cone*attenuation*(.12+.88*ndl);\n  }\n }\n col+=clamp(C*tint,0.,1.)*min(ivLightSum,vec3(.55))*(1.-smoothstep(35.,55.,dist));\n}\nvec3 outc=mix(col,haze,clamp(fog,0.,.94));"],["function cinematicSky(c,w,h,inside){","// IV: bounded per-fragment street lighting from actual nearby lamp positions.\nfunction ivSelectSceneLights(rows,p,day){\n const night=Math.max(0,Math.min(1,(.68-day)/.36)),out=new Float32Array(16);\n if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z)||!night)return out;\n const candidates=[],seen=new Set();\n for(const o of rows||[]){\n  if(!o||o.kind!=='lamp'||o.moving||!Number.isFinite(o.x)||!Number.isFinite(o.z)||Math.abs(o.pitch||0)>.15||Math.abs(o.roll||0)>.15)continue;\n  const dx=o.x-p.x,dz=o.z-p.z,d2=dx*dx+dz*dz,key=o.x+','+o.z;\n  if(d2>=1600||seen.has(key))continue;seen.add(key);candidates.push({o,d2});\n }\n candidates.sort((a,b)=>a.d2-b.d2);\n for(let i=0;i<Math.min(4,candidates.length);i++){const {o,d2}=candidates[i];const t=Math.max(0,Math.min(1,(40-Math.sqrt(d2))/12));out.set([o.x,5.1,o.z,night*night*(3-2*night)*t*t*(3-2*t)],i*4);}\n return out;\n}\nfunction ivBindSceneLights(inside){\n if(!ivBindSceneLights.u)ivBindSceneLights.u=gl.getUniformLocation(prog,'ivSceneLights[0]');\n if(!ivBindSceneLights.u)return;\n let values=new Float32Array(16);\n if(!inside&&quality!==1&&fps>=28&&regionWorld){\n  const p=actor();if(p&&Number.isFinite(p.x)&&Number.isFinite(p.z))values=ivSelectSceneLights(localProps(p.x,p.z,40),p,realDay(worldClock(),rainMode).level);\n }\n gl.uniform4fv(ivBindSceneLights.u,values);\n}\nfunction cinematicSky(c,w,h,inside){ivBindSceneLights(inside);"]]
_iv_soft_shadow_pairs=[["float bias=.00060+.0012*(1.-max(0.,dot(n,sunDirection)));float sum=0.;","float incidence=clamp(dot(n,sunDirection),0.,1.);float bias=.00038+.00115*(1.-incidence);float texel=max(.0004,ccIVShadowTexel);float blocker=0.,blockerCount=0.;for(int bx=-1;bx<=1;bx+=2){for(int by=-1;by<=1;by+=2){float d=shadowDepth(texture2D(shadowTex,uv.xy+vec2(float(bx),float(by))*texel*2.));float blocked=1.-step(uv.z-bias,d);blocker+=d*blocked;blockerCount+=blocked;}}float separation=max(0.,uv.z-blocker/max(1.,blockerCount));float radius=mix(.85,3.1,smoothstep(.001,.036,separation)*step(.5,blockerCount));float sum=0.;"],["vec2(float(i),float(j))*1.35*ccIVShadowTexel","vec2(float(i),float(j))*radius*texel"],["float edge=smoothstep(.0,.08,min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y)));","float edge=smoothstep(.018,.11,min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y)));"],["p+n*.035","p+n*mix(.018,.055,1.-clamp(dot(n,sunDirection),0.,1.))"]]
def _iv_lighting_patch(source):
    for group in (_iv_scene_light_pairs,_iv_soft_shadow_pairs):
        if all(source.count(a.encode('utf-8'))==1 for a,b in group):
            for a,b in group:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
        else:print('IV lighting group skipped: incompatible anchors',flush=True)
    return source
HTML=_iv_lighting_patch(HTML)
PEACEFUL_HTML=_iv_lighting_patch(PEACEFUL_HTML)

# IV landscape wind, tagged foliage and terrain materials, all-or-none.
_iv_landscape_pairs=[["uniform mat4 vp;uniform vec4 pose;","uniform mat4 vp;uniform float ivWindTime,ivWindStrength;uniform vec4 pose;"],["P=ry(q,pose.w)+pose.xyz;N=ry(nn,pose.w);C=c;M=m;gl_Position=vp*vec4(P,1.);","P=ry(q,pose.w)+pose.xyz;N=ry(nn,pose.w);C=c;M=m;if(m>35.05&&m<35.25){float a=dot(mod(P.xz,vec2(128.)),vec2(.17,.13))+ivWindTime*1.65;float amp=(m<35.15?.075:.025)*ivWindStrength;P.x+=sin(a)*amp;P.z+=cos(a*.83)*amp*.65;}gl_Position=vp*vec4(P,1.);"],["vec3 outc=mix(col,haze,clamp(fog,0.,.94));","\n// Foliage transmission and bark microstructure for dedicated landscape materials.\nif(M>35.05&&M<35.25){\n float ivLeafFade=1.-smoothstep(20.,90.,dist);\n float ivLeafNoise=noise2(mod(P.xz+P.y*.71,vec2(128.))*5.);\n float ivLeafBack=max(0.,dot(-n,sunDirection));\n float ivLeafTop=max(0.,n.y);\n col*=mix(.78,1.14,ivLeafNoise*ivLeafFade+.5*(1.-ivLeafFade));\n col+=C*vec3(.39,.55,.18)*ivLeafBack*light*(1.-wet*.45)*.38;\n col*=.89+.11*ivLeafTop;\n}\nif(M>35.25&&M<35.35){\n vec2 ivBark=vec2(abs(n.x)>.5?P.z:P.x,P.y);\n float ivGroove=noise2(mod(ivBark,vec2(64.))*vec2(28.,1.7));\n col*=1.+(ivGroove-.5)*.44*(1.-smoothstep(6.,40.,dist));\n}\nif(M>32.9&&M<33.2){\n float ivSlope=1.-clamp(abs(n.y),0.,1.);\n float ivLandFade=1.-smoothstep(35.,160.,dist);\n float ivTerrainNoise=noise2(mod(P.xz,vec2(128.))*.16);\n col=mix(col,col*vec3(.91,.83,.72),ivSlope*.4*ivLandFade);\n col*=1.+(ivTerrainNoise-.5)*.22*ivLandFade;\n}\nvec3 outc=mix(col,haze,clamp(fog,0.,.94));"],["SUN=lighting.sun;","SUN=lighting.sun;ivBindLandscapeWind();"],["function render(){","function ivBindLandscapeWind(){const u=ivBindLandscapeWind.u||(ivBindLandscapeWind.u=[gl.getUniformLocation(prog,'ivWindTime'),gl.getUniformLocation(prog,'ivWindStrength')]);gl.uniform1f(u[0],worldClock()%1000);gl.uniform1f(u[1],.35+.65*Math.max(0,Math.min(1,currentClimate().wet||0)));}\nfunction render(){"]]
def _iv_landscape_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_landscape_pairs):
        print('IV landscape patch skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_landscape_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_landscape_patch(HTML)
PEACEFUL_HTML=_iv_landscape_patch(PEACEFUL_HTML)

# IV screen finishing pipeline, optional and bounded.
_iv_finish_pairs=[["function render(){","// IV: optional LDR screen-space finishing pass, no GPU readback.\nconst ivFinishVS='precision highp float;attribute vec2 aPos;varying mediump vec2 uv;void main(){uv=aPos*.5+.5;gl_Position=vec4(aPos,0.,1.);}';\nconst ivFinishFS='precision mediump float;varying mediump vec2 uv;uniform sampler2D image;uniform vec2 pixel;uniform float exposure,rain;\\nfloat lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}\\nvec3 bright(vec3 c){float l=lum(c);float knee=smoothstep(.70,.96,l);return c*knee*max(.0,l-.58);}\\nvoid main(){\\n vec3 c=texture2D(image,uv).rgb;\\n vec3 n=texture2D(image,uv+vec2(0.,pixel.y)).rgb,s=texture2D(image,uv-vec2(0.,pixel.y)).rgb,e=texture2D(image,uv+vec2(pixel.x,0.)).rgb,w=texture2D(image,uv-vec2(pixel.x,0.)).rgb;\\n float lc=lum(c),ln=lum(n),ls=lum(s),le=lum(e),lw=lum(w);\\n float hi=max(lc,max(max(ln,ls),max(le,lw))),lo=min(lc,min(min(ln,ls),min(le,lw))),range=hi-lo;\\n float edge=smoothstep(.045,.19,range);\\n // Walk along the luminance edge, not across the silhouette.\\n vec2 gradient=vec2(le-lw,ln-ls);\\n vec2 tangent=vec2(-gradient.y,gradient.x)/max(.001,length(gradient));\\n vec2 offset=tangent*pixel*.85;\\n vec3 aa=(texture2D(image,uv+offset).rgb+texture2D(image,uv-offset).rgb)*.5;\\n float al=lum(aa);\\n if(al>=lo-.015&&al<=hi+.015)c=mix(c,aa,edge*.48);\\n // Restrained local-contrast recovery away from strong edges.\\n vec3 local=(n+s+e+w)*.25;\\n c=clamp(c+(c-local)*(.10*(1.-edge)),min(min(n,s),min(e,w))-.025,max(max(n,s),max(e,w))+.025);\\n // Soft-knee wide bloom with small, fixed sample budget.\\n vec3 bloom=vec3(0.);\\n for(int i=0;i<4;i++){float a=float(i)*1.5707963+.7853982;bloom+=bright(texture2D(image,uv+vec2(cos(a),sin(a))*pixel*(5.+rain*4.)).rgb);}\\n c+=bloom*(.065+.055*rain);\\n c*=exposure;\\n c=c/(1.+max(vec3(0.),c-vec3(.80))*.9);\\n c=mix(c,c*vec3(.95,.99,1.05),rain*.18);\\n gl_FragColor=vec4(clamp(c,0.,1.),1.);\\n}';\nfunction ivFinishExposure(previous,target,dt){\n if(!Number.isFinite(previous))previous=1;\n target=Number.isFinite(target)?Math.max(.92,Math.min(1.12,target)):1;\n dt=Number.isFinite(dt)?Math.max(0,Math.min(.10,dt)):0;\n return previous+(target-previous)*(1-Math.exp(-dt*2.4));\n}\nfunction ivFinishFrame(now){\n const st=ivFinishFrame.state||(ivFinishFrame.state={failed:false,exposure:1,at:now,w:0,h:0,paused:false,recoverAt:0,disabled:new URLSearchParams(location.search).get('post')==='off'});\n if(st.failed||st.disabled||quality<2||cv.width<2||cv.height<2){st.at=now;return;}\n if(!Number.isFinite(fps)||fps<33){st.paused=true;st.recoverAt=0;st.at=now;return;}\n if(st.paused){if(fps<42){st.recoverAt=0;st.at=now;return;}if(!st.recoverAt)st.recoverAt=now;if(now-st.recoverAt<2000){st.at=now;return;}st.paused=false;st.recoverAt=0;}\n const w=cv.width,h=cv.height;\n if(w*h>4200000)return;\n const dt=(now-st.at)/1000;st.at=now;\n const day=realDay(worldClock(),rainMode).level,wet=roomAt?0:Math.max(0,Math.min(1,currentClimate().wet||0));\n st.exposure=ivFinishExposure(st.exposure,roomAt?1:1.04+(1-day)*.065-wet*.035,dt);\n let changed=false;\n try{\n  if(!st.program){\n   const compile=(type,source,fragment)=>{const a=gl.createShader(type);if(!a)throw Error('post shader');gl.shaderSource(a,cc44ShaderSource(source,fragment,cc44Backend.modern,!!(preciseFragments&&preciseFragments.precision>0)));gl.compileShader(a);if(!gl.getShaderParameter(a,gl.COMPILE_STATUS)){const msg=gl.getShaderInfoLog(a);gl.deleteShader(a);throw Error(msg);}return a;};\n   let vs=null,fs=null;\n   try{vs=compile(gl.VERTEX_SHADER,ivFinishVS,false);fs=compile(gl.FRAGMENT_SHADER,ivFinishFS,true);st.program=gl.createProgram();if(!st.program)throw Error('post program');gl.attachShader(st.program,vs);gl.attachShader(st.program,fs);gl.linkProgram(st.program);if(!gl.getProgramParameter(st.program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(st.program));}finally{if(vs)gl.deleteShader(vs);if(fs)gl.deleteShader(fs);}\n   st.pos=gl.getAttribLocation(st.program,'aPos');if(st.pos<0)throw Error('post position');\n   st.u=['image','pixel','exposure','rain'].map(k=>gl.getUniformLocation(st.program,k));\n   st.b=gl.createBuffer();st.tex=gl.createTexture();if(!st.b||!st.tex)throw Error('post buffers');\n   gl.bindBuffer(gl.ARRAY_BUFFER,st.b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);bound=null;\n   gl.activeTexture(gl.TEXTURE0+5);gl.bindTexture(gl.TEXTURE_2D,st.tex);\n   for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);\n   for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);\n  }\n  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.activeTexture(gl.TEXTURE0+5);gl.bindTexture(gl.TEXTURE_2D,st.tex);\n  if(st.w!==w||st.h!==h){gl.copyTexImage2D(gl.TEXTURE_2D,0,gl.RGBA,0,0,w,h,0);if(gl.getError()!==gl.NO_ERROR)throw Error('post allocation');st.w=w;st.h=h;}else gl.copyTexSubImage2D(gl.TEXTURE_2D,0,0,0,0,0,w,h);\n  changed=true;gl.useProgram(st.program);gl.viewport(0,0,w,h);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.depthMask(false);\n  for(const k of ['p','n','c','m'])if(A[k]>=0)gl.disableVertexAttribArray(A[k]);\n  gl.bindBuffer(gl.ARRAY_BUFFER,st.b);gl.enableVertexAttribArray(st.pos);gl.vertexAttribPointer(st.pos,2,gl.FLOAT,false,0,0);\n  gl.uniform1i(st.u[0],5);gl.uniform2f(st.u[1],1/w,1/h);gl.uniform1f(st.u[2],st.exposure);gl.uniform1f(st.u[3],wet);\n  gl.drawArrays(gl.TRIANGLES,0,3);\n }catch(e){st.failed=true;console.warn('IV post fallback',e);if(st.program)gl.deleteProgram(st.program);if(st.tex)gl.deleteTexture(st.tex);if(st.b)gl.deleteBuffer(st.b);}\n finally{if(changed){gl.disableVertexAttribArray(st.pos);gl.useProgram(prog);for(const k of ['p','n','c','m'])if(A[k]>=0)gl.enableVertexAttribArray(A[k]);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);}gl.activeTexture(gl.TEXTURE0);bound=null;}\n}\nfunction render(){"],["if(!mapOpen){render();try{ivLensStep(now);}catch(_){}window.cc36LastRender=now;}","if(!mapOpen){render();ivFinishFrame(now);try{ivLensStep(now);}catch(_){}window.cc36LastRender=now;}"]]
def _iv_finish_patch(source):
    if not all(source.count(a.encode('utf-8'))==1 for a,b in _iv_finish_pairs):
        print('IV finishing patch skipped: incompatible anchors',flush=True)
        return source
    for a,b in _iv_finish_pairs:source=source.replace(a.encode('utf-8'),b.encode('utf-8'),1)
    return source
HTML=_iv_finish_patch(HTML)
PEACEFUL_HTML=_iv_finish_patch(PEACEFUL_HTML)

# IV live intro, installed after all existing client patches and before compression.
_iv_live_intro_js="\n/* Direct Wurst City start: no scripted aerial flyover or camera lock. */\n(()=>{\n'use strict';\nwindow.wcStartWithoutFlyover=true;\nwindow.ccIVIntroFog=()=>0;\nif(typeof releaseNew!=='function')return;\nconst nativeNew=releaseNew;\nreleaseNew=function(mode){\n const accepted=!releaseBusy&&(!releaseValid(releaseSaved)||releaseConfirm===mode);\n const result=nativeNew.apply(this,arguments);\n if(!accepted)return result;\n if(scene==='cut'&&cut?.id==='intro')finishCut();\n if(scene==='sleep')finishSleep();\n if(scene==='play'){resetInput();showHUD();hud();}\n return result;\n};\n})();\n"
def _iv_live_intro(source):
    end=source.rfind(b'</body>')
    if end<0:
        raise RuntimeError('IV live intro missing body end')
    # Preserve the final fog expression, whatever earlier rendering patches chose.
    fog=_cc49re.compile(rb"gl\.uniform1f\(U\.fogFar,([^;\n]+)\);")
    candidates=list(fog.finditer(source))
    main=[m for m in candidates if b"scene==='flight'" in m.group(1)]
    if not main:
        main=[m for m in candidates if b'cc37DrawDistance' in m.group(1)]
    if len(main)==1:
        m=main[0]
        replacement=b"gl.uniform1f(U.fogFar,Math.max(window.ccIVIntroFog?window.ccIVIntroFog():0,("+m.group(1)+b")));"
        source=source[:m.start()]+replacement+source[m.end():]
    else:
        print('IV intro fog fallback:',[m.group(1)[:150] for m in candidates],flush=True)
    end=source.rfind(b'</body>')
    return source[:end]+b'<script>\n'+_iv_live_intro_js.encode('utf-8')+b'\n</script>\n'+source[end:]
# IV hotfix: residential placement, walk-in doors and weather-only lens.
def _iv_play_hotfix(source):
    for old,new in [["let plots=[];for(let x=-325;x<=-290;x+=3)for(let z=50;z<=95;z+=3)if(roadDist(x,z)>13&&roadDist(x,z+8)>1)plots.push({x,z});if(plots.length)Object.assign(home,plots.sort((a,b)=>D(a,{x:-300,z:65})-D(b,{x:-300,z:65}))[0]);shops.push(home);","let plots=[];for(const bounds of [[-350,-220,15,145],[-350,145,-320,320]]){for(let x=bounds[0];x<=bounds[1];x+=3)for(let z=bounds[2];z<=bounds[3];z+=3){if(roadDist(x,z)<Math.hypot(home.w,home.d)/2+3||roadDist(x,z+home.d/2+2)<2||shops.some(o=>Math.abs(x-o.x)<(home.w+o.w)/2+5&&Math.abs(z-o.z)<(home.d+o.d)/2+5))continue;plots.push({x,z});}if(plots.length)break;}if(!plots.length)throw Error('Kein sicheres Wohngrundstück');Object.assign(home,plots.sort((a,b)=>D(a,{x:-300,z:65})-D(b,{x:-300,z:65}))[0]);shops.push(home);"],["function movePerson(p,dx,dz){","function ivAutoDoor(p,dx,dz){if(p!==player||car||!active()||Math.hypot(dx,dz)<.001||performance.now()<doorFireUntil)return false;if(roomAt){if(p.z<-5.65&&Math.abs(p.x)<1.2&&dz<-.001){exit();return true;}return false;}let best=null,dist=2.2;for(const group of [shops,extraBuildings])for(const s of group){if(s.type==='park'||!s.door)continue;const a=s.door.a||0,nx=Math.sin(a),nz=Math.cos(a),x=p.x-s.door.x,z=p.z-s.door.z,front=x*nx+z*nz,side=x*nz-z*nx,d=Math.hypot(x,z);if(d>dist||Math.abs(side)>1.05||front< -1.35||dx*nx+dz*nz>=-.001)continue;if(lastDoor&&D(s.door,lastDoor)<.2&&D(p,lastDoor)<1.6)continue;best=s;dist=d;}if(!best)return false;if(regionIndex===0&&!free&&story===0&&best.type==='garage')startCut('garage');else enter(best);return true;}\nfunction movePerson(p,dx,dz){if(ivAutoDoor(p,dx,dz))return;"],["function rainOverlay(on){","function rainOverlay(on){on=!!on&&!roomAt&&currentClimate().rain>.12;if(!on){rainCanvas.style.display='none';if(rainCtx)rainCtx.clearRect(0,0,rainCanvas.width,rainCanvas.height);}"]]:
        a,b=old.encode('utf-8'),new.encode('utf-8')
        if source.count(a)!=1: raise RuntimeError('IV play hotfix anchor: '+repr(a[:100]))
        source=source.replace(a,b,1)
    source=source.replace("if(!rainCtx||rainCanvas.style.display==='none'){".encode('utf-8'),"if(!rainCtx||roomAt||currentClimate().rain<=.12||rainCanvas.style.display==='none'){".encode('utf-8'),1)
    return source
HTML=_iv_play_hotfix(HTML)
PEACEFUL_HTML=_iv_play_hotfix(PEACEFUL_HTML)
HTML=_iv_live_intro(HTML)
PEACEFUL_HTML=_iv_live_intro(PEACEFUL_HTML)
# Public branding only, after all legacy patch anchors have been applied.
def _city_brand(source):
    source=_cc49re.sub(rb'\b(?:Caventra[ \t]+(?:Coast|City)(?:[ \t]+IV)?|Coast[ \t]+City(?:[ \t]+OneWorld)?(?:[ \t]+Classic)?)\b',b'Caventra City',source,flags=_cc49re.I)
    source=_cc49re.sub(rb'<title>[^<]*</title>',b'<title>Caventra City</title>',source,count=1)
    source=_cc49re.sub(rb'(<meta property="og:site_name" content=")[^"]*(")',rb'\g<1>Caventra City\g<2>',source,count=1)
    return source.replace(b'Caventra City',b'Wurst City').replace(b'caventra-coast-iv.onrender.com',b'wurst-city.onrender.com').replace(b'coast-city.onrender.com',b'wurst-city.onrender.com')
HTML=_city_brand(HTML)
PEACEFUL_HTML=_city_brand(PEACEFUL_HTML)
_IDEA_DEVELOPER_HTML=_city_brand(_IDEA_DEVELOPER_HTML)
# Remove ocean geometry underneath island terrain; keep open sea only.
def _iv_sea_fix(source):
    anchor="m.floor(-4850,-2650,5000,2650,-.12,[.11,.44,.55],7);".encode('utf-8')
    if source.count(anchor)!=1: raise RuntimeError('IV sea floor anchor missing')
    source=source.replace(anchor,b'ccIVSea(m,region);',1)
    fn=b'function makeRegion(region){'
    if source.count(fn)!=1: raise RuntimeError('IV sea mesh anchor missing')
    return source.replace(fn,"function ccIVSea(m,region){\n if(region!==0){m.floor(195,-550,550,550,-2,[.11,.44,.55],7);return;}\n const w=cc49Layout(),polys=w.islands.map(v=>v.poly);\n const edges=polys.flatMap(p=>p.map((a,i)=>[a,p[(i+1)%p.length]]));\n const seg=(x,z,a,b)=>{const dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz);};\n function tile(x,z,size){const cx=x+size/2,cz=z+size/2,r=size*Math.SQRT1_2+1;\n const land=polys.some(p=>cc34Inside(p,cx,cz));\n const edge=edges.some(([a,b])=>seg(cx,cz,a,b)<=r+.15);\n const bridge=w.bridges.some(v=>cc49Seg(cx,cz,v.a,v.b)<=r+v.w/2+.15);\n const special=cx+r>=-520&&cx-r<=-365&&cz+r>=-76&&cz-r<=132;\n if(!land&&!edge&&!bridge&&!special){m.floor(x,z,x+size,z+size,-2,[.11,.44,.55],7);return;}\n if(size<=4){if(!land&&!special&&!w.bridges.some(v=>cc49Seg(cx,cz,v.a,v.b)<=v.w/2+.15))m.floor(x,z,x+size,z+size,-2,[.11,.44,.55],7);return;}\n if(land&&!edge&&!bridge&&!special)return;\n const h=size/2;tile(x,z,h);tile(x+h,z,h);tile(x,z+h,h);tile(x+h,z+h,h);\n }\n for(let x=-5120;x<5120;x+=256)for(let z=-2816;z<2816;z+=256)tile(x,z,256);\n}\n".encode('utf-8')+fn,1)
HTML=_iv_sea_fix(HTML)
PEACEFUL_HTML=_iv_sea_fix(PEACEFUL_HTML)
# Stable heading-up minimap: no nonlinear perspective distortion.
def _iv_minimap_fix(source):
    pattern=rb'function ccIVMiniProject\(x,z,y,p,a,k,W,H\)\{.*?\n\}'
    source,n=_cc49re.subn(pattern,"function ccIVMiniProject(x,z,y,p,a,k,W,H){\n a=Number.isFinite(a)?a:0;const dx=x-p.x,dz=z-p.z,forward=Math.sin(a)*dx+Math.cos(a)*dz,right=-Math.cos(a)*dx+Math.sin(a)*dz;\n return [W/2+right*k,H/2-forward*k-Math.min(12,Math.max(0,y||0))*.35*k];\n}\n".encode('utf-8'),source,count=1,flags=_cc49re.S)
    if n!=1: raise RuntimeError('IV minimap projection missing')
    source=source.replace(b'ccIVMiniProject(x,z,y,p,p.a||0,k,W,H)',b'ccIVMiniProject(x,z,y,p,(roomAt?yaw:(car?car.a:p.a))||0,k,W,H)',1)
    source=source.replace(b'ccIVMiniInfo(ctx,W,H,p.a||0,cc38Nav,regionIndex)',b'ccIVMiniInfo(ctx,W,H,(roomAt?yaw:(car?car.a:p.a))||0,cc38Nav,regionIndex)',1)
    source=source.replace(b'let q=project(p.x,p.z),f=project(p.x+Math.sin(p.a||0)*10,p.z+Math.cos(p.a||0)*10)',b'let q=project(p.x,p.z),heading=(roomAt?yaw:(car?car.a:p.a))||0,f=project(p.x+Math.sin(heading)*10,p.z+Math.cos(heading)*10)',1)
    return source
HTML=_iv_minimap_fix(HTML)
PEACEFUL_HTML=_iv_minimap_fix(PEACEFUL_HTML)
# IV day 1: static facade weathering, applied only to opaque masonry/concrete.
def _iv_facade_weather(source):
    anchor="float ivFogHeight=max(0.,(P.y+eye.y)*.5);".encode('utf-8')
    if source.count(anchor)!=1: raise RuntimeError('IV facade weather anchor mismatch')
    return source.replace(anchor,"// IV: world-anchored facade weathering, broad detail only to avoid shimmer.\nif(interiorLight<.5 && M>33.2 && M<33.6 && abs(n.y)<.65 && dist<95.){\n vec2 ivWallUV=vec2(abs(n.x)>.5?P.z:P.x,P.y);\n float ivWallFade=1.-smoothstep(28.,95.,dist);\n float ivWallStreak=smoothstep(.35,.82,noise2(ivWallUV*vec2(1.7,.12)));\n float ivWallPatch=noise2(ivWallUV*.27);\n float ivWallBase=1.-smoothstep(.15,2.4,max(0.,P.y));\n float ivWallDirt=clamp(.17*ivWallStreak+.12*ivWallPatch+.16*ivWallBase,0.,.42);\n col*=mix(vec3(1.),vec3(.69,.66,.61),ivWallDirt*ivWallFade*(1.+.35*clamp(wet,0.,1.)));\n}\n".encode('utf-8')+anchor,1)
HTML=_iv_facade_weather(HTML)
PEACEFUL_HTML=_iv_facade_weather(PEACEFUL_HTML)
# IV day 2: broad road surface variation, no geometry or gameplay changes.
def _iv_road_resurface(source):
    anchor=b'float ivFogHeight=max(0.,(P.y+eye.y)*.5);'
    if source.count(anchor)!=1: raise RuntimeError('IV road resurfacing anchor mismatch')
    return source.replace(anchor,"// IV day 2: broad asphalt resurfacing and rain-darkened aggregate.\nif(interiorLight<.5 && M>31.5 && M<32.5 && n.y>.8 && dist<85.){\n vec2 ivRoadUV2=mod(P.xz,vec2(128.));\n float ivRoadFade2=1.-smoothstep(22.,85.,dist);\n float ivRoadBroad2=noise2(ivRoadUV2*vec2(.19,.31));\n float ivRoadSeal2=smoothstep(.57,.78,ivRoadBroad2);\n float ivRoadWet2=clamp(wet,0.,1.);\n col*=1.-ivRoadFade2*(.11*ivRoadSeal2+.08*ivRoadWet2*(1.-ivRoadBroad2));\n}\n".encode('utf-8')+anchor,1)
HTML=_iv_road_resurface(HTML)
PEACEFUL_HTML=_iv_road_resurface(PEACEFUL_HTML)
# IV paving detail, using existing material and distance fade.
def _iv_paving_detail(source):
    anchor=b'float ivFogHeight=max(0.,(P.y+eye.y)*.5);'
    if source.count(anchor)!=1: raise RuntimeError('IV paving anchor mismatch')
    return source.replace(anchor,"// IV paving: staggered slabs, distance-filtered joints and individual stone tones.\nif(interiorLight<.5 && M>.5 && M<1.5 && n.y>.85 && dist<48.){\n vec2 ivSlabGrid=P.xz/vec2(.8,1.2);\n ivSlabGrid.x+=.5*mod(floor(ivSlabGrid.y),2.);\n vec2 ivSlabCell=fract(ivSlabGrid);\n vec2 ivSlabEdge=min(ivSlabCell,1.-ivSlabCell);\n float ivSlabJoint=1.-smoothstep(.012,.036,min(ivSlabEdge.x,ivSlabEdge.y));\n float ivSlabFade=1.-smoothstep(12.,48.,dist);\n float ivSlabTone=noise2(floor(ivSlabGrid)*.71);\n col*=1.+ivSlabFade*((ivSlabTone-.5)*.12-ivSlabJoint*.25);\n}\n".encode('utf-8')+anchor,1)
HTML=_iv_paving_detail(HTML)
PEACEFUL_HTML=_iv_paving_detail(PEACEFUL_HTML)
# IV glazing: existing facade material, no extra textures or draw calls.
def _iv_facade_glazing(source):
    anchor="col=mix(interior,refl,.25+.43*glassF);col*=.75+.25*w.y;".encode('utf-8')
    modern=b'col=wcSRGB(mix(wcLinear(interior)*vec3(.83,.94,.96),wcLinear(refl),glassF));'
    if source.count(modern)==1:
        return source.replace(modern,b'float wcPaneSky=smoothstep(-.18,.24,rr.y);vec3 wcPaneEnv=mix(horizon*.24,refl,wcPaneSky);col=wcSRGB(mix(wcLinear(interior)*vec3(.83,.94,.96),wcLinear(wcPaneEnv),glassF));',1)
    if source.count(anchor)!=1: raise RuntimeError('IV facade glazing anchor mismatch')
    return source.replace(anchor,"// IV facade glazing: dark lower city reflection, bright upper sky and occupied rooms at dusk.\nfloat ivPaneF=.04+.96*pow(1.-clamp(abs(dot(v,n)),0.,1.),5.);\nfloat ivPaneSky=smoothstep(-.18,.24,rr.y);\nvec3 ivPaneEnv=mix(horizon*.24,refl,ivPaneSky);\nfloat ivPaneNight=1.-smoothstep(.30,.72,light);\nfloat ivPaneOccupied=step(.74,room);\nfloat ivPaneNear=1.-smoothstep(22.,85.,length(eye-P));\nfloat ivPaneBlind=smoothstep(.43,.48,w.y)*step(.36,room)*step(room,.74);\nvec3 ivPaneInside=mix(interior*.58,vec3(.34,.24,.13),ivPaneOccupied*ivPaneNight);\nivPaneInside*=1.-ivPaneBlind*.34*ivPaneNear;\ncol=mix(ivPaneInside,ivPaneEnv,.18+.72*ivPaneF);\ncol+=vec3(.22,.13,.045)*ivPaneOccupied*ivPaneNight*(1.-ivPaneF)*(.65+.35*w.y);\ncol*=.78+.22*w.y;".encode('utf-8'),1)
HTML=_iv_facade_glazing(HTML)
PEACEFUL_HTML=_iv_facade_glazing(PEACEFUL_HTML)
# IV vehicle clearcoat: directional environment and dual-lobe sunlight, no extra samples.
def _iv_vehicle_clearcoat(source):
    anchor="col*=tint;col=mix(col,atmosphere(rr),.10+.32*fr+wet*.13);vec3 halfV=normalize(v+sunDirection);col+=vec3(.85,.89,.95)*pow(max(0.,dot(n,halfV)),60.)*.63;".encode('utf-8')
    if source.count(anchor)!=1:
        print('IV vehicle clearcoat skipped: incompatible shader anchor',flush=True)
        return source
    return source.replace(anchor,"col*=tint;float ivCoatF=.04+.96*pow(1.-clamp(abs(dot(v,n)),0.,1.),5.);float ivCoatSky=smoothstep(-.22,.28,rr.y);vec3 ivCoatEnv=mix(horizon*.22,atmosphere(rr),ivCoatSky);float ivCoatWeight=.08+.64*ivCoatF+.10*clamp(wet,0.,1.);col=mix(col,ivCoatEnv,ivCoatWeight);vec3 halfV=normalize(v+sunDirection);float ivCoatNH=max(0.,dot(n,halfV));float ivCoatSpec=.44*pow(ivCoatNH,110.)+.18*pow(ivCoatNH,24.);col+=mix(vec3(1.,.58,.31),vec3(.92,.95,1.),smoothstep(.10,.65,sunDirection.y))*ivCoatSpec*light;".encode('utf-8'),1)
HTML=_iv_vehicle_clearcoat(HTML)
PEACEFUL_HTML=_iv_vehicle_clearcoat(PEACEFUL_HTML)

# IV audio recovery: unlock on trusted Safari gestures and isolate soundtrack from FX.
_iv_audio_recovery_js="(function(){\nlet lastGesture=-Infinity;\nfunction recover(e){\n if(!e.isTrusted||document.hidden)return;\n if(e.type==='keydown'&&e.repeat)return;\n const now=performance.now();if(now-lastGesture<80&&sound&&sound.c.state==='running')return;lastGesture=now;\n try{readSoundPrefs();soundEnabled=true;if(!soundSettings.muted){unlockSound();if(typeof ccIVMusicUpdate==='function')ccIVMusicUpdate(true);}}catch(err){console.warn('Audio recovery:',err.message);}\n}\nfor(const type of ['pointerup','touchend','click','keydown'])window.addEventListener(type,recover,true);\nconst oldTick=tickSound;tickSound=function(){try{oldTick();}catch(e){console.warn('Audio effect:',e.message);}try{if(typeof ccIVMusicUpdate==='function')ccIVMusicUpdate();}catch(e){console.warn('Soundtrack:',e.message);}};\nconst test=document.getElementById('sndtest');if(test)test.addEventListener('click',()=>{soundSettings.muted=false;if(soundSettings.music===0)soundSettings.music=.42;if(soundSettings.effects===0)soundSettings.effects=.70;saveSound();soundEnabled=true;unlockSound();if(typeof ccIVMusicUpdate==='function')ccIVMusicUpdate(true);updateSoundUI();},true);\n})();"
def _iv_audio_recovery(source):
    marker=b'</body>'
    pos=source.rfind(marker)
    if pos<0: raise RuntimeError('IV audio body missing')
    source=source.replace('Ton ist beim Start aus. Zum Einschalten TON TESTEN drücken.'.encode('utf-8'),'Ton startet beim ersten Antippen. Bei Problemen TON TESTEN drücken.'.encode('utf-8'))
    source=source.replace(b'soundFailed=true;soundEnabled=false;console.warn',b'soundFailed=true;console.warn')
    return source[:source.rfind(marker)]+b'<script>'+_iv_audio_recovery_js.encode('utf-8')+b'</script>'+source[source.rfind(marker):]
HTML=_iv_audio_recovery(HTML)
PEACEFUL_HTML=_iv_audio_recovery(PEACEFUL_HTML)
# Physical branches use the existing doors, collision grid and shared wallet.
def _iv_banks(source):
    def edit(old,new):
        nonlocal source
        key=old.encode()
        if source.count(key)!=1: raise RuntimeError('IV bank anchor: '+old)
        source=source.replace(key,new.encode(),1)
    anchor='if(region===0)cc41Shops(shops,roadDist);'
    edit(anchor,anchor+"""
if(region===0){
 for(const island of cc49Layout().islands.slice(0,11)){
  let best=null,score=Infinity;
  for(let dx=-150;dx<=150;dx+=6)for(let dz=-150;dz<=150;dz+=6){
   const x=island.x+dx,z=island.z+dz;
   if(Math.hypot(dx,dz)>=score||cc46StuntReserve(x,z,16)||x>155&&x<390||
      Math.abs(x+1370)<110&&Math.abs(z-30)<200||
      shops.some(s=>D(s,{x,z})<Math.max(32,s.w+16)))continue;
   if(![-9,9].every(a=>[-9,10].every(b=>cc34Inside(island.poly,x+a,z+b))))continue;
   const r=roadDist(x,z),front=roadDist(x,z+7.4);
   if(r<11||r>25||front<3||front>15)continue;
   const value=Math.hypot(dx,dz)+3*Math.abs(front-6);
   if(value<score){score=value;best={x,z};}
  }
  if(best)shops.push({...best,w:13,d:12,type:'bank',name:'BANK '+island.name});
 }
}
""")
    edit("if(o.x>=175||(!o.landmark","if((o.x>=175&&o.type!=='bank')||(!o.landmark")
    anchor="if(s.type==='market'){for(let x of [-4,4])"
    edit(anchor,"""if(s.type==='bank'){
 b.floor(-7.8,-6.8,7.8,6.8,.02,[.48,.57,.59],9);
 for(const x of [-5,5]){
  prop(x,1,1.35,.9,1.85,[.09,.22,.26]);
  b.box(x,1.06,.53,.98,.58,.06,[.17,.85,.67],5);
  b.box(x,.78,.49,.65,.08,.14,[.7,.76,.78]);
  for(let i=0;i<4;i++)for(let j=0;j<5;j++)
   b.box(x+(i-1.5)*.62,.45+j*.43,6.82,.59,.4,.07,[.41,.48,.53]);
 }
 b.box(0,1.12,4.82,5.9,1.6,.06,[.51,.74,.78],4);
 for(let x of [-2.9,-1,1,2.9])b.box(x,1.1,4.82,.08,1.7,.1,[.19,.25,.28]);
 return {m:b.upload(),obs};
 }"""+anchor)
    edit("if(roomAt===home){if(atBed())","""if(roomAt.type==='bank'){
 if(typeof ccPeaceTakePhoto!=='undefined'){notice('Bank · Spielgeld $'+Math.floor(cash).toLocaleString('de-DE'));return;}
 if(D(player,{x:0,z:3.3})>=2.5){notice('Gehe zur Mitte des Bankschalters');return;}
 if(pending){notice('Arcade-Nebenmission läuft');return;}
 if(robbed.has(roomAt)){notice('Nebenmission bereits abgeschlossen');return;}
 pending={shop:roomAt,time:3};notice('BANK-ARCADE-NEBENMISSION GESTARTET');return;
 }if(roomAt===home){if(atBed())""")
    edit("else if(type==='civic'){put","else if(type==='civic'||type==='bank'){put")
    anchor="if(o.kind==='switch'){add(st.lights?"
    edit(anchor,"""if(roomAt?.type==='bank'&&(o.kind==='counter'||(o.kind==='cabinet'&&!o.fixture))){
  $('worldTitle').textContent=o.kind==='counter'?'Bankschalter':'Geldautomat';
  add('Guthaben prüfen',()=>worldPage('Spielgeld $'+Math.floor(cash).toLocaleString('de-DE')));
 }else """+anchor)
    anchor='if(mini)ccIVMiniInfo(ctx,W,H,'
    edit(anchor,"""ivDrawMarkers(ctx,W,H,shops,project);"""+anchor)
    anchor="btn('Übersicht',()=>"
    edit(anchor,"""btn('$ Bank',()=>{
  const pos=roomAt?roomAt.door:actor();
  const bank=ivFeatures.bank(pos,shops);
  if(!bank){notice('Banken gibt es in San Velora.');return;}
  way={...bank.door};routeKey='';updateRoute();redraw();closeMap();notice(bank.name);
 });"""+anchor)
    return source
HTML=_iv_banks(HTML)
PEACEFUL_HTML=_iv_banks(PEACEFUL_HTML)
# Compatible client changes ship as a single immutable, same-origin module.
# Never put player messages, ideas, account data or runtime input in this source.
_IV_FEATURES=r"""({
 css:`
 body #stats #stars{box-sizing:border-box;width:clamp(116px,17vw,156px);border:1px solid #ffffff38;
 background:linear-gradient(115deg,#0c1729ed,#112337bb);border-radius:8px;
 box-shadow:0 2px 6px #0005,inset 0 1px #ffffff12;line-height:0;margin-top:4px;
 transform-origin:left center;pointer-events:none}
 body #stats #stars svg{width:100%;height:auto;display:block}
 body #stats #stars[data-level="6"]{background:linear-gradient(115deg,#530f20ed,#22111ee0);
 border-color:#ff8c70;box-shadow:0 0 10px #ff431f66}
 @media(max-width:500px){body #stats #stars{width:102px}}
 body.cc76clean #ccChatToggle:not([hidden]){
 display:block!important;position:fixed!important;top:calc(var(--top) + var(--map) + 7px)!important;
 right:var(--right)!important;min-width:76px;min-height:40px;padding:6px 10px;
 background:#102338ee;border:1px solid #78d6dd;pointer-events:auto!important;
 touch-action:manipulation;z-index:610}
 body #ccChatPanel:not([hidden]){z-index:980!important;right:max(8px,env(safe-area-inset-right));
 top:max(8px,env(safe-area-inset-top));width:min(360px,94vw);max-height:72dvh!important}
 #ccChatPanel #ccChatText{font-size:16px;min-height:38px}
 #ccChatPanel #ccChatLog{min-height:38px;overflow-wrap:anywhere}
 `,
 chatTitle:'WURST CITY · LIVE-CHAT',
 bank(pos,shops){return shops.filter(s=>s.type==='bank').sort((a,b)=>Math.hypot(a.door.x-pos.x,a.door.z-pos.z)-Math.hypot(b.door.x-pos.x,b.door.z-pos.z))[0]},
 markers(ctx,W,H,shops,project){
  ctx.save();
  try{
   ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 13px Arial';
   for(const s of shops)if(s.type==='bank'){
    const [x,y]=project(s.door.x,s.door.z);
    if(x<-10||y<-10||x>W+10||y>H+10)continue;
    ctx.fillStyle='#063c32';ctx.strokeStyle='#71ffbb';ctx.lineWidth=1.5;
    ctx.beginPath();ctx.arc(x,y,8,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle='#fff';ctx.fillText('$',x,y+.6);
   }
  }finally{ctx.restore()}
 }
})"""
_IV_REV='__IV_BUILD__'
_IV_MODULE=('export const api=1;export default '+_IV_FEATURES+';').encode()
_IV_HOT=r"""
const ivBaseFeatures=__FEATURES__;
let ivFeatures=ivBaseFeatures,ivRevision='__REV__',ivLoading=false,ivRetry=0;
const ivStyle=document.createElement('style');
document.head.append(ivStyle);
function ivInstall(next,rev){
 if(!next||typeof next.css!=='string'||typeof next.chatTitle!=='string'||
    typeof next.markers!=='function'||typeof next.bank!=='function')throw Error('Live module');
 ivStyle.textContent=next.css;
 const h=document.querySelector('#ccChatPanel header b');
 if(h)h.textContent=next.chatTitle;
 ivFeatures=next;ivRevision=rev;
}
var ivLiveFns;
const ivLiveShell='__IV_SHELL__',ivLiveMode='__IV_MODE__',ivLiveNames=__IV_NAMES__;
const ivSheet=document.querySelector('style'),ivStartCSS=ivSheet.textContent;
let ivRejected='',ivPrevious=null;
function ivRevertLive(){
 const old=ivPrevious;
 if(!old){ivLiveFns=undefined;ivInstall(ivBaseFeatures,'__IV_BUILD__');ivSheet.textContent=ivStartCSS;return}
 ivRejected=ivRevision;ivPrevious=null;
 ivLiveFns=old.logic;ivSheet.textContent=old.css;
 ivInstall(old.features,old.rev);
 ivStationCache=null;ivLastMetro=-Infinity;
 console.warn('Live update reverted; previous version retained');
}
function ivUseLive(mod,rev){
 if(mod.api!==2||mod.rev!==rev||mod.mode!==ivLiveMode||mod.shell!==ivLiveShell){
  ivRejected=rev;return false;
 }
 if(typeof mod.css!=='string'||!mod.logic||!ivLiveNames.every(k=>typeof mod.logic[k]==='function'))throw Error('Live functions');
 const previous={features:ivFeatures,rev:ivRevision,logic:ivLiveFns,css:ivSheet.textContent};
 ivInstall(mod.default,rev);
 ivPrevious=previous;ivLiveFns=mod.logic;ivRejected='';
 try{
  if(mod.css!==previous.css)ivSheet.textContent=mod.css;
  ivStationCache=null;ivLastMetro=-Infinity;
  const stars=$('stars');
  if(stars){delete stars.dataset.level;stars.replaceChildren();ivWantedHUD(wanted)}
  if(ivTrip)ivRideLabel();
  if(mapOpen)drawMap($('map'),false);
  return ivRevision===rev;
 }catch(e){if(ivRevision===rev)ivRevertLive();return false}
}
__WC_AUTO_UPDATE__
function ivDrawMarkers(...args){
 try{ivFeatures.markers(...args)}catch(e){ivRevertLive();ivRetry=Date.now()+60000}
}
async function ivRestoreLobby(epoch){
 if(dot3D||!onlineSession||epoch!==onlineEpoch)return false;
 try{
  const d=await owAPI('join',{joinNonce:ivGetJoinNonce()});
  if(!d?.token||!Number.isInteger(d.slot)||!Number.isInteger(d.leader))return false;
  if(epoch!==onlineEpoch||!onlineSession){
   owAPI('leave',{token:d.token}).catch(()=>{});return false;
  }
  ivJoinNonce=null;onlineEpoch++;owBusy=false;
  mpClear();onlinePeers.clear();owDrivers.clear();owEvents=[];owLastHits.clear();
  onlineSession={token:d.token,slot:d.slot};owLeader=d.leader;p2pHost=d.slot===owLeader;
  mpJoinedWorld=true;mpRegion=null;mpLastCars=0;dotNavAt=-1e9;
  ccChatSince=0;ccUnread=0;ccChatLog?.replaceChildren();
  owFails=0;ccRetryAt=0;onlineUI();notice('Wieder verbunden');return true;
 }catch(e){return false}
}
"""
def _iv_live(source):
    def edit(a,b):
        nonlocal source
        if source.count(a.encode())!=1: raise RuntimeError('Live anchor '+a[:45])
        source=source.replace(a.encode(),b.encode(),1)
    js=_IV_HOT.replace('__FEATURES__',_IV_FEATURES).replace('__REV__',_IV_REV).replace('__WC_AUTO_UPDATE__',Path(__file__).with_name('wc_live_updates.js').read_text(encoding='utf-8'))
    edit('init(true);render();ccChatSetup();dotSetup();',js+'\ninit(true);render();ccChatSetup();ivInstall(ivBaseFeatures,ivRevision);dotSetup();')
    edit('ccChatReceive(q);owFails=0;', 'ccChatReceive(q);if(q.live&&q.live!==ivRevision)ivRefresh(q.live);owFails=0;')
    edit('ccChatToggle.hidden=!mpConnected();', "ccChatToggle.hidden=!mpConnected()||mapOpen||phoneOpen||(!dot3D&&scene!=='play');")
    edit('ccChatRefresh();}\nfunction ccChatSetup()', "ccChatRefresh();if(value&&mpConnected())ccChatText.focus();else ccChatText.blur();}\nfunction ccChatSetup()")
    edit('if(e.status===403||e.status===401||++owFails>=12){ccRetryAt=0;', """if(e.status===403&&!dot3D){
      if(await ivRestoreLobby(epoch)||epoch!==onlineEpoch)return;
      if(++owFails<12){ccRetryAt=performance.now()+2500;return;}
    }
    if(e.status===403||e.status===401||++owFails>=12){ccRetryAt=0;""")
    return source
HTML=_iv_live(HTML)
PEACEFUL_HTML=_iv_live(PEACEFUL_HTML)
# IV-METRO: station network, animated platform and scheduled through trains.
_IV_METRO=r"""
var ivTrip=null,ivEntryMesh=null,ivEntryLock=null;
let ivClock=null,ivStationCache=null,ivLastMetro=-Infinity;
const ivPlan=[
 [0,'Sunset',-92,-54],[0,'West Hills',-315,-200],[0,'Westpark',-535,115],
 [12,'Stunt Park',-1190,-360],[12,'West Airport',-1455,100],
 [11,'Race Island',-1760,90],[11,'Grand Prix',-1810,570],
 [2,'North West',-610,1190],[2,'Summit',-390,1700],[2,'North Pier',60,1380],
 [3,'North Coast',600,1440],[3,'Cap Marina',1110,1260],[3,'Nordkap',1390,1750],
 [4,'Coral North',1860,1440],[5,'Cross Bay',2360,1160],
 [6,'East North',3080,1250],[6,'East Point',3550,1570],
 [7,'East Cove',3840,1020],[7,'Ocean Drive',3980,460],[7,'Lighthouse',3710,170],
 [8,'South East',3020,555],[8,'Südhafen',2690,-65],
 [1,'Central Bay',1580,550],[1,'Bay Plaza',1510,-110],
 [9,'South Coast',1820,-750],[9,'Laguna',1240,-980],[9,'South Beach',575,-780],
 [10,'Little Key',940,-270],[0,'Flughafen',275,35],[0,'Hafen',129,111],
 [0,'Altstadt',-105,300],[0,'Markt',42,39]
];
function ivStations(){
 if(regionIndex!==0)return [];
 if(ivStationCache?.world===regionWorld)return ivStationCache.stops;
 const stops=[],islands=cc49Layout().islands;
 // Stable sites, independent of traffic, players and destructible street furniture.
 const props=regionWorld.streetProps.map(o=>({x:o.ox??o.x,z:o.oz??o.z,w:o.w,d:o.d,a:o.oa||0}));
 for(const [island,name,tx,tz] of ivPlan){
  const poly=islands[island].poly,candidates=[];
  for(const r of roads){
   const mid=r.pts[6];if(!mid||Math.hypot(mid.x-tx,mid.z-tz)>750)continue;
   for(let j=1;j<r.pts.length;j+=2){
    const a=r.pts[j-1],b=r.pts[j],len=D(a,b)||1;
    for(const side of [-1,1]){
     const k=side*(r.w/2+3.1)/len,x=b.x+(b.z-a.z)*k,z=b.z-(b.x-a.x)*k;
     const dist=(x-tx)**2+(z-tz)**2;
     if(dist<540**2)candidates.push({x,z,dist});
    }
   }
  }
  candidates.sort((a,b)=>a.dist-b.dist);
  function fits(x,z,r){
   return cc34Inside(poly,x,z)&&regionWorld.roadDist(x,z)>r&&
    stops.every(p=>Math.hypot(x-p.x,z-p.z)>55)&&
    !cc36Nearby(blocks,x,z,r).some(o=>boxHit(x,z,r,o))&&
    !cc36Nearby(props,x,z,r).some(o=>boxHit(x,z,r,o));
  }
  let site=candidates.find(p=>fits(p.x,p.z,2.4))||candidates.find(p=>fits(p.x,p.z,1.3));
  if(!site){
   for(let j=0;j<8000&&!site;j++){
    const r=6*Math.sqrt(j),x=tx+r*Math.cos(j*2.4),z=tz+r*Math.sin(j*2.4);
    if(fits(x,z,1.25))site={x,z};
   }
  }
  if(site)stops.push({x:site.x,z:site.z,name,island,i:stops.length});
 }
 const base=[];
 for(const [island,v] of islands.entries()){
  const group=stops.filter(s=>s.island===island),poly=v.poly;
  const X=poly.map(p=>p[0]),Z=poly.map(p=>p[1]),x0=Math.min(...X),z0=Math.min(...Z),dx=Math.max(...X)-x0,dz=Math.max(...Z)-z0;
  const pool=[];
  function candidate(x,z){
   if(!cc34Inside(poly,x,z))return;
   const d=regionWorld.roadDist(x,z);if(d<1.8)return;
   pool.push({x,z,weight:d<12?1:.48,gap:Infinity});
  }
  for(const r of roads){
   const m=r.pts[6];if(!m||m.x<x0-220||m.x>x0+dx+220||m.z<z0-220||m.z>z0+dz+220)continue;
   for(let j=2;j<r.pts.length;j+=3){
    const a=r.pts[j-1],b=r.pts[j],k=(r.w/2+3.4)/(D(a,b)||1);
    for(const dir of [-1,1])candidate(b.x+dir*(b.z-a.z)*k,b.z-dir*(b.x-a.x)*k);
   }
  }
  function space(a){for(const p of pool)p.gap=Math.min(p.gap,(p.x-a.x)**2+(p.z-a.z)**2)}
  function fill(){
   for(const a of group)space(a);
   while(group.length<30){
    let best=null,score=0;
    for(const p of pool)if(p.gap>18*18&&p.weight*p.gap>score){best=p;score=p.weight*p.gap}
    if(!best)break;
    const {x,z}=best;best.weight=0;
    if(![blocks,props].every(list=>!cc36Nearby(list,x,z,1.7).some(o=>boxHit(x,z,1.7,o))))continue;
    if(![[2,0],[-2,0],[0,2],[0,-2]].every(([a,b])=>cc34Inside(poly,x+a,z+b)))continue;
    const name=v.name+' '+String(group.length+1).padStart(2,'0');
    const station={x,z,island,name,i:stops.length};
    group.push(station);stops.push(station);space(station);
   }
  }
  fill();
  for(const n of [15,34,65]){
   if(group.length>=30)break;
   for(let i=0;i<n;i++)for(let j=0;j<n;j++)candidate(x0+dx*(i+.5)/n,z0+dz*(j+.5)/n);
   fill();
  }
  if(!group.length)continue;
  const hub=group[0],local=[hub],rest=group.slice(1);
  while(rest.length){const a=local[local.length-1];rest.sort((b,c)=>D(a,b)-D(a,c));local.push(rest.shift())}
  base.push(...local);
 }
 stops.lines=ivOrders(base);
 ivStationCache={world:regionWorld,stops};return stops;
}
// Estimate server time on a monotonic timeline. Ignore stale and slow responses.
function ivMetroSample(server,sent,received){
 const rtt=received-sent;
 if(!Number.isSafeInteger(server)||server<=0||!Number.isFinite(rtt)||rtt<0||rtt>2000)return;
 const target=server+rtt/2;
 if(!ivClock){
  // Keep the time base of a trip that began before the first sync.
  if(ivTrip?.phase==='board'||ivTrip?.phase==='ride')return;
  ivClock={at:received,time:target,sent,rtt};
  return;
 }
 const c=ivClock,dt=received-c.at;
 if(sent<=c.sent||dt<=0||rtt>c.rtt+40+dt*.02)return;
 const predicted=c.time+dt;
 // Correct by at most 5% of elapsed time so no train runs backwards.
 const limit=dt*.05;
 c.time=predicted+Math.max(-limit,Math.min(limit,(target-predicted)*.2));
 c.at=received;c.sent=sent;c.rtt=Math.min(rtt,c.rtt+dt*.005);
}
function ivMetroNow(){return ivClock?ivClock.time+(performance.now()-ivClock.at):Date.now()}
const ivCycle=14000,ivDwell=4500,ivRun=ivCycle-ivDwell,ivStairs=4600;
const ivUnit=t=>Math.max(0,Math.min(1,t)),ivEase=t=>{t=ivUnit(t);return t*t*(3-2*t)};
const ivAt=(st,i)=>st[(i%st.length+st.length)%st.length];
function ivDeparture(i,t){
 return Math.floor(t/ivCycle)*ivCycle+ivDwell;
}
function ivClosestStation(p){
 let best,dist=Infinity;
 for(const s of ivStations()){const d=D(s,p);if(d<dist){best=s;dist=d}}
 return best;
}
function ivMetroMap(ctx,project,mini){
 const stops=ivStations();if(!stops.length)return;
 const pts=stops.map(s=>project(s.x,s.z));
 ctx.save();
 ctx.font='bold 11px system-ui';ctx.textBaseline='middle';ctx.textAlign='center';
 const near=ivClosestStation(player);
 for(const s of stops){
  const [x,y]=pts[s.i],r=mini||s===near?9:6;
  if(x< -20||x>ctx.canvas.width+20||y< -20||y>ctx.canvas.height+20)continue;
  if(!mini&&s!==near){ctx.fillStyle='#47baff';ctx.fillRect(x-2,y-2,4,4);continue}
  ctx.fillStyle='#063789';ctx.fillRect(x-r,y-r,2*r,2*r);
  ctx.fillStyle='#fff';ctx.fillText('U',x,y);
  if(!mini&&s===near){ctx.fillStyle='#082040';ctx.fillRect(x-48,y-27,96,16);ctx.fillStyle='#fff';ctx.fillText(s.name,x,y-19)}
 }
 ctx.restore();
}
function ivStreetMetro(){
 if(regionIndex!==0||roomAt||scene!=='play'||outdoor||ivTrip)return;
 for(const s of ivStations()){
  if(D(s,player)>145)continue;
  if(!ivEntryMesh){
   const b=new Mesh(),navy=[.025,.12,.34],silver=[.54,.63,.7],light=[.76,.94,1];
   b.box(0,.015,0,2.3,.06,2.1,navy);
   for(let j=0;j<8;j++){const h=.045+j*.009,z=j*.25-.9;b.box(0,.075,z,1.85,h,.25,[.13+j*.012,.16+j*.012,.20+j*.012]);b.box(0,.075+h,z+.098,1.85,.012,.035,j===0||j===7?[1,.72,.10]:silver);}
   b.box(0,.085,1.03,1.85,.025,.10,[1,.72,.10]);
   for(const side of [-1,1]){
    b.box(side,0,0,.12,.96,2.1,silver);b.box(side,.96,0,.14,.08,2.2,light,5);
    b.box(side,0,-.96,.14,3.8,.14,navy);
   }
   b.box(0,3,-.96,2.36,1.35,.2,[.02,.24,.8],5);
   for(const side of [-1,1]){
    for(const x of [-.35,.35])b.box(x,3.3,-.96+side*.11,.17,.81,.04,light,5);
    b.box(0,3.23,-.96+side*.11,.77,.17,.04,light,5);
   }
   ivEntryMesh=b.upload();bound=null;
  }
  draw(ivEntryMesh,s.x,0,s.z);
 }
}
// Perspective in metres. The platform, carriage and tunnel move in separate frames.
function ivPaintMetro(g,w,h,F){
 const {phase,time,door,train,dir,stop,near,world}=F;
 const down=phase==='down',up=phase==='up',inside=phase==='ride',walk=phase==='board';
 const u=ivEase(time/ivStairs),walkT=ivEase(time/1550);
 const cz=down?-14+8.45*u:up?1+14.5*u:walk?-5.55+6.55*walkT:inside?1:-5.55;
 const cy=1.53+(down?4.7*(1-u):up?4.7*ivUnit((cz-6)/9):inside?.018*Math.sin(world*.25):walk?.05*Math.sin(walkT*14):0);
 const lens=Math.min(w*.82,h*.92,(down||phase==='platform'||walk)?w*(.51+.31*(walk?walkT:0)):Infinity),cx=w*.5,hy=h*(down?-.14+.63*u*u*u:up?.64:.49);
 const px=(x,z)=>cx+x*lens/(z-cz),py=(y,z)=>hy+(cy-y)*lens/(z-cz);
 function panel(x,y,z,a,b,c){
  if(z<=cz+.08)return;
  const k=lens/(z-cz),left=cx+x*k;
  if(left>w||left+a*k<0)return;
  g.fillStyle=c;g.fillRect(left,py(y+b,z),a*k+.55,b*k+.55);
 }
 function plane(x,y,z,X,Y,Z,c){
  if(Z<=cz+.1)return;
  if(z<cz+.1){const a=(cz+.1-z)/(Z-z);y+=(Y-y)*a;z=cz+.1}
  g.fillStyle=c;g.beginPath();g.moveTo(px(x,z),py(y,z));g.lineTo(px(X,z),py(y,z));
  g.lineTo(px(X,Z),py(Y,Z));g.lineTo(px(x,Z),py(Y,Z));g.closePath();g.fill();
 }
 function wall(x,y,z,Y,Z,c){
  if(Z<=cz+.1)return;
  z=Math.max(z,cz+.1);g.fillStyle=c;g.beginPath();g.moveTo(px(x,z),py(y,z));g.lineTo(px(x,z),py(Y,z));g.lineTo(px(x,Z),py(Y,Z));g.lineTo(px(x,Z),py(y,Z));g.closePath();g.fill();
 }
 function sign(t,x,y,z,size,c){
  if(z<=cz+.25)return;
  const n=lens*size/(z-cz);if(n<4||n>h)return;
  g.font='800 '+n+'px sans-serif';g.fillStyle=c;g.textAlign='center';g.textBaseline='middle';g.fillText(t,px(x,z),py(y,z));
 }
 function stairs(z0,base,slope,progress){
  for(const side of [-1,1]){
   wall(side*1.72,-1,z0,10,z0+9.6,'#23384a');
   plane(side*1.64-.065,base+2.55,z0,side*1.64+.065,base+2.55+slope*4.7,z0+9,'#def6f9');
  }
  for(let j=25;j>=-1;j--){
   const q=Math.max(0,j+progress),q2=Math.min(25,j+1+progress);if(q>=q2)continue;
   const z=z0+q*.36,y=base+slope*q*.188;
   panel(-1.22,y-.19,z,2.44,.2,'#19252c');
   plane(-1.22,y,z,1.22,y,z0+q2*.36,j%2?'#586873':'#687783');
   panel(-1.22,y-.015,z,2.44,.025,'#ffd265');
   for(const a of [-1.12,1.12])plane(a-.035,y+.01,z,a+.035,y+.01,z0+q2*.36,'#ffcb51');
  }
  for(const a of [-1.32,1.32]){
   plane(a-.12,base+.86,z0,a+.12,base+.86+slope*4.7,z0+9,'#8097a4');
   plane(a-.08,base+1,z0,a+.08,base+1+slope*4.7,z0+9,'#101d2c');
   plane(a-.025,base+.92,z0,a+.025,base+.92+slope*4.7,z0+9,'#5de0ff');
  }
 }
  const index=F.stopIndex??0,code=String(index+1).padStart(2,'0');
 const [accent,dark,light]=[
  ['#009987','#074449','#92f7df'],['#ce6430','#612f28','#ffcf81'],
  ['#5970c9','#27366e','#aacbff'],['#af4079','#561d48','#ffb9cf'],
  ['#0679ab','#083552','#8de5fa'],['#548740','#203f35','#c7ef93']
 ][index%6];
 const ink='#0b1c2b',paper='#effafa',steel='#698495';
 function pillar(x,z){
  panel(x-.27,0,z,.54,4,steel);panel(x-.24,0,z,.38,4,'#bed1d7');
  panel(x-.27,0,z,.54,.27,ink);panel(x-.27,1.08,z,.54,1.02,accent);
  panel(x-.27,2.1,z,.54,.055,light);panel(x-.27,3.54,z,.54,.42,dark);
  sign(F.line,x,1.77,z-.01,.22,paper);sign(code,x,1.39,z-.01,.18,paper);
  for(let i=1;i<10;i++)panel(x-.27,i*.35,z,.54,.009,'#12203133');
 }
 function bench(x,z){
  panel(x-1,.24,z,2,.095,ink);
  for(const a of [-.84,.84])panel(x+a,0,z,.07,.45,steel);
  for(let i=0;i<4;i++){
   const a=x-1+i*.505;
   panel(a,.37,z,.475,.54,dark);panel(a+.025,.45,z,.42,.42,accent);
   panel(a,.35,z-.08,.48,.09,light);
  }
  for(const a of [-1,0,1])panel(x+a-.022,.33,z-.1,.044,.27,steel);
 }
 function kiosk(x,z,map){
  panel(x-.64,0,z,1.28,2.18,ink);panel(x-.59,.09,z,1.18,2.04,steel);
  panel(x-.56,1.79,z,1.12,.31,dark);
  sign(map?'Netzplan':'Tickets',x,1.946,z-.01,.18,paper);
  if(map){
   panel(x-.54,.4,z,1.08,1.35,paper);
   const coords=ivPlan.map(s=>[x-.48+(s[2]+1920)/6100,.55+(s[3]+1100)/2750]);
   g.beginPath();for(const [a,b] of coords)g.lineTo(px(a,z),py(b,z));g.closePath();g.strokeStyle=dark;g.lineWidth=Math.max(1,.018*lens/(z-cz));g.stroke();
   for(const [a,b] of coords)panel(a-.012,b-.012,z,.024,.024,accent);
   const [a,b]=coords[index]||coords[0];panel(a-.044,b-.044,z,.088,.088,'#eb443a');
   sign('SAN VELORA',x,1.62,z-.01,.093,ink);
  }else{
   panel(x-.51,.8,z,1.02,.92,ink);panel(x-.45,1.09,z,.61,.54,'#9bdefb');
   sign(F.line,x-.15,1.39,z-.01,.19,dark);
   for(let i=0;i<3;i++)panel(x+.23,1.18+i*.16,z,.18,.09,i===2?light:steel);
   panel(x-.42,.89,z,.81,.065,paper);panel(x-.39,.33,z,.78,.23,ink);
   panel(x-.34,.51,z,.68,.028,light);
  }
 }
 function mural(x,z){
  panel(x-1.6,.57,z,3.2,1.87,dark);
  panel(x-1.52,.65,z,3.04,1.71,light);
  for(let i=0;i<15;i++){
   const a=x-1.5+i*.2,b=.2+((index+5)*(i+1)*17%29)*.031;
   panel(a,.66,z,.18,b,accent);
   for(let k=0;k<3&&k*.16+.17<b;k++)panel(a+.04,.76+k*.16,z,.08,.05,paper);
  }
  sign(stop.toUpperCase(),x,2.09,z-.01,.21,dark);
 }
 const sky=g.createLinearGradient(0,0,0,h);sky.addColorStop(0,'#071424');sky.addColorStop(1,'#425c72');g.fillStyle=sky;g.fillRect(0,0,w,h);
 if(up){
  panel(-12,4,19,24,10,'#91d5fa');panel(-6,4.7,17,12,3,'#374f66');
  panel(-3,6.1,16.9,6,.86,'#0c4082');sign('↑  '+stop,0,6.52,16.8,.4,'white');
  plane(-8,0,3,8,0,6,'#849398');
  if(cz<5.4){
   for(const x of [-3.45,3.45]){panel(x-1.72,0,5.69,3.44,4,dark);mural(x,5.64);pillar(Math.sign(x)*1.99,5.55)}
   panel(-1.72,2.52,5.55,3.44,.55,ink);sign('↑  Ausgang  ·  '+code,0,2.8,5.53,.24,light);
  }
  stairs(6,0,1,(time/175)%1);
 }else{
  const offset=dir*world,shift=offset%5;
  panel(-60,-2,9,120,9,'#0b111c');
  for(let i=-6;i<=6;i++){
   const x=i*5-shift;
   panel(x,0,8.5,4.93,4.6,'#1b2b3a');panel(x,1,8.4,5,.075,'#be6034');
   panel(x,1.16,8.4,5,.055,'#c79854');panel(x,2.35,8.2,2,.095,'#d7faff');
   panel(x,-.3,6,.23,5,'#0b1926');panel(x,2,5.98,.09,.38,'#59dff5');
  }
  // Platforms slide past the opposite windows on departure and approach.
  if(Math.abs(near)<28){
   const x=-dir*near;
   panel(x-14,-.2,5.9,28,5,'#c4d2d3');
   for(let j=-27;j<=27;j++)panel(x+j*.5,0,5.88,.012,4,'#9bafb4');
   for(let j=0;j<=10;j++)panel(x-14,j*.32,5.88,28,.013,'#9bafb4');
   panel(x-14,1.09,5.86,28,.42,accent);panel(x-14,3.2,5.85,28,1,dark);
   plane(x-14,0,3,x+14,0,6,'#869ba4');
   plane(x-14,.01,3.24,x+14,.01,3.49,'#ffd658');
   for(let j=-12;j<=12;j+=4){
    const a=x+j;if(Math.abs(a)>2.6+w*(6-cz)/(2*lens))continue;
    if(j%8)mural(a,5.74);
    else{
     panel(a-1.62,1.19,5.72,3.24,.89,dark);
     sign(stop,a,1.72,5.7,.295,paper);sign(F.line+'   /   '+code,a,1.39,5.7,.15,light);
     bench(a,4.97);
    }
    panel(a-1.8,3,5.5,3.6,.105,'#f3ffff');pillar(a+2,4.38);
   }
  }
 }
 // The carriage has two sliding doors on each side and a clear centre aisle.
 function carriage(z,x,open,outer){
  const body=outer?'#d4e0e5':'#e0e7e8';
  for(let i=-4;i<=4;i++){
   const a=x+i*5.8;if(Math.abs(a)>3+w*(z-cz)/(2*lens))continue;
   panel(a-2.9,-.16,z,5.8,.85,body);panel(a-2.9,.2,z,5.8,.3,'#007eaa');
   panel(a-2.9,2.04,z,5.8,.92,body);panel(a-2.9,2.53,z,5.8,.25,'#103452');
   for(const side of [-1,1]){
    panel(a+side*2.8-.1,.65,z,.2,1.5,body);
    panel(a+side*.88-.09,.65,z,.18,1.5,body);
    panel(a+side*1.85-.88,.68,z,1.76,1.36,'rgba(15,54,78,.22)');
    panel(a+side*1.85-.88,1.96,z,1.76,.075,'#233344');
    const d=a+side*(.4+open*.79)-.4;
    panel(d,0,z-.02,.79,.93,'#087ab0');panel(d,1.95,z-.02,.79,.26,'#087ab0');
    for(const edge of [0,.67])panel(d+edge,.88,z-.02,.12,1.12,'#07527e');
    for(const y of [.88,1.95])panel(d+.085,y,z-.04,.62,.05,'#102637');
    panel(d+.12,.93,z-.02,.55,1.02,'rgba(73,132,161,.18)');
    panel(d+(side===1?.01:.74),0,z-.06,.04,2.14,'#14283d');
   }
   panel(a-.92,2.18,z-.05,1.84,.28,'#081622');
   sign(F.line+'  ·  '+F.dest,a,2.32,z-.06,.122,'#ffd169');
   panel(a-.44,2.09,z-.05,.88,.045,open>.1?'#47fcbd':'#ff8947');
  }
 }
 if(!up||cz<3){
  plane(train-26,0,0,train+26,0,3,'#405967');
  plane(train-26,2.65,0,train+26,2.65,3,'#a7bcc3');
  carriage(3,train,up?ivEase(time/430):inside?door:0,false);
  for(const side of [-1,1]){
   plane(train+side*.86-.05,0,0,train+side*.86+.05,0,3,'#ffbd4c');
   plane(train+side*.88-.12,2.6,0,train+side*.88+.12,2.6,3,'#f5ffff');
   const a=train+side*1.69;
   panel(a-.63,.1,2.71,1.26,.5,'#124576');
   for(let j=0;j<3;j++){panel(a-.61+j*.415,.47,2.66,.398,.58,'#14749d');panel(a-.61+j*.415,.5,2.4,.398,.09,'#44b9d1')}
   panel(train+side*.96-.026,0,2.37,.052,2.66,'#ffc252');
   panel(train+side*.96-.012,0,2.36,.012,2.66,'#fff1c5');
  }
  if(cz<0)carriage(0,train,door,true);
 }
 if(cz<0){
  plane(-40,0,-18,40,0,-.12,'#8397a3');
  for(let j=-15;j<=15;j++)plane(j,.005,-10,j+.016,.005,-.12,'#495f71');
  for(let j=1;j<=9;j++)plane(-20,.008,-j,20,.008,-j+.02,'#526776');
  plane(-30,.012,-.64,30,.012,-.32,'#ffd265');
  for(let j=-50;j<50;j++)plane(j*.15,.014,-.59,j*.15+.04,.014,-.36,'#d5952b');
  plane(-.17,.012,-10,.17,.012,-.58,'#ffcb55');
  plane(-30,4,-5,30,4,0,'#1c3447');
  for(let i=-16;i<=16;i++)plane(i*.6,3.98,-5,i*.6+.09,3.98,0,steel);
  for(const z of [-.65,-2.5,-4.3]){
   panel(-12,3.74,z,24,.23,ink);
   for(let j=-10;j<=10;j+=3)panel(j,3.76,z,2.52,.083,'#e1ffff');
  }
  for(const x of [-7,-2.84,2.84,7])pillar(x,-1.23);
  if(cz< -1.94){
   kiosk(-2.34,-1.88,false);kiosk(2.34,-1.88,true);
   bench(-4.65,-1.65);bench(4.65,-1.65);
   for(const a of [-1.23,1.23])panel(a,2.57,-1.88,.038,1.37,steel);
   panel(-1.68,2.05,-1.89,3.36,1.14,'#080f18');
   panel(-1.68,2.78,-1.89,3.36,.41,dark);sign(code+'   '+F.origin,0,2.99,-1.9,.232,paper);panel(-1.68,2.76,-1.89,3.36,.035,light);
   sign(F.line+'   '+F.dest,0,2.56,-1.9,.204,'#ffd371');
   sign(F.arrival||'Einfahrt',0,2.25,-1.9,.16,'#a4f6e5');
  }
  if(down)stairs(-14,4.7,-1,(time/175)%1);

 }
 const shade=g.createLinearGradient(0,0,0,h);shade.addColorStop(0,'#001123bb');shade.addColorStop(.28,'#00112300');shade.addColorStop(.72,'#00112300');shade.addColorStop(1,'#001123cc');g.fillStyle=shade;g.fillRect(0,0,w,h);
}
const ivBoard=document.createElement('button'),ivCab=document.createElement('section');
ivBoard.type='button';ivBoard.hidden=ivCab.hidden=true;
ivBoard.style.cssText='position:fixed;left:50%;bottom:27%;transform:translateX(-50%);z-index:615;background:#094cc8;color:white;border:1px solid white;padding:12px;border-radius:12px;touch-action:manipulation;pointer-events:auto';
ivCab.id='ivTransit';
ivCab.innerHTML=`<style>
#ivTransit{position:fixed;inset:0;z-index:99999;background:#071523;color:white;pointer-events:auto;font:600 clamp(13px,2.1vmin,18px) system-ui}
#ivTransit[hidden],#ivTransit [hidden]{display:none!important}
#ivTransit canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#ivTransit header,#ivTransit footer{position:absolute;left:50%;transform:translateX(-50%);width:min(94%,660px);background:#07192de8;border:1px solid #ffffff36;border-radius:16px;padding:10px 14px;box-sizing:border-box;box-shadow:0 6px 24px #0004}
#ivTransit header{top:max(env(safe-area-inset-top),10px);display:flex;align-items:center;gap:12px}
#ivTransit header b{background:#087aca;padding:6px 10px;border-radius:8px;font-size:1.28em}
#ivTransit header span{flex:1}
#ivTransit footer{bottom:max(env(safe-area-inset-bottom),12px);text-align:center}
#ivTransit footer div{display:flex;align-items:center;gap:7px;justify-content:center;flex-wrap:wrap}
#ivTransit button,#ivTransit select{position:static;transform:none;width:auto;height:auto;max-width:100%;margin:0;border:1px solid #ffffff55;font:inherit;color:white;border-radius:9px;padding:10px;background:#1a3955;touch-action:manipulation;pointer-events:auto}
#ivTransit select{min-width:0;flex:1}
#ivTransit button.primary{background:#56e6c6;color:#062535}
#ivTransit button:disabled{opacity:.64}
#ivTransit progress{display:block;width:100%;height:6px;margin:6px 0 10px;accent-color:#5cecd0}
#ivTransit canvas{touch-action:none;pointer-events:auto}
#ivTransit .ivStick{position:absolute;bottom:clamp(90px,18%,152px);left:5%;width:108px;height:108px;background:#08223cb0;border:2px solid #ffffff99;border-radius:50%;touch-action:none;display:grid;place-items:center}
#ivTransit .ivStick i{width:43px;height:43px;background:#91e6fc;border-radius:50%;pointer-events:none}
#ivTransit .ivPlanBox{position:absolute;inset:0;background:#061729;display:grid;grid-template-rows:auto minmax(0,1fr) auto auto;gap:7px;padding:max(9px,env(safe-area-inset-top)) 12px max(8px,env(safe-area-inset-bottom))}
#ivTransit .ivPlanBox div{display:flex;gap:6px;align-items:center;justify-content:center}
#ivTransit .ivPlanBox canvas{position:static;width:100%;height:100%;min-height:0}
#ivTransit .ivAuto{background:#59edce;color:#05253c}
#ivTransit .ivSummary{text-align:center}
@media(max-height:460px){#ivTransit button,#ivTransit select{padding:6px}#ivTransit .ivStick{bottom:83px;width:86px;height:86px}#ivTransit header,#ivTransit footer{padding:5px}}
</style><canvas></canvas><header><b>U</b><span></span><small></small></header>
<div class="ivStick"><i></i></div>
<footer><span></span><progress max="1"></progress><div><button class="ivMapBtn">Zielkarte</button><button type="button" class="primary">Einsteigen</button><button class="ivExit" type="button">Ausgang</button></div></footer>
<section class="ivPlanBox" hidden><div><select class="ivIsland" aria-label="Insel"></select><select class="ivDest" aria-label="Zielstation"></select></div>
<canvas class="ivPlot"></canvas><span class="ivSummary"></span><div><select class="ivLine" aria-label="Linie"></select><button class="ivAccept">Zurück</button><button class="ivAuto">Automatisch einsteigen</button></div></section>
`;
document.body.append(ivBoard,ivCab);
const ivUI=q=>ivCab.querySelector(q),ivScreen=ivUI('canvas'),ivG=ivScreen.getContext('2d',{alpha:false}),ivSelect=ivUI('.ivDest'),ivGo=ivUI('.primary'),ivExit=ivUI('.ivExit');
for(const n of [ivCab,ivBoard])for(const ev of ['pointerdown','pointerup','touchstart','touchend','mousedown','mouseup','click','keydown','keyup'])n.addEventListener(ev,e=>e.stopPropagation());
const ivColors=['#258cd9','#d63964','#0c997c','#914bc5','#e07a18','#15718c','#bd4150','#4c69cd'];
function ivOrders(base){
 // Interleave local stops into eight complete, bidirectional circuits.
 return [1,2,3,6,9,20,21,62].map((step,id)=>{
  const order=[];
  for(let offset=0;offset<step;offset++)
   for(let j=offset;j<base.length;j+=step)order.push(base[j]);
  const pos=new Map(order.map((s,i)=>[s.i,i]));
  return {id,order,pos};
 });
}
function ivPath(from,to,lines,t,manual=-1){
 let best;
 for(const line of lines){
  if(manual>=0&&manual!==line.id)continue;
  const n=line.order.length,i=line.pos.get(from.i),j=line.pos.get(to.i);
  for(const dir of [1,-1]){
   const count=((j-i)*dir+n)%n;
   const shift=line.id*1750;
   let depart=ivDeparture(i,t-shift)+shift;
   if(depart-t<2000)depart+=ivCycle;
   const arrive=depart+count*ivCycle-ivDwell;
   if(!best||arrive<best.arrive||arrive===best.arrive&&count<best.count)
    best={line,dir,count,depart,arrive,i};
  }
 }
 return best;
}
function ivSetRoute(q,t){
 const p=ivPath(q.from,q.dest,q.stops.lines,t,q.manual);
 if(q.line===p.line&&q.route?.[q.count]===q.dest&&q.dir===p.dir)return;
 q.line=p.line;q.dir=p.dir;q.count=p.count;
 q.route=Array.from({length:p.count+1},(_,k)=>ivAt(p.line.order,p.i+k*p.dir));
 ivRideLabel();
}
const ivMapBtn=ivUI('.ivMapBtn'),ivPlanBox=ivUI('.ivPlanBox'),ivPlot=ivUI('.ivPlot'),ivLine=ivUI('.ivLine'),ivIsland=ivUI('.ivIsland'),ivAccept=ivUI('.ivAccept');
function ivMinutes(ms){const n=Math.max(0,Math.ceil(ms/1000));return Math.floor(n/60)+' min '+String(n%60).padStart(2,'0')+' s'}
function ivOption(el,value,label){
 const o=document.createElement('option');o.textContent=label;o.value=String(value);el.append(o);
}
function ivPlotMap(q){
 const islands=cc49Layout().islands,id=Number(ivIsland.value),all=id<0;
 const polys=islands.filter((_,i)=>all||i===id).map(v=>v.poly);
 const X=polys.flat().map(a=>a[0]),Z=polys.flat().map(a=>a[1]);
 const x0=Math.min(...X),z0=Math.min(...Z),dx=Math.max(...X)-x0,dz=Math.max(...Z)-z0;
 const W=ivPlot.width=Math.max(320,ivPlot.clientWidth*2),H=ivPlot.height=Math.max(220,ivPlot.clientHeight*2);
 const g=ivPlot.getContext('2d'),k=Math.min((W-50)/dx,(H-50)/dz);
 const xy=(x,z)=>[W/2+(x-x0-dx/2)*k,H/2-(z-z0-dz/2)*k];
 g.fillStyle='#061d34';g.fillRect(0,0,W,H);
 for(const poly of polys){
  g.beginPath();for(const a of poly)g.lineTo(...xy(...a));g.closePath();g.fillStyle='#204766';g.fill();g.strokeStyle='#4d809f';g.lineWidth=2;g.stroke();
 }
 g.beginPath();for(const a of q.route)g.lineTo(...xy(a.x,a.z));g.strokeStyle='#ffcb53';g.lineWidth=5;g.stroke();
 q.points=[];
 for(const a of q.stops){
  if(!all&&a.island!==id)continue;
  const [x,y]=xy(a.x,a.z);q.points.push({a,x,y});
  g.beginPath();g.arc(x,y,all?3:10,0,Math.PI*2);g.fillStyle='#ceeaff';g.fill();
 }
 for(const a of [q.from,q.dest]){
  if(!all&&a.island!==id)continue;
  const [x,y]=xy(a.x,a.z);g.beginPath();g.arc(x,y,14,0,Math.PI*2);g.fillStyle=a===q.from?'#43f1b1':'#ffb234';g.fill();
 }
 const now=ivMetroNow();
 ivLine.replaceChildren();ivOption(ivLine,-1,'Beste Verbindung · U'+(ivPath(q.from,q.dest,q.stops.lines,now).line.id+1));
 for(const line of q.stops.lines){
  const p=ivPath(q.from,q.dest,[line],now);
  ivOption(ivLine,line.id,'U'+(line.id+1)+' · '+p.count+' Halte · '+ivMinutes(p.arrive-now));
 }
 ivLine.value=String(q.manual);
 ivUI('.ivSummary').textContent=(all?'Insel antippen':'Station antippen')+' · '+q.from.name+' → '+q.dest.name+' · U'+(q.line.id+1)+' · '+q.count+' Halte';
}
function ivDestinations(q){
 ivSelect.replaceChildren();
 for(const p of q.stops)if(p!==q.from)ivOption(ivSelect,p.i,(p.i+1)+' · '+p.name);
 ivSelect.value=String(q.dest.i);
}
ivMapBtn.onclick=()=>{
 const q=ivTrip;if(!ivIsHall())return;
 if(q.arrived){
  // Keep the physical platform separate from the planned destination.
  const here=q.dest,next=ivAt(q.line.order,q.line.pos.get(here.i)+q.dir);
  Object.assign(q,{from:here,dest:next,arrived:false,manual:-1,early:false,auto:false,
   route:null,line:null,depart:null,arrive:null,position:null,blocked:false});
  ivDestinations(q);ivSetRoute(q,ivMetroNow());
 }
 ivRelease();q.auto=false;ivIsland.replaceChildren();ivOption(ivIsland,-1,'Alle Inseln');
 cc49Layout().islands.forEach((v,i)=>ivOption(ivIsland,i,v.name));ivIsland.value='-1';
 q.mapAt=ivMetroNow();ivPlanBox.hidden=false;ivPlotMap(q);
};
ivIsland.onchange=()=>ivPlotMap(ivTrip);
ivPlot.onclick=e=>{
 const q=ivTrip,b=ivPlot.getBoundingClientRect(),x=(e.clientX-b.left)*ivPlot.width/b.width,y=(e.clientY-b.top)*ivPlot.height/b.height;
 const d=p=>Math.hypot(p.x-x,p.y-y),a=q.points.reduce((u,v)=>d(u)<d(v)?u:v).a;
 if(Number(ivIsland.value)<0)ivIsland.value=String(a.island);
 else if(a!==q.from){q.dest=a;q.manual=-1;ivSelect.value=String(a.i);ivSetRoute(q,ivMetroNow())}
 ivPlotMap(q);
};
ivLine.onchange=()=>{const q=ivTrip;q.manual=Number(ivLine.value);ivSetRoute(q,ivMetroNow());ivPlotMap(q)};
ivAccept.onclick=()=>{ivPlanBox.hidden=true;ivRelease();ivRideLabel()};
ivUI('.ivAuto').onclick=()=>{ivAccept.onclick();ivTrip.auto=true;ivRideLabel()};
window.addEventListener('resize',()=>{if(ivIsHall()&&!ivPlanBox.hidden)ivPlotMap(ivTrip)});

let ivHallMesh=null;
const ivKeys=new Set(),ivStick=ivUI('.ivStick'),ivKnob=ivUI('.ivStick i');
let ivTouch=null,ivLook=null,ivDX=0,ivDY=0;
function ivRelease(){
 ivTouch=ivLook=null;ivDX=ivDY=0;ivKeys.clear();ivKnob.style.transform='';
}
function ivIsHall(){return ivTrip?.phase==='hall'}
for(const event of ['keydown','keyup'])window.addEventListener(event,e=>{
 if(event==='keyup')ivKeys.delete(e.code);
 if(!ivIsHall()||!ivPlanBox.hidden||!['KeyW','KeyS','KeyA','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyQ','KeyE'].includes(e.code))return;
 if(e.target===ivSelect&&e.code.startsWith('Arrow')&&event==='keydown')return;
 e.preventDefault();e.stopImmediatePropagation();
 if(event==='keydown')ivKeys.add(e.code);else ivKeys.delete(e.code);
},true);
window.addEventListener('blur',ivRelease);
function ivSteer(e){
 const r=ivStick.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;
 const l=Math.max(1,Math.hypot(x,y)/36);ivDX=x/l/36;ivDY=-y/l/36;
 ivKnob.style.transform='translate('+x/l+'px,'+y/l+'px)';
}
ivStick.onpointerdown=e=>{ivTouch=e.pointerId;ivStick.setPointerCapture(ivTouch);ivSteer(e)};
ivStick.onpointermove=e=>{if(ivTouch===e.pointerId)ivSteer(e)};
ivStick.onlostpointercapture=ivStick.onpointerup=ivStick.onpointercancel=e=>{if(ivTouch===e.pointerId){ivTouch=null;ivDX=ivDY=0;ivKnob.style.transform=''}};
ivScreen.onpointerdown=e=>{if(ivIsHall()){ivLook={id:e.pointerId,x:e.clientX};ivScreen.setPointerCapture(e.pointerId)}};
ivScreen.onpointermove=e=>{if(ivIsHall()&&ivLook?.id===e.pointerId){ivTrip.cam+=(e.clientX-ivLook.x)*.007;ivLook.x=e.clientX}};
ivScreen.onlostpointercapture=e=>{if(ivLook?.id===e.pointerId)ivLook=null};
function ivEnterHall(q,arrived){
 Object.assign(q,{phase:'hall',arrived,x:arrived?1.35:-1.35,z:arrived?-5:11.6,cam:arrived?Math.PI:0,
  face:arrived?0:Math.PI,stride:0,gait:0,stamp:null,atDoor:false,reserved:false});
 ivRelease();ivRideLabel();
}
const ivBelt=1.5;
function ivStepZ(i,side,t){return (i+((side*t*ivBelt/.4)%1+1)%1)*.4}
function ivFloor(x,z,t){
 if(z>=10)return 5;if(z<=0)return 0;
 const side=Math.sign(x),offset=ivStepZ(0,side,t);
 return clamp((Math.floor((z-offset)/.4)*.4+offset+.2)*.5,0,5);
}
function ivFree(x,z){
 if(z>-.33&&z<10.33)return Math.abs(x)>.42&&Math.abs(x)<2.33;
 if(z>=10.33)return Math.abs(x)<4.57&&z<14.8;
 if(z< -7.52||Math.abs(x)>11.55)return false;
 const a=Math.abs(x);
 return !(Math.abs(a-4.1)<.64&&Math.abs(z+4)<.64||
  Math.abs(a-7)<1.76&&Math.abs(z+1.6)<.73||Math.abs(a-3.85)<1&&Math.abs(z+1.25)<.78);
}
function ivWalkHall(q,dt,t){
 const key=(a,b)=>Number(ivKeys.has(a)||ivKeys.has(b));
 q.cam+=dt*2*(key('KeyE')-key('KeyQ'));
 const f=ivDY+key('KeyW','ArrowUp')-key('KeyS','ArrowDown'),r=ivDX+key('KeyD','ArrowRight')-key('KeyA','ArrowLeft');
 const k=3.55/Math.max(1,Math.hypot(r,f)),c=Math.cos(q.cam),s=Math.sin(q.cam);
 const vx=(r*c+f*s)*k,vz=(r*s-f*c)*k;
 const belt=q.z>0&&q.z<10?Math.sign(q.x)*ivBelt:0;
 const x=q.x+vx*dt,z=q.z+(vz+belt)*dt;
 if(ivFree(x,q.z))q.x=x;
 if(ivFree(q.x,z))q.z=z;
 q.y=ivFloor(q.x,q.z,t);
 q.gait=Math.min(1,Math.hypot(vx,vz)/3.55);q.stride+=dt*q.gait*12;
 if(q.gait>.05)q.face=Math.atan2(vx,vz);
 if(q.z<10)q.blocked=false;
 if(q.z>=13.6){ivEndMetro(q,q.arrived,true);return}
 const atDoor=!q.arrived&&q.z< -4.85&&Math.abs(q.x)<2.3;
 if(q.atDoor!==atDoor){q.atDoor=atDoor;q.reserved=false;ivSelect.disabled=ivGo.disabled=false;ivRideLabel()}
}
function ivBuildHall(){
 const shell=new Mesh(),step=new Mesh(),train=new Mesh(),door=new Mesh(),color=new Mesh();
 const wall=[.54,.63,.69],tile=[.32,.42,.49],dark=[.038,.08,.14],metal=[.38,.49,.59],light=[.88,.97,1],yellow=[1,.67,.06],blue=[.02,.36,.66];
 const box=(...args)=>shell.box(...args);
 box(0,-.55,-4,24,.55,8,tile);box(0,4.52,12.5,10,.48,5,tile);
 box(0,-1.2,-10,24,.15,4,dark);box(0,-1.2,-12,24,7,.2,wall);
 for(const z of [-9.3,-10.7])box(0,-1,z,24,.21,.12,metal);
 for(let i=-12;i<=12;i++){
  box(i,.002,-4,.016,.006,8,metal);box(i,0,-11.86,.02,4,.02,metal);
  box(i,4.68,-5,.085,.12,13,metal);
 }
 for(let i=1;i<8;i++)box(0,.002,-i,24,.006,.02,metal);
 box(0,.012,-7.42,24,.015,.29,yellow);box(0,4.9,-5,24,.12,14,dark);
 box(0,0,-11.75,24,.29,.12,dark);color.box(0,1.25,-11.72,24,.74,.12,light);
 box(0,5,15,10,4,.2,wall);box(0,5,14.8,4,3,.12,blue);
 for(const side of [-1,1]){
  const X=side*4.1;
  box(side*12,0,-4,.2,5,8,wall);box(side*7.38,0,.1,9.3,5,.25,wall);
  box(side*4.95,5,12.5,.1,4,5,wall);
  box(X,0,-4,.55,5,.55,wall);color.box(X,1,-4,.59,1.28,.59,light);
  box(side*7,.29,-1.6,2.7,.16,.66,dark);
  for(let i=-1;i<=1;i++){color.box(side*7+i*.89,.45,-1.36,.84,.59,.16,light);box(side*7+i*.89,0,-1.6,.1,.4,.42,metal)}
  box(side*3.85,0,-1.25,1.26,2.24,.72,dark);
  box(side*3.85,1.09,-1.63,.93,.7,.04,[.19,.79,.92],5);
  box(side*3.85,.64,-1.63,.69,.07,.04,yellow);
  for(const z of [-2,-6])box(side*5.7,4.56,z,10.8,.12,.17,light,5);
  for(let j=0;j<25;j++){
   const z=j*.4+.2,y=z*.5;
   box(side*2.85,y-.51,z,.25,4.85,.41,wall);
   box(side*2.69,y+2,z,.06,.12,.41,light,5);
  }
  for(let i=0;i<5;i++)box(side*1.35,.014,-i-.5,.14,.012,.76,side===1?yellow:light);
 }
 for(const x of [-2.64,0,2.64])for(let i=0;i<25;i++){
  const z=i*.4+.2,y=z*.5;
  box(x,y-.32,z,.16,1.21,.425,metal);box(x,y+.89,z,.21,.12,.41,dark);
 }
 step.box(0,-.32,0,2.49,.32,.403,dark);step.box(0,-.016,0,2.47,.016,.33,metal);
 step.box(0,0,-.175,2.47,.015,.04,yellow);
 train.box(0,-.26,0,24,.25,2.95,dark);train.box(0,2.42,0,24,.5,2.95,wall);
 train.box(0,0,-1.43,24,2.44,.14,blue);
 for(const side of [-1,1]){
  train.box(side*6.45,0,1.42,11.08,2.43,.14,wall);
  train.box(side*6.45,.33,1.52,11.08,.27,.09,blue);
  for(let j=0;j<5;j++)train.box(side*(2.15+j*2.12),.9,1.515,1.68,1.14,.045,dark);
 }
 door.box(0,0,0,.92,2.42,.09,blue);door.box(0,.9,.06,.69,1.18,.05,dark);
 bound=null;return [shell,step,train,door,color].map(m=>m.upload());
}
function ivRenderHall(q,t,p,g,w,h){
 if(!ivHallMesh)ivHallMesh=ivBuildHall();
 const [shell,step,train,door,color]=ivHallMesh;
 const c=Math.cos(q.cam),s=Math.sin(q.cam),y=q.y,sz=q.z;
 let distance=3.25;
 for(let d=.4;d<=3.25;d+=.12){
  const x=q.x-d*s,z=sz+d*c;
  if(z>14.68||z< -7.94||Math.abs(x)>11.8||(z>=0&&z<=10&&Math.abs(x)>2.58)||(z>10&&Math.abs(x)>4.67)){distance=d-.1;break}
 }
 const eye=[q.x-distance*s,y+2.35+Math.max(0,ivFloor(q.x,sz+c*distance,t/1000)-y)*.73,sz+distance*c];
 const descent=ivUnit((sz-7)/3)*Math.max(0,c);
 const target=[q.x+s*.7,y+1.02-descent*.95,sz-c*.7],vp=mul(projection(w/h,67,0),look(eye,target));
 gl.useProgram(prog);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.disable(gl.BLEND);
 gl.viewport(0,0,cv.width,cv.height);gl.clearColor(.09,.16,.23,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 gl.uniformMatrix4fv(U.vp,false,vp);gl.uniform3fv(U.eye,eye);gl.uniform3fv(U.sky,[.45,.57,.73]);gl.uniform1f(U.light,1);gl.uniform1f(U.fogFar,110);
 bound=null;draw(shell);
 const station=q.arrived?q.dest:q.from;
 draw(color,0,0,0,0,[[.04,.59,.63],[.87,.42,.09],[.34,.32,.82],[.14,.6,.35]][station.i%4]);
 for(const side of [-1,1])for(let i=-1;i<=25;i++){
  const z=ivStepZ(i,side,t/1000)+.2;
  draw(step,side*1.32,clamp(z*.5,0,5),z);
 }
 const l=p.left,x=q.dir*(l>0?0:l> -ivRun/2?37*ivEase(-l/4200):-37*ivEase((ivRun+l)/4200));
 const open=ivEase((ivDwell-l)/500)*ivEase(l/450);
 draw(train,x,0,-9.6);
 for(const side of [-1,1])draw(door,x+side*(.46+open*.94),0,-8);
 (window.ccCharPlayerDraw||draw)(window.ccMyModel||characterHigh[expansion?.avatar||0]||characterHigh[0],q.x,y,sz,q.face,white,unit,0,[q.stride,0,0,q.gait]);
 g.drawImage(cv,0,0,w,h);
 function label(text,x,y,z,bg){
  const m=i=>vp[i]*x+vp[i+4]*y+vp[i+8]*z+vp[i+12],d=m(3);
  if(d<1)return;
  const X=w*(1+m(0)/d)/2,Y=h*(1-m(1)/d)/2;
  const size=clamp(h* .26/d,11,26);g.font='bold '+size+'px system-ui';g.textAlign='center';g.textBaseline='middle';
  const width=g.measureText(text).width+size;
  g.fillStyle=bg;g.fillRect(X-width/2,Y-size*.82,width,size*1.64);
  g.fillStyle='white';g.fillText(text,X,Y);
 }
 if(c>.1){
  label('U'+(q.line.id+1)+'   '+station.name,0,3.52,-8,ivColors[q.line.id]);
  if(q.z>1)label('↓ Bahnsteig',-1.32,Math.min(5.4,q.z*.45+.7),q.z-3.4,'#103457');
 }else if(c<-.1){
  label('↑ Straße',1.33,q.z<0?2.54:7.34,q.z<0?0:14.6,'#064861');
  if(sz< -2)for(const side of [-1,1])label('Tickets',side*3.85,1.97,-1.7,'#102941');
 }
}
function ivHallFrame(q,t){
 const dt=clamp((t-(q.stamp??t))/1000,0,.066);q.stamp=t;
 if(!ivPlanBox.hidden){if(q.mapAt==null||t-q.mapAt>1000){q.mapAt=t;ivSetRoute(q,t);if(document.activeElement!==ivLine)ivPlotMap(q)}return}
 ivWalkHall(q,dt,t/1000);if(!ivTrip)return;
 if(!q.arrived)ivSetRoute(q,t);
 const p=ivPlatform(q,t);
 if(q.atDoor&&q.auto&&p.open){ivStartRide(q,t,p);return}
 const text=q.blocked?'Ausgang belegt · Erneut zur Tür gehen oder umsteigen':q.arrived?'Rolltreppe zum Ausgang oder direkt umsteigen':q.z>0?'Rolltreppe · Mit Stick oder WASD gehen':!q.atDoor?'Zur Mitte der gelben Linie gehen':p.open?'Türen offen':p.left>0?'Türen schließen':'Einfahrt in '+Math.ceil((ivRun+p.left)/1000)+' s';
 const hint=ivUI('footer span');if(hint.textContent!==text)hint.textContent=text;

 ivRenderHall(q,t,p,ivG,ivScreen.width,ivScreen.height);
}

function ivRideLabel(){
 const q=ivTrip;if(!q||!q.line)return;
 const hall=q.phase==='hall';
 ivStick.hidden=!hall;ivMapBtn.hidden=!hall;
 ivMapBtn.textContent=q.arrived?'Umsteigen':'Zielkarte';
 ivExit.hidden=q.phase!=='ride'||!!q.early;ivExit.textContent='Nächster Halt · aussteigen';
 ivGo.hidden=!hall||q.arrived||(!q.atDoor&&!q.auto);
 ivGo.textContent=q.auto?'Automatik stoppen':'Einsteigen';
 ivUI('progress').hidden=hall;
 ivUI('header b').textContent='U'+(q.line.id+1);
 ivUI('header b').style.background=ivColors[q.line.id];
 ivUI('header span').textContent=q.arrived?q.dest.name+' · Ausgang':q.from.name+' → '+q.dest.name;
 ivUI('header small').textContent=q.arrived?'Straße':q.count+' Halt'+(q.count===1?'':'e');
}

function ivCanRide(){return active()&&!dot3D&&!car&&!roomAt&&!outdoor&&!race&&!wanted&&!mpDead&&!ccChatOpen&&regionIndex===0&&(free||!!onlineSession||story>=5)}
function ivPlatform(q,t){
 const shift=q.line.id*1750,depart=ivDeparture(q.from.i,t-shift)+shift,left=depart-t;
 return {depart,open:left>=2000&&left<=ivDwell-500,left};
}
function ivEndMetro(q,land,street=land){
 ivRelease();ivPlanBox.hidden=true;ivBoard.hidden=true;resetInput();
 const here=land?q.dest:q.from;
 if(!street||(!land&&here===q.origin)||regionIndex!==0||car||roomAt||mpDead||scene!=='play'||wanted||q.phase!=='hall'){
  ivTrip=null;ivCab.hidden=true;return;
 }
 let exit=null;
 for(let j=0;j<90&&!exit;j++){
  const r=Math.sqrt(j)*.52,x=here.x+r*Math.cos(j*2.4),z=here.z+r*Math.sin(j*2.4);
  if(r>=2.6&&regionWorld.roadDist(x,z)>.5&&clearWalk(x,z))exit={x,z};
 }
 if(!exit){q.z=12.3;q.y=5;q.blocked=true;q.auto=false;ivRideLabel();return}
 ivTrip=null;ivCab.hidden=true;
 player.x=exit.x;player.z=exit.z;player.a=yaw=0;protectDoorTransition();
 if(way&&D(way,q.origin)<6)way=null;
 routeKey='';updateRoute();notice('U-Bahn · '+here.name+' · Ausgestiegen');
}
function ivEnterMetroFromStreet(){
 if(!ivCanRide()||!ivG)return;
 const st=ivStations(),s=ivClosestStation(player);
 if(!s||st.length<2||Math.abs(player.x-s.x)>.92||Math.abs(player.z-s.z)>.94)return;
 ivEntryLock=s;
 const dest=way&&D(s,way)>55?ivClosestStation(way):null;
 ivTrip={phase:'hall',manual:-1,auto:false,start:ivMetroNow(),from:s,dest:dest&&dest!==s?dest:ivAt(st.lines[0].order,st.lines[0].pos.get(s.i)+1),stops:st};
 ivTrip.origin=s;
 ivSelect.disabled=ivGo.disabled=false;ivGo.textContent='Einsteigen';ivDestinations(ivTrip);
 resetInput();unlock();closeWheel();ivBoard.hidden=true;ivCab.hidden=false;
 ivPlanBox.hidden=true;ivEnterHall(ivTrip,false);ivSetRoute(ivTrip,ivMetroNow());ivLastMetro=-Infinity;
}
ivBoard.onclick=null;
ivSelect.onchange=()=>{
 const q=ivTrip;if(!ivIsHall())return;
 const stop=q.stops[Number(ivSelect.value)];if(!stop||stop===q.from)return;
 q.dest=stop;q.manual=-1;ivIsland.value=String(stop.island);ivSetRoute(q,ivMetroNow());ivPlotMap(q);
};
function ivStartRide(q,t,p){
 if(!q.atDoor||!p.open||mpDead||wanted)return;
 q.phase='board';q.start=t;q.depart=p.depart;q.arrive=p.depart+q.count*ivCycle-ivDwell;
 ivRelease();ivRideLabel();
}
ivGo.onclick=()=>{
 const q=ivTrip;if(!ivIsHall()||q.arrived)return;
 if(q.auto){q.auto=false;ivRideLabel();return}
 const t=ivMetroNow();ivSetRoute(q,t);const p=ivPlatform(q,t);
 if(!p.open){q.auto=true;ivRideLabel();return}
 ivStartRide(q,t,p);
};

ivExit.onclick=()=>{
 const q=ivTrip;if(!q)return;
 const t=ivMetroNow();
 if(q.phase==='ride'){
  const steps=Math.max(1,Math.min(q.count,Math.ceil((t-q.depart)/ivCycle)));
  q.count=steps;q.dest=q.route[steps];q.arrive=q.depart+steps*ivCycle-ivDwell;
  q.early=true;ivRideLabel();ivExit.hidden=true;
 }else if(q.phase==='hall'&&q.z>10)ivEndMetro(q,q.arrived,true);
};
function ivMetroFrame(q,t){
 const st=q.stops;
 const scale=Math.min(1.5,devicePixelRatio||1,1280/Math.max(innerWidth,innerHeight));
 const w=Math.max(1,Math.floor(innerWidth*scale)),h=Math.max(1,Math.floor(innerHeight*scale));
 if(ivScreen.width!==w||ivScreen.height!==h){ivScreen.width=w;ivScreen.height=h}
 if(q.phase==='board'&&t>=q.start+1550){q.phase='ride';ivRideLabel()}
 if(q.phase==='ride'&&t>=q.arrive){q.auto=false;ivEnterHall(q,true)}
 if(q.phase==='hall'){ivHallFrame(q,t);return}
 const phase=q.phase,time=Math.max(0,t-q.start);

 let message='',progress=0,train=0,door=0,world=0,near=0,stop=q.from.name;
 if(phase==='ride'){
  const step=Math.max(0,Math.floor((t-q.depart+ivDwell)/ivCycle)),elapsed=t-q.depart-step*ivCycle;
  const a=q.route[step],b=q.route[step+1];
  const u=ivEase(elapsed/ivRun),meters=D(a,b);
  if(step>0&&elapsed<0)door=ivEase((elapsed+ivDwell)/440)*ivEase(-elapsed/440);
  world=u*meters;near=u<.5?world:world-meters;stop=u<.5?a.name:b.name;
  q.position={x:a.x+(b.x-a.x)*u,z:a.z+(b.z-a.z)*u};
  progress=(step+u)/q.count;
  message=(elapsed<0?'Halt · '+a.name:'Nächster Halt · '+b.name)+'   /   '+Math.ceil((q.arrive-t)/1000)+' s bis '+q.dest.name;
 }else{
  door=1;progress=ivUnit(time/1550);message='Einsteigen · Richtung '+q.dest.name;
 }
 const text=ivUI('footer span');if(text.textContent!==message)text.textContent=message;
 ivUI('progress').value=progress;
 ivPaintMetro(ivG,w,h,{phase,time,train,door,world,near,dir:q.dir,stop,origin:q.from.name,dest:q.dest.name,line:'U'+(q.line.id+1),stopIndex:st.find(s=>s.name===stop)?.i});
 if(phase==='ride'){
  const g=ivG,k=Math.min(w*.26,h*.39)/6300;
  g.save();g.translate(w*.025,h*.28);g.scale(k,k);
  g.fillStyle='#06152ade';g.fillRect(0,0,6300,3600);
  const x=s=>s.x+2250,y=s=>2200-s.z;
  for(const island of cc49Layout().islands){
   g.beginPath();for(const [X,Z] of island.poly)g.lineTo(X+2250,2200-Z);
   g.closePath();g.fillStyle='#254664';g.fill();
  }
  g.beginPath();g.moveTo(x(q.from),y(q.from));
  for(let i=1;i<=q.count;i++){const a=q.route[i];g.lineTo(x(a),y(a))}
  g.strokeStyle='#4decca';g.lineWidth=68;g.stroke();
  function dot(s,r,c){g.fillStyle=c;g.beginPath();g.arc(x(s),y(s),r,0,2*Math.PI);g.fill()}
  for(const a of st)dot(a,21,'#e6f4ff');
  dot(q.dest,135,'#ffc752');dot(q.position,158,'white');dot(q.position,105,'#0084e7');g.restore();
 }
}
function ivMetroTick(now){
 if(now-ivLastMetro<(ivTrip?30:140))return;
 ivLastMetro=now;
 if(ivTrip){
  const q=ivTrip;
  if(scene!=='play'||regionIndex!==0||mpDead||car||roomAt||wanted){ivEndMetro(q,false);return}
  try{ivMetroFrame(q,ivMetroNow())}catch(err){ivEndMetro(q,false);notice('U-Bahn · Fahrt unterbrochen');console.warn(err)}
  return;
 }
 if(!ivCanRide()){ivBoard.hidden=true;return}
 const s=ivClosestStation(player);
 ivBoard.hidden=true;
 if(ivEntryLock&&D(player,ivEntryLock)>3)ivEntryLock=null;
 if(!s||!ivG||ivEntryLock===s)return;
 if(Math.abs(player.x-s.x)<=.92&&Math.abs(player.z-s.z)<=.94)ivEnterMetroFromStreet();
}
"""
def _iv_metro(source):
    def edit(a,b):
        nonlocal source
        if source.count(a.encode())!=1: raise RuntimeError('U1 anchor '+a[:45])
        source=source.replace(a.encode(),b.encode(),1)
    edit('const ivBaseFeatures=',_IV_METRO+'\nconst ivBaseFeatures=')
    edit('function active(){return ', 'function active(){return !ivTrip&&')
    edit('if(!outside)drawFX()}', 'if(!outside){ivStreetMetro();drawFX()}}')
    edit('if(!mapOpen){render();','if(!mapOpen&&!ivTrip){render();')
    edit('dotUpdate(now);ccPadTick(dt);','dotUpdate(now);ivMetroTick(now);ccPadTick(dt);')
    edit("let q=await owAPI('state',d);", "const ivSent=performance.now();let q=await owAPI('state',d);")
    edit('ccChatReceive(q);if(q.live', 'ccChatReceive(q);ivMetroSample(q.metroTime,ivSent,performance.now());if(q.live')
    edit('function mpStateExtras(s){let o=actor();return {...s,visible:releaseStarted', 'function mpStateExtras(s){let o=actor();return {...s,visible:!ivTrip&&releaseStarted')
    edit('ivDrawMarkers(ctx,W,H,shops,project);','ivDrawMarkers(ctx,W,H,shops,project);ivMetroMap(ctx,project,mini);')
    edit("btn('$ Bank',", """btn('U1–U8',()=>{
      const stop=ivClosestStation(roomAt?roomAt.door:actor());
      if(!stop){notice('Die U-Bahn fährt in San Velora.');return}
      way={x:stop.x,z:stop.z};routeKey='';updateRoute();redraw();closeMap();notice('U · '+stop.name);
    });btn('$ Bank',""")
    return source
HTML=_iv_metro(HTML)
PEACEFUL_HTML=_iv_metro(PEACEFUL_HTML)
# Keep the raw controller implementation authoritative when both generations exist.
def _wc_single_pad(source):
    duplicate=b'ccPadTick(dt);gamePolishFrame(now,dt);wcPadTick(dt);'
    if source.count(b'function wcPadTick(dt){')==1:
        if source.count(duplicate)!=1: raise RuntimeError('WC controller tick anchor mismatch')
        source=source.replace(duplicate,b'gamePolishFrame(now,dt);wcPadTick(dt);',1)
    return source
HTML=_wc_single_pad(HTML)
PEACEFUL_HTML=_wc_single_pad(PEACEFUL_HTML)

# The HUD, incident counter and save loader share the same six-level scale.
_IV_METER=r"""
function ivWantedLevel(n){return Math.max(0,Math.min(6,Math.floor(Number(n)||0)))}
function ivWantedHUD(value){
 const row=$('stars'),level=ivWantedLevel(value),prev=Number(row.dataset.level||0);
 if(row.dataset.level===String(level))return;
 row.dataset.level=String(level);row.setAttribute('role','img');
 row.setAttribute('aria-label','Fahndung '+level+' von 6');
 if(!row.firstElementChild){
  const shape='12,1.8 15.1,8.35 22.35,9.25 17,14.3 18.4,21.6 12,18 5.6,21.6 7,14.3 1.65,9.25 8.9,8.35';
  let icons='';
  for(let i=0;i<6;i++)icons+='<g transform="translate('+ (i*25+3) +' 3)"><polygon points="'+shape+'" stroke-linejoin="round" stroke-width="1.45"/><path d="M12 4.5L12 12 4.7 10.1 9.7 9.5Z" fill="#ffffff" opacity=".58"/></g>';
  row.innerHTML='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 155 30" aria-hidden="true"><defs><linearGradient id="ivAmber" x2="0%" y2="100%"><stop stop-color="#fffad1"/><stop offset=".46" stop-color="#ffdc58"/><stop offset="1" stop-color="#ff930f"/></linearGradient><linearGradient id="ivFlame" x2="0%" y2="100%"><stop stop-color="#fff3ba"/><stop offset=".5" stop-color="#ff7541"/><stop offset="1" stop-color="#ff293d"/></linearGradient></defs>'+icons+'</svg>';
 }
 row.querySelectorAll('g').forEach((g,i)=>{
  const on=i<level;
  g.setAttribute('fill',on?(level===6?'url(#ivFlame)':'url(#ivAmber)'):'#26354a');
  g.setAttribute('stroke',on?(level===6?'#ffbf90':'#fff6bb'):'#9cb0c4');
  g.lastElementChild.setAttribute('stroke','none');g.lastElementChild.setAttribute('opacity',on?'.58':'0');
 });
 if(level>prev&&row.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches)
  row.animate([{transform:'scale(1)'},{transform:'scale(1.09)'},{transform:'scale(1)'}],{duration:320,easing:'ease-out'});
}
"""
def _iv_meter(source):
    def edit(a,b):
        nonlocal source
        if source.count(a.encode())!=1: raise RuntimeError('Wanted level anchor '+a[:45])
        source=source.replace(a.encode(),b.encode(),1)
    edit('function applyIncidentReport(){wanted=Math.min(5,wanted+1);',_IV_METER+'\nfunction applyIncidentReport(){wanted=ivWantedLevel(wanted+1);ivWantedHUD(wanted);')
    edit('wanted=clamp(d.wanted||0,0,5);','wanted=ivWantedLevel(d.wanted);')
    edit("$('stars').textContent='★'.repeat(wanted)+'☆'.repeat(5-wanted);",'ivWantedHUD(wanted);')
    edit("el('stars').style.visibility=wanted?'visible':'hidden';","ivWantedHUD(wanted);el('stars').style.visibility=wanted?'visible':'hidden';")
    # Keep the existing level 1–5 balance and allow extra pursuit at maximum.
    edit('length<Math.min(2,wanted)&&guards.filter','length<(wanted===6?4:Math.min(2,wanted))&&guards.filter')
    return source
HTML=_iv_meter(HTML)
PEACEFUL_HTML=_iv_meter(PEACEFUL_HTML)

# IV: secret airport bakery, accessible bunker rooms, military exhibits and level-6 patrol.
# Applied after all map and safety-mode edits; no changes to legacy branches.
_IV_BASE_JS=r"""
function ivBasePlot(shops,roadDist){
 const airport=shops.find(o=>o.type==='airport');
 if(!airport)return null;
 const land=cc49Layout().islands;
 let best=null,score=Infinity;
 for(let dx=-420;dx<=420;dx+=5)for(let dz=-420;dz<=420;dz+=5){
  const x=airport.x+dx,z=airport.z+dz,d=Math.hypot(dx,dz);
  if(d<48||d>420||d>=score||cc46StuntReserve(x,z,16))continue;
  if(Math.abs(x-(airport.x+7))<42&&Math.abs(z-(airport.z-2))<33)continue;
  if(x>155&&x<390||shops.some(o=>Math.abs(x-o.x)<(13+o.w)/2+7&&Math.abs(z-o.z)<(12+o.d)/2+8))continue;
  if(!land.some(i=>[-9,9].every(a=>[-9,10].every(b=>cc34Inside(i.poly,x+a,z+b)))))continue;
  const rd=roadDist(x,z),front=roadDist(x,z+7.4);
  if(rd<12||rd>29||front<2.8||front>19)continue;
  best={x,z,w:13,d:12,type:'bakery',name:'AIRPORT BAECKEREI'};score=d;
 }
 return best;
}
function ivBaseVehicle(b,kind,x,z,scale=1){
 const olive=[.31,.37,.27],dark=[.12,.15,.13],glass=[.23,.38,.43],metal=[.48,.53,.49];
 const box=(X,Y,Z,w,h,d,c)=>b.box(x+X*scale,Y*scale,z+Z*scale,w*scale,h*scale,d*scale,c);
 const ell=(X,Y,Z,w,h,d,c)=>b.ell(x+X*scale,Y*scale,z+Z*scale,w*scale,h*scale,d*scale,c,12,8);
 if(kind==='tank'){
  box(0,.35,0,3.8,1.15,5.7,olive);box(0,1.5,-.35,2.4,.85,2.8,olive);
  box(0,1.83,2.05,.26,.26,3.2,metal);
  for(const k of [-1,1]){box(k*1.72,.1,0,.78,.85,5.95,dark);for(let n=0;n<6;n++)ell(k*1.99,.53,-2.3+n*.92,.17,.42,.42,metal);}
 }else if(kind==='heli'){
  ell(0,1.25,0,1.05,.95,2.15,olive);ell(0,1.45,1.26,.88,.62,.86,glass);box(0,1.05,-2.8,.34,.38,3.5,olive);box(0,1.35,-4.25,.17,.95,.6,olive);
  box(0,2.13,0,.21,.53,.21,metal);box(0,2.64,0,8.5,.09,.19,dark);box(0,2.66,0,.19,.09,7,dark);
  for(const k of [-1,1]){box(k*.92,.13,0,.15,.13,3.3,metal);box(k*.92,.2,-.8,.14,.95,.14,metal);box(k*.92,.2,.8,.14,.95,.14,metal);}
 }else{
  ell(0,1.08,0,.79,.60,4.1,olive);ell(0,1.6,1.25,.57,.45,1.2,glass);
  for(const k of [-1,1]){
   b.tri([x,1.12*scale,z+1.4*scale],[x+k*3.5*scale,1.10*scale,z-1.6*scale],[x,1.10*scale,z-2.1*scale],olive);
   box(k*.5,.35,-1.1,.22,.52,.52,dark);
  }
  box(0,1.28,-2.95,.16,1.4,1.1,olive);box(0,.23,2.4,.19,.62,.54,dark);
 }
}
function ivBaseRoom(kind,bakery){
 const w=kind==='runway'?14:kind==='hangar'?13:5.8;
 const d=kind==='runway'?42:kind==='hangar'?14:12;
 const h=kind==='runway'?8:kind==='hangar'?6:3.7;
 const b=new Mesh(),obs=[],wall=[.39,.43,.43],floor=[.23,.27,.28],light=[.76,.94,.87],stripe=[.90,.69,.24];
 b.floor(-w,-d,w,d,0,floor,1);
 b.box(-w,0,0,.28,h,d*2,wall);b.box(w,0,0,.28,h,d*2,wall);
 b.box(0,0,-d,w*2,h,.28,wall);b.box(0,0,d,w*2,h,.28,wall);
 if(kind==='runway'){b.box(0,h,-12,w*2,.18,60,[.24,.28,.29]);}else b.box(0,h,0,w*2,.18,d*2,[.24,.28,.29]);
 for(let z=-d+2;z<d;z+=4){
  b.box(0,h-.19,z,w*1.4,.09,.18,light,5);
  for(const k of [-1,1]){b.box(k*(w-.24),.03,z,.22,h-.2,.28,[.26,.30,.31]);b.box(k*(w-.25),.06,z,.11,.08,1.4,stripe);}
 }
 const doors=[{x:0,z:-d+1.5,to:kind==='tunnel'?'bakery':kind==='hangar'?'tunnel':'hangar',label:'ZURUECK'}];
 if(kind!=='runway')doors.push({x:0,z:d-1.5,to:kind==='tunnel'?'hangar':'runway',label:kind==='tunnel'?'HANGAR':'STARTBAHN'});
 if(kind==='runway'){
  b.floor(-5,-d+3,5,d-3,.025,[.12,.15,.16],1);
  for(let z=-d+5;z<d-3;z+=5)b.box(0,.038,z,.13,.025,2.9,[.91,.92,.87]);
  for(let z=-d+4;z<d-2;z+=3)for(const k of [-1,1])b.box(k*5.25,.03,z,.18,.09,.18,light,5);
  b.box(0,.03,d-.5,10,.12,.25,stripe);
  doors.push({x:0,z:d-1.5,to:'surface',label:'AUSGANG FLUGHAFEN'});
  ivBaseVehicle(b,'jet',9,14,1);obs.push({x:9,z:14,w:7.3,d:8.5,h:2.8});
 }else if(kind==='hangar'){
  for(const [k,x,z,ww,dd] of [['tank',-8,-2,4.4,6.3],['heli',8,-1,8.7,8.0],['jet',-8,8,7.3,8.5]]){
   b.floor(x-4.6,z-4.8,x+4.6,z+4.8,.025,[.33,.36,.33],1);
   ivBaseVehicle(b,k,x,z,1);obs.push({x,z,w:ww,d:dd,h:2.8});
  }
  b.box(9,0,9,4,1.1,3,[.22,.30,.31]);obs.push({x:9,z:9,w:4,d:3,h:1.1});
 }else{
  for(const k of [-1,1])for(let z=-7;z<=7;z+=5){
   b.box(k*4.8,0,z,1.0,2,1.4,[.27,.32,.32]);obs.push({x:k*4.8,z,w:1,d:1.4,h:2});
  }
 }
 for(const p of doors){b.box(p.x,.02,p.z,2.5,.04,1.2,[.23,.65,.43],5);b.box(0,.08,p.z+(p.z<0?-.75:.75),2.6,2.7,.15,[.25,.39,.39]);}
 return {type:'explore',id:'iv-base-'+kind,ivBase:kind,name:kind==='tunnel'?'MILITAERBUNKER - TUNNEL':kind==='hangar'?'MILITAERBASIS - HANGAR':'UNTERIRDISCHE STARTBAHN',door:bakery.door,room:{m:b.upload(),obs},w,d,portals:doors,bakery};
}
function ivBaseOpen(kind,bakery,from){
 worldLeave();protectDoorTransition();resetInput();
 if(kind==='bakery'){enter(bakery);const spots=[{x:0,z:3.1},{x:0,z:1.5},{x:0,z:-2},{x:0,z:-5.4}];const safe=spots.find(q=>!roomAt.room.obs.some(o=>boxHit(q.x,q.z,.65,o)))||spots[3];Object.assign(player,safe,{a:PI});yaw=PI;friendTransition();notice('Baeckerei');return;}
 if(kind==='surface'){roomAt=bakery;exit();const a=shops.find(o=>o.type==='airport');if(a&&clearWalk(a.door.x,a.door.z)){Object.assign(player,{x:a.door.x,z:a.door.z,a:a.door.a||0});yaw=player.a;}notice('Flughafen - Ausgang');return;}
 const rooms=bakery.ivRooms||(bakery.ivRooms={});
 roomAt=rooms[kind]||(rooms[kind]=ivBaseRoom(kind,bakery));
 player.x=0;player.z=from==='runway'||from==='hangar'&&kind==='tunnel'?roomAt.d-3:-roomAt.d+3;
 player.a=player.z>0?PI:0;yaw=player.a;pitch=.12;jump=jv=0;aim=false;friendTransition();notice(roomAt.name);
}
function ivBaseAction(){
 if(!roomAt||car)return false;
 if(roomAt.type==='bakery'){
  if(D(player,{x:0,z:5.4})<2.2){ivBaseOpen('tunnel',roomAt,'bakery');return true;}
  return false;
 }
 if(!roomAt.ivBase)return false;
 const craft=ivMilitaryNear();if(craft){ivMilitaryStart(craft);return true;}
 const p=roomAt.portals.find(q=>D(q,player)<2.7);
 if(p){ivBaseOpen(p.to,roomAt.bakery,roomAt.ivBase);return true;}
 notice('Folge den gruenen Bodenmarkierungen zum naechsten Abschnitt');return true;
}
function ivBaseHint(){
 if(!active()||!roomAt)return;
 if(roomAt.type==='bakery'&&D(player,{x:0,z:5.4})<2.2){$('act').textContent='HINTERTUER';$('prompt').textContent='E - Geheimer Eingang';$('prompt').style.display='block';}
 else if(roomAt.ivBase){const craft=ivMilitaryNear(),p=roomAt.portals.find(q=>D(q,player)<2.7);$('act').textContent=craft?'EINSTEIGEN':p?p.label:'AKTION';$('prompt').textContent=craft?'E - '+(craft==='jet'?'KAMPFJET':'HELIKOPTER')+' PILOTIEREN':p?'E - '+p.label:roomAt.name;$('prompt').style.display='block';}
}

var ivMilitaryModels;
function ivMilitaryNear(){
 if(!roomAt?.ivBase||car)return null;
 const near=(x,z,w,d)=>Math.hypot(Math.max(0,Math.abs(player.x-x)-w/2),Math.max(0,Math.abs(player.z-z)-d/2))<2.1;
 if(roomAt.ivBase==='runway'&&near(9,14,7.3,8.5))return 'jet';
 if(roomAt.ivBase==='hangar'){
  if(near(8,-1,8.7,8))return 'heli';
  if(near(-8,8,7.3,8.5))return 'jet';
 }
 return null;
}
function ivMilitaryMesh(){
 if(ivMilitaryModels)return ivMilitaryModels;
 const jet=new Mesh(),heli=new Mesh(),hatch=new Mesh();
 ivBaseVehicle(jet,'jet',0,0);ivBaseVehicle(heli,'heli',0,0);
 hatch.box(0,0,0,14,.32,24,[.31,.35,.36]);
 for(let z=-10;z<=10;z+=2)hatch.box(0,.32,z,13.8,.08,.13,[.51,.56,.54]);
 return ivMilitaryModels={jet:jet.upload(),heli:heli.upload(),hatch:hatch.upload()};
}
function ivMilitaryStart(kind){
 if(!roomAt?.ivBase||flight||!active())return;
 const bakery=roomAt.bakery;
 const rooms=bakery.ivRooms||(bakery.ivRooms={});
 const runway=rooms.runway||(rooms.runway=ivBaseRoom('runway',bakery));
 worldLeave();resetInput();closeWheel();unlock();roomAt=runway;
 flight={ivMilitary:true,kind,mode:'pilot',phase:'underground',x:0,z:kind==='heli'?29:-32,h:0,v:0,a:0,pitch:0,bank:0,throttle:0,gear:true,airborne:false,vertical:0,t:0,hatch:0,runway,bakery,origin:regionIndex,d:{name:'San Velora'},destIndex:regionIndex,arrival:airfield.z};
 airStage=0;airView=0;beginFlight();
}
function ivMilitaryCamera(f){
 const a=f.a,dx=Math.sin(a),dz=Math.cos(a);
 if(airView===1)return {e:[f.x+dx*1.1,f.h+1.85,f.z+dz*1.1],t:[f.x+dx*80,f.h+1.85+Math.sin(f.pitch)*60,f.z+dz*80],fov:67,off:0};
 return {e:[f.x-dx*8,f.h+4.0,f.z-dz*8],t:[f.x+dx*5,f.h+1.2,f.z+dz*5],fov:65,off:0};
}
function ivMilitaryDraw(f){
 const m=ivMilitaryMesh();
 if(f.phase==='underground'){
  draw(f.runway.room.m);draw(m.hatch,-7-f.hatch*14,8,30);draw(m.hatch,7+f.hatch*14,8,30);
 }else{
  draw(ground);draw(airfield.m);
  if(Math.hypot(f.x-airportFront.x,f.z-airportFront.z)<520)drawAirportFront();
  for(const o of chunks)if(Math.hypot(o.x-f.x,o.z-f.z)<Math.min(700,300+f.h*1.5))draw(o.m);
 }
 if(airView===0)draw(m[f.kind],f.x,f.h,f.z,f.a,white,unit,-f.pitch,[0,0,0,0],[0,0,0,0],f.bank);
}
function ivMilitaryHUD(f){
 $('airread').innerHTML=(f.kind==='jet'?'KAMPFJET':'HELIKOPTER')+'<br>GESCHW '+Math.round(Math.abs(f.v)*3.6)+' km/h<br>HOEHE '+Math.round(f.h)+' m<br>SCHUB '+Math.round(f.throttle*100)+'%<br>HDG '+String(airHeading(f)).padStart(3,'0')+'°';
 $('flightstatus').textContent=f.phase==='underground'?'MILITAERBASIS · START':f.h>0?'FREIER FLUG · SAN VELORA':'ROLLEN / BODEN';
 $('airguide').textContent=f.phase==='underground'?(f.hatch<.99?'Startklappe oeffnet sich':f.kind==='jet'?'Schub + und Nase hoch halten':'Schub + zum senkrechten Start'):f.h>0?(f.kind==='jet'?'Zum Landen Richtung Flughafen, Schub senken, Fahrwerk ausfahren.':'Schub senken zum Landen; links/rechts steuern.'):'Bremse halten, um auszusteigen.';
}
function ivMilitaryEnd(ok,msg){
 const f=flight;if(!f?.ivMilitary)return;
 airHeld.clear();flight=null;airView=0;scene='play';$('airhud').style.display='none';$('airresult').style.display='none';
 if(!ok||f.phase==='underground'){
  roomAt=f.runway;Object.assign(player,{x:0,z:-34,a:0});yaw=0;pitch=.12;
 }else{
  roomAt=null;
  const options=[{x:f.x+5,z:f.z},{x:f.x-5,z:f.z},{x:f.x,z:f.z+5},{x:f.x,z:f.z-5},shops.find(s=>s.type==='airport')?.door,f.bakery.door];
  const q=options.find(q=>q&&clearWalk(q.x,q.z))||f.bakery.door;
  Object.assign(player,{x:q.x,z:q.z,a:f.a});yaw=f.a;pitch=.28;
 }
 protectDoorTransition();resetInput();friendTransition();showHUD();hud();notice(msg);
}
function ivMilitarySurface(f){
 f.phase='surface';roomAt=null;f.x=223;f.z=airfield.z-116;f.h=f.kind==='heli'?12:8;f.a=0;f.airborne=true;f.vertical=0;
 notice('Startklappe offen · Freier Flug');
}
function ivMilitaryTick(f,dt){
 clock+=dt;f.t+=dt;
 const held=k=>Number(airHeld.has(k)),steer=held('airleft')-held('airright'),tilt=held('pitchup')-held('pitchdown'),brake=held('airbrake');
 f.throttle=clamp(f.throttle+dt*.65*(held('throttleplus')-held('throttleminus')),0,1);
 f.pitch=approach(f.pitch,tilt*.23,dt*.65);f.bank=approach(f.bank,-steer*.42,dt);
 if(f.phase==='underground'){
  if(f.throttle>.08||f.hatch>0)f.hatch=Math.min(1,f.hatch+dt*.75);
  if(f.kind==='heli'){
   if(f.hatch>=1)f.h+=dt*Math.max(0,(f.throttle-.28)*9);
   if(f.h>=6.5){ivMilitarySurface(f);return;}
  }else{
   f.v=approach(f.v,brake?0:f.throttle*46,dt*(brake?22:14));
   f.z+=f.v*dt;
   if(f.z>=28&&f.hatch>=.99&&f.v>=20&&f.pitch>.045){ivMilitarySurface(f);return;}
   if(f.z>34){ivMilitaryEnd(false,'Start abgebrochen · Nase frueher anheben');return;}
  }
  ivMilitaryHUD(f);return;
 }
 f.a+=steer*dt*(f.kind==='heli'?.85:.52);
 if(f.kind==='heli'){
  f.v=approach(f.v,held('pitchdown')*35-held('pitchup')*16,dt*13);
  f.vertical=approach(f.vertical,(f.throttle-.42)*19,dt*12);
 }else{
  const ground=f.h<=.001;
  f.v=approach(f.v,ground?(brake?0:f.throttle*64):17+f.throttle*85,dt*(ground&&brake?22:10));
  if(!ground||f.v>=23&&f.pitch>.045){f.vertical=approach(f.vertical,f.v*Math.sin(f.pitch)*1.25-Math.max(0,24-f.v)*.7,dt*13);}
  else f.vertical=0;
 }
 f.x+=Math.sin(f.a)*f.v*dt;f.z+=Math.cos(f.a)*f.v*dt;
 const oldH=f.h;f.h=clamp(f.h+f.vertical*dt,0,450);
 const runway=Math.abs(f.x-223)<13&&Math.abs(f.z-airfield.z)<140;
 if(f.h===0){
  if(oldH>0){
   const safe=f.kind==='heli'?(Math.abs(f.vertical)<9&&Math.abs(f.v)<12&&clearWalk(f.x,f.z)):(runway&&f.gear&&Math.abs(f.vertical)<10&&f.v<58);
   if(!safe){ivMilitaryEnd(false,'Landung fehlgeschlagen · zurueck zur Basis');return;}
  }
  if(f.kind==='heli'&&Math.abs(f.v)<1.5&&f.throttle<.4){ivMilitaryEnd(true,'Sicher gelandet');return;}
  if(f.kind==='jet'&&(!runway||f.v<1.5&&brake)){ivMilitaryEnd(runway,runway?'Sicher gelandet':'Piste verlassen');return;}
 }
 if(Math.abs(f.x)>6500||Math.abs(f.z)>4500){ivMilitaryEnd(false,'Flugbereich verlassen');return;}
 ivMilitaryHUD(f);
}

let ivBasePatrolModels=null;
function ivBasePatrol(){
 if(wanted!==6||roomAt)return;
 if(!ivBasePatrolModels){const a=new Mesh(),b=new Mesh();ivBaseVehicle(a,'jet',0,0);ivBaseVehicle(b,'tank',0,0);ivBasePatrolModels=[a.upload(),b.upload()];}
 const p=actor(),a=clock*.15;
 draw(ivBasePatrolModels[0],p.x+65*Math.sin(a),53,p.z+65*Math.cos(a),a+PI/2);
 // Armoured escort uses the existing pursuit guards, on valid road positions.
 for(const g of guards.slice(0,2))if(g.hp>0&&D(g,p)<70){
  const n=nearestNode(g);
  if(n&&D(n,g)<12&&!blocks.some(o=>boxHit(n.x,n.z,3,o)))draw(ivBasePatrolModels[1],n.x,0,n.z,g.a);
 }
}
"""
def _iv_military(source, peaceful=False):
    original=source
    def edit(a,b):
        nonlocal source
        key=a.encode()
        if source.count(key)!=1: raise ValueError('military anchor '+a[:70])
        source=source.replace(key,b.encode(),1)
    try:
        # Place the bakery before city meshes and door-clearance zones are generated.
        edit('const forecourt=(()=>{', "if(region===0){const bakery=ivBasePlot(shops,roadDist);if(bakery)shops.push(bakery);}\nconst forecourt=(()=>{")
        # Hoisted declarations must be visible to makeRegion(0); initialize the
        # patrol cache separately, before the first rendered frame.
        edit('function makeRegion(region){',_IV_BASE_JS.replace('let ivBasePatrolModels=null;','var ivBasePatrolModels;')+'\nfunction makeRegion(region){')
        edit("if(s.type==='market'){for(let x of [-4,4])", """if(s.type==='bakery'){
 b.floor(-7.8,-6.8,7.8,6.8,.02,[.65,.53,.38],1);
 for(const x of [-5,5]){prop(x,2,2.0,4.5,1.05,[.55,.37,.21]);for(let z=.4;z<4;z+=.55)b.ell(x,1.17,z,.32,.12,.25,[.76,.51,.23],9,5);}
 b.box(0,.05,6.65,1.85,2.6,.18,[.31,.24,.17]);b.box(.65,1.12,6.52,.12,.13,.1,[.74,.65,.43]);
 return {m:b.upload(),obs};
 }if(s.type==='market'){for(let x of [-4,4])""")
        edit('function action(){if(!active())return;', 'function action(){if(!active())return;if(ivBaseAction())return;')
        edit('function worldEnter(s){','function worldEnter(s){if(s.ivBase||s.type===\'bakery\'){worldSit=null;return;}')
        edit('function clearWalk(x,z){','function clearWalk(x,z){if(roomAt?.ivBase)return Math.abs(x)<roomAt.w-.35&&Math.abs(z)<roomAt.d-.35&&!roomAt.room.obs.some(o=>boxHit(x,z,.35,o));')
        edit('function ivAutoDoor(p,dx,dz){','function ivAutoDoor(p,dx,dz){if(roomAt?.ivBase)return false;')
        edit("Math.abs(x)>7.8||Math.abs(z)>6.8||roomAt.room.obs", "Math.abs(x)>(roomAt.ivBase?roomAt.w-.1:7.8)||Math.abs(z)>(roomAt.ivBase?roomAt.d-.1:6.8)||roomAt.room.obs")
        # Add hints after the existing prompt logic, keeping other room actions.
        edit("if(performance.now()>toastUntil)$('toast').textContent='';","ivBaseHint();if(performance.now()>toastUntil)$('toast').textContent='';")
        if not peaceful:
            edit("drawPoliceAir();","drawPoliceAir();ivBasePatrol();")
        edit('function aviationCamera(){','function aviationCamera(){if(flight?.ivMilitary)return ivMilitaryCamera(flight);')
        edit('function drawAviation(){','function drawAviation(){if(flight?.ivMilitary){ivMilitaryDraw(flight);return;}')
        edit('function airHUD(){','function airHUD(){if(flight?.ivMilitary){ivMilitaryHUD(flight);return;}')
        edit('function airFinish(ok,reason){','function airFinish(ok,reason){if(flight?.ivMilitary){ivMilitaryEnd(false,reason);return;}')
        edit('function tickAviation(dt){','function tickAviation(dt){if(flight?.ivMilitary){ivMilitaryTick(flight,dt);return;}')
        print('IV military installed ('+('peace' if peaceful else 'main')+')',flush=True)
        return source
    except ValueError as exc:
        # A future incompatible shell must not make the game unbootable.
        print('IV military skipped:',exc,flush=True)
        return original
HTML=_iv_military(HTML)
PEACEFUL_HTML=_iv_military(PEACEFUL_HTML,True)
# Wurst City: explicit shared room identity and stable shopkeeper object.
for _wc_old,_wc_new in [(b"const mpRoom=()=>roomAt?",b"const mpRoom=()=>roomAt?.ivBase?'explore:iv-base-'+roomAt.ivBase:roomAt?"),(b"human({...staffState(roomAt),x:0,z:5.8,a:PI},0,3,",b"human(Object.assign(staffState(roomAt),{x:0,z:5.8,a:PI}),0,3,")]:
    HTML=HTML.replace(_wc_old,_wc_new,1)






# Functions in the main classic script share its global lexical environment with
# same-origin ES modules. Leave every state variable and event listener in place.
_IV_SLOTS = {
    'drawMap':'function openMap(', 'hud':"$('start').onclick=", 'render':'function cc49Remaining(',
    'worldHUD':'function worldClose(', 'updateRoute':'function cc36Bounds(',
    'tickSound':'function updateSoundUI(', 'ccIVMusicChoice':'const ccIVMusic=',
    'ccIVMusicUpdate':"document.addEventListener('visibilitychange'",
    'tickRace':'function finishRace(', 'tickAnimals':'function drawAnimals(',
    'tickCustomers':'function worldDrawCustomers(', 'drawCarDamage':'// Airport forecourt',
    'tickFX':'function drawFX(', 'tickNPC':'function impactFX(', 'physics':'// Render and interface',
    'ivWantedLevel':'function ivWantedHUD(', 'ivWantedHUD':'function applyIncidentReport(',
    'ivStations':'// Estimate server time', 'ivDeparture':'function ivClosestStation(',
    'ivClosestStation':'function ivMetroMap(', 'ivMetroMap':'function ivStreetMetro(', 'ivPaintMetro':'const ivBoard=',
    'ivRideLabel':'function ivCanRide(', 'ivCanRide':'function ivPlatform(', 'ivMetroFrame':'function ivMetroTick(', 'ivMetroTick':'const ivBaseFeatures=',
    'ccChatReceive':'function ccChatRefresh(', 'ccChatRefresh':'function ccChatShow(',
    'ccChatShow':'function ccChatSetup(', 'ccIVMiniProject':'function ccIVMiniBuildings(',
    'ccIVMiniBuildings':'function ccIVMiniBuilding(', 'ccIVMiniBuilding':'function ccIVMiniInfo(',
    'ccIVMiniInfo':'function drawMap(', 'ivLensStep':'function rainOverlay(',
    'ivFinishExposure':'function ivFinishFrame(', 'ivFinishFrame':'function render('
}

_IV_LIVE_NEUTRAL={}
def _iv_pack_live(data,mode):
    source=data.decode()
    parts=[]
    # Only explicit, independently replaceable top-level declarations. If a
    # boundary changes, leave that section in the non-replaceable shell.
    for name,end in _IV_SLOTS.items():
        anchor='\nfunction '+name+'('
        if source.count(anchor)!=1: continue
        start=source.index(anchor)+1
        stop=source.find('\n'+end,start)
        if stop<0: continue
        body=source[start:stop].rstrip()
        if not body.endswith('}') or '\nfunction ' in body or '\n</script' in body: continue
        parts.append((start,start+len(body),name,body))
    shell=source
    for start,stop,name,body in sorted(parts,reverse=True):
        # Keep references captured by the game's HUD and rendering decorators.
        stub=('function '+name+'(){const f=ivLiveFns?.'+name+';'
              'if(!f)return ivBase_'+name+'.apply(this,arguments);'
              'try{return f.apply(this,arguments)}catch(err){ivRevertLive();return ivBase_'+name+'.apply(this,arguments)}}')
        source=source[:start]+stub+'\nfunction ivBase_'+body[len('function '):]+source[stop:]
        shell=shell[:start]+'/* live '+name+' */'+shell[stop:]
    css=source.split('<style>',1)[1].split('</style>',1)[0]
    shell=shell.replace('<style>'+css+'</style>','<style></style>',1).replace(_IV_FEATURES,'__features__',1)
    signature=hashlib.sha256(shell.encode()+b'\0crown-city:sv:pedcontact-v1').hexdigest()[:24]
    names=[p[2] for p in parts]
    _IV_LIVE_NEUTRAL[mode]={'signature':signature,'css':css,'bodies':['function ivBase_'+body[len('function '):] for _,_,name,body in parts]}
    logic=',\n'.join(name+':'+body for _,_,name,body in parts)
    module=('export const api=2, shell='+json.dumps(signature)+', mode='+json.dumps(mode)+
            ', rev='+json.dumps(_IV_REV)+', css='+json.dumps(css)+', logic={\n'+logic+
            '\n};\nexport default '+_IV_FEATURES+';')
    source=source.replace('__IV_SHELL__',signature).replace('__IV_MODE__',mode).replace('__IV_NAMES__',json.dumps(names))
    return source.replace('__IV_BUILD__',_IV_REV).encode(),module.encode()

# IV app: durable local checkpoint and IndexedDB recovery.
_CAVENTRA_SAVE_JS=r"""
<script>
(()=>{
'use strict';
if(location.pathname!=='/'&&location.pathname!=='/index.html')return;
if(new URLSearchParams(location.search).get('dot')==='1')return;
if(typeof releasePack!=='function'||typeof releaseValid!=='function')return;
 if(typeof releaseClassicSaveWorld==='function'&&!releaseClassicSaveWorld())return;
const key='coast-city-save-v1',mirror=key+'-backup',app=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true||new URLSearchParams(location.search).get('app')==='1';
let dbPromise,lastSavedAt=0,lastCash,writing=false;
function valid(d){try{return releaseValid(d)&&Number.isFinite(d.stamp)}catch(_){return false}}
function newest(...list){return list.filter(valid).sort((a,b)=>b.stamp-a.stamp)[0]||null}
function read(k){try{return JSON.parse(localStorage.getItem(k)||'null')}catch(_){return null}}
function db(){
 if(!dbPromise)dbPromise=new Promise((resolve,reject)=>{
  const req=indexedDB.open('caventra-player-checkpoints',1);
  req.onupgradeneeded=()=>req.result.createObjectStore('saves');
  req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);req.onblocked=()=>reject(Error('Storage blocked'));
 }).catch(e=>{dbPromise=null;throw e});
 return dbPromise;
}
async function dbRead(){const d=await db();return new Promise((ok,no)=>{const r=d.transaction('saves','readonly').objectStore('saves').get(key);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function dbWrite(value){const d=await db();return new Promise((ok,no)=>{const tx=d.transaction('saves','readwrite'),st=tx.objectStore('saves'),r=st.get(key);r.onsuccess=()=>{if(!valid(r.result)||r.result.stamp<=value.stamp)st.put(value,key)};tx.oncomplete=()=>ok(true);tx.onabort=tx.onerror=()=>no(tx.error)})}
function store(d){
 let ok=false;const raw=JSON.stringify(d);
 try{localStorage.setItem(key,raw);ok=true}catch(_){}
 try{localStorage.setItem(mirror,raw);ok=true}catch(_){}
 return ok;
}
function menu(){
 if(scene!=='menu')return;
 releaseMenu();
 if(app&&valid(releaseSaved)&&$('start'))$('start').textContent='SPIEL FORTSETZEN';
}
const initial=newest(releaseSaved,read(key),read(mirror));
if(initial){releaseSaved=initial;store(initial);menu()}
dbRead().then(d=>{
 if(releaseStarted||scene!=='menu')return;
 const recovered=newest(releaseSaved,d);
 if(recovered){releaseSaved=recovered;store(recovered);menu();dbWrite(recovered).catch(()=>{})}
}).catch(()=>{});
const prevStart=$('start').onclick;
$('start').onclick=function(...args){
 if(app&&scene==='menu'&&valid(releaseSaved)&&!releaseBusy){if(releaseRestore(releaseSaved))return;}
 return prevStart.apply(this,args);
};
if(app){
 const newStory=document.createElement('button');newStory.textContent='NEUE STORY';newStory.id='ccAppNewStory';
 const start=$('start');start.insertAdjacentElement('afterend',newStory);
 newStory.addEventListener('click',()=>{if(scene==='menu')releaseNew('story')});
 const oldMenu=releaseMenu;releaseMenu=function(...args){const result=oldMenu.apply(this,args);newStory.hidden=scene!=='menu'||!valid(releaseSaved);if(scene==='menu'&&valid(releaseSaved))start.textContent='SPIEL FORTSETZEN';return result};
 menu();
}
releaseSave=async function(manual=false){
 if(!releaseSafe()){if(manual)releaseStatusSet('Erst aktiven Auftrag / Interaktion beenden.');return false}
 if(releaseBusy||writing)return false;
 let d;try{d=releasePack();if(!valid(d))return false}catch(_){return false}
 const epoch=releaseEpoch;writing=true;releaseBusy=true;
 try{
  const local=store(d);const backup=dbWrite(d).catch(()=>false);
  if(!local&&!(await backup)){if(manual)releaseStatusSet('Speicher nicht verfuegbar.');return false}
  if(epoch!==releaseEpoch)return false;
  releaseSaved=d;releaseAutoAt=clock;lastSavedAt=Date.now();lastCash=d.cash;
  if(manual){releaseStatusSet('Spielstand gespeichert');releaseMenu()}
  return true;
 }finally{writing=false;releaseBusy=false}
};
function checkpoint(){if(releaseStarted&&releaseSafe()&&!releaseBusy)releaseSave(false).catch(()=>{})}
setInterval(()=>{if(document.hidden||!releaseStarted)return;if(Date.now()-lastSavedAt>=5000||cash!==lastCash)checkpoint()},2000);
document.addEventListener('visibilitychange',()=>{if(document.hidden)checkpoint()});
window.addEventListener('pagehide',checkpoint);
if(app&&navigator.storage?.persist){document.addEventListener('pointerdown',()=>navigator.storage.persist().catch(()=>{}),{once:true})}
})();
</script>
"""
HTML=HTML.replace(b'cash=Math.max(0,d.cash);',b'cash=d.cash;',1)
if b'</body>' not in HTML:raise RuntimeError('IV app checkpoint insertion point missing')
HTML=HTML.replace(b'</body>',_CAVENTRA_SAVE_JS.encode()+b'</body>',1)

_FAST_ONLINE_EARLY="<script>\n(()=>{let fast=null;\nwindow.ccPrepareOnline=function(name,nonce,clicked){\n if(fast&&!fast.finished)return fast;\n name=Array.from(String(name||'').normalize('NFC').replace(/[^\\p{L}\\p{N}_-]/gu,'')).slice(0,20).join('');\n if(!window.wcAccountSession?.token)throw Error('Bitte zuerst anmelden.');\n name=window.wcAccountSession.name;\n nonce=nonce||Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');\n const start=performance.now(),ctl=new AbortController();let result=null,adopted=false,closed=false;\n const leave=()=>{if(!adopted&&result?.token)navigator.sendBeacon('/api/leave',new Blob([JSON.stringify({token:result.token})],{type:'application/json'}))};\n const timer=setTimeout(()=>ctl.abort(),10000);\n const promise=fetch('/api/iv/accelerator/join',{method:'POST',headers:{'Content-Type':'application/json'},cache:'no-store',body:JSON.stringify({name,joinNonce:nonce,account_token:window.wcAccountSession.token}),signal:ctl.signal}).then(async r=>{const d=await r.json();if(!r.ok)return {error:d.error||'Serverfehler',status:r.status};if(typeof d.token!=='string'||!Number.isInteger(d.slot)||!Number.isInteger(d.leader))return {error:'Ungültige Serverantwort',status:502};result=d;if(closed)leave();return {data:d,ms:Math.round(performance.now()-start)}}).catch(()=>({network:true})).finally(()=>clearTimeout(timer));\n const obj={name,nonce,promise,start,clicked:clicked||Date.now(),finished:false,running:false,adopt(){adopted=true},cancel(){closed=true;leave();ctl.abort();this.finished=true}};\n fast=window.ccFastOnline=obj;\n window.addEventListener('pagehide',()=>{closed=true;leave();if(!adopted)ctl.abort()},{once:true});\n return obj;\n};\nif(new URLSearchParams(location.search).get('online')==='1'){try{const t=JSON.parse(sessionStorage.getItem('cc-fast-online-v1')||'null');sessionStorage.removeItem('cc-fast-online-v1');if(t&&typeof t.accountToken==='string'&&/^[a-f0-9]{32}$/.test(t.nonce)&&Math.abs(Date.now()-t.at)<45000){window.wcAccountSession={name:t.name,token:t.accountToken};window.ccPrepareOnline(t.name,t.nonce,t.at)}}catch(_){}}\n})();\n</script>".encode('utf-8')
_FAST_ONLINE_LATE="<script>\n(()=>{window.ccRunPreparedOnline=async function(){\nconst fast=window.ccFastOnline;if(!fast||fast.running||fast.finished)return;fast.running=true;\ntry{\n if(typeof onlineConnect!=='function'||typeof owAPI!=='function'||typeof cc12Name==='undefined'||!window.ccReady)throw Error('Spielcode nicht vollständig geladen.');\n cc12Name=fast.name;try{localStorage.setItem('cc12-player-name',fast.name)}catch(_){}\n const original=owAPI;let claimed=false,networkMs=null;\n owAPI=async function(action,data){if(action!=='join'||claimed)return original.apply(this,arguments);claimed=true;const pre=await fast.promise;if(pre.data&&performance.now()-fast.start<45000){networkMs=pre.ms;fast.adopt();return pre.data}if(pre.error)throw Object.assign(Error(pre.error),{status:pre.status});const t=performance.now();const d=await original.call(this,action,{...data,joinNonce:fast.nonce});networkMs=Math.round(performance.now()-t);return d};\n window.ccNativeOnlineStart=fast.start;\n try{await onlineConnect(true)}finally{owAPI=original}\n if(onlineSession){fast.adopt();console.info('Caventra accelerator: HTTP handshake',networkMs,'ms');}\n else{fast.cancel();window.ccNativeOnlineStart=null;const panel=document.getElementById('onlinePanel');if(panel)panel.style.display='flex';const input=panel?.querySelector('input');if(input)input.value=fast.name}\n }catch(e){fast.cancel();window.ccNativeOnlineStart=null;console.warn('Fast Online:',e);const panel=document.getElementById('onlinePanel');if(panel)panel.style.display='flex'}\n finally{fast.finished=true;}\n};\nif(window.ccFastOnline){if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>window.ccRunPreparedOnline(),{once:true});else setTimeout(()=>window.ccRunPreparedOnline(),0);}\n})();\n</script>".encode('utf-8')
if b'<style>' not in HTML or b'</body>' not in HTML:raise RuntimeError('Fast Online insertion point missing')
_NATIVE_ONLINE_TIMING="<script>\n(()=>{let timer=null;function check(){try{const start=window.ccNativeOnlineStart;if(!Number.isFinite(start))return;if(!onlineSession||scene!=='play'||document.hidden||!active())return;window.ccNativeOnlineStart=null;const ms=Math.round(performance.now()-start);window.ccLastOnlineReadyMs=ms;console.info('Caventra IV online ready',ms,'ms');if(typeof notice==='function')notice('Online bereit · '+(ms/1000).toFixed(2)+' s')}catch(e){console.warn('Online timing:',e)}}document.addEventListener('visibilitychange',check);timer=setInterval(check,200);})();\n</script>".encode('utf-8')
_WC_ACCOUNT_UI=b'<script>'+Path(__file__).with_name('wurst_account_ui.js').read_bytes()+b'</script>'
HTML=HTML.replace(b'<style>',_WC_ACCOUNT_UI+_FAST_ONLINE_EARLY+b'<style>',1).replace(b'</body>',_FAST_ONLINE_LATE+_NATIVE_ONLINE_TIMING+b'</body>',1)

# Instrument world construction separately from downloading and joining.
# Preserve the original synchronous world generation and its return value.
def _iv_boot_profile(source):
    a=b'let regionIndex=0,regionWorld=makeRegion(0);'
    b=b"let regionIndex=0,regionWorld=(function(){const t=performance.now();try{return makeRegion(0)}finally{window.ccWorldBuildMs=Math.round(performance.now()-t);console.info('Caventra world build',window.ccWorldBuildMs,'ms')}})();"
    if source.count(a)==1:source=source.replace(a,b,1)
    else:print('IV world profiling anchor missing',flush=True)
    return source
HTML=_iv_boot_profile(HTML)
PEACEFUL_HTML=_iv_boot_profile(PEACEFUL_HTML)

# IV: include status/UI in the native connection error boundary.
for _join_src_name in ('HTML','PEACEFUL_HTML'):
    _join_src=globals()[_join_src_name]
    _join_a="onlineUI();onlineStatus('Verbinde mit der gemeinsamen Welt …');try{let d=await owAPI".encode('utf-8')
    _join_b="try{onlineStatus('Verbinde mit der gemeinsamen Welt …');onlineUI();let d=await owAPI".encode('utf-8')
    if _join_src.count(_join_a)==1:globals()[_join_src_name]=_join_src.replace(_join_a,_join_b,1)


# Start lobby preflight immediately and reuse the fully initialized free world
# only for the first unsaved multiplayer start. Other modes keep normal init.
_IV_ONLINE_BACKGROUND="<script>\n(()=>{if(new URLSearchParams(location.search).get('dot')==='1'||location.pathname.startsWith('/dot'))return;\nconst started=performance.now();let current=null,last=0;\nwindow.ccOnlineBackground={started,phase:'connecting',ready:false};\nwindow.ccWarmOnline=function(force=false){\n if(current)return current;\n if(!force&&last&&performance.now()-last<20000)return Promise.resolve(window.ccOnlineBackground);\n const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),8000);\n current=fetch('/api/iv/accelerator',{cache:'no-store',signal:ctl.signal}).then(async r=>{\n  const d=await r.json();if(!r.ok||!d.ok)throw Error('Server nicht erreichbar');\n  const w=window.ccOnlineBackground;Object.assign(w,{phase:'prepared',ready:true,serverMs:Math.round(performance.now()-started),revision:d.revision,hasSpace:d.hasSpace});\n  last=performance.now();\n  // Warm the actual multiplayer update module in parallel, without executing it twice.\n  if(/^[a-f0-9]{20}$/.test(d.revision)&&!w.preloaded){w.preloaded=true;const link=document.createElement('link');link.rel='modulepreload';link.href='/iv-live/main-'+d.revision+'.mjs';document.head.append(link);}\n  return w;\n }).catch(()=>{Object.assign(window.ccOnlineBackground,{phase:'retry',ready:false});return window.ccOnlineBackground}).finally(()=>{clearTimeout(timer);current=null});\n return current;\n};\nwindow.ccWarmOnline();\ndocument.addEventListener('visibilitychange',()=>{if(!document.hidden)window.ccWarmOnline()});\n})();\n</script>".encode('utf-8')
# Insert before the actual account script, not the first <style> token
# (which can occur inside the account overlay's JavaScript string).
if HTML.count(_WC_ACCOUNT_UI)!=1: raise RuntimeError('WC background bootstrap anchor mismatch')
HTML=HTML.replace(_WC_ACCOUNT_UI,_IV_ONLINE_BACKGROUND+_WC_ACCOUNT_UI,1)
def _iv_reuse_boot_world(source):
    pairs=[["function init(isFree=false){","function init(isFree=false){window.ccInitialWorldReady=false;"],["init(true);render();ccChatSetup();","init(true);window.ccInitialWorldReady=true;render();ccChatSetup();"],["else{releaseStarted=true;releaseFreeButton();finishSleep();exit();releaseDaily();}","else{releaseStarted=true;if(window.ccInitialWorldReady&&regionIndex===0&&roomAt===home&&free){window.ccInitialWorldReady=false;sleep={t:8.5,guest:null,start:{...player},oldClock:-220};scene='sleep';}else{window.ccInitialWorldReady=false;releaseFreeButton();}finishSleep();exit();releaseDaily();}"]]
    if not all(source.count(a.encode())==1 for a,b in pairs):
        print('IV initial world reuse skipped: incompatible anchors',flush=True)
        return source
    for a,b in pairs:source=source.replace(a.encode(),b.encode(),1)
    return source
HTML=_iv_reuse_boot_world(HTML)

# IV: standing hit reactions for nonfatal NPC hits, retain collision-safe motion.
for _reaction_a,_reaction_b in [["function fallTilt(p){if(p.cc91Remote)return p.cc91Tilt||0;if(p.dead)","function fallTilt(p){if(p.cc91Remote)return p.cc91Tilt||0;if(p.motion?.ivStandingHit&&!p.dead)return (p.fallSign||1)*Math.min(.20,Math.max(0,p.stun||0)*.45);if(p.dead)"],["p.motion.hitMark=true;p.motion.vx=dir[0]*(lower?.7:1.5);","p.motion.hitMark=true;if(p.hp>0){p.stun=p.stunMax=.38;p.motion.ivStandingHit=true;p.motion.y=0;p.motion.vy=0;}p.motion.vx=dir[0]*(lower?.7:1.5);"]]:
    HTML=HTML.replace(_reaction_a.encode(),_reaction_b.encode(),1)

# Fictional equipment surface detail, peer aim pose, and short stylized hit marks.
for _visual_a,_visual_b in [["b.box(.265,.901,.055,.052,.025,len*.8,c);if(i>1)b.box(.265,.75,.03,.065,.10,.08,c);","b.box(.265,.901,.055,.052,.025,len*.8,c);b.box(.265,.924,.055-len*.26,.025,.022,.035,[.48,.49,.50]);b.box(.265,.924,.055+len*.31,.023,.022,.023,[.48,.49,.50]);for(const x of [.221,.309])b.box(x,.83,.055,.009,.038,len*.67,[.31,.33,.36]);if(i>1)b.box(.265,.75,.03,.065,.10,.08,c);"],["let armed=p===player?weapon:(guards.includes(p)?1:0);let aimingNow=(p===player&&armed&&aim)","let armed=p===player?weapon:(p.slot?p.weapon||0:guards.includes(p)?1:0);let aimingNow=(p===player&&armed&&aim)||(p.slot&&armed&&p.ivAiming)"],["m.hitMark&&!m.markPlaced&&m.age>.52&&m.y<.10&&p.stun>.35","m.hitMark&&!m.markPlaced&&m.age>.10&&m.y<.10&&(p.stun>.05||p.dead)"]]:
    HTML=HTML.replace(_visual_a.encode(),_visual_b.encode(),1)

# IV gameplay: repeatable city challenges and a six-stage arcade pursuit balance.
def _iv_gameplay(source):
    edits=[
        ("\n function pursuit(dt){", "\nfunction pursuit(dt){"),
        ("length<(wanted===6?4:Math.min(2,wanted))&&guards.filter", "length<Math.min(6,wanted)&&guards.filter"),
        ("dt*3.1,z=g.z+Math.cos(a)*dt*3.1", "dt*(3.4+wanted*.23),z=g.z+Math.cos(a)*dt*(3.4+wanted*.23)"),
        ("if(d<10){seen=true;g.wait-=dt;", "if(d<16)seen=true;if(d<10){g.wait-=dt;"),
        ("hp=Math.max(0,hp-5);damageFlash=.95;", "hp=Math.max(0,hp-(8+wanted*2));damageFlash=.95;"),
        ("g.wait=3;if(!hp){mpDown();break}", "g.wait=Math.max(1.65,3.2-wanted*.22);if(!hp){mpDown();break}"),
        ("wanted--;cool=8;if(!wanted)", "wanted--;cool=10+wanted*2;if(!wanted)"),
        ("lifeState.done.add(j.id);cash+=j.reward;", "if(!j.ivRepeat)lifeState.done.add(j.id);cash+=j.reward;"),
        ("if(lifeTab==='jobs'){if(lifeJob)add('Aktiven Job abbrechen',()=>{lifeCancelJob();lifeRefresh();});", """if(lifeTab==='jobs'){if(lifeJob)add('Aktiven Job abbrechen',()=>{lifeCancelJob();lifeRefresh();});
 if(!dot3D){
  const pos=roomAt?roomAt.door:actor();
  for(const [kind,title,bonus] of [[4,'Express-Challenge',1.25],[2,'Stadtrallye',1.20],[3,'Foto-Challenge',1.15]]){
   const pool=c.jobs.filter(j=>j.kind===kind&&j.points.length>1).sort((a,b)=>D(a.points[0],pos)-D(b.points[0],pos));
   const candidates=pool.slice(0,Math.min(5,pool.length));if(!candidates.length)continue;
   const source=candidates[Math.floor(Date.now()/300000)%candidates.length];
   const job={...source,ivRepeat:true,name:title+' · '+source.name,reward:Math.round(source.reward*bonus)};
   add(title+' · $'+job.reward+' · '+Math.round(D(job.points[0],pos))+' m · wiederholbar',()=>lifeStartJob(job));
  }
 }"""),
        ("add('Stadtführer','cc7book');", "add('Stadtführer','cc7book');if(!dot3D)add('Stadt-Challenges',null,()=>lifeOpen('jobs'));"),
    ]
    for a,b in edits:
        n=source.count(a.encode())
        if n==1:source=source.replace(a.encode(),b.encode(),1)
        else:print('IV gameplay anchor skipped:',a[:70],n,flush=True)
    return source

HTML=_iv_gameplay(HTML)
# Preserve state while applying compatible gameplay function updates.
_IV_SLOTS.update({
    'pursuit':'function physics(',
    'lifeInteract':'function lifeCapture(',
    'lifeTick':'function lifeHUD(',
    'lifeHUD':'let lifeOnlyOpen=',
    'lifeRefresh':"$('lifephone').onclick="
})

# Visual-only timestamp on the existing successful shot animation event.
_iv_shot_anchor=b"soundEvent('shot');ccShotPanic();"
if HTML.count(_iv_shot_anchor)==1:
    HTML=HTML.replace(_iv_shot_anchor,b"window.ivShotVisualAt=performance.now();soundEvent('shot');ccShotPanic();",1)
# IV over-the-shoulder presentation; same camera-relative input and aim projection.
_iv_old_aim=b"if(aim&&!car){let e=[p.x-Math.sin(yaw)*2.5-Math.cos(yaw)*.65,1.65+jump,p.z-Math.cos(yaw)*2.5+Math.sin(yaw)*.65];return {e,t:e.map((v,i)=>v+[Math.sin(yaw)*Math.cos(pitch),-Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch)][i]*20),fov:48,off:0}}"
_iv_right_aim=b"""if(aim&&!car){
 const sy=Math.sin(yaw),cy=Math.cos(yaw),cp=Math.cos(pitch);
 const shoulder=[p.x,1.43+jump,p.z];
 const offset=[-cy*.72-sy*1.90,.20,sy*.72-cy*1.90];
 let fraction=1;
 for(let i=1;i<=16;i++){
  const k=i/16,x=shoulder[0]+offset[0]*k,y=shoulder[1]+offset[1]*k,z=shoulder[2]+offset[2]*k;
  const blocked=roomAt?(Math.abs(x)>7.55||Math.abs(z)>6.55||roomAt.room.obs.some(o=>y<o.h+.10&&boxHit(x,z,.12,o))):blocks.some(o=>y<o.h+.10&&boxHit(x,z,.12,o));
  if(blocked){fraction=Math.max(.08,(i-1)/16);break;}
 }
 const e=shoulder.map((v,i)=>v+offset[i]*fraction);
 const f=[sy*cp,-Math.sin(pitch),cy*cp];
 return {e,t:e.map((v,i)=>v+f[i]*20),fov:46,off:0}
}"""
if HTML.count(_iv_old_aim)==1:
    HTML=HTML.replace(_iv_old_aim,_iv_right_aim,1)
else:
    print('IV shoulder camera: base anchor unavailable',flush=True)

# Wurst City: smooth aim transition in the base camera; both camera endpoints retain collision checks.
_wc_cam_start=b'function camera(){if(vehicleEntry'
_wc_cam_end=b'f=gameCameraFraction(f,rad);return {e:t.map((v,i)=>v+d[i]*f),t,fov:car?57+clamp(Math.abs(car.v||0)/30,0,1)*7:57,off:.24}}'
if HTML.count(_wc_cam_start)==1 and HTML.count(_wc_cam_end)==1 and HTML.count(_iv_right_aim)==1:
    HTML=HTML.replace(_wc_cam_start,b'let wcAimBlend=0,wcAimAt=0;function camera(){const now=performance.now(),dt=Math.max(0,Math.min(.06,(now-wcAimAt)/1000));wcAimAt=now;const target=scene==="play"&&!car&&!vehicleEntry&&aim?1:0;wcAimBlend=scene!=="play"||car||vehicleEntry?0:clamp(wcAimBlend+(target?1:-1)*dt/.38,0,1);let wcShoulder=null;if(vehicleEntry',1)
    _wc_blend_aim=_iv_right_aim.replace(b'if(aim&&!car){',b'if(wcAimBlend>0&&!car){',1).replace(b'return {e,t:e.map((v,i)=>v+f[i]*20),fov:46,off:0}',b'wcShoulder={e,t:e.map((v,i)=>v+f[i]*20),fov:46,off:0};if(wcAimBlend>=1)return wcShoulder',1)
    HTML=HTML.replace(_iv_right_aim,_wc_blend_aim,1)
    HTML=HTML.replace(_wc_cam_end,b'f=gameCameraFraction(f,rad);const normal={e:t.map((v,i)=>v+d[i]*f),t,fov:car?57+clamp(Math.abs(car.v||0)/30,0,1)*7:57,off:.24};if(!wcShoulder)return normal;const w=wcAimBlend*wcAimBlend*(3-2*wcAimBlend),e=normal.e.map((v,i)=>mix(v,wcShoulder.e[i],w)),a=norm(sub(normal.t,normal.e)),b=norm(sub(wcShoulder.t,wcShoulder.e)),dir=norm(a.map((v,i)=>mix(v,b[i],w)));return {e,t:e.map((v,i)=>v+dir[i]*20),fov:mix(normal.fov,wcShoulder.fov,w),off:mix(normal.off,0,w)}}',1)
else:
    print('Wurst smooth camera anchor unavailable',flush=True)

# IV nearby ambient pedestrian behavior, preserving existing route and collision logic.
_iv_old_step=b"function pedestrianStep(p,dt){let id=personProfile(p);if(id.restUntil>clock){p.phase=0;return true;}if(clock>id.stopAt){id.restUntil=clock+1.7+(id.id%5)*.5;id.stopAt=id.restUntil+13+id.id%23;p.phase=0;return true;}return false;}"
_iv_new_step=b"""function pedestrianStep(p,dt){
 let id=personProfile(p),near=!roomAt&&D(p,actor())<42;
 if(id.restUntil>clock){p.phase=0;return true;}
 if(clock>id.stopAt){
  id.restUntil=clock+(near?3.5:1.7)+(id.id%5)*.5;
  id.stopAt=id.restUntil+(near?8:18)+id.id%19;
  if(near&&!p.cc91Remote&&!p.stun&&!p.dead&&!p.motion&&!(p.gesture?.until>clock)&&!(p.chatUntil>clock)&&!(p.panicUntil>clock)){
   // Four stable personalities: phone enthusiast, social, observer, mixed.
   // Change activities only at existing scheduled rests, never while walking.
   const profile=id.id%4,cycle=id.novaRestCycle??(Math.floor(id.id/4)%4);
   const activity=['pplp','wlwp','lllp','plwl'][profile][cycle];
   id.novaRestCycle=(cycle+1)%4;
   if(activity==='p'){
    const duration=(id.restUntil-clock)*(profile===0?.85:.60);
    p.gesture={type:'phone',until:clock+duration};
   }else if(activity==='w'){
    const q=people.find(q=>q!==p&&!q.dead&&!q.stun&&!q.motion&&q.hp>0&&!(q.panicUntil>clock)&&!(q.chatUntil>clock)&&Number.isFinite(q.x)&&Number.isFinite(q.z)&&D(q,p)<3);
    if(q)p.gesture={type:'wave',until:Math.min(id.restUntil,clock+1.5),face:{x:q.x,z:q.z}};
   }
   // No explicit gesture means the original idle/look animation is retained.
  }
  p.phase=0;return true;
 }
 return false;
}"""
if HTML.count(_iv_old_step)==1:
    HTML=HTML.replace(_iv_old_step,_iv_new_step,1)
else:
    print('IV ambient pedestrian anchor skipped',flush=True)
# Add independent pedestrian functions to the supported live-update interface.
_IV_SLOTS.update({'pedestrianStep':'function pedestrianAvoid(', 'pedestrianMotion':'function personFace('})

# IV: consistent landing duration for the pose renderer and base character fallback.
HTML=HTML.replace(b'player.landingUntil=clock+.24;',b'player.landingUntil=clock+.32;',1)
HTML=HTML.replace(b"(p.landingUntil-clock)/.24",b"(p.landingUntil-clock)/.32",1)

# IV arcade distance limit; loaded world and normal obstruction checks still apply.
HTML=HTML.replace(b'let best=60,hit=null;',b'let best=20000,hit=null;',1)

# IV city life: visible cleanup targets and walk-over collection, using existing job rewards.
for _iv_city_old,_iv_city_new in [("function expTick(dt){if(!expJob)return;let j=expJob;if(clock>j.deadline||regionIndex!==j.region||wanted||j.type.id==='repair'&&car===j.disabled||j.type.id==='taxi'&&(car!==j.vehicle||(car.damage||0)-j.damage>25)){expEnd(false,'Auftrag gescheitert · Zeit, Fahrzeug oder Region');return;}if(j.type.id==='run'&&expCanAct())expAct();}","function expTick(dt){if(!expJob)return;let j=expJob;if(clock>j.deadline||regionIndex!==j.region||wanted||j.type.id==='repair'&&car===j.disabled||j.type.id==='taxi'&&(car!==j.vehicle||(car.damage||0)-j.damage>25)){expEnd(false,'Auftrag gescheitert · Zeit, Fahrzeug oder Region');return;}if(j.type.id==='run'&&expCanAct())expAct();else if(j.type.id==='clean'&&!car&&expCanAct()&&D(player,expGoal())<1.35){const step=j.step;if(expAct()&&expJob===j&&j.step!==step)notice('Stadtreinigung · '+j.step+'/'+j.pts.length+' gesammelt');}}"),("function expDraw(){let g=expGoal();if(!g||roomAt||D(actor(),g)>120)return;if(!expModels)expModels=expMesh();let j=expJob,id=j.type.id,m=expModels;draw(marker,g.x,0,g.z);if(id==='taxi'){if(j.step===0)human({x:g.x,z:g.z,a:0},0,2);else draw(m.flag,g.x,0,g.z);}else if(id==='clean')draw(m.litter,g.x,0,g.z);else if(id==='search')draw(j.step===3?m.bag:m.clue,g.x,0,g.z);else if(id==='repair'){draw(m.repair,g.x,0,g.z);human({x:g.x+.8,z:g.z,a:0},0,3);}else draw(m.flag,g.x,0,g.z);}","function expDraw(){let g=expGoal();if(!g||roomAt||D(actor(),g)>120)return;if(!expModels)expModels=expMesh();let j=expJob,id=j.type.id,m=expModels;draw(marker,g.x,0,g.z);if(id==='taxi'){if(j.step===0)human({x:g.x,z:g.z,a:0},0,2);else draw(m.flag,g.x,0,g.z);}else if(id==='clean'){for(let i=j.step;i<j.pts.length;i++){const p=j.pts[i];if(D(actor(),p)<65)draw(m.litter,p.x,0,p.z);}}else if(id==='search')draw(j.step===3?m.bag:m.clue,g.x,0,g.z);else if(id==='repair'){draw(m.repair,g.x,0,g.z);human({x:g.x+.8,z:g.z,a:0},0,3);}else draw(m.flag,g.x,0,g.z);}")]:
    _iv_city_a,_iv_city_b=_iv_city_old.encode(),_iv_city_new.encode()
    if HTML.count(_iv_city_a)==1: HTML=HTML.replace(_iv_city_a,_iv_city_b,1)
    else: print('IV city life anchor skipped',flush=True)
# Police V3: wanted-only dispatch, with a rotating 50-character roster.
# Keep the existing maximum of six active guards and normal collision/AI logic.
def _iv_restore_police(source):
    import re
    before=b'let p=actor();if(!wanted){guards=guards.filter(g=>g.dead);return}'
    after=r"""let p=actor();
   if(!wanted){guards=guards.filter(g=>g.dead);return;}
   if(race)return;
   if(ivPoliceNext>clock+2)ivPoliceNext=clock;""".encode()
    if source.count(before)!=1:
        print('Police V3: pursuit body anchor missing',flush=True)
        return source
    pattern=rb'if\(guards\.filter\(g=>g\.hp>0\)\.length<[^\n]+?if\(n\)guards\.push\(\{x:n\.x,z:n\.z,a:0,phase:0,wait:2,hp:GUARD_HP,maxHP:GUARD_HP,stun:0\}\)\}'
    matches=list(re.finditer(pattern,source))
    if len(matches)!=1:
        print('Police V3: dispatch anchor missing',flush=True)
        return source
    helper=r"""let ivPoliceNext=0,ivPoliceSerial=0;
function ivPoliceSpawn(p){
 if(!wanted||!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return false;
 const free=q=>D(q,p)>=34&&D(q,p)<=74&&clearWalk(q.x,q.z)&&guards.every(g=>g.hp<=0||D(g,q)>5);
 // Use existing road nodes where available; never appear ten metres in front
 // of a player. Keep only the next clear position in the normal world area.
 const candidates=nodes.filter(q=>free(q)).sort((a,b)=>D(a,p)-D(b,p));
 let q=candidates[0];
 if(!q){
  const base=Number.isFinite(p.a)?p.a:yaw;
  for(const radius of [40,52,64]){
   for(let i=0;i<16;i++){
    const a=base+i*Math.PI/8,point={x:p.x+Math.sin(a)*radius,z:p.z+Math.cos(a)*radius};
    if(free(point)){q=point;break;}
   }
   if(q)break;
  }
 }
 if(!q)return false;
 guards.push({x:q.x,z:q.z,a:angle(q,p),phase:0,wait:2,hp:GUARD_HP,maxHP:GUARD_HP,stun:0,wcPoliceIndex:ivPoliceSerial++%50});
 return true;
}
""".encode()
    source=source[:matches[0].start()]+b'if(guards.filter(g=>g.hp>0).length<Math.min(6,wanted)&&clock>=ivPoliceNext){ivPoliceNext=clock+.65;ivPoliceSpawn(p);}' +source[matches[0].end():]
    source=source.replace(before,after,1)
    source=source.replace(b'function pursuit(dt){',helper+b'function pursuit(dt){if(!wanted){guards=guards.filter(g=>g.dead);policeHeli=null;return;}',1)
    return source

HTML=_iv_restore_police(HTML)

# Wurst City branding is applied after inherited gameplay patches, before
# hashing, compression and engine splitting. Keep internal API names intact.
def _wurst_brand(source):
    source=_cc49re.sub(rb'\b(?:caventra[ \t]+(?:city|coast)(?:[ \t]+IV)?|coast[ \t]+city(?:[ \t]+oneworld)?(?:[ \t]+classic)?)\b',lambda m: b'WURST CITY' if m.group(0).isupper() else b'Wurst City',source,flags=_cc49re.I)
    return _cc49re.sub(rb'(?:caventra-coast-iv|caventra-city|coast-city)\.onrender\.com',b'wurst-city.onrender.com',source,flags=_cc49re.I)
HTML=_wurst_brand(HTML)
PEACEFUL_HTML=_wurst_brand(PEACEFUL_HTML)


# Wurst City: accessible procedurally furnished upper floors and code-gated local flight.
_WC_UPPER_FLOORS=r"""
(()=>{
'use strict';
// Deterministic upper floors; use the existing room renderer and room identity.
function wcHash(value){let h=2166136261;for(const c of String(value)){h=Math.imul(h^c.charCodeAt(0),16777619)}return h>>>0}
function wcBuildingKey(b,region){return [region,b.type,b.id??b.name??'house',Math.round((b.door?.x||0)*10),Math.round((b.door?.z||0)*10)].join(':')}
function wcFloorCount(b){const h=Number(b.h??b.height);return Math.max(2,Math.min(18,Number.isFinite(h)&&h>0?Math.round(h/3.5):3))}
function wcFloorPlan(key,n){
 const seed=wcHash(key),hash=wcHash(key+':'+n),kind=(seed+n-1)%4;
 const rand=i=>((Math.imul(hash^(i*2654435761),2246822519)>>>0)%10000)/10000;
 const accent=[.18+rand(1)*.39,.22+rand(2)*.35,.24+rand(3)*.35];
 const wall=[.76+rand(4)*.13,.73+rand(5)*.12,.69+rand(6)*.13];
 const wood=[.29+rand(7)*.21,.20+rand(8)*.16,.14+rand(9)*.13];
 const floor=[[.53,.47,.39],[.49,.53,.56],[.62,.57,.45],[.39,.44,.47]][kind];
 const props=[],detail=[];
 const prop=(x,z,w,d,h,c)=>props.push({x,z,w,d,h,c});
 const deco=(x,y,z,w,h,d,c,m=0)=>detail.push({x,y,z,w,h,d,c,m});
 // Clear central corridor and lift landing on every level, with distinct uses.
 const offset=(rand(10)-.5)*.55,side=hash&1?1:-1;
 if(kind===0){ // apartments
  for(const x of [-4.6,4.6]){prop(x,3.8,2.1,2.65,.42,wood);deco(x,.42,3.8,1.98,.20,2.5,accent);deco(x,.64,4.7,1.7,.16,.50,[.9,.88,.81]);prop(x,-.1,2.45,.95,.45,accent);deco(x,.45,.25,2.45,.6,.23,accent);prop(x+offset,1.65,1.2,.72,.48,wood)}
 }else if(kind===1){ // offices
  for(const x of [-4.5,4.5])for(const z of [-1.0,2.7]){prop(x+offset,z,2.1,1.05,.78,wood);deco(x,.78,z+.17,.86,.54,.10,[.10,.14,.17]);prop(x,z-1.08,.56,.52,.62,accent)}
  prop(side*6.4,5.1,1.45,.72,1.9,[.4,.42,.44]);
 }else if(kind===2){ // cafe / shared lounge
  prop(-5.4,4.65,3.1,1.15,1.05,wood);deco(-5.4,1.05,4.65,3.16,.10,1.20,[.8,.76,.69]);
  for(const x of [-4.0,4.0])for(const z of [-.9,2.3]){prop(x+offset,z,1.45,1.1,.78,wood);for(const d of [-1,1])prop(x+offset,z+d*1.04,.55,.50,.53,accent)}
 }else{ // studio / library
  for(const x of [-6.35,6.35]){prop(x,1.0,.90,5.4,2.25,wood);for(let j=0;j<5;j++)for(let k=0;k<5;k++)deco(x,.35+k*.38,-1.1+j*.9,.94,.25,.54,[.20+rand(j+k*5+21)*.55,.29,.34+rand(j+40)*.3]);}
  prop(-3.65,3.3,1.85,1.15,.76,wood);prop(3.65,-.55,1.85,1.15,.76,wood);
 }
 // Distinct wall-art palette and number of light strips per building and floor.
 for(const x of [-5,0,5]){deco(x,1.5,6.82,1.45,.84,.05,accent);deco(x,1.66,6.76,.95,.32,.035,[.79,.78,.70]);}
 for(let i=0;i<2+hash%3;i++)deco(-5+i*(10/(1+hash%3)),3.43,0,1.15,.06,.22,[.95,.93,.84],5);
 return {kind,accent,wall,wood,floor,props,detail,label:['Wohnungen','Büros','Aufenthaltsraum','Bibliothek / Studio'][kind]};
}
function wcMakeFloor(base,n){
 const key=wcBuildingKey(base,regionIndex),p=wcFloorPlan(key,n),b=new Mesh(),obs=[];
 b.floor(-8,-7,8,7,0,p.floor,1);
 for(const x of [-8,8])b.box(x,0,0,.24,3.8,14,p.wall);
 b.box(0,0,7,16,3.8,.24,p.wall);b.box(-4.6,0,-7,6.8,3.8,.24,p.wall);b.box(4.6,0,-7,6.8,3.8,.24,p.wall);
 b.box(0,3.65,0,16,.12,14,[.83,.82,.78]);
 for(const x of [-7.82,7.82])for(const z of [-3.6,.4,4.1]){b.box(x,1.2,z,.06,1.5,2.30,[.20,.36,.48],5);b.box(x,1.16,z,.10,.08,2.43,[.43,.44,.45]);}
 for(const o of p.props){b.box(o.x,0,o.z,o.w,o.h,o.d,o.c);obs.push({x:o.x,z:o.z,w:o.w,d:o.d,h:o.h});}
 for(const o of p.detail)b.box(o.x,o.y,o.z,o.w,o.h,o.d,o.c,o.m);
 // Lift vestibule at the same accessible doorway on each floor.
 b.box(-1.32,0,-6.78,.13,2.8,.18,[.31,.34,.37]);b.box(1.32,0,-6.78,.13,2.8,.18,[.31,.34,.37]);
 b.box(0,2.73,-6.78,2.77,.16,.18,[.31,.34,.37]);b.box(0,2.96,-6.75,.65,.25,.09,p.accent,5);
 b.floor(-1.22,-6.55,1.22,-4.55,.012,[.19,.47,.54],1);
 bound=null;return {...base,type:'explore',style:'office',landmark:null,lifeType:null,id:'wc-floor-'+wcHash(key).toString(36)+'-'+n,name:(base.name||'Gebäude')+' · '+n+'. OG · '+p.label,room:{m:b.upload(),obs},wcBase:base,wcLevel:n,wcLabel:p.label};
}
const floorPanel=document.createElement('div'),floorLabel=document.createElement('span');
floorPanel.style.cssText='position:fixed;left:50%;bottom:21%;transform:translateX(-50%);z-index:610;display:none;align-items:center;gap:6px;padding:7px;background:#102234e8;border:1px solid #91a8ba;border-radius:12px;color:#fff;font:600 13px system-ui;pointer-events:auto;';
function wcButton(parent,label,fn){const b=document.createElement('button');b.type='button';b.textContent=label;b.style.cssText='padding:9px 12px;border-radius:7px;touch-action:manipulation;white-space:nowrap;';b.onclick=fn;parent.append(b);return b}
const down=wcButton(floorPanel,'▼',()=>wcChangeFloor(-1));floorPanel.append(floorLabel);const up=wcButton(floorPanel,'▲',()=>wcChangeFloor(1));document.body.append(floorPanel);
function wcFloorAllowed(){return !!(roomAt&&roomAt.door&&roomAt.type!=='park'&&!roomAt.ivBase&&!car&&!outdoor&&!race&&!wanted&&!pending&&!mpDead&&!dot3D&&scene==='play'&&active()&&!(worldRoom()?.basket?.size)&&Math.abs(player.x)<2.05&&player.z< -3.2);}
function wcFreeFloor(q){if(q?.wcBase&&q.room?.m?.b){gl.deleteBuffer(q.room.m.b);bound=null;}}
function wcChangeFloor(delta,force=false){
 const current=roomAt;if(!current||(!force&&!wcFloorAllowed()))return false;
 const base=current.wcBase||current,level=current.wcLevel||0,n=level+delta;if(n<0||n>=wcFloorCount(base))return false;
 if(n===0){enter(base);}
 else{
  // Build before changing the current room, so a failed allocation leaves it intact.
  let next;try{next=wcMakeFloor(base,n)}catch(e){console.warn('Upper floor',e);notice('Etage derzeit nicht verfügbar');return false}
  if(!level)worldLeave();roomAt=next;wcFreeFloor(current);
  player.x=0;player.z=-5.4;player.a=yaw=0;pitch=.12;jump=jv=0;aim=false;resetInput();protectDoorTransition();friendTransition();
 }
 notice(n===0?'Erdgeschoss':roomAt.name);return true;
}
const oldExit=exit;exit=function(){if(roomAt?.wcLevel){return wcChangeFloor(-1,true)}return oldExit.apply(this,arguments)};
const oldEnter=enter;enter=function(){const old=roomAt;const result=oldEnter.apply(this,arguments);if(old?.wcBase&&old!==roomAt)wcFreeFloor(old);return result};

// Server-validated admin flight, local free-flight only (network height isn't synchronized).
let wcFlightAuthorized=false,wcFlight=null;
const flightPanel=document.createElement('div');
flightPanel.style.cssText='position:fixed;right:12px;bottom:30%;z-index:610;display:none;flex-direction:column;gap:5px;align-items:stretch;pointer-events:auto;';
const fly=wcButton(flightPanel,'Fliegen',()=>wcToggleFlight());
const rise=wcButton(flightPanel,'▲ Höher',()=>{if(wcFlight)wcFlight.target=Math.min(100,wcFlight.target+12)});
const lower=wcButton(flightPanel,'▼ Tiefer',()=>{if(wcFlight)wcFlight.target=Math.max(8,wcFlight.target-12)});
document.body.append(flightPanel);
window.wcAdminFlyUnlock=()=>{wcFlightAuthorized=true;notice('Admin-Flugmodus freigeschaltet · Freies Spiel');};
function wcCanFly(){return wcFlightAuthorized&&!onlineSession&&!car&&!roomAt&&!outdoor&&!race&&!wanted&&!mpDead&&!dot3D&&scene==='play'&&!(typeof ivTrip!=='undefined'&&ivTrip);}
function wcSafeLand(x,z){return clearWalk(x,z)&&(typeof cc93Land!=='function'||cc93Land(x,z))}
function wcToggleFlight(){
 if(!wcCanFly()){notice(onlineSession?'Fliegen ist vorerst nur offline möglich':'Zum Fliegen zu Fuß nach draußen gehen');return}
 if(!wcFlight){if(!wcSafeLand(player.x,player.z))return;wcFlight={height:Math.max(0,jump),target:24,safe:{x:player.x,z:player.z}};aim=false;resetInput();notice('Flugmodus · Stick oder WASD');}
 else if(wcSafeLand(player.x,player.z)){wcFlight.target=0;notice('Landung');}else notice('Zum Landen über eine freie Fläche fliegen');
}
const oldWalk=gameWalk;gameWalk=function(p,dx,dz,dt,desired){
 if(p!==player||!wcFlight)return oldWalk.apply(this,arguments);
 const f=wcFlight,speed=f.target===0?0:Math.min(16,desired*2.35);
 if(!Number.isFinite(dx)||!Number.isFinite(dz))return;
 const x=p.x+dx*speed*dt,z=p.z+dz*speed*dt;
 if(Math.abs(x)<5100&&Math.abs(z)<2600){
  const nearby=typeof cc36Nearby==='function'?cc36Nearby(blocks,x,z,2):blocks;
  const blocked=nearby.some(o=>f.height<(Number(o.h)||35)+2&&boxHit(x,z,.65,o));
  if(!blocked&&(f.height>5||wcSafeLand(x,z))){p.x=x;p.z=z;}
 }
 p.walkSpeed=0;p.walkVX=p.walkVZ=0;if(speed>.05)p.a=turn(p.a,Math.atan2(dx,dz),dt*8);
 if(wcSafeLand(p.x,p.z))f.safe={x:p.x,z:p.z};
};
const oldPhysics=physics;physics=function(dt){
 let f=wcFlight;if(f&&!wcCanFly()){if(!roomAt&&!car){player.x=f.safe.x;player.z=f.safe.z}wcFlight=null;jump=jv=0;f=null;}
 if(f){
  if(f.target===0&&!wcSafeLand(player.x,player.z))f.target=12;
  f.height=approach(f.height,f.target,dt*9);jump=Math.max(.02,f.height);jv=0;input.fire=false;
  if(f.target===0&&f.height<=.01){wcFlight=null;jump=jv=0;resetInput();notice('Gelandet');}
 }
 const result=oldPhysics.apply(this,arguments);
 if(wcFlight){jump=Math.max(.02,wcFlight.height);jv=0;}
 return result;
};
const oldSafe=releaseSafe;releaseSafe=function(){return !wcFlight&&oldSafe.apply(this,arguments)};
const oldHud=hud;hud=function(){
 const result=oldHud.apply(this,arguments);
 const available=wcFloorAllowed();floorPanel.style.display=available?'flex':'none';
 if(available){const n=roomAt.wcLevel||0,max=wcFloorCount(roomAt.wcBase||roomAt)-1;floorLabel.textContent=n?'Etage '+n+'/'+max:'Aufzug · EG/'+max;down.disabled=n===0;up.disabled=n>=max;}
 flightPanel.style.display=wcFlightAuthorized&&scene==='play'&&!roomAt&&!car&&!mpDead&&!mapOpen&&!phoneOpen?'flex':'none';
 fly.textContent=wcFlight?'Landen':'Fliegen';rise.hidden=lower.hidden=!wcFlight;
 return result;
};
})();
"""
def _wc_upper_floors(source):
    end=source.rfind(b'</body>')
    if end<0: raise RuntimeError('Wurst floors script anchor missing')
    return source[:end]+b'<script>\n'+_WC_UPPER_FLOORS.encode('utf-8')+b'\n</script>\n'+source[end:]
HTML=_wc_upper_floors(HTML)
# V12 native geometry adapter: shares the existing renderer, no Three.js dependency.
_wc_v12_anchor=b'class Mesh{'
if HTML.count(_wc_v12_anchor)==1:
    HTML=HTML.replace(_wc_v12_anchor,"function wcV12DecodeGLB(buffer){const d=new DataView(buffer);if(d.byteLength<20||d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==d.byteLength)throw Error('Invalid GLB');let doc,bin;for(let p=12;p<d.byteLength;){if(p+8>d.byteLength)throw Error('Chunk header');const n=d.getUint32(p,true),t=d.getUint32(p+4,true);p+=8;if(p+n>d.byteLength)throw Error('Chunk length');if(t===0x4e4f534a)doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,p,n)));if(t===0x004e4942)bin=buffer.slice(p,p+n);p+=n;}if(!doc||!bin)throw Error('Missing GLB chunks');return {doc,bin};}function wcV12Geometry(buffer){const {doc,bin}=wcV12DecodeGLB(buffer),dv=new DataView(bin);function read(id){const a=doc.accessors[id],v=doc.bufferViews[a.bufferView],n={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[a.type],size={5121:1,5123:2,5125:4,5126:4}[a.componentType];if(!n||!size||a.sparse||v.buffer!==0)throw Error('Unsupported accessor');const stride=v.byteStride||n*size,base=(v.byteOffset||0)+(a.byteOffset||0),out=[];for(let i=0;i<a.count;i++)for(let j=0;j<n;j++){const p=base+i*stride+j*size;if(p+size>(v.byteOffset||0)+v.byteLength)throw Error('Accessor bounds');out.push(a.componentType===5126?dv.getFloat32(p,true):a.componentType===5125?dv.getUint32(p,true):a.componentType===5123?dv.getUint16(p,true):dv.getUint8(p));}return out;}return (doc.meshes||[]).map(mesh=>{const p=[],n=[],c=[];for(const q of mesh.primitives){if((q.mode??4)!==4)throw Error('Unsupported primitive');const pos=read(q.attributes.POSITION),nor=q.attributes.NORMAL==null?null:read(q.attributes.NORMAL),idx=q.indices==null?Array.from({length:pos.length/3},(_,i)=>i):read(q.indices),col=doc.materials?.[q.material]?.pbrMetallicRoughness?.baseColorFactor||[1,1,1,1];if(idx.length%3)throw Error('Triangle count');for(let k=0;k<idx.length;k+=3){const ids=idx.slice(k,k+3);if(ids.some(i=>!Number.isInteger(i)||i<0||i*3+2>=pos.length||(nor&&i*3+2>=nor.length)))throw Error('Index bounds');const [a,b,d]=ids.map(i=>pos.slice(i*3,i*3+3)),u=b.map((v,j)=>v-a[j]),v=d.map((v,j)=>v-a[j]),cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...cross)||1;for(const i of ids){p.push(...pos.slice(i*3,i*3+3));n.push(...(nor?nor.slice(i*3,i*3+3):cross.map(x=>x/len)));c.push(...col.slice(0,3));}}}return {positions:p,normals:n,colors:c};});}function wcV12UploadGLB(buffer){const {doc}=wcV12DecodeGLB(buffer),geo=wcV12Geometry(buffer),out=[],identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];const mul=(a,b)=>Array.from({length:16},(_,i)=>{const row=i%4,col=i>>2;return [0,1,2,3].reduce((v,k)=>v+a[k*4+row]*b[col*4+k],0);});function local(node){if(node.matrix)return node.matrix;const [x,y,z,w]=node.rotation||[0,0,0,1], [a,b,c]=node.scale||[1,1,1],t=node.translation||[0,0,0];return [(1-2*y*y-2*z*z)*a,2*(x*y+z*w)*a,2*(x*z-y*w)*a,0,2*(x*y-z*w)*b,(1-2*x*x-2*z*z)*b,2*(y*z+x*w)*b,0,2*(x*z+y*w)*c,2*(y*z-x*w)*c,(1-2*x*x-2*y*y)*c,0,...t,1];}function walk(i,parent,seen){if(seen.has(i))throw Error('Node cycle');const node=doc.nodes[i],m=mul(parent,local(node)),next=new Set(seen).add(i);if(node.mesh!=null){const g=geo[node.mesh],p=[],n=[];const a=m.slice(0,3),b=m.slice(4,7),c=m.slice(8,11),cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],A=cross(b,c),B=cross(c,a),C=cross(a,b),det=a.reduce((v,x,j)=>v+x*A[j],0);if(Math.abs(det)<1e-12)throw Error('Singular transform');for(let k=0;k<g.positions.length;k+=3){const [x,y,z]=g.positions.slice(k,k+3),[u,v,w]=g.normals.slice(k,k+3);p.push(...[0,1,2].map(j=>a[j]*x+b[j]*y+c[j]*z+m[12+j]));const q=[0,1,2].map(j=>(A[j]*u+B[j]*v+C[j]*w)/det),l=Math.hypot(...q)||1;n.push(...q.map(x=>x/l));}const colors=g.colors.slice();if(det<0)for(let k=0;k<p.length;k+=9)for(const arr of [p,n,colors])for(let j=0;j<3;j++){const v=arr[k+3+j];arr[k+3+j]=arr[k+6+j];arr[k+6+j]=v;}out.push({name:node.name||String(i),mesh:wcV12NativeMesh(p,n,colors)});}for(const child of node.children||[])walk(child,m,next);}for(const i of doc.scenes[doc.scene||0].nodes||[])walk(i,identity,new Set());return out;}const wcV12AssetCache=new Map();function wcV12LoadAsset(url){if(wcV12AssetCache.has(url))return wcV12AssetCache.get(url);const job=fetch(url).then(r=>{if(!r.ok)throw Error('GLB HTTP '+r.status);return r.arrayBuffer();}).then(wcV12UploadGLB).catch(e=>{wcV12AssetCache.delete(url);throw e;});wcV12AssetCache.set(url,job);return job;}function wcV12ReleaseAsset(url){const job=wcV12AssetCache.get(url);if(!job)return false;wcV12AssetCache.delete(url);job.then(parts=>{for(const part of parts)if(part.mesh.b)gl.deleteBuffer(part.mesh.b);}).catch(()=>{});return true;}function wcV12ChunkStreamer(entries,{radius=180,retain=240,maxPending=2}={}){const active=new Map(),assets=new Map();let pending=0;const rows=entries.map((e,i)=>({...e,key:i}));return {update(x,z){for(const [id,v] of active){if(Math.hypot(v.x-x,v.z-z)>retain)active.delete(id);}const usedUrls=new Set(Array.from(active.values(),e=>e.url));for(const [url,a] of assets){if(!usedUrls.has(url)&&a.parts){assets.delete(url);wcV12ReleaseAsset(url);}}const near=rows.filter(e=>Math.hypot(e.x-x,e.z-z)<=radius).sort((a,b)=>Math.hypot(a.x-x,a.z-z)-Math.hypot(b.x-x,b.z-z));for(const e of near){if(assets.has(e.url)){active.set(e.key,e);continue;}if(pending>=maxPending)continue;active.set(e.key,e);const a={parts:null};assets.set(e.url,a);pending++;wcV12LoadAsset(e.url).then(parts=>{a.parts=parts;}).catch(()=>{assets.delete(e.url);for(const [id,v] of active)if(v.url===e.url)active.delete(id);}).finally(()=>pending--);}},render(){for(const e of active.values()){const a=assets.get(e.url);if(a&&a.parts)wcV12DrawAsset(a.parts,e.x,e.y||0,e.z,e.yaw||0,e.scale||1);}}};}function wcV12DrawAsset(parts,x,y,z,yaw=0,scale=1){for(const part of parts)draw(part.mesh,x,y,z,yaw,white,[scale,scale,scale]);}function wcV12NativeMesh(positions,normals,colors){if(positions.length%9||normals.length!==positions.length||colors.length!==positions.length)throw Error('Invalid V12 mesh');const b=new Mesh();for(let i=0;i<positions.length;i+=3){for(let j=0;j<3;j++)if(!Number.isFinite(positions[i+j])||!Number.isFinite(normals[i+j])||!Number.isFinite(colors[i+j]))throw Error('Invalid vertex');b.v.push(positions[i],positions[i+1],positions[i+2],normals[i],normals[i+1],normals[i+2],colors[i],colors[i+1],colors[i+2],0);}return b.upload();}".encode('utf-8')+b'\n'+_wc_v12_anchor,1)

PEACEFUL_HTML=_wc_upper_floors(PEACEFUL_HTML)
# Explicit opaque-water tag for the offscreen scene. Outside capture output is unchanged.
def _wc_p3_materials(source):
    pairs=[
        (b'vec3 ccIVGrade(vec3 c){',b'uniform float wcP3Capture;\nvec3 ccIVGrade(vec3 c){'),
        (b'gl_FragColor=vec4(ccIVGrade(outc),1.);',b'gl_FragColor=vec4(ccIVGrade(outc),(wcP3Capture>.5&&M>6.5&&M<7.5)?.25:1.);'),
        (b'if(M>9.5&&M<10.){vec2 tile=P.xz*vec2(4.,3.);tile.x+=.5*mod(floor(tile.y),2.);vec2 f=fract(tile);float edge=min(min(f.x,1.-f.x),min(f.y,1.-f.y));float grain=fract(dot(floor(tile),vec2(.618,.377)));col=C*(.84+.24*grain)*light;col*=mix(.48,1.,smoothstep(.025,.075,edge));}',b'if(M>9.5&&M<10.){vec2 tile=P.xz/vec2(.48,.62);tile.x+=.5*mod(floor(tile.y),2.);vec2 f=fract(tile);float edge=min(min(f.x,1.-f.x),min(f.y,1.-f.y));float dTile=length(eye-P),fade=1.-smoothstep(8.,42.,dTile),grain=hash2(floor(tile));float joint=1.-smoothstep(.012,.034+dTile*.001,edge);float grit=noise2(mod(P.xz,64.)*19.);float stain=noise2(P.xz*.72)*noise2(P.xz*2.3);float crack=1.-smoothstep(.009,.025+dTile*.0007,abs(f.x-.43-.09*sin(f.y*8.+grain*6.)));col=C*(.90+.18*grain)*light;col*=1.-fade*(joint*.34+stain*.13+crack*.21*step(.91,grain));col*=1.+(grit-.5)*.11*fade;col*=1.-wet*.14;}'),
    ]
    for old,new in pairs:
        if source.count(old)!=1: raise RuntimeError('Photo material anchor changed: '+repr(old[:100]))
        source=source.replace(old,new,1)
    exposure=b'st.exposure=ivFinishExposure(st.exposure,roomAt?1:1.04+(1-day)*.065-wet*.035,dt);'
    if source.count(exposure)==1:
        source=source.replace(exposure,b'st.exposure=ivFinishExposure(st.exposure,(wcP2Begin.state?.valid&&wcP2Begin.state?.exposureValid&&!wcP2Begin.state?.p3Off)?1:(roomAt?1:1.04+(1-day)*.065-wet*.035),dt);',1)
    return source

HTML=_wc_p3_materials(HTML)
PEACEFUL_HTML=_wc_p3_materials(PEACEFUL_HTML)
# Photo-referenced architecture, applied before the render pipeline is packed.
def _wc_photo_architecture(source):
    js=Path(__file__).with_name('photorealism_architecture.js').read_bytes()
    # These pure architecture/vegetation helpers are shared by both render paths.
    # Insert before the outer region builder, not inside its Classic-only scope.
    anchor=b'function makeRegion('
    pairs=[
        (anchor,js+b'\n'+anchor),
        (b"if(h>5.3){for(let y=3.0;y<h-1.6;y+=3.0){for(let side of [-1,1]){let bx=x+side*w*.26;if(Math.abs(bx-x)<1.9)continue;b.box(bx,y,z+d*.5+.30,w*.25,.15,.57,stone);b.box(bx,y+.15,z+d*.5+.55,w*.25,.48,.06,metal);}}}",b"wcP3ClassicBalconies(b,o,col);"),
        (b"if(o.type==='explore'&&o.style==='hotel'){for(let y=3.1;y<h-1;y+=3){b.box(x,y,z+d/2+.24,w*.62,.12,.53,pale);b.box(x,y+.12,z+d/2+.46,w*.62,.42,.055,[.34,.40,.44],4);}}",b"if(o.type==='explore'&&o.style==='hotel')wcP3ClassicBalconies(b,o,col);"),
        (b'for(const f of tile.buildings){const x=(f.b[0]+f.b[2])/2,z=(f.b[1]+f.b[3])/2,y=H(x,z)+f.base',b'const facadeBudget={left:180000};for(const f of tile.buildings){const x=(f.b[0]+f.b[2])/2,z=(f.b[1]+f.b[3])/2,y=H(x,z)+f.base'),
        (b'col,f.h>20?33.7:33.5);}}poly(buildingsMesh',b'col,f.h>20?33.7:33.5);if(ring===f.rings[0]&&facadeBudget.left>100)wcP3Wall(buildingsMesh,a,q,y,top,col,facadeBudget,f.h>=8&&f.h<=24&&f.base<.5&&f.b[2]-f.b[0]<35&&f.b[3]-f.b[1]<35&&Math.sin(x*.17+z*.31)>.05&&wcP3GeoBalconyClear(tile.buildings,f,a,q));}}poly(buildingsMesh'),
    ]
    for old,new in pairs:
        if source.count(old)!=1: raise RuntimeError('Photo architecture anchor changed: '+repr(old[:100]))
        source=source.replace(old,new,1)
    return source

HTML=_wc_photo_architecture(HTML)
PEACEFUL_HTML=_wc_photo_architecture(PEACEFUL_HTML)
# Phase 4: photo-reference close-up materials and geometry, plus an optional
# extended-range forward output when the renderer has a complete FP16 target.
def _wc_p4_patch(source):
    shaders=Path(__file__).with_name('photorealism_phase4.glsl').read_bytes()
    # Functions are inserted after wcSRGB, atmosphere and noise helpers are declared.
    marker=b'// World-space mortar and brick relief, with distance-filtered microdetail.'
    paint_start=b'if(M>2.5&&M<3.5){vec3 v=normalize(eye-P);float fr=pow(1.-abs(dot(v,n)),3.);'
    paint_end=b'if(M>3.5&&M<4.5){float broken=0.;'
    classic_start=b'if(Math.sin(X*.38+Z*.19)>-.15){b.ell(X,1.75,Z,'
    classic_end=b'continue;}b.ell(X,2.48,Z,'
    if any(source.count(a)!=1 for a in (marker,paint_start,paint_end,classic_start,classic_end)):
        raise RuntimeError('Phase 4 material or classic tree anchor changed')
    source=source.replace(marker,shaders+b'\n'+marker,1)
    a=source.index(paint_start);b=source.index(paint_end,a)
    source=source[:a]+b'if(M>2.5&&M<3.5){col=wcP4Paint(C*tint,n,normalize(eye-P),localP,wet);}'+source[b:]
    a=source.index(classic_start);b=source.index(classic_end,a)+len(b'continue;}')
    source=source[:a]+b'if(Math.sin(X*.38+Z*.19)>-.15){wcP4Tree(b,X,0,Z,X*.173+Z*.397);continue;}'+source[b:]
    vegetation=Path(__file__).with_name('photorealism_vegetation.js').read_bytes()
    pairs=[
        (b'function wcP3Wall(b,a,q,base,top,col,budget,balconies,windows=true){',vegetation+b'\nfunction wcP3Wall(b,a,q,base,top,col,budget,balconies,windows=true){'),
        (b'details.box(x,y,z,.28,4.6,.28,[.42,.30,.19]);',b'if(count<160&&Math.sin(x*.21-z*.12)>.15){const cx=a[0]+dx*d/L-dz/L*(road.w/2-.28),cz=a[1]+dz*d/L+dx/L*(road.w/2-.28);wcP4Drain(details,cx,.038,cz,dx/L,dz/L);}if(count<75&&Math.sin(x*.31+z*.17)>.12){wcP4Tree(details,x,y,z,x*.133+z*.367);count++;continue;}details.box(x,y,z,.28,4.6,.28,[.42,.30,.19]);'),
        (b'b.ell(side*.92,.355,z,.205,.355,.355,rubber,16,8);ccIVRim',b'b.ell(side*.92,.355,z,.205,.355,.355,rubber,16,8);for(let tire=wheelStart+9;tire<b.v.length;tire+=10)b.v[tire]=35.48;ccIVRim'),
        (b'col=mix(C*.38+vec3(.015,.025,.04),atmosphere(reflect(-v,n)),.25+.67*fr);',b'if(M>4.005&&M<4.045){float lower=smoothstep(.72,1.18,localP.y);float seat=1.-smoothstep(.10,.24,abs(abs(localP.x)-.44));float dash=1.-smoothstep(.8,1.28,abs(localP.z));vec3 cabin=mix(vec3(.055,.058,.060),vec3(.14,.139,.125),seat*.42+dash*.18);vec3 reflectEnv=atmosphere(reflect(-v,n));float f=.04+.96*pow(1.-clamp(abs(dot(v,n)),0.,1.),5.);col=mix(cabin*(.55+.45*lower),reflectEnv,.12+.78*f);col*=1.-.025*noise2(localP.xz*45.);}else col=mix(C*.38+vec3(.015,.025,.04),atmosphere(reflect(-v,n)),.25+.67*fr);'),
        (b'// IV day 2: broad asphalt resurfacing and rain-darkened aggregate.',b"// Phase 4: photo-scale plaster microtexture and restrained runoff.\nif(M>=33.4&&M<33.6&&abs(n.y)<.65&&dist<36.){vec2 wall=vec2(dot(P.xz,normalize(vec2(-n.z,n.x))),P.y);float closeFade=1.-smoothstep(6.,36.,dist);float grain=noise2(mod(wall,64.)*18.);float broad=noise2(wall*vec2(.55,.28));float runoff=smoothstep(.72,.93,noise2(wall*vec2(4.5,.18)));float splash=(1.-smoothstep(.15,1.1,P.y))*noise2(wall*2.7);col*=1.+closeFade*((grain-.5)*.095+(broad-.5)*.075-runoff*.055-splash*.06); }\n// IV day 2: broad asphalt resurfacing and rain-darkened aggregate."),
        (b'if(M>35.5&&M<39.5){',b'if(M>35.05&&M<35.25){float trans=max(0.,dot(-n,sunDirection));float detail=1.-smoothstep(8.,40.,dist);col*=.91+.13*noise2(P.xz*3.+P.y);col+=C*vec3(.24,.30,.08)*trans*light*.45;col*=1.+(noise2(P.xz*22.)-.5)*.09*detail;}if(M>35.25&&M<35.44){float bark=noise2(vec2(P.x+P.z,P.y)*vec2(18.,2.2));col*=.83+.28*bark;}if(M>35.44&&M<35.50){float wheelZ=localP.z<0.?-1.34:1.34;float angle=atan(localP.y-.355,localP.z-wheelZ);float tread=1.-smoothstep(.06,.17,abs(fract(angle*12.+abs(localP.x)*21.)-.5));float df=1.-smoothstep(4.,15.,dist);col*=1.-.34*tread*df*(1.-abs(n.x));col+=vec3(.012)*df*noise2(localP.yz*140.);}if(M>35.5&&M<39.5){'),
        (b'gl_FragColor=vec4(ccIVGrade(color),1.);return;',b'gl_FragColor=vec4(wcP4HDR>.5?wcP4Linear(color):ccIVGrade(color),1.);return;'),
        (b'gl_FragColor=vec4(1.,.79,.49,a*.48',b'gl_FragColor=vec4(wcP4Output(vec3(1.,.79,.49)),a*.48'),
        (b'gl_FragColor=vec4(tint,alpha);return;',b'gl_FragColor=vec4(wcP4Output(tint),alpha);return;'),
        (b'gl_FragColor=vec4(.085,.105,.14,a);return;',b'gl_FragColor=vec4(wcP4Output(vec3(.085,.105,.14)),a);return;'),
        (b'gl_FragColor=vec4(.055,.065,.08,a*.46);return;',b'gl_FragColor=vec4(wcP4Output(vec3(.055,.065,.08)),a*.46);return;'),
        (b'vec3 outc=mix(col,haze,clamp(fog,0.,.94));vec3 film=',b'vec3 outc=mix(col,haze,clamp(fog,0.,.94));if(wcP4HDR<.5){vec3 film='),
        (b')-.5)/255.;if(eye.y<-.15&&interiorLight<.5)',b')-.5)/255.;}if(eye.y<-.15&&interiorLight<.5)'),
        (b'gl_FragColor=vec4(ccIVGrade(outc),(wcP3Capture',b'gl_FragColor=vec4(wcP4HDR>.5?wcP4Linear(outc):ccIVGrade(outc),(wcP3Capture'),
        # Avoid double application of the old CC50 paint specular.
        (b'&& !(M>.5&&M<1.5) && !(M>31.5&&M<32.5)',b'&& !(M>.5&&M<1.5) && !(M>2.5&&M<3.5) && !(M>31.5&&M<32.5)'),
    ]
    for old,new in pairs:
        if source.count(old)!=1: raise RuntimeError('Phase 4 anchor changed: '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    return source

HTML=_wc_p4_patch(HTML)
PEACEFUL_HTML=_wc_p4_patch(PEACEFUL_HTML)
# Original uploaded model integration (shared GPU buffers + per-placement LOD).
def _wc_original_patch(source):
    js=Path(__file__).with_name('wc_original_assets.js').read_bytes()+b'\n'+Path(__file__).with_name('wc_house_access.js').read_bytes()
    pairs=[
        (b'class Mesh{',js+b'\nclass Mesh{'),
        (b'return {b,n:this.v.length/10}}}',b'return {b,n:this.v.length/10,wcOriginal:this.wcOriginal}}}'),
        (b'gl.drawArrays(gl.TRIANGLES,0,m.n)}',b'gl.drawArrays(gl.TRIANGLES,m.wcFirst||0,m.n);if(m.wcOriginal)wcDrawOriginal(m.wcOriginal,x,y,z)}'),
        (b'function prepareShadows(c,inside){',b'function prepareShadows(c,inside){wcOriginalEye=c.e;'),
        (b'const c=camera(),p=car||player,light=realDay(worldClock(),rainMode),',b'const c=camera();wcOriginalEye=c.e;const p=car||player,light=realDay(worldClock(),rainMode),'),
        (b'm.box(x,0,z,.34,h,.34,[.34,.25,.16],35.3);\n    ccIVForestCrown(m,x,z,h,q);',b'wcRegisterTree(m,x,0,z,q,h);'),
        (b'b.box(o.x,0,o.z,o.w,o.h,o.d,col,realFacadeMaterial(o));',b"if(o.type==='explore'&&(o.style==='apartment'||o.style==='studio')){const placement=wcRegisterHouse(b,o.x,0,o.z,o.w,o.h,o.d,wcHouseStreetAngle(o.x,o.z,roads,o.w,o.d));if(placement){o.wcOriginalPlacement=placement;return;}}b.box(o.x,0,o.z,o.w,o.h,o.d,col,realFacadeMaterial(o));"),
        (b'if(b.v.length)chunks.push({x:x+20,z:z+20,m:b.upload()})',b'if(b.v.length||b.wcOriginal?.length)chunks.push({x:x+20,z:z+20,m:b.upload()})'),
        (b'if(mesh.v.length)tile.meshes.push(mesh.upload())',b'if(mesh.v.length||mesh.wcOriginal?.length)tile.meshes.push(mesh.upload())'),
        (b'const facadeBudget={left:180000};for(const f of tile.buildings)',b'const wcTileStreetSegments=wcRoadSegments(tile.roads),facadeBudget={left:180000};for(const f of tile.buildings)'),
        (b'score:(a===0?0:3)+Math.abs(offset)*.2+Math.min(roadDist(p.x,p.z),30)*.025',b'score:o.wcOriginalPlacement?Math.max(0,roadDist(p.x,p.z))*.35+(Math.cos(a-o.wcOriginalPlacement.a)>.9?0:6)+Math.abs(offset)*.25:(a===0?0:3)+Math.abs(offset)*.2+Math.min(roadDist(p.x,p.z),30)*.025'),
        (b'o.door=e.p;let side=',b'o.door=e.p;if(o.wcOriginalPlacement)o.wcOriginalPlacement.a=e.a;let side='),
        (b'const ring=f.rings[0];for(let i=0;i<ring.length;i++){const a=ring[i],b=ring[(i+1)%ring.length],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<2)continue;',b'const ring=f.rings[0];if(f.wcFacade){const l=f.wcFacade,dx=Math.cos(l.a)*l.w,dz=-Math.sin(l.a)*l.w,d=Math.hypot(player.x-l.fx,player.z-l.fz);if(d<dist){dist=d;best={f,x:l.fx,z:l.fz,dx,dz,L:l.w};}continue;}for(let i=0;i<ring.length;i++){const a=ring[i],b=ring[(i+1)%ring.length],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<2)continue;'),
        (b'let door=null;for(const side of [-1,1]){const X=x-dz/L*side*1.1,Z=z+dx/L*side*1.1;',b'let door=null;for(const side of (best.f.wcFacade?[1]:[-1,1])){const X=x-dz/L*side*1.1,Z=z+dx/L*side*1.1;'),
        (b'let col=f.h>20?[.52,.62,.65]:[.78,.74,.66];for(const ring of f.rings)',b'let col=f.h>20?[.52,.62,.65]:[[.78,.74,.66],[.69,.67,.61],[.83,.77,.71],[.63,.69,.70],[.77,.68,.55]][Math.floor(wcAssetHash(x,z)*5)];const lot=wcHouseLot(f,wcTileStreetSegments,tile.buildings);if(lot&&wcRegisterHouse(buildingsMesh,lot.x,y,lot.z,lot.w,top-y,lot.d,lot.a,true)){f.wcFacade=lot;continue;}for(const ring of f.rings)'),
    ]
    for old,new in pairs:
        if source.count(old)!=1: raise RuntimeError('Original assets anchor changed: '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    start=b"if(Math.sin(X*.38+Z*.19)>-.15){wcP4Tree(b,X,0,Z,X*.173+Z*.397);continue;}"
    end=b'if(b.v.length||b.wcOriginal?.length)chunks.push'
    a=source.index(start);z=source.index(end,a)
    source=source[:a]+b'wcRegisterTree(b,X,0,Z,X*.173+Z*.397);}'+source[z:]
    start=b'if(count<75&&Math.sin(x*.31+z*.17)>.12){wcP4Tree(details'
    end=b'count++;}}}\nfor(const mesh of [ground'
    a=source.index(start);z=source.index(end,a)
    source=source[:a]+b'wcRegisterTree(details,x,y,z,x*.133+z*.367);'+source[z:]
    # Existing gameplay buildings retain their entrances and collision boxes.
    return source
HTML=_wc_original_patch(HTML)
PEACEFUL_HTML=_wc_original_patch(PEACEFUL_HTML)



# Correct every original house mesh and consistently bind exterior entries to interior rooms.
def _wc_house_access_patch(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1: raise RuntimeError('House access anchor '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    def span(start,end,new):
        nonlocal source
        a=source.index(start);z=source.index(end,a)
        source=source[:a]+new+b'\n'+source[z:]
    rep(b'const entryMesh=new Mesh();',b'const entryMesh=new Mesh(),wcEntryRoadAt=wcRoadLocal(wcRoadSegments(roads));')
    rep(b'for(let o of extraBuildings){let candidates=[];',b'for(let o of extraBuildings){let candidates=[],wcEntryRoads=wcEntryRoadAt(o.x,o.z);')
    rep(b'score:o.wcOriginalPlacement?Math.max(0,roadDist(p.x,p.z))*.35+(Math.cos(a-o.wcOriginalPlacement.a)>.9?0:6)+Math.abs(offset)*.25:(a===0?0:3)+Math.abs(offset)*.2+Math.min(roadDist(p.x,p.z),30)*.025',b'score:Math.min(550,wcFacadeRoadScore(x,z,dx,dz,wcEntryRoads))+Math.abs(offset)*.27+(o.wcOriginalPlacement?1-Math.cos(a-o.wcOriginalPlacement.a):0)')
    span(b'o.door=e.p;if(o.wcOriginalPlacement)o.wcOriginalPlacement.a=e.a;',b'\n}\nchunks.push({x:0,z:0,m:entryMesh.upload()',b'o.door=e.p;o.wcEntry=e;if(o.wcOriginalPlacement){const m=o.wcOriginalPlacement;m.a=e.a;m.wcEntry={offset:(e.x-o.x)*Math.cos(e.a)-(e.z-o.z)*Math.sin(e.a)};}else wcEmitEntrance(entryMesh,e);')
    # Do not place flat legacy facade meshes over the actual uploaded house geometry.
    rep(b"for(let o of [...buildings,...shops]){if(o.x>174||o.type==='park'||!o.h)continue;",b"for(let o of [...buildings,...shops]){if(o.wcOriginalPlacement||o.x>174||o.type==='park'||!o.h)continue;")
    rep(b"for(let o of [...buildings,...shops]){if(o.x>173||!o.h||o.type==='airport'||o.type==='park')continue;",b"for(let o of [...buildings,...shops]){if(o.wcOriginalPlacement||o.x>173||!o.h||o.type==='airport'||o.type==='park')continue;")
    rep(b'cc93County(region,chunks,blocks,roadDist);cc37Suburbs',b'const wcBeforeLate=new Set(blocks);cc93County(region,chunks,blocks,roadDist);cc37Suburbs')
    rep(b'const cityShadows=shadeMesh.upload();return {realWorld,lifeContent,',b'const wcLateAccess=wcAttachLateHomes(blocks.filter(o=>!wcBeforeLate.has(o)),extraBuildings,blocks,chunks,roads,(x,z)=>region!==0||cc34Land(x,z),boxHit);const wcHouseAudit={region,early:extraBuildings.length-wcLateAccess.entrances,late:wcLateAccess,all:extraBuildings.length,missing:extraBuildings.filter(o=>!o.door).length};const cityShadows=shadeMesh.upload();return {wcHouseAudit,realWorld,lifeContent,')
    rep(b"function ensureExploreRoom(o){if(o.type!=='explore')return;let variant=",b"function ensureExploreRoom(o){if(o.type!=='explore')return;if(!o.landmark&&!o.lifeType&&(o.style==='apartment'||o.style==='studio')){const v=wcHomeVariant(o),key='wcDetailedHome:'+v;if(!interiorCache.has(key))interiorCache.set(key,wcDetailedHome(v));o.room=interiorCache.get(key);o.wcDetailedHome=true;return;}let variant=")
    rep(b"function worldEnter(s){if(s.ivBase||s.type==='bakery')",b"function worldEnter(s){if(s.wcDetailedHome||s.ivBase||s.type==='bakery')")
    # Late residences used to have purely decorative south-side doors; remove them so only the linked entrance remains.
    rep(b"b.box(x,0,z+d/2+.04,.85,2.1,.09,[.35,.27,.20]);blocks.push({x,z,w,d,h:h+roof,cc33House:true,cc37Suburb:true});",b"blocks.push({x,z,w,d,h:h+roof,cc33House:true,cc37Suburb:true});")
    span(b'// Detailed closed entrance: facade-recessed frame, threshold, glazing and handle.',b'// Roof profile remains within the original building envelope.',b'// The road-facing working entry is installed after all neighbouring houses.')
    span(b'const dh=Math.min(2.12,body-.12);',b'\n}\n// Spatial broad phase',b'// Working entrance attached by the complete-map pass.')
    # Pre-compute a stable entry for every ground-level streamed building, using actual ring geometry.
    rep(b'const wcTileStreetSegments=wcRoadSegments(tile.roads),facadeBudget={left:180000};for(const f of tile.buildings)',b'const wcTileStreetSegments=wcRoadSegments(tile.roads),wcTileRoadAt=wcRoadLocal(wcTileStreetSegments),wcTileNear=wcSpatialBuildings(tile.buildings,f=>f.b),facadeBudget={left:180000};tile.wcAccessAudit={houses:0,entrances:0,blocked:0};for(const f of tile.buildings)')
    rep(b'const lot=wcHouseLot(f,wcTileStreetSegments,tile.buildings);if(lot&&wcRegisterHouse(buildingsMesh,lot.x,y,lot.z,lot.w,top-y,lot.d,lot.a,true)){f.wcFacade=lot;continue;}for(const ring of f.rings)',b'const localRoads=wcTileRoadAt(x,z),entry=wcGeoAccess(f,wcTileNear,localRoads,(X,Z)=>waterFeature(tile,X,Z));f.wcEntry=entry;if(f.base<=1&&f.h>=2.6){tile.wcAccessAudit.houses++;if(entry)tile.wcAccessAudit.entrances++;else tile.wcAccessAudit.blocked++;}const lot=entry?wcHouseLot(f,localRoads,wcTileNear(x,z,Math.max(f.b[2]-f.b[0],f.b[3]-f.b[1])),entry):null;const placement=lot&&wcRegisterHouse(buildingsMesh,lot.x,y,lot.z,lot.w,top-y,lot.d,lot.a,true);if(placement){placement.wcEntry={offset:entry.offset};f.wcFacade=lot;continue;}for(const rawRing of f.rings)')
    rep(b'for(const rawRing of f.rings){for(let i=0;i<ring.length;i++)',b'for(const rawRing of f.rings){const ring=wcOrientedRing(rawRing,rawRing===f.rings[0]);for(let i=0;i<ring.length;i++)')
    rep(b'if(ring===f.rings[0]&&facadeBudget.left>100)wcP3Wall(buildingsMesh,a,q,y,top,col,facadeBudget,',b'if(rawRing===f.rings[0]&&facadeBudget.left>900)wcP3Wall(buildingsMesh,a,q,y,top,col,facadeBudget,')
    rep(b'&&wcP3GeoBalconyClear(tile.buildings,f,a,q));}}poly(buildingsMesh,f.rings,top,[.64,.65,.61],33.85);}',b'&&wcP3GeoBalconyClear(tile.buildings,f,a,q));else if(rawRing===f.rings[0])wcBasicFacade(buildingsMesh,a,q,y,top,wcAssetHash(x,z,i),entry);}}poly(buildingsMesh,f.rings,top,[.64,.65,.61],33.85);if(entry)wcEmitEntrance(buildingsMesh,entry,y,entry.width);}')
    rep(b'const details=new Mesh();let count=0;for(const road of tile.roads)',b'wcGeoEntryGrid(tile);const details=new Mesh();let count=0;for(const road of tile.roads)')
    span(b'function geoNearby(){',b'function geoInitRamps()',Path(__file__).with_name('wc_geo_entry.js').read_bytes())
    return source
HTML=_wc_house_access_patch(HTML)
PEACEFUL_HTML=_wc_house_access_patch(PEACEFUL_HTML)

# Vehicle interiors, transparent glazing and joint-constrained collision motion.
def _wc_vehicle_patch(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1: raise RuntimeError('Vehicle anchor '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    def span(start,end,new):
        nonlocal source
        a=source.index(start);z=source.index(end,a)
        source=source[:a]+new+b'\n'+source[z:]
    js=Path(__file__).with_name('wc_vehicle_physics.js').read_bytes()
    rep(b'class Mesh{',js+b'\nclass Mesh{')
    rep(b'if(m.wcOriginal)wcDrawOriginal(m.wcOriginal,x,y,z)}',b'if(m.wcOriginal)wcDrawOriginal(m.wcOriginal,x,y,z);if(m.wcGlass)wcVehicleDrawGlass(m,x,y,z,a,t,s,tilt,character,joints,roll,face)}\nconst wcVehicleRawDraw=draw;')
    rep(b'for(let j=0;j<8;j++){let k=(j+1)%8,A=sec[i][j]',b'for(let j=0;j<8;j++){if(j===4&&i>=3&&i<=5)continue;let k=(j+1)%8,A=sec[i][j]')
    rep(b'b.tri(sec[7][0],sec[7][j],sec[7][j+1],paint,3);',b'b.tri(sec[9][0],sec[9][j],sec[9][j+1],paint,3);')
    rep(b'b.quad(E,F,G,I,paint,3);',b'b.quad(E,F,G,I,paint,3);b.quad([-.83,h,-1.60],[.83,h,-1.60],[.83,h,rear],[-.83,h,rear],paint,3);b.quad([-.83,h,.97],[.83,h,.97],[.82,h-.015,1.25],[-.82,h-.015,1.25],paint,3);wcCabinDetail(b,suv,h,H,rear);')
    rep(b'b.quad(Q,C,G,R,[.13,.19,.24],4);doorPart(()=>b.quad(B,Q,R,F,[.13,.19,.24],4));',b'b.quad(Q,C,G,R,[.13,.19,.24],4.04);doorPart(()=>b.quad(B,Q,R,F,[.13,.19,.24],4.04));')
    rep(b'return {body:b.upload(),door:door.upload()};}const model=b.upload();model.cc99Vertices=new Float32Array(b.v);return model;',b'return {body:wcVehicleUpload(b),door:wcVehicleUpload(door)};}return wcVehicleUpload(b);')
    rep(b'if(shadowPass>.5){float d=gl_FragCoord.z;',b'if(shadowPass>.5){if(M>4.006&&M<4.045)discard;float d=gl_FragCoord.z;')
    rep(b'uniform vec4 cc100Glass;',b'uniform vec4 cc100Glass;uniform vec4 wcCrashGlass;')
    rep(b'if(M>39.5){vec3 r=',b'''if(M>4.006&&M<4.045){float broken=abs(M-4.01)<.004?cc100Glass.x:abs(M-4.02)<.004?cc100Glass.y:abs(M-4.03)<.004?cc100Glass.z:cc100Glass.w;
 float impact=abs(M-4.01)<.004?wcCrashGlass.x:abs(M-4.02)<.004?wcCrashGlass.y:abs(M-4.03)<.004?wcCrashGlass.z:wcCrashGlass.w;
 if(broken>.5||impact>.90)discard;
 vec3 v=normalize(eye-P),nn=normalize(N);float fr=pow(1.-abs(dot(v,nn)),3.);
 vec3 c=mix(vec3(.16,.27,.32),atmosphere(reflect(-v,nn)),.25+.60*fr);float alpha=.13+.34*fr;
 // Directional collision severity supplied by the original source car model.
 // Hairline fracture network lives on the actual source pane, not a screen overlay.
 if(impact>.18){
  vec2 q=(M>4.025?localP.zy:localP.xy)-vec2(.11,1.04);
  float r=length(q),a=atan(q.y,q.x);
  float spokes=abs(sin(a*6.0+sin(r*24.0+a*2.7)*.34));
  float radial=1.-smoothstep(.018,.078,spokes);
  float rings=1.-smoothstep(.017,.052,abs(fract(r*7.2+.22*sin(a*5.))-.5));
  float fracture=max(radial,rings*.72)*smoothstep(.14,.66,impact)*(1.-smoothstep(.32+impact*.53,.55+impact*.65,r));
  c=mix(c,vec3(.69,.77,.80),fracture*.86);alpha=max(alpha,fracture*.83);
 }
 gl_FragColor=vec4(wcP4Output(c),alpha);return;}if(M>39.5){vec3 r=''')
    rep(b'function drawCarDamage(o){let d=',b'function drawCarDamage(o){wcDrawCarOccupant(o);let d=')
    rep(b'if(bound===m)bound=null;gl.deleteBuffer(m.b);}e.models=null;',b'if(bound===m||bound===m.wcGlass)bound=null;gl.deleteBuffer(m.b);if(m.wcGlass)gl.deleteBuffer(m.wcGlass.b);}e.models=null;')
    rep(b'TRAFFIC_MAX=124, TRAFFIC_NEAR=38, CC40_PARK_MAX=24, CC40_WORLD_MAX=150',b'TRAFFIC_MAX=144, TRAFFIC_NEAR=52, CC40_PARK_MAX=8, CC40_WORLD_MAX=156')
    rep(b'function placeTraffic(c,e,s){release(c);',b'function placeTraffic(c,e,s){c.wcDriverOut=false;release(c);')
    rep(b'function traffic(dt){\n  refreshTraffic(dt);',b'function traffic(dt){\n  refreshTraffic(dt);for(const c of cars)wcCoast(c,dt,(c,x,z,a)=>clearCar(c,x,z,a));')
    span(b'function contactNPC(p,c,next){',b'function returnToPath',b'function contactNPC(p,c,next){return wcVehicleImpact(p,c,next);}')
    rep(b'function tickNPC(p,dt){\n let m=',b'function tickNPC(p,dt){if(p.wcRagdoll)return wcTickRagdoll(p,dt,clearWalk);\n let m=')
    rep(b'function human(p,phase=0,kind=0,tilt=0){',b'function human(p,phase=0,kind=0,tilt=0){if(p.wcRagdoll){wcDrawRagdoll(p);return;}')
    rep(b'let hit=[...people,...guards].find(p=>'+(b'p.hp>0&&!p.dead&&' if b'let hit=[...people,...guards].find(p=>p.hp>0' in source else b'')+b'boxHit(p.x,p.z,.4,{...car,x,z,a}));if(hit){contactNPC(hit,car,{...car,x,z,a});break}',b'for(const p of [...people,...guards])if(wcCanImpact(p)&&boxHit(p.x,p.z,.4,{...car,x,z,a}))contactNPC(p,car,{...car,x,z,a});')
    rep(b'glass=material>4.006&&material<4.045?Math.round((material-4)*100)-1:-1;best=t;',b'glass=material>4.006&&material<4.045?Math.round((material-4)*100)-1:-1;if(glass>=0&&((c.cc100Glass||0)&(1<<glass)))continue;best=t;')
    rep(b'if(D(c,player)>60||c.cc93Wreck||!cc97Ray(cam.e,dir,c,[-1.3,-.1,-2.4],[1.3,2.1,2.4]))continue;',b'const localEye=[cam.e[0],cam.e[1]-(c.wcGround||0),cam.e[2]];if(D(c,player)>60||c.cc93Wreck||!cc97Ray(localEye,dir,c,[-1.3,-.1,-2.4],[1.3,2.1,2.4]))continue;')
    rep(b'const hit=cc99MeshRay(c,cam.e,dir,dist);if(hit){best={c,hit};dist=hit.t;}',b'let hit=cc99MeshRay(c,localEye,dir,dist);const occupant=cc97Peace()?null:wcDriverRay(c,localEye,dir,hit?hit.t:dist);if(occupant)hit=occupant;if(hit){best={c,hit};dist=hit.t;}')
    rep(b'cc97HitLocal(c,h);c.panelDamage=',b'if(h.driver){if(cc97Own(c))wcDriverHit(c);cc97PublishHit(c,null,h);return;}cc97HitLocal(c,h);c.panelDamage=')
    rep(b'glass:hit.glass??-1});',b'glass:hit.glass??-1,driver:hit.driver===true});')
    rep(b'cc100HitOld(c,hit);const m=',b'if(hit.driver){if(c.mode===\'traffic\'&&!cc97Peace())wcDriverHit(c);return;}cc100HitOld(c,hit);const m=')
    rep(b'function geoFindCar(){return cars.filter(c=>!c.geoTraffic)',b'function geoFindCar(){return cars.filter(c=>!c.geoTraffic||(c.mode===\'park\'&&Math.abs(c.v)<.5))')
    rep(b'else if(wcClimbStep(dt)){input.fire=false;}',b'else if(wcPlayerImpact(dt,onlinePeers.values())){input.fire=false;}else if(wcClimbStep(dt)){input.fire=false;}')
    rep(b"if(c.mode!=='traffic')continue;\n    if(!c.crossing&&D(c,roomAt?roomAt.door:actor())>220)continue;",b"if(c.mode!=='traffic')continue;\n    if(!c.crossing&&D(c,roomAt?roomAt.door:actor())>220)continue;for(const p of [...people,...guards])if(wcCanImpact(p)&&D(p,c)<3&&boxHit(p.x,p.z,.35,c))wcVehicleImpact(p,c,c);")
    rep(b'if(bound===old)bound=null;gl.deleteBuffer(old.b);',b'if(bound===old||bound===old.wcGlass)bound=null;gl.deleteBuffer(old.b);if(old.wcGlass)gl.deleteBuffer(old.wcGlass.b);')
    geo=Path(__file__).with_name('wc_geo_traffic.js').read_bytes()
    span(b'function lifeFor(t){',b'physics=function(dt){if(!activated',geo)
    rep(b'physics=function(dt){if(!activated||roomAt)return oldPhysics(dt);clock+=dt;',b'physics=function(dt){if(!activated||roomAt)return oldPhysics(dt);clock+=dt;wcGeoTick(dt,car||player);')
    rep(b'car.x=x;car.z=z;car.a=a;if(!wetAt(x,z)&&geoCarClear',b'if(flightHeight<.5){for(const q of wcGeoPedestrians)if(wcCanImpact(q)&&boxHit(q.x,q.z,.4,{...car,x,z,a}))wcVehicleImpact(q,car,{...car,x,z,a});if(cars.some(o=>o!==car&&D(o,{x,z})<3.2&&boxHit(x,z,.9,o))){car.v=0;break;}}car.x=x;car.z=z;car.a=a;if(!wetAt(x,z)&&geoCarClear')
    rep(b'else {const L=Math.max(1,Math.hypot(input.x,input.y)),dx=',b'else if(wcPlayerImpact(dt,peers.values(),geoClear)){input.fire=false;}else {const L=Math.max(1,Math.hypot(input.x,input.y)),dx=')
    return source
HTML=_wc_vehicle_patch(HTML)
PEACEFUL_HTML=_wc_vehicle_patch(PEACEFUL_HTML)

# Natural land, dense streamed grass, urban gap infill and world-space sun shadows.
def _wc_landscape_patch(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1: raise RuntimeError('Landscape anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    def span(start,end,new):
        nonlocal source
        a=source.index(start);z=source.index(end,a)
        source=source[:a]+new+b'\n'+source[z:]
    js=Path(__file__).with_name('wc_landscape.js').read_bytes()
    rep(b'class Mesh{',js+b'\nclass Mesh{')
    rep(b'return {b,n:this.v.length/10,wcOriginal:this.wcOriginal}',b'return {b,n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:wcSurfaceTriangles(this.v)}')
    # Mark grass on the actual terrain (sand and paved ground remain unchanged).
    rep(b'm.tri(pt(a),pt(c),pt(b),col,33.1);else m.tri(pt(a),pt(b),pt(c),col,33.1)',b'm.tri(pt(a),pt(c),pt(b),col,6);else m.tri(pt(a),pt(b),pt(c),col,6)')
    rep(b'[.31,.41,.35]][region],33.1)',b'[.31,.41,.35]][region],6)')
    rep(b'const colors=[[.61,.64,.50],[.62,.65,.51],[.60,.63,.49]];',b'const colors=[[.35,.47,.25],[.38,.49,.27],[.34,.46,.25]];')
    rep(b'colors[(i+j)%3],33.1);',b'colors[(i+j)%3],6);')
    # Remove the old fixed city-centre-only grass patch grids, including misplaced blades.
    span(b'for(let X=-360;X<176;X+=32)for(let Z=-360;Z<360;Z+=32){',b'const street=new Mesh(),placed=[];',b'// Grass is streamed around the camera everywhere using the completed world geometry.')
    rep(b'const wcLateAccess=wcAttachLateHomes(',b'const wcDoorReserve=wcSpatialBuildings([...extraBuildings,...shops].filter(o=>o.door),o=>[o.door.x-2,o.door.z-2,o.door.x+2,o.door.z+2]);const wcTreeReserve=wcSpatialBuildings(usableProps.filter(o=>o.kind==="tree"),o=>[o.x-1,o.z-1,o.x+1,o.z+1]);const wcGapCount=wcClassicInfill(region,roads,blocks,chunks,roadDist,(x,z,r)=>wcTreeReserve(x,z,r).some(o=>Math.hypot(x-o.x,z-o.z)<r+.7)||airportReserved(x,z,r)||parkReserved(x,z,r)||beachReserved(x,z,r)||wcDoorReserve(x,z,r).some(o=>Math.abs(x-o.door.x)<r+2&&Math.abs(z-o.door.z)<r+2));const wcLateAccess=wcAttachLateHomes(')
    rep(b'const cityShadows=shadeMesh.upload();return {wcHouseAudit,',b'const cityShadows=shadeMesh.upload(),wcGround=wcClassicGround(region,ground,chunks,detailChunks,streetMesh,blocks,roads,[...shops,...extraBuildings],(x,z)=>airportReserved(x,z,.1)||beachReserved(x,z,.1),boxHit,roadDist);return {wcGround,wcGapCount,wcHouseAudit,')
    rep(b'}draw(ground);cc84DrawPark();',b'}draw(ground);wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,quality);cc84DrawPark();')
    rep(b'let old=regionWorld,next=',b'wcGrassClassic.clear();let old=regionWorld,next=')
    # Streamed tiles use the same gap rules, exact building/water masks, and a per-tile ground sampler.
    rep(b'function build(tile){const b=tile.bounds,',b'function build(tile){tile.wcGapCount=wcGeoInfill(tile);const b=tile.bounds,')
    rep(b'if(mesh.v.length||mesh.wcOriginal?.length)tile.meshes.push(mesh.upload());bound=null;',b'if(mesh.v.length||mesh.wcOriginal?.length)tile.meshes.push(mesh.upload());tile.wcGround=wcGeoGround(tile,tile.meshes);bound=null;')
    # Grass colouring shares a world-space decay field for distant ground and actual individual blades.
    span(b'if(M>5.5&&M<6.5){float grassDetail=',b'if(M>6.5&&M<7.5)',br'''if(M>5.5&&M<6.5){float decay=clamp((.5+.24*sin(P.x*.117+sin(P.z*.097)*2.)+.18*cos(P.z*.173-P.x*.061)+.08*sin((P.x+P.z)*.59)-.29)/.39,0.,1.);float nearGrass=1.-smoothstep(8.,75.,length(eye-P));float tuft=noise2(P.xz*4.2);float fine=noise2(P.xz*vec2(23.,31.));vec3 live=mix(vec3(.21,.36,.115),vec3(.39,.52,.21),tuft);vec3 dead=mix(vec3(.125,.105,.047),vec3(.30,.23,.095),tuft);if(M<6.25){col=mix(live,dead,decay)*(.82+.31*mix(.5,fine,nearGrass))*light;}else{col=C*tint*(.81+.22*tuft)*light;}col*=.93+.09*max(0.,dot(n,sunDirection));}''')
    rep(b'if(m>35.05&&m<35.25){float a=',b'if(m>6.25&&m<6.5){float a=localP.y*.2+dot(mod(P.xz,vec2(128.)),vec2(.31,.27))+ivWindTime*2.7;float amp=clamp(localP.y,0.,.26)*.23*ivWindStrength;P.x+=sin(a)*amp;P.z+=cos(a*.83)*amp*.55;}if(m>35.05&&m<35.25){float a=')
    rep(b'col*=mix(vec3(.50,.62,.75),vec3(1.),vis);if(interiorLight>.5)',b'col*=mix(vec3(.50,.62,.75),vec3(1.),vis);if(M>5.5&&M<6.5)col*=mix(vec3(.91,.87,.70),vec3(1.),vis);if(interiorLight>.5)')
    # Keep sun shadows active on supported devices at low FPS; lower refresh frequency instead of disabling.
    rep(b'if(blocked||!supported||quality===1||!Number.isFinite(fps)||!Number.isFinite(scale))return false;\n return previous?fps>=30&&scale>=.59:fps>=37&&scale>=.67;',b'if(blocked||!supported||!Number.isFinite(fps)||!Number.isFinite(scale))return false;\n return true;')
    rep(b'elapsed>(fps<45?230:115)||movement>4.5',b'elapsed>(fps<24?360:fps<38?200:100)||movement>2.8')
    rep(b'function prepareShadows(c,inside){',b'function prepareShadows(c,inside,world=null){')
    rep(b'let p=sleepExterior()?home:actor(),now=performance.now(),g=shadowGPU;',b'let p=world?world.p:sleepExterior()?home:actor(),now=performance.now(),g=shadowGPU,worldKey=world?world.key:regionIndex;')
    rep(b'shadowRegion!==regionIndex,ccIVWasShadowReady,fps)',b'shadowRegion!==worldKey,ccIVWasShadowReady,fps)')
    rep(b'shadowRegion=regionIndex;shadowStamp=now;',b'shadowRegion=worldKey;shadowStamp=now;')
    rep(b'let r=67,n=1,f=200,ortho=',b'let r=quality===3?64:53,n=1,f=235,ortho=')
    rep(b'try{for(let o of chunks)if(!o.farScenery',b'try{if(world){world.casters(center);}else{for(let o of chunks)if(!o.farScenery')
    rep(b'drawStreetProps(p,65);}finally{gl.bindFramebuffer',b'drawStreetProps(p,65);}}finally{gl.bindFramebuffer')
    rep(b'for(let o of chunks)if(!o.farScenery&&!o.allEntries&&Math.hypot(o.x-center[0],o.z-center[2])<115)',b'for(let o of chunks)if(!o.farScenery&&!o.allEntries&&Math.hypot(o.x-center[0],o.z-center[2])<135)')
    # Avoid detaching shadow from wall/ground contact; broaden the soft penumbra only with blocker distance.
    rep(b'mix(.018,.055,1.-clamp(dot(n,sunDirection),0.,1.))',b'mix(.018,.045,1.-clamp(dot(n,sunDirection),0.,1.))')
    rep(b'float bias=.00038+.00115*(1.-incidence);float texel=max(.0004,ccIVShadowTexel);',b'''float bias=.00025+.00065*(1.-incidence);float texel=max(.0004,ccIVShadowTexel);
    vec3 rowX=vec3(shadowVP[0].x,shadowVP[1].x,shadowVP[2].x),rowY=vec3(shadowVP[0].y,shadowVP[1].y,shadowVP[2].y),rowZ=vec3(shadowVP[0].z,shadowVP[1].z,shadowVP[2].z);
    vec3 plane=vec3(dot(rowX,n)/max(dot(rowX,rowX),1.e-8),dot(rowY,n)/max(dot(rowY,rowY),1.e-8),dot(rowZ,n)/max(dot(rowZ,rowZ),1.e-8));
    vec2 grad=abs(plane.z)>.001?clamp(-plane.xy/plane.z,vec2(-2.),vec2(2.)):vec2(0.);''')
    rep(b'float d=shadowDepth(texture2D(shadowTex,uv.xy+vec2(float(bx),float(by))*texel*2.));float blocked=1.-step(uv.z-bias,d);blocker+=d*blocked;',b' vec2 off=vec2(float(bx),float(by))*texel*2.;float d=shadowDepth(texture2D(shadowTex,uv.xy+off));float blocked=1.-step(uv.z+dot(grad,off)-bias,d);blocker+=(d-dot(grad,off))*blocked;')
    rep(b'float radius=mix(.85,3.1,smoothstep(.001,.036,separation)*step(.5,blockerCount));',b'float radius=mix(.75,3.2,smoothstep(.001,.043,separation)*step(.5,blockerCount));')
    rep(b'float d=shadowDepth(texture2D(shadowTex,uv.xy+vec2(float(i),float(j))*radius*texel));float weight=(2.-abs(float(i)))*(2.-abs(float(j)));sum+=weight*step(uv.z-bias,d);',b'vec2 off=vec2(float(i),float(j))*radius*texel;float d=shadowDepth(texture2D(shadowTex,uv.xy+off));float weight=(2.-abs(float(i)))*(2.-abs(float(j)));sum+=weight*step(uv.z+dot(grad,off)-bias,d);')
    # Geo mode previously unconditionally disabled the shadow map. Reuse the same real shadow pass.
    rep(b'SUN=light.sun;const wcP2Frame=wcP2Begin(c,w,h,false);',b'''SUN=light.sun;ivBindLandscapeWind();geoY=0;const wcGeoShadow=prepareShadows(c,false,{p,key:'geo:'+tiles.size,casters(center){for(const t of tiles.values()){const b=t.bounds;if(center[0]<b[0]-180||center[0]>b[2]+180||center[2]<b[1]-180||center[2]>b[3]+180)continue;for(const m of t.meshes)draw(m);}for(const a of cars)if(D(a,p)<75){geoY=heightAt(a.x,a.z)+(a===car?flightHeight+geoStuntHeight:0);drawCarDamage(a);geoY=0;}if(!car){geoY=heightAt(player.x,player.z);human(player,walkPhase);geoY=0;}}});const wcP2Frame=wcP2Begin(c,w,h,false);''')
    rep(b'gl.uniform1f(U.shadowPass,0);gl.uniform1f(U.shadowOn,0);cinematicSky(c,w,h,false);',b'gl.uniform1f(U.shadowPass,0);gl.uniform1f(U.shadowOn,wcGeoShadow?1:0);cinematicSky(c,w,h,false);')
    rep(b'drawGeoLife(t,p,performance.now());}drawGeoRamps(p);',b'drawGeoLife(t,p,performance.now());}wcGrassGeo.draw(Array.from(tiles.keys()).sort().join("|"),c.e[0],c.e[2],(x,z)=>{const t=need(x,z);return t?.wcGround?t.wcGround(x,z):null;},quality);drawGeoRamps(p);')
    return source


# Phase 2: capture after auxiliary shadows/probes, resolve after all geometry
# wrappers. Patch both the original and the streamed geo renderer.
def _wc_phase2_patch(source):
    start=b'function render(){'
    end=b'\nfunction syncCrosshair(){'
    capture=b"let realShadows=prepareShadows(c,inside||scene==='airbrief'||scene==='boarding');"
    projection=b'gl.uniformMatrix4fv(U.vp,false,mul(projection(w/h,c.fov,c.off),look(c.e,c.t)));'
    if source.count(start)!=1 or source.count(end)!=1:
        raise RuntimeError('Phase 2 render anchors changed')
    a=source.index(start); b=source.index(end,a)
    body=source[a:b]
    if body.count(capture)!=1 or body.count(projection)!=1:
        raise RuntimeError('Phase 2 render capture anchors changed')
    body=body.replace(capture,capture+b'const wcP2Frame=wcP2Begin(c,w,h,inside);',1)
    vp=b'gl.uniformMatrix4fv(U.vp,false,wcP2Frame?wcP2Frame.vp:mul(projection(w/h,c.fov,c.off),look(c.e,c.t)));'
    body=body.replace(projection,vp,1)
    source=source[:a]+body+source[b:]
    geo=b'SUN=light.sun;gl.viewport(0,0,w,h);'
    if source.count(geo)!=1 or not source[source.index(geo):].startswith(geo):
        raise RuntimeError('Phase 2 geo capture anchor changed')
    a=source.index(geo); b=source.index(b'geoY=0;}};',a)+len(b'geoY=0;}};')
    body=source[a:b]
    if body.count(projection)!=1:
        raise RuntimeError('Phase 2 geo projection anchor changed')
    body=body.replace(geo,b'SUN=light.sun;const wcP2Frame=wcP2Begin(c,w,h,false);gl.viewport(0,0,w,h);',1).replace(projection,vp,1)
    source=source[:a]+body+source[b:]
    # Do not place declarations inside the hot-reloadable Phase 1 function slot.
    slot=b'const ivFinishVS=' if b'const ivFinishVS=' in source else start
    a=source.index(slot)
    shader=Path(__file__).with_name('photorealism_phase2.js').read_bytes()+b'\n'+Path(__file__).with_name('photorealism_phase3.js').read_bytes()
    source=source[:a]+shader+b'\n'+source[a:]
    end=source.rfind(b'</body>')
    if end<0: raise RuntimeError('Phase 2 install anchor missing')
    return source[:end]+b'<script>\nwcP2Install();\n</script>\n'+source[end:]

HTML=_wc_phase2_patch(HTML)
PEACEFUL_HTML=_wc_phase2_patch(PEACEFUL_HTML)
HTML=_wc_landscape_patch(HTML)
PEACEFUL_HTML=_wc_landscape_patch(PEACEFUL_HTML)

# Complete city horizon, continuous streaming, fine urban props and dual-resolution sun shadows.
def _wc_city_continuity_patch(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1: raise RuntimeError('Continuity anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    def span(start,end,new):
        nonlocal source
        a=source.index(start);z=source.index(end,a)
        source=source[:a]+new+b'\n'+source[z:]
    js=Path(__file__).with_name('wc_city_continuity.js').read_bytes()
    rep(b'class Mesh{',js+b'\nclass Mesh{')
    # Complementary dither: matching near geometry and low-detail buildings cover one another.
    rep(b'float vis=1.-smoothstep(cc45Fade.x,cc45Fade.y,length(P.xz-eye.xz));float pattern=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));if(vis<=pattern)discard;',b'float vis=1.-smoothstep(abs(cc45Fade.x),cc45Fade.y,length(P.xz-eye.xz));float pattern=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));if(cc45Fade.x<0.){if(pattern<vis)discard;}else if(vis<=pattern)discard;')
    rep(b'const cityShadows=shadeMesh.upload(),wcGround=wcClassicGround(',b'''const wcStreetNear=wcSpatialBuildings(blocks.filter(o=>o.w>1&&o.d>1),wcRectBounds),wcMicro=wcStreetDetails(roads,{available:(x,z,onRoad)=>(region!==0||cc34Land(x,z))&&!wcStreetNear(x,z,.1).some(o=>boxHit(x,z,.13,o))&&(onRoad?roadDist(x,z)<.06:roadDist(x,z)>.25&&roadDist(x,z)<1.70)&&!airportReserved(x,z,.1)&&!parkReserved(x,z,.1)&&!beachReserved(x,z,.1)});detailChunks.push(...wcMicro.chunks);const wcHorizon=wcHorizonBuild(blocks),cityShadows=shadeMesh.upload(),wcGround=wcClassicGround(''')
    rep(b'return {wcGround,wcGapCount,wcHouseAudit,',b'return {wcHorizon,wcStreetDetailCount:wcMicro.count,wcGround,wcGapCount,wcHouseAudit,')
    rep(b'...old.detailChunks.map(c=>c.m),...old.shops',b'...old.detailChunks.map(c=>c.m),...(old.wcHorizon||[]).map(c=>c.m),...old.shops')
    rep(b'{const r=cc37DrawDistance();for(let o of chunks){if(o.farScenery||o.allEntries){cc45Range();draw(o.m);continue;}const far=r+(o.skyline?125:o.cc37Suburb?40:0);if(!cc45Chunk(o,c,far,100))continue;cc45Range(Math.max(80,far-85),far);draw(o.m);}cc45Range();}',b'{const r=cc37DrawDistance(),start=Math.max(92,r-48),end=r+28;wcDrawHorizon(regionWorld,c,r);for(let o of chunks){if(o.farScenery||o.allEntries){cc45Range();draw(o.m);continue;}if(!cc45Chunk(o,c,end,110))continue;cc45Range(start,end);draw(o.m);}cc45Range();}')
    # Match distance clipping to true world visibility, then haze unobtrusively into the sky.
    rep(b'f=scene===\'flight\'?2300:650;',b'f=scene===\'flight\'?2300:1050;')
    rep(b'uniform float light;uniform float fogFar;',b'uniform float light;uniform float fogFar,wcStreamHorizon;')
    rep(b'float sunAmt=pow(max(0.,dot(normalize(P-eye),sunDirection)),6.);',b'if(interiorLight<.5){float horizonLimit=wcStreamHorizon>0.?wcStreamHorizon:950.;fog=max(fog,smoothstep(max(8.,horizonLimit*.56),horizonLimit,length(P.xz-eye.xz)));}float sunAmt=pow(max(0.,dot(normalize(P-eye),sunDirection)),6.);')
    rep(b'vec3 outc=mix(col,haze,clamp(fog,0.,.94));',b'vec3 outc=mix(col,haze,clamp(fog,0.,1.));')
    rep(b"'shadowVP','shadowOn','shadowPass','interiorLight','sunDirection','wcLamp[0]']",b"'shadowVP','shadowOn','shadowPass','interiorLight','sunDirection','wcLamp[0]','wcNearShadowTex','wcNearShadowVP','wcNearShadowTexel','wcNearShadowOn','wcFarShadowSpan','wcStreamHorizon']")
    # Earlier priority and retention of visible tiles. Slow data sources fade into sky, never a fabricated city.
    span(b'function stream(x,z){',b'async function pump(){',br'''function stream(x,z){if(!template)return;let [tx,ty]=tileXY(x,z,14),v=car?.v||0,a=car?.a||yaw||0;
 const plan=wcStreamPlan(tx,ty,x,z,Math.sin(a)*v*7,Math.cos(a)*v*7,tileBounds),desired=new Set(plan.map(q=>q.k)),priority=new Map(plan.map(q=>[q.k,q.priority]));
 for(const q of plan)enqueue(q.tx,q.ty,14);
 for(let i=requests.length-1;i>=0;i--)if(requests[i].z===14&&!desired.has(requests[i].k))requests.splice(i,1);
 requests.sort((a,b)=>(a.z===14?priority.get(a.k)??10000:20000)-(b.z===14?priority.get(b.k)??10000:20000));
 if(mapOpen||overviewTiles.size===0){const u=tileXY(range[0],range[2],11),v=tileXY(range[1],range[3],11);for(let i=u[0];i<=v[0];i++)for(let j=u[1];j<=v[1];j++)enqueue(i,j,11);}
 pump();
 const ready=plan.every(q=>tiles.has(q.k));
 for(const [k,t] of tiles){if(desired.has(k))continue;const d=Math.max(Math.abs(t.tx-tx),Math.abs(t.ty-ty));if((ready&&d>1)||(tiles.size>16&&d>2)){wcFacilityCancelTile(t);wcFurnitureDisposeTile(t);for(const m of t.meshes){if(bound===m)bound=null;gl.deleteBuffer(m.b);}tiles.delete(k);}}
}''')
    rep(b'gl.uniform1f(U.fogFar,600);',b'gl.uniform1f(U.fogFar,650);const [wcTx,wcTy]=tileXY(c.e[0],c.e[2],14);gl.uniform1f(U.wcStreamHorizon,wcLoadedViewDistance(c.e[0],c.e[2],wcTx,wcTy,(X,Z)=>tiles.has(key(X,Z,14)),tileBounds));')
    rep(b'let realShadows=prepareShadows(c,inside||scene===\'airbrief\'||scene===\'boarding\');',b'gl.uniform1f(U.wcStreamHorizon,0);let realShadows=prepareShadows(c,inside||scene===\'airbrief\'||scene===\'boarding\');')
    rep(b'if(p.x<b[0]-700||p.x>b[2]+700||p.z<b[1]-700||p.z>b[3]+700)continue;',b'if(p.x<b[0]-1050||p.x>b[2]+1050||p.z<b[1]-1050||p.z>b[3]+1050)continue;')
    # Apply the same street details to every downloaded tile; avoid neighbouring-tile duplicates.
    rep(b'tile.wcGround=wcGeoGround(tile,tile.meshes);bound=null;',b'''tile.wcGround=wcGeoGround(tile,tile.meshes);const wcDetailRoad=wcRoadLocal(wcRoadSegments(tile.roads)),wcDetailNear=wcSpatialBuildings(tile.buildings,f=>f.b),wcTileMicro=wcStreetDetails(tile.roads,{surface:(x,z,onRoad)=>onRoad?.026:.009,available:(x,z,onRoad)=>x>tile.bounds[0]+1&&x<tile.bounds[2]-1&&z>tile.bounds[1]+1&&z<tile.bounds[3]-1&&!waterFeature(tile,x,z)&&!wcDetailNear(x,z,.2).some(f=>inside(x,z,f.rings))&&(onRoad?wcDetailRoad(x,z).some(r=>wcRoadDistance(x,z,r)<r.w/2):wcDetailRoad(x,z).reduce((d,r)=>Math.min(d,wcRoadDistance(x,z,r)-r.w/2),Infinity)>.15&&wcDetailRoad(x,z).some(r=>wcRoadDistance(x,z,r)<r.w/2+1.05))});tile.wcDetailCount=wcTileMicro.count;tile.meshes.push(...wcTileMicro.chunks.map(o=>o.m));bound=null;''')
    # Replace square PCF with a circular filter and real two-resolution cascades.
    span(b'float sunVisibility(vec3 p,vec3 n){',b'float hash2(vec2 v)',Path(__file__).with_name('wc_soft_shadows.glsl').read_bytes())
    rep(b'function initShadow(){try{const size=cc44Backend.modern?2048:1536,tex=',b'function initShadow(requested=0){try{const size=requested||(cc44Backend.modern?2048:1536),tex=')
    span(b'function prepareShadows(c,inside,world=null){',b'shadowGPU=preciseFragments',Path(__file__).with_name('wc_soft_shadows.js').read_bytes())
    # P2 can allocate post-processing textures on unit 5 after shadow preparation.
    rep(b'const wcP2Frame=wcP2Begin(c,w,h,inside);',b'const wcP2Frame=wcP2Begin(c,w,h,inside);wcBindNearShadowTexture();')
    rep(b'const wcP2Frame=wcP2Begin(c,w,h,false);',b'const wcP2Frame=wcP2Begin(c,w,h,false);wcBindNearShadowTexture();')
    return source
HTML=_wc_city_continuity_patch(HTML)
PEACEFUL_HTML=_wc_city_continuity_patch(PEACEFUL_HTML)

# Selected engine runtime integration, after all legacy patch anchors have been applied.
def _wc_selected_engine(source):
    names=('engine_world_runtime.js','engine_asset_runtime.js','engine_geometry_runtime.js',
           'engine_physics_runtime.js','engine_mesh_query.js','engine_motion_runtime.js','engine_scene_runtime.js')
    runtime=b'\n'.join(Path(__file__).with_name(name).read_bytes() for name in names)+b'\n'
    anchor=b'function wcV12DecodeGLB(buffer){' if b'function wcV12DecodeGLB(buffer){' in source else b'class Mesh{'
    if source.count(anchor)!=1: raise RuntimeError('Selected engine runtime anchor mismatch')
    source=source.replace(anchor,runtime+anchor,1)

    # Keep legacy queries for mutable prop lists; the building collider list is indexed once.
    old=b'function cc36Nearby(list,x,z,r=1){'
    new=b"""function cc36Nearby(list,x,z,r=1){
 let staticList=false;try{staticList=list===blocks;}catch(_){} // region construction precedes the global blocks binding
 if(!staticList)return wcLegacyNearby(list,x,z,r);
 const nearby=cc36Nearby.engineIndex||(cc36Nearby.engineIndex=WCGeometry.createNearbyIndex(WCWorldRuntime.SpatialGrid,{cell:32}));
 return nearby(list,x,z,r);
}
function wcLegacyNearby(list,x,z,r=1){"""
    if source.count(old)!=1: raise RuntimeError('Selected collision query anchor mismatch')
    source=source.replace(old,new,1)

    # Preserve door, sidewalk, prop and one-way movement semantics; split long displacements.
    old=b'function movePerson(p,dx,dz){if(ivAutoDoor(p,dx,dz))return;'
    new=b"""function movePerson(p,dx,dz){
 if(!Number.isFinite(dx)||!Number.isFinite(dz))return;
 if(ivAutoDoor(p,dx,dz))return;
 if(Math.hypot(dx,dz)<=.18){wcEngineMoveStep(p,dx,dz);return;}
 let stopped=false;
 WCMotion.substepWalk(p,dx,dz,(actor,x,z)=>{
  if(stopped)return;
  const ox=actor.x,oz=actor.z;
  wcEngineMoveStep(actor,x,z);
  if(actor.x===ox&&actor.z===oz)stopped=true;
 });
}
function wcEngineMoveStep(p,dx,dz){"""
    if source.count(old)!=1: raise RuntimeError('Selected movement anchor mismatch')
    source=source.replace(old,new,1)

    # Upgrade only the native GLB adapter. Original prepacked city assets use their existing path.
    if b'function wcV12DecodeGLB(buffer){' in source:
        a=source.index(b'function wcV12DecodeGLB(buffer){')
        b=source.index(b'function wcV12DrawAsset(',a)
        source=source[:a]+b"""function wcV12DecodeGLB(buffer){return WCAssets.parseGLB(buffer);}
function wcV12Geometry(buffer){return WCAssets.decodeGeometry(buffer).geometry;}
function wcV12DisposeMesh(mesh){if(bound===mesh)bound=null;if(mesh?.b)gl.deleteBuffer(mesh.b);}
function wcV12UploadGLB(buffer){
 const transaction=WCGeometry.createUploadTransaction(wcV12NativeMesh,wcV12DisposeMesh);
 return WCScene.uploadScene(buffer,WCAssets.decodeGeometry,transaction);
}
const wcV12AssetPool=WCWorldRuntime.createAssetPool(
 url=>fetch(url).then(r=>WCGeometry.boundedResponse(r)).then(wcV12UploadGLB),
 parts=>{for(const part of parts)wcV12DisposeMesh(part.mesh);}
);
const wcV12AssetCache=new Map();
function wcV12LoadAsset(url){
 const old=wcV12AssetCache.get(url);if(old)return old.promise;
 const lease=wcV12AssetPool.acquire(url);
 wcV12AssetCache.set(url,lease);
 lease.promise.catch(()=>{if(wcV12AssetCache.get(url)===lease){wcV12AssetCache.delete(url);lease.release();}});
 return lease.promise;
}
function wcV12ReleaseAsset(url){
 const lease=wcV12AssetCache.get(url);if(!lease)return false;
 wcV12AssetCache.delete(url);lease.release();return true;
}
function wcV12ChunkStreamer(entries,options={}){
 return WCWorldRuntime.createWorldStreamer(entries,wcV12AssetPool,wcV12DrawAsset,options);
}
"""+source[b:]
    return source

HTML=_wc_selected_engine(HTML)
PEACEFUL_HTML=_wc_selected_engine(PEACEFUL_HTML)


# Vehicle-entry branch fix: only the local simulation in the normal game mode.
_WC_ENTRY_RIG="// Arm repair: reuse the ORIGINAL mesh, shoulder/elbow/wrist/hand joint hierarchy\n// and vertex bone IDs. No approximate position-based vertex stretching.\nfunction studioArmAngles(clip,phase,mode,amount,elapsed){\n const result={},q=phase*Math.PI*2,t=elapsed;\n for(const sg of [1,-1]){\n   const sh=sg===1?2:5,el=sh+1,hand=sh+2,wr=sg===1?14:15;\n   const set=(a,b,c,d)=>{result[sh]=a;result[el]=b;result[wr]=c||[0,0,0];result[hand]=d||[0,0,0];};\n   const rest=()=>set([0,-sg*5,-sg*(63+2*Math.sin(t*2+sg))],[0,-sg*7,sg*7],[0,0,sg*3]);\n   rest();\n   if(mode==='stand'){\n     if(!['idle','walk','run'].includes(clip))return null; // original baked action clips remain intact\n     if(clip==='walk'||clip==='run'){\n       const swing=Math.sin(q)*sg,amp=clip==='walk'?26:48;\n       set([0,-sg*swing*amp,-sg*(61+5*Math.cos(q))],\n           [0,-sg*(15+24*Math.max(0,swing)),sg*(10+7*Math.cos(q))],\n           [0,sg*8*swing,sg*4]);\n     }\n   }else if(mode==='ambientWave'){\n     if(sg===1){\n       set([0,-12,-12],[0,-6,104+13*Math.sin(t*7)],\n           [0,8*Math.sin(t*7),26*Math.sin(t*7)],[0,0,5*Math.sin(t*7)]);\n     }\n   }else if(mode==='ambientPhone'){\n     if(sg===1){\n       set([0,-8,-4],[0,-5,146+3*Math.sin(t*2.7)],\n           [0,-13,-5]);\n     }else{\n       const h=Math.sin(t*3);\n       set([0,8,-sg*56],[0,sg*-(12+10*h),sg*(12+10*h)]);\n     }\n   }else if(mode==='ambientChat'){\n     const h=Math.sin(t*3.6+sg*.7),beat=Math.sin(t*5.2+sg*1.7);\n     set([0,-sg*(34+12*h),-sg*(35+13*beat)],\n         [0,-sg*(12+9*beat),sg*(66+24*h)],\n         [0,sg*12*h,sg*15*beat]);\n   }else if(mode==='wipe'){\n     if(sg===1){\n       const wipe=Math.sin(t*5.8);\n       set([0,-24-8*wipe,6+7*wipe],[0,-18,130+12*wipe],[0,11*wipe,-15]);\n     }\n   }else if(mode==='ambientLook'){\n     if(sg===1)set([0,-27,-25],[0,-18,106+12*Math.sin(t*2)],[0,0,-12]);\n   }else if(mode==='swim'){\n     const f=t*5+(sg===1?0:Math.PI);\n     set([0,-sg*(65*Math.cos(f)),sg*(16+63*Math.sin(f))],\n         [0,-sg*18,sg*(24+28*Math.max(0,Math.sin(f)))],[0,sg*8,0]);\n   }else if(mode==='carDoor'||mode==='carClose'){\n     if(sg===1)set([0,-72,-8],[0,-12,16],[0,0,5]);\n   }else if(mode==='carPull'){\n     set([0,-sg*(72-26*amount),-sg*(12+10*amount)],[0,-sg*12,sg*(18+42*amount)]);\n   }else if(mode==='carStep'){\n     set([0,-sg*(35+20*amount),-sg*(48-12*amount)],[0,-sg*15,sg*42]);\n   }else if(mode==='carSeat'||mode==='carDriver'){\n     set([0,-sg*67,-sg*15],[0,-sg*10,sg*40]);\n   }else if(mode==='seat'||mode==='entry'){\n     const a=mode==='seat'?1:amount;\n     set([0,-sg*(5+48*a),-sg*(63-23*a)],[0,-sg*(7+22*a),sg*(7+65*a)]);\n   }else if(mode==='action'){\n     set([0,-sg*(20+25*amount),-sg*(55-32*amount)],[0,-sg*22,sg*(45+38*amount)]);\n   }else if(mode==='land'){\n     set([0,-sg*(10+40*amount),-sg*(63-22*amount)],[0,-sg*20,sg*(7+40*amount)]);\n   }else return null; // jump and lying retain their original baked / whole-body motion\n }\n return result;\n}\nfunction applyArmPose(m,v,clip,phase,mode,amount,elapsed){\n const angles=studioArmAngles(clip,phase,mode,amount,elapsed);\n if(!angles||!m.originalJoints)return;\n const bones=m.originalJoints,read=i=>[v[i*10],v[i*10+1],v[i*10+2]],\n anchor=read(m.anchorStart),restAnchor=m.rest[m.anchorStart];\n const axes=[1,2,3].map(i=>norm(sub(read(m.anchorStart+i),anchor)));\n // Matrix columns: direction; exact affine hierarchy from the game rig.\n const mul=(a,b)=>[a[0][0]*b[0]+a[1][0]*b[1]+a[2][0]*b[2],a[0][1]*b[0]+a[1][1]*b[1]+a[2][1]*b[2],a[0][2]*b[0]+a[1][2]*b[1]+a[2][2]*b[2]];\n const rot=(v,r)=>{let [x,y,z]=v,[a,b,c]=r.map(k=>k*Math.PI/180),co=Math.cos(a),si=Math.sin(a);[y,z]=[y*co-z*si,y*si+z*co];co=Math.cos(b);si=Math.sin(b);[x,z]=[x*co+z*si,-x*si+z*co];co=Math.cos(c);si=Math.sin(c);return [x*co-y*si,x*si+y*co,z];};\n const matrices={},origins={};\n for(const chain of [[2,3,14,4],[5,6,15,7]]){\n   for(let i=0;i<chain.length;i++){\n     const j=chain[i],parent=chain[i-1],r=angles[j]||[0,0,0],\n       parentAxes=i?matrices[parent]:axes,\n       parentPos=i?origins[parent]:anchor,\n       parentRest=i?bones[parent].o:restAnchor;\n     const local=[[1,0,0],[0,1,0],[0,0,1]].map(a=>rot(a,r));\n     matrices[j]=local.map(a=>mul(parentAxes,a));\n     const d=mul(parentAxes,sub(bones[j].o,parentRest));\n     origins[j]=parentPos.map((a,k)=>a+d[k]);\n   }\n }\n // The entire bread segment, its end cap and wrist move together; normals rotate too.\n // Only the original arm-bone vertices are touched; face and body remain game-original.\n if(!m.armVertices){m.armVertices=[];for(let i=0;i<m.n;i++)if([2,3,4,5,6,7,14,15].includes(m.bones[i]))m.armVertices.push(i);}\n for(const i of m.armVertices){\n   const b=m.bones[i],mat=matrices[b],org=origins[b],rr=m.rest[i],joint=bones[b].o,k=i*10,\n     px=rr[0]-joint[0],py=rr[1]-joint[1],pz=rr[2]-joint[2],n=m.restNormals[i];\n   for(let a=0;a<3;a++){\n      v[k+a]=org[a]+mat[0][a]*px+mat[1][a]*py+mat[2][a]*pz;\n      v[k+3+a]=mat[0][a]*n[0]+mat[1][a]*n[1]+mat[2][a]*n[2];\n   }\n }\n m.armOrigins=origins; // also useful for positioning a hand prop and verifying poses\n}\n\nfunction applyCarLegs(m,v,mode,amount){\n if(!['carStep','carSeat','carClose','carDriver'].includes(mode))return;\n const sit=mode==='carStep'?clamp((amount-.45)/.55,0,1):1,\n step=mode==='carStep'?Math.sin(clamp(amount,0,1)*PI):0;\n const bones=m.originalJoints, matrices={},origins={};\n const rx=a=>[[1,0,0],[0,Math.cos(a),Math.sin(a)],[0,-Math.sin(a),Math.cos(a)]];\n const mul=(a,b)=>a[0].map((_,k)=>a[0][k]*b[0]+a[1][k]*b[1]+a[2][k]*b[2]);\n for(const [side,chain] of [[1,[8,9,16,10]],[-1,[11,12,17,13]]]){\n   const lift=side===1?step:step*.35;\n   const angles=[-1.47*sit-.85*lift,1.40*sit+1.25*lift,-.06*sit,-.07*lift];\n   for(let j=0;j<chain.length;j++){\n     let id=chain[j],prev=chain[j-1],r=rx(angles[j]),p=bones[id].o;\n     if(!j){matrices[id]=r;origins[id]=p.slice();}\n     else{matrices[id]=r.map(col=>mul(matrices[prev],col));let q=mul(matrices[prev],sub(p,bones[prev].o));origins[id]=q.map((v,k)=>v+origins[prev][k]);}\n   }\n }\n for(let i=0;i<m.n;i++){const id=m.bones[i],mat=matrices[id];if(!mat)continue;const xyz=mul(mat,sub(m.rest[i],bones[id].o)),n=mul(mat,m.restNormals[i]),k=i*10;\n    for(let d=0;d<3;d++){v[k+d]=origins[id][d]+xyz[d];v[k+d+3]=n[d];}\n }\n}\n"
_WC_ENTRY_RUNTIME="function beginVehicleEntry(c){\n if(vehicleEntry||car||roomAt||!['traffic','park'].includes(c.mode))return false;\n if(Math.abs(c.v||0)>3.2){notice('Warte, bis das Auto langsamer wird');return false;}\n const occupied=c.mode==='traffic',stand=carLightPoint(c,1.60,.05),route=entryRoute(c,stand);\n if(!route){notice('Geh zur linken Fahrertür');return false;}\n const pullStand=carLightPoint(c,2.16,.05);\n const escape=occupied?[carLightPoint(c,2.7,-1.02),carLightPoint(c,2.45,1.15),carLightPoint(c,2.15,-1.7)].find(p=>clearWalk(p.x,p.z)&&entryPathClear(stand,p)):null;\n if(occupied&&(!escape||!clearWalk(pullStand.x,pullStand.z)||!entryPathClear(stand,pullStand))){notice('Nicht genug Platz neben der Fahrertür');return false;}\n const pts=[{x:player.x,z:player.z},...route],seat=carLightPoint(c,.43,.20);\n let distance=0;for(let i=1;i<pts.length;i++)distance+=D(pts[i-1],pts[i]);\n let driver=null;if(occupied){let edge=c.e||edges[0];if(!edge)return false;\n driver={...seat,a:c.a,e:edge,s:clamp(c.s||edge.L/2,3,edge.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true};}\n let models=carMesh(!!c.kind,damageLevels(c),true);\n vehicleEntry={c,driver,stand,pullStand,escape,seat,pts,distance,walkTime:Math.max(.12,distance/3.5),t:0,open:0,models,pPose:'walk',pAction:0,pY:0,dSit:1,dY:-.25,dWalk:0};\n release(c);c.crossing=null;c.next=null;c.mode='entry';c.v=0;aim=false;jump=jv=0;resetInput();closeWheel();notice('Zur Fahrertür gehen');return true;\n}\nfunction tickVehicleEntry(dt){\n const e=vehicleEntry;if(!e)return;const c=e.c;if(!cars.includes(c)||roomAt){cancelVehicleEntry();return;}\n clock+=dt;e.t+=dt;const t=e.t-e.walkTime,sm=x=>{x=clamp(x,0,1);return x*x*(3-2*x);},at=(p,a,b,k)=>{p.x=mix(a.x,b.x,k);p.z=mix(a.z,b.z,k);};\n const facing=angle(e.stand,c);\n if(t<0){let d=e.distance*clamp(e.t/e.walkTime,0,1);e.pPose='walk';e.pY=0;for(let i=1;i<e.pts.length;i++){let a=e.pts[i-1],b=e.pts[i],l=D(a,b);if(d<=l||i===e.pts.length-1){at(player,a,b,clamp(d/Math.max(.001,l),0,1));if(l>.01)player.a=angle(a,b);break;}d-=l;}return;}\n const occupied=!!e.driver,openEnd=.90,pullEnd=occupied?2.45:openEnd,seatEnd=pullEnd+2.10,closeEnd=seatEnd+.65;\n if(t<openEnd){\n  at(player,e.stand,e.stand,0);player.a=turn(player.a,facing,dt*12);e.pPose='carDoor';e.pAction=sm(t/.25);\n  e.open=sm((t-.22)/.68);\n  if(t>.22&&!e.doorSound){e.doorSound=true;soundEvent('door');}\n }else if(occupied&&t<pullEnd){\n  const u=sm((t-openEnd)/(pullEnd-openEnd));e.open=1;e.pPose='carPull';e.pAction=u;at(player,e.stand,e.pullStand,u);player.a=facing;\n  const k=sm((t-openEnd-.12)/1.14);at(e.driver,e.seat,e.stand,k);e.dSit=1-k;e.dY=-.25*(1-k);e.driver.a=c.a-Math.PI/2;\n  if(!e.pullNotice){e.pullNotice=true;notice('Fahrer aussteigen lassen');}\n }else if(t<seatEnd){\n  e.open=1;const a=occupied?e.pullStand:e.stand,u=sm((t-pullEnd)/2.10),walk=sm(u/.30),step=sm((u-.30)/.70);\n  if(occupied){const k=sm((t-pullEnd)/1.30);at(e.driver,e.stand,e.escape,k);e.driver.a=angle(e.stand,e.escape);e.dY=0;e.dSit=0;e.dWalk=k<.99?1:0;e.driver.phase+=dt*8;}\n  if(u<.30){at(player,a,e.stand,walk);e.pPose='walk';e.pAction=0;player.a=facing;}\n  else{at(player,e.stand,e.seat,step);e.pPose='carStep';e.pAction=step;player.a=turn(player.a,c.a,dt*8*sm((u-.38)/.40));}\n  e.pY=-.25*sm((u-.65)/.35);\n  if(!e.enterNotice){e.enterNotice=true;notice('Einsteigen');}\n }else{\n  at(player,e.seat,e.seat,0);player.a=c.a;e.pY=-.25;e.pPose='carClose';e.pAction=1;e.open=1-sm((t-seatEnd)/.65);\n  if(occupied){at(e.driver,e.escape,e.escape,0);e.dSit=0;e.dY=0;e.dWalk=0;}\n  if(t>=closeEnd){\n   if(occupied){const driver=e.driver;driver.a=angle(c,driver);driver.driverUntil=clock+5;driver.driverSource={x:c.x,z:c.z};driver.returning=true;driver.formerDriver=true;people.push(driver);\n    if(people.filter(p=>p.formerDriver).length>18){let far=people.filter(p=>p.formerDriver&&D(p,player)>70).sort((a,b)=>D(b,player)-D(a,player))[0];if(far)people.splice(people.indexOf(far),1);}}\n   freeEntryMeshes(e);vehicleEntry=null;finishVehicleEntry(c);notice('Eingestiegen');\n  }\n }\n}\n"
"""Wurst City: local, fail-closed eye/vehicle entry animation patches.
No network, persistence, economy, NPC health or multiplayer authority changes.
"""

def _wc_entry_one(s,a,b):
    if s.count(a)!=1:
        raise ValueError(f'entry patch requires exactly one anchor: {a[:90]!r}, found {s.count(a)}')
    return s.replace(a,b,1)

def _wc_entry_span(s,start,end,new):
    if s.count(start)!=1: raise ValueError(f'entry patch start missing/ambiguous: {start}')
    lo=s.index(start);hi=s.index(end,lo)
    return s[:lo]+new+s[hi:]

def _wc_entry_animation(html):
    s=html.decode('utf-8')
    # Eyes were already fixed on the current development branch.
    lo=s.index('function makeJannick(){');hi=s.index('let jannick=null;',lo)
    rig=s[lo:hi]
    rig=_wc_entry_one(rig,'wcLiving:true,faceStart,faceEnd,anchorStart','wcLiving:true,faceStart,faceEnd,anchorStart,rest:pos,restNormals:nor,originalJoints:joints')
    rig+=_WC_ENTRY_RIG+'\n'
    s=s[:lo]+rig+s[hi:]
    # This applies to locally controlled parked cars and simulated traffic NPCs only.
    s=_wc_entry_one(s,"if(c){if(c.mode==='traffic'){beginVehicleEntry(c);return;}finishVehicleEntry(c);}", "if(c){if(['traffic','park'].includes(c.mode)){beginVehicleEntry(c);return;}finishVehicleEntry(c);}")
    runtime=_WC_ENTRY_RUNTIME+'\n'
    s=_wc_entry_span(s,'function beginVehicleEntry(c)','function driverReact(p,dt)',runtime)
    s=_wc_entry_span(s,'if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){','\n let armed=p===player?', '''if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){
 let e=vehicleEntry;
 if(p===player){
   if(e.pPose==='walk'){draw(model,p.x,0,p.z,p.a,white,bodyScale,0,[e.t*12,0,0,.65],[0,0,0,0],0,face);}
   else{let k=e.pAction||0;draw(model,p.x,e.pY||0,p.z,p.a,white,bodyScale,0,[0,0,0,2],[0,0,1.05,.75*k],0,face);}
 }else if(e.dWalk){draw(model,p.x,0,p.z,p.a,white,bodyScale,0,[p.phase||0,0,0,.65],[0,0,0,0],0,face);}
 else{let k=e.dSit||0;draw(model,p.x,e.dY||0,p.z,p.a,white,bodyScale,0,[0,0,0,k>.05?2:0],[.65*k,.95*k,.55,.42],0,face);}
 return;}
''')
    s=_wc_entry_one(s,"if(vehicleEntry?.driver&&!people.includes(vehicleEntry.driver)&&vehicleEntry.t>=vehicleEntry.walkTime+.25)","if(vehicleEntry?.driver&&!people.includes(vehicleEntry.driver))")
    old="else if(own&&vehicleEntry){if(vehicleEntry.t<vehicleEntry.walkTime){clip='walk';phase=vehicleEntry.t*1.6;}else{poseMode='entry';action=clamp((vehicleEntry.t-vehicleEntry.walkTime)/1.5,0,1);}}"
    # The game’s imported mesh needs these poses before the generic character modes.
    s=_wc_entry_one(s,old,"")
    first="if(mode< -2.5){poseMode='lie';action=face?.[0]||0;}"
    new="""if(own&&vehicleEntry){const e=vehicleEntry;if(e.pPose==='walk'){clip='walk';phase=e.t*1.6;}else{clip='idle';phase=0;poseMode=e.pPose;action=e.pAction||0;}}
  else if(mode< -2.5){poseMode='lie';action=face?.[0]||0;}"""
    s=_wc_entry_one(s,first,new)
    # Cache must include animation time, as arm and leg geometry is articulated live.
    s=_wc_entry_one(s,"+(m.wcLiving?':'+wobble.join(','):'');","+(m.wcLiving?':'+wobble.join(','):'')+(poseMode.startsWith('car')?':'+Math.round(clock*30):'');")
    s=_wc_entry_one(s,"gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;","if(m.wcLiving&&poseMode.startsWith('car')){applyArmPose(m,v,clip,phase,poseMode,action,clock);applyCarLegs(m,v,poseMode,action);}gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;")
    return s.encode('utf-8')

HTML=_wc_entry_animation(HTML)

# Living NPC V2: merge the low-priority behaviors into BOTH active city simulations.
def _wc_npc_v2(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('NPC V2 anchor mismatch '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    anchor=b'class Mesh{'
    runtime=b'\n'.join(Path(__file__).with_name(name).read_bytes() for name in ('WurstCityLivingNPC.js','wc_npc_v2_bridge.js'))+b'\n'
    one(anchor,runtime+anchor)

    # Real game events, preserving legacy damage, panic and authority.
    one(b'function ccShotPanic(){if(roomAt)return;cc91Shot();',b"function ccShotPanic(){if(roomAt)return;wcV2Emit('GUNSHOT',player,'jannick');cc91Shot();")
    one(b'function rememberPlayer(p){if(!people.includes(p)||p.hp<=0)return;',b"function rememberPlayer(p){if(!people.includes(p)||p.hp<=0)return;wcV2Brain(p).remember('jannick',35,'DIRECT_HARM',clock);wcV2Emit('FIGHT',p,'jannick',p);")
    one(b'shove(player,p);p.annoy=',b"shove(player,p);wcV2Brain(p).remember('jannick',20,'BUMP',clock);wcV2Emit('BUMP',p,'jannick',p);p.annoy=")
    one(b"p.wcRagdoll=wcCreateRagdoll(p,c,next);p.wcImpactUntil=clock+2;",b"p.wcRagdoll=wcCreateRagdoll(p,c,next);p.wcImpactUntil=clock+2;if(p!==player&&p.civilian)wcV2Emit('CRASH',p,c===car?'jannick':null,p);")
    one(b'if(p.brave===undefined)p.brave=Math.random()<.36;',b'if(p.brave===undefined)p.brave=p.civilian||people.includes(p)?wcV2Brain(p).personality.bravery>.65:Math.random()<.36;')
    one(b'function witnessRecognition(p){if(!p.remembersPlayer||p.hp<=0||roomAt||p.stun)return false;',b"function witnessRecognition(p){if(!p.remembersPlayer||p.hp<=0||roomAt||p.stun)return false;const memory=wcV2Brain(p).memoryOf('jannick',clock);if(!memory||memory.grudge<7){p.remembersPlayer=false;return false;}")
    one(b'let id=Math.abs(Math.floor((p.e?.u.i||0)*31+(p.e?.v.i||0)*17+(p.s||0)*19+(p.kind||0)*53));',b'let id=Number.isFinite(p.wcV2Seed)?p.wcV2Seed:Math.abs(Math.floor((p.e?.u.i||0)*31+(p.e?.v.i||0)*17+(p.s||0)*19+(p.kind||0)*53));')

    # The classic simulation retains original routes, collision, injuries and pair dialogue.
    one(b'if(cc91Sim()){ccScanDanger(dt);streetSocial(dt);for(let p of people){',b'if(cc91Sim()){ccScanDanger(dt);streetSocial(dt);const wcV2Frame=wcV2World(people);for(let p of people){')
    one(b'if(!cc91Near(p,130))continue;if(p.returning&&returnToPath(p,dt))continue;',b'if(!cc91Near(p,130))continue;if(wcNpcV2.step(p,dt,wcV2Frame))continue;if(p.returning&&returnToPath(p,dt))continue;')
    one(b'if(q&&Math.random()<.42){p.chatMate=q;',b'if(q&&wcV2CanChat(p)&&wcV2CanChat(q)&&Math.random()<.18+.36*wcV2Brain(p).personality.sociability*wcV2Brain(q).personality.sociability){p.chatMate=q;')

    # The streaming city has its own pedestrian loop: update the existing actors in place.
    old=b"people.push({a0:[a[0]+x,a[1]+z],b0:[b[0]+x,b[1]+z],x:a[0]+x,z:a[1]+z,a:dir,L,offset:n*9,phase:n,kind:n%5,civilian:true,hp:100});"
    new=b"""const offset=n*9,cycle=(offset%(2*L))/L,routeK=cycle<1?cycle:2-cycle;
 people.push({a0:[a[0]+x,a[1]+z],b0:[b[0]+x,b[1]+z],x:a[0]+x+(b[0]-a[0])*routeK,z:a[1]+z+(b[1]-a[1])*routeK,a:dir+(cycle>1?Math.PI:0),L,offset,phase:0,kind:n%5,civilian:true,hp:100,wcV2Seed:Math.abs(Math.floor(a[0]*17+a[1]*31+n*53))});"""
    one(old,new)
    old=b"ped.push(q);if(q.wcRagdoll){wcTickRagdoll(q,dt,geoClear);continue;}q.offset+=dt*1.25;const f=(q.offset%(2*q.L))/q.L,k=f<1?f:2-f;q.x=q.a0[0]+(q.b0[0]-q.a0[0])*k;q.z=q.a0[1]+(q.b0[1]-q.a0[1])*k;q.a=Math.atan2(q.b0[0]-q.a0[0],q.b0[1]-q.a0[1])+(f>1?Math.PI:0);"
    one(old,b'ped.push(q);')
    one(b'wcGeoPedestrians=ped;\n for(const c of active)',b"""wcGeoPedestrians=ped;window.wcV3GeoPeople=ped;
 const wcV2Frame=wcV2GeoWorld(ped,geoClear,wetAt),wcV2Authority=cc91Sim();
 for(const q of ped){
  if(q.wcRagdoll){wcTickRagdoll(q,dt,geoClear);continue;}
  if(q.dead||q.hp<=0)continue;
  if(q.stun>0){q.stun=Math.max(0,q.stun-dt);q.wcV3GeoSpeed=0;continue;}
  const ox=q.x,oz=q.z,identity=personProfile(q);
  const handled=wcAirportExteriorStep(q,dt,identity.pace)||(wcV2Authority&&wcNpcV2.step(q,dt,wcV2Frame));
  if(!handled)WCLivingNPC.routeStep(q,dt,identity.pace,(x,z)=>geoClear(x,z)&&!wetAt(x,z));
  const displacement=Math.hypot(q.x-ox,q.z-oz),speed=displacement/Math.max(.001,dt);
  q.wcV3GeoSpeed=mix(q.wcV3GeoSpeed||0,Math.min(speed,8),1-Math.exp(-dt*12));
  identity.walk=mix(identity.walk||0,speed>.035?clamp(.19+speed*.22,0,1):0,1-Math.exp(-dt*8));
  if(displacement>.001)identity.phase=((identity.phase||0)+displacement*TAU/1.4)%TAU;
  q.phase=identity.phase||0;
 }
 wcV2GeoCaption(ped);
 for(const c of active)""")
    one(b'human(q,now*.006+q.phase,q.kind);geoY=0;',b'human(q,q.phase||0,q.kind);geoY=0;')
    return source

HTML=_wc_npc_v2(HTML)
PEACEFUL_HTML=_wc_npc_v2(PEACEFUL_HTML)

# Gameplay integration: keep Classic and the geographic world on their own terrain rules.
def _wc_next_gameplay(source):
    def one(old,new):
        nonlocal source
        if source.count(old)!=1:
            raise RuntimeError('gameplay anchor mismatch: '+repr(old[:100]))
        source=source.replace(old,new,1)
    one(b'function cc94Swim(p){return',b'''var wcGeoRules=null;
function cc94Swim(p){if(wcGeoRules?.active())return wcGeoRules.swimming(p);return''')
    one(b'function cc93Tick(now,dt){cc93Context();',b'function cc93Tick(now,dt){if(wcGeoRules?.active())return;cc93Context();')
    one(b'function geoClear(x,z){return !collides(x,z);}',b'''function geoClear(x,z){return !collides(x,z);}
function geoWet(x,z){return wetAt(x,z)&&!nearRoad(x,z);}
function geoDry(x,z){return !!need(x,z)&&geoClear(x,z)&&!geoWet(x,z);}
function geoFootprint(c,x,z,a,predicate){
 for(const side of [-1,0,1])for(const f of [-1,0,1]){
  const xx=x+Math.cos(a)*side*c.w*.48+Math.sin(a)*f*c.d*.48,zz=z-Math.sin(a)*side*c.w*.48+Math.cos(a)*f*c.d*.48;
  if(!predicate(xx,zz))return false;
 }
 return true;
}
function geoShore(p,c=null){
 const valid=(x,z,a=p.a)=>c?geoFootprint(c,x,z,a,geoDry):geoDry(x,z);
 if(geoLastSafe&&valid(geoLastSafe.x,geoLastSafe.z,geoLastSafe.a))return {...geoLastSafe};
 for(let r=2;r<=32;r+=2)for(let i=0;i<16;i++){
  const a=i*Math.PI/8,x=p.x+Math.sin(a)*r,z=p.z+Math.cos(a)*r;
  if(valid(x,z))return {x,z,a:p.a};
 }
 return null;
}
function geoRecover(){
 const p=car||player,safe=geoShore(p,car);
 if(!safe){notice('Kein geladenes, sicheres Ufer in Reichweite');return false;}
 Object.assign(p,safe);if(car)car.v=0;geoFlight=false;flightTarget=flightHeight=0;jump=jv=0;resetInput();closeWheel();aim=false;
 notice('Zur sicheren Position zur\xc3\xbcckgekehrt');return true;
}
function geoDisableCar(c,wet){
 c.v=0;c.damage=100;c.mode='park';c.panelDamage=(c.panelDamage||[0,0,0,0]).map(v=>Math.max(24,v));
 if(c===car){Object.assign(player,{x:c.x,z:c.z,a:c.a});car=null;geoFlight=false;flightTarget=flightHeight=0;resetInput();closeWheel();aim=false;
 notice(wet?'Wasserschaden \xe2\x80\x93 schwimme ans Ufer oder nutze die Rettung':'Motorschaden \xe2\x80\x93 Fahrzeug verlassen');}
}
function geoSwim(p){
 return !!p&&!roomAt&&!outdoor&&!p.dead&&(p===player?!car&&!mpDead:!!p.slot&&!p.car)&&geoWet(p.x,p.z);
}
wcGeoRules={active:()=>activated,swimming:geoSwim};
function geoPeerInterpolation(o,dt){
 const k=1-Math.exp(-Math.max(0,Math.min(.25,dt))*12);
 o.x+=(o.tx-o.x)*k;o.z+=(o.tz-o.z)*k;o.a+=Math.atan2(Math.sin(o.ta-o.a),Math.cos(o.ta-o.a))*k;
 if(!o.car&&Math.abs(o.v)>.2)o.phase=(o.phase+Math.abs(o.v)*dt*4.5)%TAU;
}
''')
    one(b'if(flightHeight>0&&car&&(!geoCarClear(car,car.x,car.z,car.a)||wetAt(car.x,car.z))&&geoLastSafe){Object.assign(car,geoLastSafe);car.v=0;notice(\'Sicher gelandet\');}',
        b'if(flightHeight>0&&car&&(!geoCarClear(car,car.x,car.z,car.a)||geoWet(car.x,car.z))){geoRecover();}')
    one(b'if(car){let raw=input.brake?-1:input.gas?1:input.y,a=driveStep(car,dt,raw);',
        b'''if(wheelOpen){input.x=input.y=0;input.fire=false;aim=false;if(car||mapOpen||phoneOpen||cc94Swim(player)||performance.now()>wheelUntil)closeWheel();}
if(car&&(car.damage>=100||car.cc93Wreck)){geoDisableCar(car,false);return;}
if(car){let raw=input.brake?-1:input.gas?1:input.y,a=driveStep(car,dt,raw);''')
    one(b'if(!within(x,z)||(!need(x,z)&&flightHeight<.5)||(!geoFlight&&flightHeight<.5&&!geoCarClear(car,x,z,a))){car.v=0;break;}',
        b'''if(!within(x,z)||(!need(x,z)&&flightHeight<.5)){car.v=0;break;}
if(!geoFlight&&flightHeight<.5){
 if(!wcGeoPlayerCarLoaded(car,x,z,a)){car.v=0;break;}
 if(!wcGeoPlayerCarClear(car,x,z,a)){damageCar(car,Math.abs(car.v));car.v=0;break;}
 if(geoFootprint(car,x,z,a,geoWet)){car.x=x;car.z=z;car.a=a;geoDisableCar(car,true);return;}
}''')
    one(b'if(cars.some(o=>o!==car&&D(o,{x,z})<3.2&&boxHit(x,z,.9,o))){car.v=0;break;}',
        b'''const other=wcGeoPlayerVehicleContact(car,x,z,a);
if(other){const impact=Math.hypot(Math.sin(a)*car.v-Math.sin(other.a)*(other.v||0),Math.cos(a)*car.v-Math.cos(other.a)*(other.v||0));damageCar(car,impact,other);damageCar(other,impact,car);car.v=0;break;}''')
    one(b'if(!wetAt(x,z)&&geoCarClear(car,x,z,a)&&flightHeight<.5)geoLastSafe={x,z,a};',
        b'if(flightHeight<.5&&geoFootprint(car,x,z,a,geoDry))geoLastSafe={x,z,a};')
    one(b's=wetAt(player.x,player.z)&&!nearRoad(player.x,player.z)?2.0:5.7,px=player.x,pz=player.z;',
        b's=geoSwim(player)?2.8:5.7,px=player.x,pz=player.z;if(s===2.8){jump=jv=0;aim=false;input.fire=false;}')
    one(b'if(!wetAt(player.x,player.z)&&geoClear(player.x,player.z))geoLastSafe={x:player.x,z:player.z,a:player.a};',
        b'if(geoDry(player.x,player.z))geoLastSafe={x:player.x,z:player.z,a:player.a};else if(geoSwim(player)){jump=jv=0;aim=false;input.fire=false;}')
    one(b"cars.filter(c=>!c.geoTraffic||(c.mode==='park'&&Math.abs(c.v)<.5))",
        b"cars.filter(c=>(c.damage||0)<100&&!c.cc93Wreck&&(!c.geoTraffic||(c.mode==='park'&&Math.abs(c.v)<.5)))")
    one(b"geoClear(x,z)&&!wetAt(x,z)){player.x=x;",
        b"geoDry(x,z)){player.x=x;")
    one(b"$g('recover').addEventListener('click',()=>{if(!activated||roomAt||!geoLastSafe)return;const p=car||player;if(!geoClear(geoLastSafe.x,geoLastSafe.z))return;Object.assign(p,geoLastSafe);if(car)car.v=0;geoFlight=false;flightTarget=flightHeight=0;resetInput();notice('Zur letzten sicheren Position zur\xc3\xbcckgekehrt');});",
        b"$g('recover').addEventListener('click',()=>{if(activated&&!roomAt)geoRecover();});")
    one(b'heightAt(p.x,p.z)+(car?1.23+flightHeight+geoStuntHeight:1.32+jump)',
        b'heightAt(p.x,p.z)+(car?1.23+flightHeight+geoStuntHeight:geoSwim(player)?.62:1.32+jump)')
    one(b'for(const o of peers.values()){o.x+=(o.tx-o.x)*.18;o.z+=(o.tz-o.z)*.18;o.a=turn(o.a,o.ta,.22);',
        b'for(const o of peers.values()){')
    one(b'else{if(Math.abs(o.v)>.2)o.phase+=.18;human(o,o.phase,o.slot%5);}',
        b'else{human(o,o.phase,o.slot%5);}')
    one(b'tickNet(now);if(now>mapNext)',b'for(const o of peers.values())geoPeerInterpolation(o,dt);tickNet(now);if(now>mapNext)')
    one(b'for(const c of active){if(c===car)continue;if(wcCoast(c,dt,geoCarClear))continue;',b'for(const c of active){if(c===car)continue;if(c.damage>=100||c.cc93Wreck){c.v=0;c.mode=\'park\';continue;}if(wcCoast(c,dt,geoCarClear))continue;')
    one(b'v:car?.v||player.walkSpeed||0,drive:!!car',b'v:car?(car.v||0):(player.walkSpeed||0),drive:!!car')
    one(b'if(!o||Math.hypot(o.x-x,o.z-z)>80)',b'if(!o||o.name!==q.name||Math.hypot(o.x-x,o.z-z)>80)')
    # Account-backed geographic lobby: retry a lost join response with a private nonce.
    one(b"let joinRole='',adminCode=''",b"let geoJoinNonce='',joinRole='',adminCode=''")
    one(b"const d=await api('join',{account_token:accountToken});if(e!==netEpoch)return;",
        b"""if(!geoJoinNonce)geoJoinNonce=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');const d=await api('join',{account_token:accountToken,joinNonce:geoJoinNonce});if(e!==netEpoch){api('leave',{token:d.token}).catch(()=>{});return;}""")
    one(b'net=null;netEpoch++;netBusy=false;peers.clear();',b"net=null;geoJoinNonce='';netEpoch++;netBusy=false;netCount=0;peers.clear();")
    one(b"if(!r.ok)throw Error(d.error||'Serverfehler');return d;",
        b"if(!r.ok){const err=Error(d.error||'Serverfehler');err.status=r.status;throw err;}return d;")
    one(b'if(!seen.has(k))peers.delete(k);}).catch(()=>{}).finally(()=>{if(e===netEpoch)netBusy=false;});}',
        b"if(!seen.has(k))peers.delete(k);}).catch(err=>{if(e===netEpoch&&err.status===403){leave();notice('Online-Verbindung beendet \xe2\x80\x93 Spiel l\xc3\xa4uft offline weiter');}}).finally(()=>{if(e===netEpoch)netBusy=false;});}")
    return source

HTML=_wc_next_gameplay(HTML)
PEACEFUL_HTML=_wc_next_gameplay(PEACEFUL_HTML)

def _wc_geo_seats(source):
    def one(old,new):
        nonlocal source
        if source.count(old)!=1:
            raise RuntimeError('geo seat anchor mismatch: '+repr(old[:100]))
        source=source.replace(old,new,1)
    one(b'function geoPeerInterpolation(o,dt){',b'''let geoRide=null,geoOwnVehicle='',geoSeatBusy=false,geoSeatRevision=0;
function geoRideDriver(){return geoRide?[...peers.values()].find(o=>o.car&&o.vehicleId===geoRide.vehicleId)||null:null;}
function geoSeatPoint(c,i){return carLightPoint(c,i===0||i===2?-.40:.40,i<=1?.36:-.69);}
function geoSafeExit(c,i){
 const side=i===1||i===3?1:-1;
 for(const k of [side,-side]){const x=c.x+Math.cos(c.a)*2.1*k,z=c.z-Math.sin(c.a)*2.1*k;if(geoDry(x,z))return {x,z,a:c.a};}
 return null;
}
function geoDropRide(safe=null){
 if(!geoRide)return;
 const d=geoRideDriver()||player;
 const at=safe||geoSafeExit(d,geoRide.seatIndex)||geoShore(player);
 if(at)Object.assign(player,at);
 geoRide=null;player.walkSpeed=0;resetInput();closeWheel();aim=false;
}
function geoAcceptSeat(row){
 geoOwnVehicle=row?.seat==='driver'?row.vehicleId:'';
 if(row?.seat==='passenger'&&Number.isInteger(row.seatIndex)&&row.seatIndex>=1&&row.seatIndex<=3&&row.vehicleId){
  geoRide={vehicleId:row.vehicleId,seatIndex:row.seatIndex};
  const [x,z]=coord(row.lon,row.lat);Object.assign(player,{x,z,a:row.heading*Math.PI/180,walkSpeed:0});
  car=null;resetInput();closeWheel();aim=false;
 }else if(geoRide){geoDropRide();notice('Fahrt beendet');}
}
function geoNearbyDriver(){if(!net||geoRide||car)return null;return [...peers.values()].filter(o=>o.car&&o.vehicleId&&Math.abs(o.v)<3&&(o.alt||0)<.5&&D(o,player)<7).sort((a,b)=>D(a,player)-D(b,player))[0]||null;}
async function geoBoard(d){
 if(!net||geoSeatBusy||geoRide||car)return;
 const e=netEpoch,t=net;geoSeatBusy=true;geoSeatRevision++;
 try{const row=await api('seat',{token:t,op:'board',vehicleId:d.vehicleId});
  if(e!==netEpoch)return;
  geoAcceptSeat(row.self);notice('Mitfahren: Platz '+(row.self.seatIndex+1)+'/4');
 }catch(err){if(e===netEpoch)notice(err.message);}
 finally{if(e===netEpoch)geoSeatBusy=false;}
}
async function geoLeaveSeat(){
 if(!net||!geoRide||geoSeatBusy)return;const d=geoRideDriver();
 if(d&&(Math.abs(d.v)>2||(d.alt||0)>.5)){notice('Warte, bis das Fahrzeug steht');return;}
 const safe=geoSafeExit(d||player,geoRide.seatIndex);if(!safe){notice('Kein freier Platz zum Aussteigen');return;}
 const e=netEpoch,t=net;geoSeatBusy=true;geoSeatRevision++;
 try{await api('seat',{token:t,op:'leave',vehicleId:geoRide.vehicleId});if(e===netEpoch)geoDropRide(safe);}
 catch(err){if(e===netEpoch)notice(err.message);}
 finally{if(e===netEpoch)geoSeatBusy=false;}
}
function geoDrawOccupant(c,row,i,local=false){
 const p=geoSeatPoint(c,i),model=local?(window.ccMyModel||characterHigh[expansion?.avatar||0]):(window.ccPeerModel?.(row,true)||characterHigh[1+(row.slot||0)%5]),scale=.70;
 draw(model,p.x,.36,p.z,c.a,white,[scale,scale,scale],0,[0,0,0,-1],[.12,.25,.12,.25]);
}
function geoDrawRiders(c,id){
 if(!id)return;
 for(const row of peers.values())if(row.seat==='passenger'&&row.vehicleId===id)geoDrawOccupant(c,row,row.seatIndex);
 if(geoRide?.vehicleId===id)geoDrawOccupant(c,player,geoRide.seatIndex,true);
}
function geoPeerInterpolation(o,dt){''')
    one(b'!p.car)&&geoWet(p.x,p.z);',b"!p.car&&p.seat!=='passenger')&&geoWet(p.x,p.z);")
    one(b'p===player?!car&&!mpDead:',b'p===player?!car&&!geoRide&&!mpDead:')
    one(b'net=null;geoJoinNonce=',b"geoDropRide();geoOwnVehicle='';geoSeatBusy=false;geoSeatRevision++;net=null;geoJoinNonce=")
    one(b'if(!net||netBusy||now-netAt<110)return;',b'if(!net||netBusy||geoSeatBusy||now-netAt<110)return;')
    one(b'const e=netEpoch,p=roomAt?roomAt.door:car||player,[lon,lat]=ll(p.x,p.z);',b'const e=netEpoch,seatRevision=geoSeatRevision,p=roomAt?roomAt.door:car||player,[lon,lat]=ll(p.x,p.z);')
    one(b'if(e!==netEpoch)return;netCount=d.count;const seen=new Set();',b'if(e!==netEpoch||geoSeatBusy||seatRevision!==geoSeatRevision)return;netCount=d.count;const seen=new Set();')
    one(b'Object.assign(o,{tx:x,tz:z,ta:a,car:q.drive,name:q.name,v:q.v,alt:q.alt||0});',b"Object.assign(o,{tx:x,tz:z,ta:a,car:q.drive,name:q.name,v:q.v,alt:q.alt||0,seat:q.seat||'foot',vehicleId:q.vehicleId||'',seatIndex:q.seatIndex??-1});")
    one(b'if(!seen.has(k))peers.delete(k);}).catch(err=>',b'if(!seen.has(k))peers.delete(k);geoAcceptSeat(d.self);}).catch(err=>')
    one(b'if(!activated||roomAt)return oldActionGeo();if(!active())return;if(car){',b'if(!activated||roomAt)return oldActionGeo();if(!active()||geoSeatBusy)return;if(geoRide){geoLeaveSeat();return;}if(car){')
    one(b"let near=geoFindCar();if(!near){notice('Gehe zu einem Auto oder Geb",b"const driver=geoNearbyDriver();if(driver){geoBoard(driver);return;}let near=geoFindCar();if(!near){notice('Gehe zu einem Auto oder Geb")
    one(b'wcGeoTick(dt,car||player);tickFX(dt);',b'''wcGeoTick(dt,car||player);tickFX(dt);
if(geoRide){const d=geoRideDriver();if(d){Object.assign(player,geoSeatPoint(d,geoRide.seatIndex),{a:d.a,walkSpeed:0});yaw=d.a;}input.fire=false;aim=false;closeWheel();jump=jv=0;return;}
''')
    one(b"const near=!car&&geoNearby();$g('act').textContent=car?'AUS':near?'BETRETEN':'EIN';",b"const near=!car&&!geoRide&&geoNearby(),driver=geoNearbyDriver();$g('act').textContent=car||geoRide?'AUS':near?'BETRETEN':'EIN';")
    one(b"$g('prompt').textContent=near?near.label+",b"$g('prompt').textContent=geoRide?'MITFAHREN \xc2\xb7 PLATZ '+(geoRide.seatIndex+1)+'/4':driver?'Mitfahren \xc2\xb7 EIN':near?near.label+")
    one(b'const p=car||player,rad=car?7.4:4.15,h=heightAt(p.x,p.z)+(car?1.23+flightHeight+geoStuntHeight:geoSwim(player)?.62:1.32+jump),a=car?car.a+gameLookYaw:yaw,k=car?gameLookPitch:pitch;',
        b'const ride=geoRideDriver(),p=car||ride||player,rad=car||ride?7.4:4.15,h=heightAt(p.x,p.z)+(car?1.23+flightHeight+geoStuntHeight:ride?1.23+(ride.alt||0):geoSwim(player)?.62:1.32+jump),a=car||ride?p.a+gameLookYaw:yaw,k=car||ride?gameLookPitch:pitch;')
    one(b'if(!car){geoY=heightAt(player.x,player.z);human(player,walkPhase);geoY=0;}}});',b'if(!car&&!geoRide){geoY=heightAt(player.x,player.z);human(player,walkPhase);geoY=0;}}});')
    one(b'drawCarDamage(c);geoY=0;}if(!car){geoY=heightAt(player.x,player.z);human(player,walkPhase);geoY=0;}',b'drawCarDamage(c);if(c===car)geoDrawRiders(c,geoOwnVehicle);geoY=0;}if(!car&&!geoRide){geoY=heightAt(player.x,player.z);human(player,walkPhase);geoY=0;}')
    one(b'for(const o of peers.values()){if(D(o,p)>170)continue;geoY=heightAt(o.x,o.z)+(o.alt||0);if(o.car)draw(carModels[0],o.x,0,o.z,o.a,[.2,.65,.75]);else{human(o,o.phase,o.slot%5);}geoY=0;}',b"for(const o of peers.values()){if(o.seat==='passenger'||D(o,p)>170)continue;geoY=heightAt(o.x,o.z)+(o.alt||0);if(o.car){draw(wcMoreVehicleModel(o)||carModels[0],o.x,0,o.z,o.a,[.2,.65,.75]);geoDrawOccupant(o,o,0);geoDrawRiders(o,o.vehicleId);}else{human(o,o.phase,o.slot%5);}geoY=0;}")
    one(b'if(!o.car&&Math.abs(o.v)>.2)o.phase=',b"if(!o.car&&o.seat!=='passenger'&&Math.abs(o.v)>.2)o.phase=")
    one(b"flyBtn.style.display=car?.geoOwned",b"if(car&&geoOwnVehicle){const n=1+[...peers.values()].filter(o=>o.seat==='passenger'&&o.vehicleId===geoOwnVehicle).length;$g('prompt').textContent='FAHRER \xc2\xb7 '+Math.min(4,n)+'/4';}flyBtn.style.display=car?.geoOwned")
    one(b'function geoRecover(){\n const p=car||player',b"function geoRecover(){if(geoRide){notice('Erst aus dem Fahrzeug aussteigen');return false;}\n const p=car||player")
    one(b'if(!geoRequested){const btn=document.createElement',b"if(!geoRequested){if(wcOfflineMode){const online=document.getElementById('onlineMenu');if(online){online.disabled=true;online.textContent='ONLINE \xc2\xb7 INTERNET ERFORDERLICH';}const radio=document.getElementById('radio');if(radio){radio.disabled=true;radio.title='Radio-Streaming ist offline nicht verf\xc3\xbcgbar';}return;}const btn=document.createElement")
    one(b'function ccIVMusicUpdate(gesture=false){',b"const wcOfflineMode=new URLSearchParams(location.search).get('offline')==='1';function ccIVMusicUpdate(gesture=false){if(wcOfflineMode){return;}")
    one(b'function radioStep(d){if(!car)return;',b'function radioStep(d){if(wcOfflineMode||!car)return;')
    return source

HTML=_wc_geo_seats(HTML)
PEACEFUL_HTML=_wc_geo_seats(PEACEFUL_HTML)

# Finish boot only once all classic, controller and geographic modules have
# evaluated. Hoisted functions can depend on later const/let declarations.
# Do not signal ready before the first real render and menu setup succeed.
def _wc_finalize_boot(source):
    start=b'init(true);'
    ready=b"window.ccSignal('ready');$('bootmsg').style.display='none';"
    title="document.title=dot3D?'Wurst City · DOT 48':'Wurst City – OneWorld 48';".encode()
    end=b"releaseMenu();let last=performance.now()"
    tail=b'requestAnimationFrame(frame);\n</script>'
    marker=b'render();ccChatSetup();ivInstall(ivBaseFeatures,ivRevision);dotSetup();window.ccReady=true;'
    assert source.count(marker)==1 and source.count(end)==1 and source.count(tail)==1
    i=source.rfind(start,0,source.index(marker))
    j=source.index(end,i)+len(b'releaseMenu();')
    boot=source[i:j]
    assert boot.count(title)==1 and boot.count(ready)==1 and boot.count(b'window.ccReady=true;')==1
    boot=boot.replace(title,b'',1).replace(ready,b'',1).replace(b'window.ccReady=true;',b'',1)
    definition=title+b'function wcFinishBoot(){'+boot+b"last=performance.now();window.ccReady=true;"+ready+b'}\n'
    source=source[:i]+definition+source[j:]
    return source.replace(tail,b'wcFinishBoot();\n'+tail,1)

HTML=_wc_finalize_boot(HTML)
PEACEFUL_HTML=_wc_finalize_boot(PEACEFUL_HTML)

# Software WebGL has very different costs from a dedicated GPU. On the offline
# desktop default to the existing PERFORMANCE preset when SwiftShader or another
# software backend is detected; the user may still select another quality.
def _wc_software_profile(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('Software graphics anchor mismatch: '+repr(a))
        source=source.replace(a,b,1)
    backend=b"window.ccGraphicsBackend=cc44Backend.modern?'WebGL 2':'WebGL 1';"
    detector=b"""function wcDetectSoftwareGraphics(context,offline){
 if(!offline)return false;
 try{const debug=context.getExtension('WEBGL_debug_renderer_info'),renderer=String(context.getParameter(debug?debug.UNMASKED_RENDERER_WEBGL:context.RENDERER)||'');return /swiftshader|llvmpipe|softpipe|software rasterizer|microsoft basic render/i.test(renderer);}catch(_){return false;}
}
const wcSoftwareGraphics=wcDetectSoftwareGraphics(gl,new URLSearchParams(location.search).get('offline')==='1');
window.ccSoftwareGraphics=wcSoftwareGraphics;
"""
    one(backend,backend+detector)
    one(b'scale=1,quality=2,fps=60',b'scale=wcSoftwareGraphics?.55:1,quality=wcSoftwareGraphics?1:2,fps=60')
    one(b'if(blocked||!supported||!Number.isFinite(fps)||!Number.isFinite(scale))return false;',b'if(blocked||!supported||!Number.isFinite(fps)||!Number.isFinite(scale)||wcSoftwareGraphics&&quality===1)return false;')
    one(b'function cc37DrawDistance(){const now=performance.now(),tier=',b'function cc37DrawDistance(){if(wcSoftwareGraphics&&quality===1)return 95+Math.min(20,Math.abs(car?.v||0)*.20);const now=performance.now(),tier=')
    one(b'function wcFinishBoot(){init(true);',"function wcFinishBoot(){if(wcSoftwareGraphics){$('quality').textContent='GRAFIK: PERFORMANCE · '.concat(window.ccGraphicsBackend);}init(true);".encode())
    return source

HTML=_wc_software_profile(HTML)
PEACEFUL_HTML=_wc_software_profile(PEACEFUL_HTML)


# Human V3: preserve the existing renderer and authoritative game mechanics.
def _wc_human_v3_patch(source):
    def one(a,b):
        nonlocal source
        a,b=a.encode(),b.encode()
        if source.count(a)!=1:
            raise RuntimeError('Human V3 integration anchor: '+repr(a[:100])+' count='+str(source.count(a)))
        source=source.replace(a,b,1)
    one('attribute vec3 p,n,c;attribute float m;', '''attribute vec3 p,n,c;attribute float m;
attribute vec2 wcHumanUV;attribute vec4 wcHumanJoint,wcHumanWeight;
uniform float wcHumanOn,wcHumanGrip;uniform vec2 wcHumanExpression;uniform mat4 wcHumanBone[18];
varying mediump vec2 wcHumanTexUV;''')
    one('void main(){localP=p;', '''void main(){localP=p;wcHumanTexUV=vec2(0.);
if(wcHumanOn>.5){
 vec4 w=wcHumanWeight/max(.001,dot(wcHumanWeight,vec4(1.)));
 mat4 h=wcHumanBone[int(wcHumanJoint.x)]*w.x+wcHumanBone[int(wcHumanJoint.y)]*w.y+wcHumanBone[int(wcHumanJoint.z)]*w.z+wcHumanBone[int(wcHumanJoint.w)]*w.w;
 vec3 restP=p;
 // Artistic facial expression blend, only on the main characters' skin meshes.
 if(abs(wcHumanExpression.x)>.01){
  float x=abs(p.x),front=smoothstep(.095,.145,p.z);
  float mouth=(1.-smoothstep(.007,.032,abs(p.y-wcHumanExpression.y)))*smoothstep(.004,.027,x)*(1.-smoothstep(.035,.060,x))*front;
  restP.y+=wcHumanExpression.x*.018*mouth;
  float brow=(1.-smoothstep(.008,.025,abs(p.y-1.665)))*(1.-smoothstep(.026,.060,x))*smoothstep(.005,.015,x)*front;
  restP.y+=wcHumanExpression.x*.010*brow;
 }
 
 float handW=0.;
 for(int i=0;i<4;i++){float j=wcHumanJoint[i];if(abs(j-8.)<.1||abs(j-14.)<.1)handW+=w[i];}
 vec3 palm=vec3(sign(p.x)*.5115,.99985,.27425);
 float curl=wcHumanGrip*handW*smoothstep(.035,.085,length(p-palm));
 restP=mix(p,palm+(p-palm)*.68,curl*.65);
 vec3 q=rz(rx((h*vec4(restP,1.)).xyz*scale,bend.x),bend.y);
 vec3 nn=rz(rx(mat3(h)*n/max(abs(scale),vec3(.001)),bend.x),bend.y);
 P=ry(q,pose.w)+pose.xyz; N=ry(nn,pose.w); C=c; M=0.;wcHumanTexUV=wcHumanUV;
 gl_Position=vp*vec4(P,1.);return;
}''')
    one('let fs=`precision mediump float;', '''let fs=`precision mediump float;
varying mediump vec2 wcHumanTexUV;uniform sampler2D wcHumanTex;uniform float wcHumanTexOn,wcHumanAlpha,wcHumanSkin;''')
    one('void main(){if(shadowPass<.5&&cc45Fade.y>0.)', '''void main(){
 vec4 wcHumanPixel=vec4(1.);if(wcHumanTexOn>.5){wcHumanPixel=texture2D(wcHumanTex,wcHumanTexUV);if(wcHumanAlpha>.5&&wcHumanPixel.a<.45)discard;}
 if(shadowPass<.5&&cc45Fade.y>0.)''')
    one('vec3 col=C,n=normalize(N);','vec3 col=C*wcHumanPixel.rgb,n=normalize(N);')
    one('vec3 outc=mix(col,haze,clamp(fog,0.,1.));', '''if(wcHumanSkin>1.5&&wcHumanTexOn>.5){
     // Source photographs include material colors across skin and clothes. Use neutral daylight fill
     // without tinting individual complexions or bleaching clothing, preserve directional shadow.
     float daylight=clamp(light,0.,1.);float lit=max(0.,dot(n,normalize(sunDirection)));
     float vis=sunVisibility(P,n);float soft=.62+.22*lit*vis+.12*max(0.,n.y);
     vec3 actual=C*wcHumanPixel.rgb;
     vec3 photoLit=actual*soft*mix(vec3(.18,.22,.30),vec3(1.),smoothstep(.12,.75,daylight));
     col=mix(col,photoLit,smoothstep(.25,.68,daylight)*(1.-interiorLight)*.68);
    }else if(wcHumanSkin>.5&&wcHumanTexOn>.5){
     vec3 complexion=C*wcHumanPixel.rgb*vec3(1.035,.995,.975);
     float daylight=max(clamp(light,0.,1.),clamp(interiorLight*.8,0.,1.));
     float soft=.72+.28*max(0.,dot(n,normalize(sunDirection+vec3(.0,.28,.05))));
     vec3 fill=complexion*soft*mix(vec3(.30,.34,.41),vec3(1.),daylight);
     col=mix(col,max(col,fill),.65);
    }
    vec3 outc=mix(col,haze,clamp(fog,0.,1.));''')
    # Embed the modules into the character scope so existing motion/vehicle/gear controls remain unchanged.
    # Each mode retains its original gameplay landing timer (.32 main, .24 peaceful).
    landing_seconds='.32' if b'player.landingUntil=clock+.32;' in source else '.24'
    one('let jannick=null;',Path(__file__).with_name('wc_human_v3_runtime.js').read_text()+'\nconst wcHumanLandingDuration='+landing_seconds+';\n'+Path(__file__).with_name('wc_human_v3_bridge.js').read_text()+'\n'+Path(__file__).with_name('wc_lead_profiles.js').read_text()+'\n'+Path(__file__).with_name('wc_lead_bridge.js').read_text()+'\nlet jannick=null;')
    one('function modelAt(i){if(i!==3)return null;return jannick||(jannick=makeJannick());}',"function modelAt(i){if(i===0)return WCHumanV3.model('niko',gl,prog,A,U);if(i===1)return WCHumanV3.model('claude',gl,prog,A,U);if(i===3)return WCHumanV3.model('milo',gl,prog,A,U);return null;}")
    one("const names=['','','','Jannick, das Würstchen'];","const names=['Niko','Claude','','Michael'];")
    one("selection=localStorage.getItem('ccchar-choice')==='-1'?-1:3;","const saved=window.wcPendingMainCharacter??localStorage.getItem('ccchar-choice');selection=['0','1','3'].includes(String(saved))?Number(saved):3;")
    one("const choices=[null,null,null,button(names[3],()=>{selection=3;updateChoice();refresh();})];","const choices=[button(names[0],()=>window.wcSelectMainCharacter(0)),button(names[1],()=>window.wcSelectMainCharacter(1)),null,button(names[3],()=>window.wcSelectMainCharacter(3))];const danceStyleButton=button('TANZSTIL: '+['TWIST','FREESTYLE','MACARENA'][wcHumanDanceStyle],()=>{wcHumanDanceStyle=(wcHumanDanceStyle+1)%3;cc49DanceStart=-1;danceStyleButton.textContent='TANZSTIL: '+['TWIST','FREESTYLE','MACARENA'][wcHumanDanceStyle];try{localStorage.setItem('wc-human-dance-style',String(wcHumanDanceStyle));}catch(_){}});")
    one('<div id="releaseProfile"></div>','<div id="releaseProfile"></div><div id="wcMainCharacters" aria-label="Hauptfigur auswählen" style="width:min(360px,85vw);margin:5px auto;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px;"><div style="grid-column:1/-1;font-size:12px;font-weight:800;text-align:left;color:#e8c38b">HAUPTFIGUR AUSWÄHLEN</div><button type="button" data-wc-main="3" aria-pressed="false" style="width:100%;margin:0;min-height:84px;padding:4px 3px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;line-height:1.15"><img src="/assets/human-v3/80644ac68e8ea2a9.jpg" alt="" width="58" height="58" loading="lazy" decoding="async" style="object-fit:cover;border-radius:4px;max-width:100%"><span data-wc-label="">MICHAEL</span><small style="font-size:10px;font-weight:600;color:#dce7ec">$1.000.000</small></button><button type="button" data-wc-main="0" aria-pressed="false" style="width:100%;margin:0;min-height:84px;padding:4px 3px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;line-height:1.15"><img src="/assets/human-v3/15625c77a07c9040.jpg" alt="" width="58" height="58" loading="lazy" decoding="async" style="object-fit:cover;border-radius:4px;max-width:100%"><span data-wc-label="">NIKO</span><small style="font-size:10px;font-weight:600;color:#dce7ec">$10.000</small></button><button type="button" data-wc-main="1" aria-pressed="false" style="width:100%;margin:0;min-height:84px;padding:4px 3px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;line-height:1.15"><img src="/assets/human-v3/cfb4cc2e1d8c2f41.jpg" alt="" width="58" height="58" loading="lazy" decoding="async" style="object-fit:cover;border-radius:4px;max-width:100%"><span data-wc-label="">CLAUDE</span><small style="font-size:10px;font-weight:600;color:#dce7ec">$0</small></button></div>')
    one("btn.onclick=()=>{refresh();panel.style.display='flex';};","window.wcSelectMainCharacter=function(value){if(![0,1,3].includes(value))return false;wcLeadSwitch(value);selection=value;window.wcPendingMainCharacter=value;updateChoice();modelAt(value);cc49DanceStart=-1;refresh();return true;};\n const refreshMain=()=>{for(const b of document.querySelectorAll('button[data-wc-main]')){const on=Number(b.dataset.wcMain)===selection;b.setAttribute('aria-pressed',String(on));b.style.borderColor=on?'#76e2c2':'#637d8d';b.style.background=on?'#31584f':'#152532';const label=b.querySelector('[data-wc-label]');const name=(on?'✓ ':'')+({0:'NIKO',1:'CLAUDE',3:'MICHAEL'}[b.dataset.wcMain]);if(label)label.textContent=name;else b.textContent=name;}};\n for(const b of document.querySelectorAll('#wcMainCharacters button[data-wc-main]'))b.onclick=()=>window.wcSelectMainCharacter(Number(b.dataset.wcMain));\n const oldRefresh=refresh;refresh=function(){oldRefresh();refreshMain();};refreshMain();\n btn.onclick=()=>{refresh();panel.style.display='flex';};")
    one("button('ORIGINALE FIGUR',()=>{selection=-1;try{localStorage.setItem('ccchar-choice','-1');}catch(_){}if(expansion&&expansion.avatar>=3)expansion.avatar=0;refresh();});",'')
    one("status.textContent='Jannick und die Originalfiguren sind bereit. NPCs behalten ihre eigenen Originalmodelle.';","status.textContent='Michael, Niko und Claude sind auswählbar. 102 menschliche NPC-Varianten und 50 Polizeimodelle mit Distanz-LOD.';")
    one("if(selection!==3){notice('Tanzen ist mit Jannick verfügbar.');return;}","if(![0,1,3].includes(selection)){notice('Wähle eine Hauptfigur.');return;}")
    one("return (performance.now()-cc49DanceStart)/1000%cc49DanceDuration+.001;","return (performance.now()-cc49DanceStart)/1000%wcHumanDanceDuration(selection,wcHumanDanceStyle)+.001;")
    one("function renderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,own,p){","function renderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,own,p){if(m.wcHumanV3)return wcHumanRenderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,own,p);")
    one("function handPosition(m,gesture){","function handPosition(m,gesture){if(m.wcHumanV3)return m.hand;")
    one("id=own?selection:peer&&p.avatar===6?3:-1,model=modelAt(id);","id=own?selection:peer&&p.avatar===6?3:peer&&p.avatar===3?0:peer&&p.avatar===4?1:-1;let model=modelAt(id);if(!own&&!peer)model=wcNPCModel(p,wcHumanNearby(p));")
    one("if(!own&&!peer){return wcOriginalNPC(p,phase,kind,tilt);}","if(p.wcRagdoll){wcDrawRagdoll(p);return;}if(!own&&!peer&&!model)return;")
    one("const imported=model&&!failed;","const imported=model&&(model.wcHumanV3||!failed);")
    one("console.warn('Character action fallback:',e);failed=true;draw=oldDraw;","console.warn('Character action fallback:',e);if(model?.wcHumanV3)model.disabled=true;else failed=true;draw=oldDraw;if(!own&&!peer)return;")
    one("if(modelAt(selection)&&!failed)out.avatar=3+selection;out.dance=cc49DancePhase();","if([0,1,3].includes(selection)&&!failed)out.avatar=3+selection;out.dance=cc49DancePhase();out.humanDanceStyle=wcHumanDanceStyle;")
    one("if(d.avatar===6)o.avatar=6;o.dance=Number.isFinite(d.dance)?clamp(d.dance,0,9.901):0;","if([3,4,6].includes(d.avatar))o.avatar=d.avatar;o.dance=Number.isFinite(d.dance)?clamp(d.dance,0,12.001):0;o.humanDanceStyle=clamp(Math.round(Number(d.humanDanceStyle)||0),0,2);")
    one("if(d.avatar===6)p.avatar=6;p.ivAiming","if([3,4,6].includes(d.avatar))p.avatar=d.avatar;p.wcHumanDanceStyle=clamp(Math.round(Number(d.humanDanceStyle)||0),0,2);p.ivAiming")
    one("phase=d.dance-.001,target=now-phase*1000,local=p.cc49DanceSince==null?-100:((now-p.cc49DanceSince)/1000%cc49DanceDuration+cc49DanceDuration)%cc49DanceDuration;if(p.cc49DanceSince==null||Math.min(Math.abs(local-phase),cc49DanceDuration-Math.abs(local-phase))>.45)","phase=d.dance-.001,target=now-phase*1000,duration=wcHumanDanceDuration(d.avatar===3?0:d.avatar===4?1:3,p.wcHumanDanceStyle),local=p.cc49DanceSince==null?-100:((now-p.cc49DanceSince)/1000%duration+duration)%duration;if(p.cc49DanceSince==null||Math.min(Math.abs(local-phase),duration-Math.abs(local-phase))>.45)")
    return source

HTML=_wc_human_v3_patch(HTML)
PEACEFUL_HTML=_wc_human_v3_patch(PEACEFUL_HTML)

# Character presentation: every equipped game prop is carried in front, not on the back.
def _wc_carry_presentation(source):
    def one(a,b):
        nonlocal source
        a,b=a.encode(),b.encode()
        if source.count(a)!=1: raise RuntimeError('carry presentation anchor '+repr(a[:100])+' count='+str(source.count(a)))
        source=source.replace(a,b,1)
    one("transition=null,wobble=[0,0]){","transition=null,wobble=[0,0],carry=false){")
    one("gl.bindBuffer(gl.ARRAY_BUFFER,g.b);if(m.frame!==k){","m.carryMix=carry?1-gesture:0;if(carry&&m.wcLiving&&!m.wcCarryPalms){const sums=[[0,0,0],[0,0,0]],counts=[0,0];for(let j=0;j<m.n;j++){const b=m.bones[j],i=b===4?0:b===7?1:-1;if(i<0)continue;counts[i]++;for(let k=0;k<3;k++)sums[i][k]+=pose[j*6+k]/1000;}m.wcCarryPalms=sums.map((v,i)=>v.map(x=>x/Math.max(1,counts[i])));}const ck=k+':carry:'+Number(carry);gl.bindBuffer(gl.ARRAY_BUFFER,g.b);if(m.frame!==ck){")
    # Keep both hands moving as a unit and leave the locomotion clip's legs and torso intact.
    one("// Approximate whole-body action poses on the imported mesh, never switch character.", """if(carry&&m.wcLiving&&pose&&[2,3,4,5,6,7,14,15].includes(m.bones[j])){
    const i=j*6,angles=WCHumanV3.carryAngles(false).map(q=>q*(1-gesture));
    const bob=(clip==='walk'||clip==='run')?.025*Math.abs(Math.sin(phase*Math.PI*2)):0;
    const val=k=>pose[i+k]+(fx?gesture*(fx.data[ri*m.n*6+i+k]-pose[i+k]):0);
    const pos=WCHumanV3.carryRotate([val(0)/1000,val(1)/1000-1.25,val(2)/1000],angles);
    const normal=WCHumanV3.carryRotate([val(3)/32767,val(4)/32767,val(5)/32767],angles);
    const supportWeight={5:.10,6:.50,15:.82,7:1}[m.bones[j]]||0;
    if(supportWeight&&m.wcCarryPalms){
     const palms=m.wcCarryPalms.map(v=>WCHumanV3.carryRotate([v[0],v[1]-1.25,v[2]],angles));
     const forward=WCHumanV3.carryRotate([0,0,1],angles),spacing=[0,.09,.16,.21][carry]||.09;
     for(let k=0;k<3;k++)pos[k]+=(palms[0][k]+forward[k]*spacing+(k===1?.035:0)-palms[1][k])*supportWeight*(1-gesture);
    }
    v[o]=pos[0];v[o+1]=pos[1]+1.25+bob;v[o+2]=pos[2];v[o+3]=normal[0];v[o+4]=normal[1];v[o+5]=normal[2];
   }
   // Approximate whole-body action poses on the imported mesh, never switch character.""")
    one("gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;","gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=ck;")
    one("const equip=wcGearState(p,now),drawing=m.clips.drawGear&&equip.id&&equip.q<1&&poseMode==='stand'&&!tilt;if(drawing){clip='drawGear';phase=equip.q*(m.clips.drawGear.count-1)/m.clips.drawGear.count;}",
        "const equip=wcGearState(p,now),drawing=false,carry=ccLoadoutOn()&&equip.id>=1&&equip.id<=3&&poseMode==='stand'&&clip!=='dance'&&!tilt&&!(own&&vehicleEntry)&&!p.car&&!p.dead?equip.id:0;")
    one("wcHeadMotion(p,speed,a,now,poseMode,amount):[0,0]);","wcHeadMotion(p,speed,a,now,poseMode,amount):[0,0],carry);")
    one("if(p===player&&id&&active()&&!car&&!vehicleEntry){aim=true;input.fire=false;}","if(p===player&&id&&active()&&!car&&!vehicleEntry){input.fire=false;}")
    one("const held=equip&&equip.q<.43?0:ccHeld(p,character?.[3]||0,tilt);","const held=ccHeld(p,character?.[3]||0,tilt);")
    one("ccBackDraw(p,x,y,z,a,size,bend,roll,held,oldDraw,imported?model:null);","/* Inventory is not displayed on the back. */")
    one("if(ccLoadoutOn()&&!car)ccBackDraw(player,x,y,z,a,size,tilt,roll,0,draw,m&&!failed?m:null);","/* No back-mounted inventory in the alternate player draw. */")
    one("const tx=x+c*(h[0]-.265)+q*(h[2]-.055),tz=z-q*(h[0]-.265)+c*(h[2]-.055);\n  drawFn(carriedEquipment[equipped],tx,y+h[1]-.82,tz,a,white,unit,0,[0,0,0,0],[0,0,0,0]);",
        """const carryMix=clamp(m?.carryMix||0,0,1),angles=WCHumanV3.carryAngles(!!m?.wcHumanV3).map(v=>v*carryMix);
  const pivot=WCHumanV3.carryRotate([.265,.82,.055],angles);
  const tx=x+c*(h[0]-pivot[0])+q*(h[2]-pivot[2]),tz=z-q*(h[0]-pivot[0])+c*(h[2]-pivot[2]);
  drawFn(carriedEquipment[equipped],tx,y+h[1]-pivot[1],tz,a+angles[1],white,unit,angles[0],[0,0,0,0],[0,0,0,0]);""")
    # Keep the existing flash only in the actual aim state; this is a display check, not a shooting rule.
    # A legacy equipment vertex tag invokes the old skeletal shader. Duplicate the same
    # mesh with a plain material for the imported presentation; retain legacy rendering.
    one("for(let n=9;n<b.v.length;n+=10)b.v[n]=16.25;out.push(b.upload());",
        "for(let n=9;n<b.v.length;n+=10)b.v[n]=16.25;const original=b.upload();for(let n=9;n<b.v.length;n+=10)b.v[n]=0;original.wcCarryMesh=b.upload();out.push(original);")
    one("drawFn(carriedEquipment[equipped],tx,y+h[1]-pivot[1],tz,a+angles[1]",
        "drawFn(carriedEquipment[equipped].wcCarryMesh,tx,y+h[1]-pivot[1],tz,a+angles[1]")
    one("if(elapsed>=0&&elapsed<120){","if(amount>.5&&elapsed>=0&&elapsed<120){")
    return source

HTML=_wc_carry_presentation(HTML)
PEACEFUL_HTML=_wc_carry_presentation(PEACEFUL_HTML)

# Character role wallets are captured with the existing save and restored on the same entry path.
def _wc_lead_wallet_patch(source):
    def one(a,b):
        nonlocal source
        a,b=a.encode(),b.encode()
        if source.count(a)!=1: raise RuntimeError('lead wallet anchor '+repr(a[:100])+' count='+str(source.count(a)))
        source=source.replace(a,b,1)
    one('function releasePack(){releaseSyncCars();','function releasePack(){const leadProfiles=window.wcLeadSnapshot?.()||null;releaseSyncCars();')
    one('return {version:1,stamp:Date.now(),region:regionIndex,position:','return {version:1,leadProfiles,stamp:Date.now(),region:regionIndex,position:')
    one("releaseAutoAt=clock;releaseStarted=true;scene='play';showHUD();hud();notice('Spielstand geladen", "releaseAutoAt=clock;releaseStarted=true;scene='play';window.wcLeadRestore?.(d);showHUD();hud();notice('Spielstand geladen")
    one("if(mode==='free')releaseFreeButton();else releaseStartButton();releaseDaily();","if(mode==='free')releaseFreeButton();else releaseStartButton();window.wcLeadBegin?.(true);releaseDaily();")
    one("finishSleep();exit();releaseDaily();","finishSleep();exit();window.wcLeadBegin?.(true);releaseDaily();")
    # The geographical world has its own new game boot; use local role cash there as well.
    if b'cash=accountProfile?.coins??10000;hp=100;clock=0;wanted=0;weapon=0;aim=false;' in source:
        one('cash=accountProfile?.coins??10000;hp=100;clock=0;wanted=0;weapon=0;aim=false;','hp=100;clock=0;wanted=0;aim=false;if(window.wcLeadEnterWorld){window.wcLeadEnterWorld();}else{cash=accountProfile?.coins??10000;weapon=0;}')
    return source

HTML=_wc_lead_wallet_patch(HTML)
PEACEFUL_HTML=_wc_lead_wallet_patch(PEACEFUL_HTML)




# Local metric world: the same streamed gameplay renderer, with the user's
# V14 geometry instead of a remote real-world tile service.
def _wc_large_world_patch(source):
    start=b"const geoRequested=new URLSearchParams(location.search).get('world')==='miami';"
    if start not in source:return source
    a=source.index(start);b=source.index(b'setup();\n})();',a)+len(b'setup();\n})();')
    t=source[a:b]
    def rep(old,new):
        nonlocal t
        if t.count(old)!=1:raise RuntimeError('large world anchor '+repr(old[:110])+' '+str(t.count(old)))
        t=t.replace(old,new,1)
    rep(start,b"const wcLocalWorld=new URLSearchParams(location.search).get('world')==='wurst';const geoRequested=wcLocalWorld||new URLSearchParams(location.search).get('world')==='miami';")
    # Retain the experimental assets for recovery, but do not expose the abandoned
    # large map in the normal menu. Classic gameplay is the only Wurst City entry.
    aa=t.index(b'if(!geoRequested){');bb=t.index(b'const origin=',aa)
    t=t[:aa]+b"if(!geoRequested){return;}\n"+t[bb:]
    rep(b'range=[-18000,12000,-15000,17000]',b'range=wcLocalWorld?[-25000,25000,-20000,20000]:[-18000,12000,-15000,17000]')
    rep(b'const spawn=coord(-80.1870,25.7760)',b'const spawn=wcLocalWorld?[2646.695,-188.123]:coord(-80.1870,25.7760)')
    spawn_start=b'let start=spawn.slice();const tile=need(...spawn);let score=Infinity;'
    spawn_end=b'activated=true;free=true;releaseStarted=true;'
    sa=t.index(spawn_start);sb=t.index(spawn_end,sa)
    original=t[sa:sb]
    body=original[len(spawn_start):]
    t=t[:sa]+b'let start=spawn.slice(),spawnHeading=0;const tile=need(...spawn);if(wcLocalWorld){const q=wcLocalChooseSpawn(tile,spawn,(x,z)=>!collides(x,z)&&!wetAt(x,z));if(!q){notice("Gehweg wird geladen");return;}start=[q.x,q.z];spawnHeading=q.a;}else{let score=Infinity;'+body+b'}'+t[sb:]
    rep(b'player={x:start[0],z:start[1],a:0,gait:0};yaw=0;pitch=.28;',b'player={x:start[0],z:start[1],a:spawnHeading,gait:0};yaw=spawnHeading;pitch=.18;')
    rep(b'function tileXY(x,z,zoom){',b'function tileXY(x,z,zoom){if(wcLocalWorld){const s=zoom===14?512:4096;return [Math.floor(x/s),Math.floor(z/s)];}')
    rep(b'function tileBounds(tx,ty,zoom){',b'function tileBounds(tx,ty,zoom){if(wcLocalWorld){const s=zoom===14?512:4096;return [tx*s,ty*s,(tx+1)*s,(ty+1)*s];}')
    rep(b'let VectorTile,PbfReader;',b'let VectorTile,PbfReader;\n'+Path(__file__).with_name('wc_local_world.js').read_bytes()+b'\n')
    rep(b'function waterFeature(t,x,z){',b'function waterFeature(t,x,z){if(wcLocalWorld)return !!t&&!wcLocalOnLand(t,x,z);')
    rep(b'const heightAt=(x,z)=>0;',b'const heightAt=(x,z)=>wcLocalWorld?wcLocalHeight(need(x,z),x,z):0;')
    rep(b'function wetAt(x,z){const tile=need(x,z);',b'function wetAt(x,z){const tile=need(x,z);if(wcLocalWorld)return !!tile&&!wcLocalOnLand(tile,x,z);')
    rep(b'const buf=new Uint8Array(await res.arrayBuffer()),raw=new VectorTile(new PbfReader(buf)),tile=extract(raw,q.tx,q.ty,q.z,dem);if(q.z===14){build(tile);tiles.set(q.k,tile);',b'let tile;if(wcLocalWorld)tile=wcLocalTileDecode(await res.json());else{const buf=new Uint8Array(await res.arrayBuffer()),raw=new VectorTile(new PbfReader(buf));tile=extract(raw,q.tx,q.ty,q.z,dem);}if(q.z===14){if(wcLocalWorld)wcLocalBuild(tile);else build(tile);tiles.set(q.k,tile);if(wcLocalWorld)wcLocalLoadAirport(tile);')
    rep(b'onlineButton.disabled=soloButton.disabled=false;',b'soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;')
    rep(b"stat('Miami-Daten geladen \xc2\xb7 '+tile.buildings.length+' Geb\xc3\xa4udeumrisse in der Startkachel.');",b"stat((wcLocalWorld?'Wurst City V14 geladen':'Miami-Daten geladen')+' \xc2\xb7 '+tile.buildings.length+' Geb\xc3\xa4ude in der Startkachel.');")
    rep(b'async function setup(){try{',b"""async function setup(){try{if(wcLocalWorld){wcLocalMetadata=await (await fetchTimeout('/api/wc-world/meta')).json();triangulate=wcLocalTriangulate;spawn.splice(0,2,...wcLocalMetadata.spawn);template='/api/wc-world/tile/{z}/{x}/{y}';stream(...spawn);return;}""")
    # Keep online states isolated until local map multiplayer is tested.
    rep(b"onlineButton.textContent='ONLINE SPIELEN \xc2\xb7 MIAMI';soloButton.textContent='FREIES SPIEL \xc2\xb7 MIAMI';",b"onlineButton.textContent=wcLocalWorld?'ONLINE - Gesamtkarte noch nicht freigegeben':'ONLINE SPIELEN \xc2\xb7 MIAMI';soloButton.textContent=wcLocalWorld?'FREIES SPIEL \xc2\xb7 WURST CITY':'FREIES SPIEL \xc2\xb7 MIAMI';")
    rep(b"$g('subtitle').textContent='REAL MIAMI \xc2\xb7 FLAT MAP 19.2';",b"$g('subtitle').textContent=wcLocalWorld?'WURST CITY \xc2\xb7 GESAMTKARTE 50 \xc3\x97 40 km':'REAL MIAMI \xc2\xb7 FLAT MAP 19.2';if(wcLocalWorld){attr.textContent='Originale Wurst City V14 Karte \xc2\xb7 Airport V4';attr.removeAttribute('href');status.textContent='Wurst City Kartendaten werden geladen \xe2\x80\xa6';}")
    rep(b"classicButton.onclick=()=>location.href='/?v=14.0';",b"classicButton.onclick=()=>location.href='/?v=14.0'+(new URLSearchParams(location.search).get('offline')==='1'?'&offline=1':'');")
    rep(b"notice('ECHTES MIAMI \xc2\xb7 Freie Erkundung');",b"notice(wcLocalWorld?'WURST CITY \xc2\xb7 Freie Erkundung':'ECHTES MIAMI \xc2\xb7 Freie Erkundung');")
    rep(b"$g('realInfo').textContent='REAL MIAMI \xc2\xb7 '+'FLAT MAP'+' \xc2\xb7 '+",b"$g('realInfo').textContent=(wcLocalWorld?'WURST CITY \xc2\xb7 50 \xc3\x97 40 km':'REAL MIAMI \xc2\xb7 FLAT MAP')+' \xc2\xb7 '+")
    rep(b'geoInitPlaces();geoInitRamps();',b'if(!wcLocalWorld){geoInitPlaces();geoInitRamps();}else{geoPlaces=[];geoRamps=[];}')
    # No extra temporary city models or roads added by geo infill.
    rep(b'for(const m of t.meshes)draw(m);}for(const a of cars)',b'if(wcLocalWorld)wcLocalDrawTile(t,center,true);else for(const m of t.meshes)draw(m);}for(const a of cars)')
    rep(b'for(const m of t.meshes)draw(m);drawGeoLife(t,p,performance.now());',b'if(wcLocalWorld)wcLocalDrawTile(t,c.e);else for(const m of t.meshes)draw(m);drawGeoLife(t,p,performance.now());')
    rep(b'wcGrassGeo.draw(Array.from(tiles.keys()).sort().join("|"),c.e[0],c.e[2],',b'wcGrassGeo.draw(Array.from(tiles.keys()).sort().join("|"),wcLocalWorld?p.x:c.e[0],wcLocalWorld?p.z:c.e[2],')
    rep(b'},quality);drawGeoRamps(p);',b'},quality);if(wcLocalWorld)wcLocalNightPools(p,light.level);drawGeoRamps(p);')
    rep(b'S=t.z===14?768:1024;',b'S=wcLocalWorld?(t.z===14?512:192):(t.z===14?768:1024);')
    rep(b"g.fillStyle='#63795c';g.fillRect(0,0,S,S);",b"g.fillStyle=wcLocalWorld?'#2c6579':'#63795c';g.fillRect(0,0,S,S);")
    rep(b"for(const f of t.parks)fill(f.rings,'#395844');",b"if(wcLocalWorld)for(const r of t.land)fill([r],'#63795c');for(const f of t.parks)fill(f.rings,'#395844');")
    # Keep only immediate requested pixels; world spans far more chunks than Miami.
    return source[:a]+t+source[b:]
HTML=_wc_large_world_patch(HTML)
PEACEFUL_HTML=_wc_large_world_patch(PEACEFUL_HTML)

# Material family encoded in the existing facade material attribute; geometry and
# collision stay unchanged. Applied to compact buildings in the old city.
def _wc_classic_photorealism(source):
    begin=b'if(M>1.5&&M<2.5){'
    end=b'if(M>2.5&&M<3.5){'
    if source.count(begin)!=1: raise RuntimeError('classic facade material anchor')
    i=source.index(begin);j=source.index(end,i)
    shade=Path(__file__).with_name('wc_classic_photo.glsl').read_bytes()
    source=source[:i]+shade+source[j:]
    old=b'm.box(x,0,z,w-.22,body,d-.22,col,2);'
    new=b'const wcFamily=style===0?0:style===1?1:2+(wcAssetHash(x,z,24)>.5?1:0);m.box(x,0,z,w-.22,body,d-.22,col,2+wcFamily*.10);'
    if source.count(old)!=1: raise RuntimeError('classic facade geometry anchor')
    return source.replace(old,new,1)
HTML=_wc_classic_photorealism(HTML)
PEACEFUL_HTML=_wc_classic_photorealism(PEACEFUL_HTML)

# Photo-scanned materials use the existing two WebGL texture slots and asynchronous
# local assets. Preserve procedural fallback on low-memory devices or failed uploads.
def _wc_photo_assets(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('photo atlas anchor '+repr(a[:90])+' '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'float shadowDepth(vec4 t)',Path(__file__).with_name('wc_photo_materials.glsl').read_bytes()+b'\nfloat shadowDepth(vec4 t)')
    one(b'function ivBindMaterials(){',Path(__file__).with_name('wc_photo_runtime.js').read_bytes()+b'\nfunction ivBindMaterials(){')
    # Performance reduces resolution and mesh detail, not the source material identity.
    one(b"if(state.failed||new URLSearchParams(location.search).get('textures')==='legacy'||quality===1)return;",b"if(state.failed||new URLSearchParams(location.search).get('textures')==='legacy')return;")
    one(b'if(!state.ready)return;\n for(let i=0;i<2;i++)',b'if(!state.ready)return;wcPhotoStart(state);wcPhotoUpload(state);\n for(let i=0;i<2;i++)')
    one(b'gl.uniform1i(state.b,3);gl.uniform1f(state.on,1);',b'gl.uniform1i(state.b,3);gl.uniform1f(state.on,state.photoState==="photo"?(state.photoLevel||2):1);')
    # Daytime panorama from original Poly Haven HDRI pixels in unused atlas cell 15.
    # Preserve the existing night/star and twilight dynamic sky, no extra sampler.
    one(b'float nightSky=(1.-smoothstep(.24,.43,light))',b'''if(ivMaterialsOn>5.5){
 float photoWeight=smoothstep(.22,.51,sunDirection.y)*smoothstep(.36,.58,light)*smoothstep(-.05,.07,r.y);
 if(photoWeight>.001){
  float u=fract((atan(r.z,r.x)-atan(sunDirection.z,sunDirection.x))/6.28318530718+.58);
  float v=acos(clamp(r.y,-1.,1.))/3.14159265359;
  vec2 texUV=vec2(.75,.75)+vec2(.01171875+u*.9765625,.005859375+v*.48828125)*.25;
  vec3 daySky=texture2D(ivMaterialA,texUV).rgb,cloudSky=texture2D(ivMaterialA,texUV+vec2(0.,.125)).rgb;
  vec3 actualSky=mix(daySky,cloudSky,smoothstep(.08,.75,wet))*mix(.78,1.,smoothstep(.40,.82,light));
  color=mix(color,actualSky,photoWeight);
 }
}
float nightSky=(1.-smoothstep(.24,.43,light))''')
    # The original rainbow palette is reserved for night. Dark glass during daylight.
    one(b'col+=C*night*lit*.95;',b'col=mix(vec3(.012,.017,.022)+col*.075,mix(vec3(.020,.028,.034),C*.94+vec3(.045),lit),night);')
    # The compact-facade material uses the same day/night window logic.
    one(b'col=mix(col,vec3(.095,.11,.11),wcReveal*.75*wcFacadeFade);',b'''col=mix(col,vec3(.095,.11,.11),wcReveal*.75*wcFacadeFade);
 // All actual pane surface is luminous at night. Keep opaque mullions
 // and reveal edges out of the emissive mask, including at a distant LOD.
 float wcBars=max(wcMullion,wcTransom);
 wcWindowMask=(1.-max(wcBars,wcReveal))*(1.-step(.5,interiorLight));
 wcWindowDay=vec3(.010,.015,.022)+col*.035;
 wcWindowRadiance=wcArchitecturalGlow(room);
 col=mix(col,wcWindowDay,wcWindowMask);''')
    # Explicit frontages use independent colored window selection in the dedicated facade tag.
    one(b'return 4.11+.27*(a-Math.floor(a));',b'return 4.35;')
    one(b'place(u,y,ww,hh,.08,[.19,.28,.35],pane(f,j,side,axis),.025);',b'''const wcPaneSeed=wcAssetHash(x+j*1.7+side,z+f*2.9,axis+60),wcPaneColors=[[1,.49,.16],[.24,.75,1],[.62,.31,1],[.35,1,.62],[1,.85,.39]];place(u,y,ww,hh,.08,wcPaneSeed<.49?[.12,.16,.19]:wcPaneColors[Math.floor(wcPaneSeed*17)%5],pane(f,j,side,axis),.025);''')

    # Sample scanned albedo, normal XY and roughness before the existing direct-light BRDF.
    one(b'float film=clamp(wet,0.,1.)*(urbanRoad?',b"""if(ivMaterialsOn>1.5&&interiorLight<.5){
 float tile=urbanRoad?0.:urbanBrick?2.:1.;
 float fade=(1.-smoothstep(27.,92.,length(eye-P)));
 vec2 texuv=uv/(urbanRoad?3.0:urbanBrick?2.45:1.75);
 vec3 realAlbedo=wcPhotoColor(texuv,tile),nr=wcPhotoNormalRough(texuv,tile);
 vec3 photoTint=mix(vec3(1.),C,urbanRoad?.10:.27);
 col=mix(col,realAlbedo*photoTint,fade*(urbanRoad?.88:.78));
 roughness=mix(roughness,nr.b,fade*.78);
 n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*.46);
}
float film=clamp(wet,0.,1.)*(urbanRoad?""")
    # Compact facade gets photo masonry on the wall, never over the window glass.
    one(b'float wcLeft=mix(.18,.10,step(1.5,wcFamily));',b"""if(ivMaterialsOn>1.5&&abs(n.y)<.65){
 float tile=wcFamily<.5?2.:1.;
 vec2 texuv=vec2(axis,P.y)/(tile>1.5?2.45:1.75);
 vec3 tex=wcPhotoColor(texuv,tile);
 col=mix(col,tex*mix(vec3(1.),C,.24),wcFacadeFade*.77);
}
float wcLeft=mix(.18,.10,step(1.5,wcFamily));""")
    # Leave blade geometry in place; photo grass only affects underlying terrain.
    one(b'if(ivMaterialsOn>.5&&dist<105.){',b"""if(ivMaterialsOn>1.5&&dist<105.&&interiorLight<.5){
 if(M>5.5&&M<6.25||M>32.9&&M<33.2&&C.g>C.r*1.04){
  float fade=1.-smoothstep(18.,95.,dist);vec3 g=wcPhotoColor(P.xz/2.5,3.);
  col=mix(col,g*light,fade*.78);
 }
}
if(ivMaterialsOn>.5&&ivMaterialsOn<1.5&&dist<105.){""")
    return source
HTML=_wc_photo_assets(HTML)
PEACEFUL_HTML=_wc_photo_assets(PEACEFUL_HTML)

# Distance rendering without screen-door dithering: opaque geometry keeps depth
# correctness, single-LOD partitioning avoids overlapping silhouettes, and the
# atmospheric horizon continuously hides the end of the visible world.
def _wc_fog_reveal(source):
    start=b'if(shadowPass<.5&&cc45Fade.y>0.){float vis='
    i=source.find(start)
    if i<0: raise RuntimeError('range dither anchor missing')
    end=b'}if(shadowPass>.5){'
    j=source.find(end,i)
    if j<0: raise RuntimeError('range dither end missing')
    replacement=b"""float wcRangeFog=0.;
if(shadowPass<.5&&abs(cc45Fade.y)>0.){
 float nearD=abs(cc45Fade.x),farD=abs(cc45Fade.y),d=length(P.xz-eye.xz);
 float wcSwitch=.5*(nearD+farD);
 // Complementary near/far LODs have one identical world-unit switch boundary.
 if(cc45Fade.x<0.){if(d<wcSwitch)discard;}
 else if(cc45Fade.y<0.){if(d>=wcSwitch)discard;}
 else{if(d>=farD)discard;wcRangeFog=smoothstep(nearD,farD,d);}
}
if(shadowPass>.5){"""
    source=source[:i]+replacement+source[j+len(end):]
    import re
    source,n=re.subn(rb'vec3 outc=mix\(col,haze,clamp\(fog,0\.,(?:1\.|\.94)\)\);',
        b'vec3 outc=mix(col,haze,clamp(max(fog,wcRangeFog),0.,1.));',source,count=1)
    if n!=1: raise RuntimeError('range haze anchor missing')
    # The classic streamed skyline and the detailed block share the same cutoff.
    if b'wcDrawHorizon(regionWorld,c,r)' in source:
        source=source.replace(b'cc45Range(start,end);draw(o.m);',b'cc45Range(start,-end);draw(o.m);',1)
        source=source.replace(b'd>970||!cc45Chunk(o,c,920,95)',b'd>Math.max(180,Math.min(780,r*2.2))+100||!cc45Chunk(o,c,Math.max(180,Math.min(780,r*2.2)),95)',1)
        source=source.replace(b'gl.uniform1f(U.wcStreamHorizon,0);let realShadows=',b'gl.uniform1f(U.wcStreamHorizon,inside||scene==="flight"?0:Math.max(180,Math.min(780,cc37DrawDistance()*2.2)));let realShadows=',1)
        source=source.replace(b'horizonLimit*.56),horizonLimit',b'horizonLimit*.30),horizonLimit',1)
        source=source.replace(b'cc45Range(72,110);wcDrawOriginal',b'cc45Range(72,-110);wcDrawOriginal',2)
        source=source.replace(b'cc45Range(94,132);for(const f',b'cc45Range(94,-132);for(const f',1)
        source=source.replace(b'cc45Range(94,132);\n for(const f',b'cc45Range(94,-132);\n for(const f',1)
    return source
HTML=_wc_fog_reveal(HTML)
PEACEFUL_HTML=_wc_fog_reveal(PEACEFUL_HTML)

# Protect frame rate before the expanded, high-detail asset set is drawn.
# Reduce resolution and far geometry only under sustained frame pressure.
def _wc_frame_pressure(source):
    a=b'if((quality!==1)&&now-q.scaleAt>3000){if(q.down>=3){scale=clamp(scale-.075,.43,1);q.down=0;q.scaleAt=now;}else if(q.up>=8){scale=clamp(scale+.035,.43,1);q.up=0;q.scaleAt=now;}}'
    b=b'const floor=wcResolutionFloor(quality);if(scale<floor){scale=floor;q.down=q.up=0;q.scaleAt=now;}else if(now-q.scaleAt>1000&&fps<18&&scale>floor){scale=clamp(scale-(fps<10?.20:.12),floor,1);q.down=0;q.scaleAt=now;}else if(now-q.scaleAt>3000){if(q.down>=2&&scale>floor){scale=clamp(scale-.075,floor,1);q.down=0;q.scaleAt=now;}else if(q.up>=8&&scale<1){scale=clamp(scale+.035,floor,1);q.up=0;q.scaleAt=now;}}'
    if source.count(a)!=1: raise RuntimeError('frame resolution anchor')
    source=source.replace(a,b,1)
    # Preserve the selected fidelity while keeping the existing long-edge/DPR caps.
    # Both render paths share the same dimensions, including portrait screens.
    a=b'function wcGeoRenderSize(cssW,cssH,rat,preset,resScale){'
    b=b'function wcResolutionFloor(preset){return preset>=3?.85:preset===2?.67:.40;}\nfunction wcGeoRenderSize(cssW,cssH,rat,preset,resScale){'
    if source.count(a)!=1: raise RuntimeError('frame quality function anchor')
    source=source.replace(a,b,1)
    a=b'const scale=Math.max(.4,Math.min(1,Number.isFinite(resScale)?resScale:1)),fac='
    b=b'const scale=Math.max(wcResolutionFloor(preset),Math.min(1,Number.isFinite(resScale)?resScale:1)),fac='
    if source.count(a)!=1: raise RuntimeError('frame quality floor anchor')
    source=source.replace(a,b,1)
    # The geographic IIFE owns the imported source, but both renderers and
    # adaptive quality call these pure sizing helpers. Hoist the exact math
    # into the outer classic scope so the geographic renderer can inherit it.
    start=b'function wcResolutionFloor(preset){'
    end=b'\nfunction wcLocalMassingDraw('
    outer=b'function smoothstepReal('
    if source.count(start)!=1 or source.count(end)!=1 or source.count(outer)!=1:raise RuntimeError('frame size scope anchor')
    left=source.index(start);right=source.index(end,left)
    size_helpers=source[left:right]
    if size_helpers.count(b'function wcGeoRenderSize(')!=1 or size_helpers.count(b'function ' )!=2:raise RuntimeError('frame size scope helper')
    source=source[:left]+source[right:]
    source=source.replace(outer,size_helpers+b'\n'+outer,1)
    a=b'let cap=quality===3?2600:quality===2?1800:1250;let dpr=quality===3?Math.min(2.0,window.devicePixelRatio||1):quality===2?Math.min(1.45,window.devicePixelRatio||1):1;let factor=Math.min(dpr,cap/cv.clientWidth)*scale;let w=Math.max(1,Math.floor(cv.clientWidth*factor)),h=Math.max(1,Math.floor(cv.clientHeight*factor));'
    b=b'const [w,h]=wcGeoRenderSize(cv.clientWidth,cv.clientHeight,window.devicePixelRatio||1,quality,scale);'
    if source.count(a)!=1: raise RuntimeError('classic frame size anchor')
    source=source.replace(a,b,1)
    a=b'target=(quality===3?[180,235,310]:[150,195,245])[tier]+Math.min(35,Math.abs(car?.v||0)*.20);'
    b=b'target=Math.min((quality===3?[180,235,310]:[150,195,245])[tier]+Math.min(35,Math.abs(car?.v||0)*.20),(cc43Quality.state?.avg||30)<17?112:(cc43Quality.state?.avg||30)<24?145:420);'
    if source.count(a)!=1: raise RuntimeError('frame distance anchor')
    source=source.replace(a,b,1)
    a=b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,quality);'
    b=b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,Math.min(quality,cc43Quality(null,quality)+1));'
    if source.count(a)!=1: raise RuntimeError('frame grass anchor')
    return source.replace(a,b,1)
HTML=_wc_frame_pressure(HTML)
PEACEFUL_HTML=_wc_frame_pressure(PEACEFUL_HTML)

# Local wheel-surface visuals, applied after grass and weather materials.
def _wc_tire_tracks(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError("WC tire track anchor missing/ambiguous: "+repr(a))
        source=source.replace(a,b,1)
    module=__import__("pathlib").Path(__file__).with_name("wc_tire_tracks.js").read_bytes()
    one(b'function wcSurfaceTriangles(v){',module+b'\nfunction wcSurfaceTriangles(v){')
    one(b'cx,cz,y,green,area,b:',b'cx,cz,y,green,road:m>31.5&&m<32.5,area,b:')
    one(b'draw(key,x,z,ground,tier=2){',b'draw(key,x,z,ground,tier=2,marks=null){')
    one(b'need.push({k,i,j,d,level,old,step,style});',b'need.push({k,i,j,d,level,old,step,style,rev:marks?marks.chunkRevision(i,j):0});')
    one(b'if(v.old?.level===v.level&&v.old?.style===v.style||budget<=0)continue;',b'if((v.old?.level===v.level&&v.old?.style===v.style&&v.old?.trackRev===v.rev)||budget<=0)continue;')
    one(b'v.step,ground,sourceGrass);dispose(v.old);chunks.set(v.k,{level:v.level,style:v.style,',b'v.step,v.rev?(x,z)=>marks.crushed(x,z)?null:ground(x,z):ground,sourceGrass);dispose(v.old);chunks.set(v.k,{trackRev:v.rev,level:v.level,style:v.style,')
    grass=b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,'
    i=source.index(grass)
    j=source.index(b';',i)
    call=source[i:j]
    one(call,b'wcTireRuntime.tick(performance.now(),regionWorld,active()&&!roomAt?car:null,active()&&!roomAt?cars:[],p);'+call[:-1]+b',wcTireRuntime)')
    one(b'gl.enable(gl.BLEND);gl.depthMask(false);for(let o of cars)if(D(o,p)<65)draw(shadowModel,',b'wcTireRuntime.draw(performance.now(),p);gl.enable(gl.BLEND);gl.depthMask(false);for(let o of cars)if(D(o,p)<65)draw(shadowModel,')
    one(b'if(M>4.006&&M<4.045){float broken=',b"""if(M<=-8.&&M>-9.){
      float a=clamp(-M-8.,0.,.85),d=length(eye-P);
      float grain=noise2(P.xz*36.);vec3 mud=C*(.30+.70*light)*(.78+.36*grain);
      gl_FragColor=vec4(wcP4Output(mud),a*(1.-smoothstep(42.,55.,d)));return;
    }if(M>4.006&&M<4.045){float broken=""")
    return source
HTML=_wc_tire_tracks(HTML)
PEACEFUL_HTML=_wc_tire_tracks(PEACEFUL_HTML)

from wc_vehicle_visuals import apply as _wcVehicleVisuals
HTML=_wcVehicleVisuals(HTML)
PEACEFUL_HTML=_wcVehicleVisuals(PEACEFUL_HTML)

from wc_facade_patch import facade_patch as _wcFacadePatch
HTML=_wcFacadePatch(HTML)
PEACEFUL_HTML=_wcFacadePatch(PEACEFUL_HTML)

# Optional replacement city: separate local tile endpoint and no multiplayer.
def _wc_new_city_preview(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('new-city preview anchor '+repr(a)+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b"const wcLocalWorld=new URLSearchParams(location.search).get('world')==='wurst';",b"const wcNewCity=new URLSearchParams(location.search).get('world')==='newcity';const wcLocalWorld=wcNewCity||new URLSearchParams(location.search).get('world')==='wurst';const wcLocalBase=wcNewCity?'/api/wc-new-city':'/api/wc-world';")
    one(b"range=wcLocalWorld?[-25000,25000,-20000,20000]",b"range=wcNewCity?[-512,2560,-1024,4608]:wcLocalWorld?[-25000,25000,-20000,20000]")
    one(b"fetchTimeout('/api/wc-world/meta')",b"fetchTimeout(wcLocalBase+'/meta')")
    one(b"spawn.splice(0,2,...wcLocalMetadata.spawn);",b"spawn.splice(0,2,...wcLocalMetadata.spawn);if(wcNewCity&&Array.isArray(wcLocalMetadata.range))range.splice(0,4,...wcLocalMetadata.range);")
    one(b"template='/api/wc-world/tile/{z}/{x}/{y}'",b"template=wcLocalBase+'/tile/{z}/{x}/{y}'")
    one(b"fetchTimeout('/api/wc-world/'+v.key)",b"fetchTimeout(wcLocalBase+'/'+v.key)")
    one(b"const b=t.bounds,a=wcLocalMetadata.airport;if(",b"const b=t.bounds,a=wcLocalMetadata.airport;if(!a)return;if(")
    one(b"const local=geo&&typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='wurst';",b"const local=geo&&typeof location!=='undefined'&&['wurst','newcity'].includes(new URLSearchParams(location.search).get('world'));")
    one("wcLocalWorld?'Wurst City V14 geladen'".encode(),b"wcNewCity?'Neue Stadt - Vorschau geladen':wcLocalWorld?'Wurst City V14 geladen'")
    one("wcLocalWorld?'WURST CITY · GESAMTKARTE 50 × 40 km'".encode(),"wcNewCity?'WURST CITY · NEUE STADT · PROTOTYP':wcLocalWorld?'WURST CITY · GESAMTKARTE 50 × 40 km'".encode())
    one("attr.textContent='Originale Wurst City V14 Karte · Airport V4';".encode(),"attr.textContent=wcNewCity?'Neue Stadt · Parks · Freies Spiel': 'Originale Wurst City V14 Karte · Airport V4';".encode())
    one("wcLocalWorld?'FREIES SPIEL · WURST CITY'".encode(),"wcNewCity?'FREIES SPIEL · NEUE STADT':wcLocalWorld?'FREIES SPIEL · WURST CITY'".encode())
    one("wcLocalWorld?'WURST CITY · 50 × 40 km'".encode(),"wcNewCity?'NEUE STADT · PROTOTYP':wcLocalWorld?'WURST CITY · 50 × 40 km'".encode())
    one("wcLocalWorld?'WURST CITY · Freie Erkundung'".encode(),"wcNewCity?'NEUE STADT · Freie Erkundung (Vorschau)':wcLocalWorld?'WURST CITY · Freie Erkundung'".encode())
    one(b"if(!geoRequested){return;}\n",b"""if(!geoRequested){const btn=document.createElement('button');btn.textContent='NEUE STADT \xc2\xb7 ORIGINALMODELLE';btn.style.gridColumn='span 2';btn.onclick=()=>location.href='/?world=newcity'+(new URLSearchParams(location.search).get('offline')==='1'?'&offline=1':'');(document.querySelector('#menu .cc13actions')||document.getElementById('menu'))?.prepend(btn);const old=document.getElementById('free'),online=document.getElementById('onlineMenu');if(old)old.textContent='KLASSISCHE KARTE \xc2\xb7 FREIES SPIEL';if(online&&!online.disabled)online.textContent='ONLINE SPIELEN \xc2\xb7 KLASSIK';return;}\n""")
    one(b'let cap=quality===2?1700:1200,dpr=quality===2?Math.min(1.4,devicePixelRatio||1):1,fac=Math.min(dpr,cap/cv.clientWidth),w=Math.max(1,Math.floor(cv.clientWidth*fac)),h=Math.max(1,Math.floor(cv.clientHeight*fac));',b'const [w,h]=wcGeoRenderSize(cv.clientWidth,cv.clientHeight,devicePixelRatio||1,quality,scale);')
    one(b"const wcP2Frame=wcP2Begin(c,w,h,false);",b"if(wcNewCity){wcFacadeBegin(c);wcMidFacadeBegin();wcArchDecorBegin();}const wcP2Frame=wcP2Begin(c,w,h,false);")
    return source
HTML=_wc_new_city_preview(HTML)
PEACEFUL_HTML=_wc_new_city_preview(PEACEFUL_HTML)

# Source material UVs occupy C.rg only on four negative dedicated facade tags.
# Exact source scan is shaded through the same BRDF, street lights, fog and filmic pipeline.
def _wc_source_facade_photo(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('source facade photo anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'if(urbanRoad||urbanPaving||urbanConcrete||urbanBrick){',Path(__file__).with_name('wc_source_facade_photo.glsl').read_bytes()+b' else if(urbanRoad||urbanPaving||urbanConcrete||urbanBrick){')
    one(b'float vis=(urbanRoad||urbanPaving||urbanConcrete||urbanBrick)?1.:sunVisibility(P,n);',b'float vis=(urbanRoad||urbanPaving||urbanConcrete||urbanBrick||wcSourceFace)?1.:sunVisibility(P,n);')
    one(b'col+=C*vec3(1.,.72,.38)*wcLamp[li].w',b'col+=wcFaceAlbedo*vec3(1.,.72,.38)*wcLamp[li].w')
    one(b'col=mix(col,max(col,C*vec3(.30,.37,.49))+C*vec3(.08,.10,.15),nightFill*.82);',b'col=mix(col,max(col,wcFaceAlbedo*vec3(.30,.37,.49))+wcFaceAlbedo*vec3(.08,.10,.15),nightFill*.82);')
    one(b'col+=clamp(C*wcSurfaceTint,0.,1.)*min(ivLightSum,vec3(.55))',b'col+=clamp(wcFaceAlbedo*wcSurfaceTint,0.,1.)*min(ivLightSum,vec3(.55))')
    one(b'if(dist<65. && M<10.',b'if(dist<65. && !wcSourceFace && M<10.')
    one(b'outc+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;',b'/* deterministic, grain-free image */')
    one(b'vec3 groundBounce=vec3(.14,.12,.10);',b'vec3 groundBounce=mix(vec3(.14,.12,.10),vec3(.24,.22,.19),daySun);')
    one(b'vec3 b=mix(vec3(l),c,mix(1.12,.93,clamp(wet,0.,1.)));',b'vec3 b=mix(vec3(l),c,mix(1.045,.95,clamp(wet,0.,1.)));')
    one(b'vec3(.88,.96,1.10),low*.65',b'vec3(.95,.98,1.035),low*.55')

    return source
HTML=_wc_source_facade_photo(HTML)
PEACEFUL_HTML=_wc_source_facade_photo(PEACEFUL_HTML)

def wc_facility_photo(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('facility shader anchor '+repr(a[:100])+' '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'vec3 col=C*wcHumanPixel.rgb,n=normalize(N);',b'''vec3 col=C*wcHumanPixel.rgb,n=normalize(N);
 bool wcFacRoad=M>32.14&&M<32.26;
 bool wcFacConcrete=M>33.535&&M<33.60;
 bool wcFacMetal=M>33.725&&M<33.80;
 // Architectural glass occupies the 4.1..4.4 band; original vehicles
 // use their separate <4.1 or negative source-glass material tags.
 bool wcFacGlass=M>4.1&&M<4.4&&wcVehicleTint<.5&&interiorLight<.5;
 float wcWindowMask=0.;
 vec3 wcWindowDay=vec3(.010,.015,.022),wcWindowRadiance=vec3(0.);
 bool wcFacGrass=M>6.04&&M<6.18;
 bool wcFacWater=M>7.06&&M<7.24;
''')
    one(b'col=mix(col,realAlbedo*photoTint,fade*(urbanRoad?.88:.78));',b'''if(wcFacRoad||wcFacConcrete){
  // Use luminance-normalized scanned detail, preserving original runway/paving
  // gray and color rather than replacing source-correct paint with an atlas hue.
  float texL=dot(realAlbedo,vec3(.2126,.7152,.0722));
  float textureGain=clamp(texL/(urbanRoad?.350:.523),.62,1.38);
  col=mix(col,C*textureGain,fade*.82);
 }else col=mix(col,realAlbedo*photoTint,fade*(urbanRoad?.88:.78));''')
    one(b'col=mix(C*.55,atmosphere(rr),.52);col=mix(col,vec3(.34,.38,.40),metal);col*=.85+.15*f.y;',
        b'''if(wcFacMetal){
 float wcFres=pow(1.-abs(dot(normalize(eye-P),n)),4.);
 col=mix(C*(.87+.20*rnd),C*.72+atmosphere(rr)*.28,.14+.24*wcFres);
 col*=1.-metal*.12;
 }else{col=mix(C*.55,atmosphere(rr),.52);col=mix(col,vec3(.34,.38,.40),metal);col*=.85+.15*f.y;}''')
    # One deterministic palette across all architectural window families.
    # Emit above display white on the FP16 path for real bloom; no occupancy
    # cutoff anywhere. Retain the existing fog/filmic output and day glass.
    one(b'float shadowDepth(vec4 t)',b'''vec3 wcArchitecturalGlow(float seed){
 vec3 room=seed<.20?vec3(1.,.49,.16):seed<.40?vec3(.29,.70,1.):seed<.60?vec3(.72,.40,1.):seed<.80?vec3(.43,1.,.67):vec3(1.,.85,.46);
 return room*(1.12+.32*fract(seed*17.73))+vec3(.025);
}
float shadowDepth(vec4 t)''')
    one(b'if(M>4.30&&M<4.40){float night=',b'if(wcFacGlass||(M>4.30&&M<4.40&&wcVehicleTint<.5)){float night=')
    one(b'col=mix(vec3(.012,.017,.022)+col*.075,mix(vec3(.020,.028,.034),C*.94+vec3(.045),lit),night);',
        b'''if(wcFacGlass){
 // Opaque architectural window only; color and reflectivity vary per pane.
 vec3 wcView=normalize(eye-P);float reflectAmt=.03+.10*pow(1.-abs(dot(wcView,n)),4.);
 wcWindowDay=vec3(.010,.015,.022)+atmosphere(reflect(-wcView,n))*reflectAmt*.16;
 vec3 wcKey=floor(clamp(C,0.,1.)*16.+.5);float wcSeed=hash2(vec2(wcKey.r*7.+wcKey.b*3.,wcKey.g*11.+wcKey.b*5.));
 wcWindowMask=1.;wcWindowRadiance=wcArchitecturalGlow(wcSeed);
 col=wcWindowDay;
 }else col=mix(vec3(.012,.017,.022)+col*.075,mix(vec3(.020,.028,.034),C*.94+vec3(.045),lit),night);''')
    one(b'if(M>4.1&&M<4.4){vec2 pane=',b'if(M>4.1&&M<4.4&&!wcFacGlass&&wcVehicleTint<.5){vec2 pane=')
    # Resolve emission after direct illumination, shadow attenuation,
    # reflectivity, weather, local street lamps, and opacity branches.
    # Every actual window surface lights at full night; fog still applies.
    one(b'vec3 outc=mix(col,haze,clamp(max(fog,wcRangeFog),0.,1.));',b'''if(M>4.401&&M<4.409&&interiorLight<.5){wcWindowMask=1.;wcWindowDay=vec3(.018,.021,.027)+C*.045;wcWindowRadiance=C*1.24+vec3(.04);}
    float wcAllWindowsNight=1.-smoothstep(.08,.42,light);
    col=mix(col,mix(wcWindowDay,wcWindowRadiance,wcAllWindowsNight),clamp(wcWindowMask,0.,1.));
    vec3 outc=mix(col,haze,clamp(max(fog,wcRangeFog),0.,1.));''')

    one(b'if(M<6.25){col=mix(live,dead,decay)*(.82+.31*mix(.5,fine,nearGrass))*light;}',
        b'''if(wcFacGrass){col=C*(.88+.20*tuft)*light;}
 else if(M<6.25){col=mix(live,dead,decay)*(.82+.31*mix(.5,fine,nearGrass))*light;}''')
    one(b'col=mix(col,g*light,fade*.78);',b'''if(wcFacGrass){
  float wcGrassL=dot(g,vec3(.2126,.7152,.0722));
  col=mix(col,C*clamp(wcGrassL/.515,.66,1.32)*light,fade*.63);
 }else col=mix(col,g*light,fade*.78);''')
    one(b'float shore=exp(-coastD*.085);vec3 deep=',b'''if(wcFacWater){
  // Original relocated harbor center (680,-85.33), not old classic beach x=195.
  vec2 wcH=P.xz-vec2(680.,-85.33);
  coastD=abs(1.-length(wcH/vec2(215.,119.)))*119.;
  if(wcH.x>190.&&abs(wcH.y)<49.)coastD=max(18.,coastD);
 }
 float shore=exp(-coastD*.085)*(wcFacWater?.18:1.);vec3 deep=''')
    one(b'deep=mix(deep,vec3(.19,.52,.45),shore*.62);',
        b'deep=mix(deep,vec3(.19,.52,.45),shore*.62);if(wcFacWater)deep=mix(C,vec3(.025,.16,.22),.35);')
    return source

HTML=wc_facility_photo(HTML)
PEACEFUL_HTML=wc_facility_photo(PEACEFUL_HTML)

# Use matching streamed lamp geometry to light the actual new city's streets.
def _wc_wear_lighting(source):
    a=b'float ivFogHeight=max(0.,(P.y+eye.y)*.5);'
    if source.count(a)!=1:raise RuntimeError('wear fog anchor')
    source=source.replace(a,Path(__file__).with_name('wc_material_wear.glsl').read_bytes()+b'\n'+a,1)
    a=b'cinematicSky(c,w,h,false);geoY=0;for(const t of tiles.values())'
    if source.count(a)!=1:raise RuntimeError('geo light anchor '+str(source.count(a)))
    return source.replace(a,b'cinematicSky(c,w,h,false);if(wcLocalWorld)wcLocalBindStreetLights(p,light.level);geoY=0;for(const t of tiles.values())',1)
HTML=_wc_wear_lighting(HTML)
PEACEFUL_HTML=_wc_wear_lighting(PEACEFUL_HTML)

from wc_crash_particles import apply as _wcCrashParticles
HTML=_wcCrashParticles(HTML)
PEACEFUL_HTML=_wcCrashParticles(PEACEFUL_HTML)

# Actual source car asset models, retained gameplay and distance-bounded GPU budget.
from wc_reference_vehicles import apply as _wcRefVehicles
HTML=_wcRefVehicles(HTML)
PEACEFUL_HTML=_wcRefVehicles(PEACEFUL_HTML)

from wc_more_vehicles import apply as _wcMoreVehicles
HTML=_wcMoreVehicles(HTML)
PEACEFUL_HTML=_wcMoreVehicles(PEACEFUL_HTML)

# Near tile ordering prevents farther buildings consuming the source facade budget first.
def _wc_reference_streets(source):
    a=b'if(wcLocalWorld)wcLocalBindStreetLights(p,light.level);geoY=0;for(const t of tiles.values())'
    b=b'if(wcLocalWorld)wcLocalBindStreetLights(p,light.level);geoY=0;const wcOrderedTiles=wcNewCity?[...tiles.values()].sort((a,b)=>{return wcLocalTileDetailScore(a,c.e)-wcLocalTileDetailScore(b,c.e)}):tiles.values();if(wcNewCity)wcCanopyPrepare(wcOrderedTiles,c.e,wcFurnitureTier(),p);for(const t of wcOrderedTiles)'
    if source.count(a)!=1:raise RuntimeError('reference streets ordering anchor')
    return source.replace(a,b,1)
HTML=_wc_reference_streets(HTML)
PEACEFUL_HTML=_wc_reference_streets(PEACEFUL_HTML)

# Source-derived tree UV cards, alpha-tested in visible and shadow passes.
def _wc_tree_leaf_reference(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('tree leaf anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'uniform sampler2D wcHumanTex;',b'uniform sampler2D wcHumanTex;uniform sampler2D wcTreeLeafTex;uniform float wcTreeLeafOn;')
    one(b'vec4 wcHumanPixel=vec4(1.);',b'''vec4 wcTreeSample=vec4(1.);bool wcTreeCard=M>35.165&&M<35.205;bool wcGrassCard=M>6.36&&M<6.46;bool wcDenseGrassCard=M>6.39&&M<6.415;bool wcLawnGrassCard=M>6.415&&M<6.46;
 if(wcTreeCard||wcGrassCard){if(wcTreeLeafOn<.5)discard;vec2 foliageUV=(C.rg*.984375+vec2(.0078125))*.5;foliageUV.x+=(wcGrassCard&&!wcDenseGrassCard)?.5:0.;foliageUV.y+=(wcDenseGrassCard||wcLawnGrassCard)?.5:0.;wcTreeSample=texture2D(wcTreeLeafTex,foliageUV);if(wcTreeSample.a<(wcLawnGrassCard?.22:wcDenseGrassCard?.22:wcGrassCard?.28:.32))discard;}
 vec3 wcLeafBase=wcTreeCard||wcGrassCard?wcTreeSample.rgb:C;
 vec4 wcHumanPixel=vec4(1.);''')
    one(b'vec3 col=C*wcHumanPixel.rgb,n=normalize(N);',b'vec3 col=wcLeafBase*wcHumanPixel.rgb,n=normalize(N);')
    one(b'col=C*wcSurfaceTint*(.81+.22*tuft)*light;',b'col=wcGrassCard?wcLeafBase*vec3(1.10,1.17,1.06)*(.81+.22*tuft)*light:C*wcSurfaceTint*(.81+.22*tuft)*light;')
    one(b'col+=C*vec3(.24,.30,.08)*trans*light*.45;',b'col+=wcLeafBase*vec3(.24,.30,.08)*trans*light*.45;')
    one(b'vec3 wcFaceAlbedo=C;',b'vec3 wcFaceAlbedo=wcLeafBase;')
    one(b'col+=C*vec3(.39,.55,.18)*ivLeafBack',b'col+=wcLeafBase*vec3(.39,.55,.18)*ivLeafBack');
    return source
HTML=_wc_tree_leaf_reference(HTML)
PEACEFUL_HTML=_wc_tree_leaf_reference(PEACEFUL_HTML)

# Reference road/paving: actual scanned material for new-city slab geometry.
# Legacy sidewalks, source facade UVs, airport material subtags remain unchanged.
def _wc_reference_street_surface(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('street source anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'bool urbanPaving=M>.5&&M<1.5;',b'''bool wcScannedRoad=ivMaterialsOn>1.5&&interiorLight<.5&&M>=32.03125&&M<=32.0625; // Exact binary endpoints include 32.05 after mediump rounding.
bool wcScannedWalk=M>9.635&&M<9.661;
bool wcScannedJoint=M>9.661&&M<9.685;
bool urbanPaving=(M>.5&&M<1.5)||wcScannedWalk||wcScannedJoint;''')
    one(b'vec2 texuv=uv/(urbanRoad?3.0:urbanBrick?2.45:1.75);',b'vec2 texuv=uv/(urbanRoad?3.0:urbanBrick?2.45:1.75);')
    one(b'}else col=mix(col,realAlbedo*photoTint,fade*(urbanRoad?.88:.78));',b'''}else if(wcScannedRoad||wcScannedWalk||wcScannedJoint){
 // Actual source scan grain, normalized toward the cool neutral paving of the
 // approved street. Physical slab cuts/curbs still come from geometry.
 float sourceL=dot(realAlbedo,vec3(.2126,.7152,.0722));
 vec3 neutralScan=mix(realAlbedo,vec3(sourceL),wcScannedRoad?.65:.82);
 float scaleL=wcScannedRoad?1.12:wcScannedJoint?.72:1.10;
 float macro= .93+.13*noise2(P.xz*.19);
 col=mix(col,clamp(neutralScan*scaleL*macro,0.,1.),fade*.97);
 wcFaceAlbedo=col;
 }else col=mix(col,realAlbedo*photoTint,fade*(urbanRoad?.88:.78));''')
    one(b'n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*.46);',b'n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*(wcScannedRoad||wcScannedWalk?.74:.46));')
    one(b'if(M>9.5&&M<10.){vec2 tile=P.xz/vec2(.48,.62);',b'if(M>9.5&&M<10.&&!wcScannedWalk&&!wcScannedJoint){vec2 tile=P.xz/vec2(.48,.62);')
    # Existing grass scan is naturally ochre. Retain its real luminosity texture,
    # restore living grass hue, blend to physically generated blade color.
    one(b'}else col=mix(col,g*light,fade*.78);',b'''}else {
 float gL=dot(g,vec3(.2126,.7152,.0722));
 vec3 grassBase=mix(vec3(.26,.35,.14),vec3(.41,.44,.20),noise2(P.xz*.21));
 vec3 sourceGrass=grassBase*clamp(gL/.52,.60,1.42)*light;
 col=mix(col,sourceGrass,fade*.84);
 }''')
    return source
HTML=_wc_reference_street_surface(HTML)
PEACEFUL_HTML=_wc_reference_street_surface(PEACEFUL_HTML)

from wc_reference_gear import apply as _wcReferenceGear
HTML=_wcReferenceGear(HTML)
PEACEFUL_HTML=_wcReferenceGear(PEACEFUL_HTML)

# Source photographs supply real details; avoid legacy noise-contour asphalt
# cracks and overly blue shadow color on the approved physical street style.
def _wc_reference_daylight(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('reference daylight anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'vec3 skyIrradiance=mix(vec3(.23,.28,.37),wcLinear(zenith)*.65+wcLinear(horizon)*.35,daySun);',b'''vec3 rawSky=wcLinear(zenith)*.65+wcLinear(horizon)*.35;
 // Sky SH diffuse irradiance is broadly integrated over the hemisphere,
 // not just the saturated zenith. Keep daylight shadows mildly cool.
 float skyLum=dot(rawSky,vec3(.2126,.7152,.0722));
 vec3 neutralSky=vec3(max(.22,skyLum))*vec3(.96,.99,1.04);
 vec3 skyIrradiance=mix(vec3(.23,.28,.37),mix(rawSky,neutralSky,.82),daySun);''')
    one(b'if(M>31.5&&M<32.5&&dist<55.){float near_=',b'if(M>31.5&&M<32.5&&dist<55.&&!wcScannedRoad){float near_=')
    one(b'if(M>31.5&&M<32.5){float nearRoad=',b'if(M>31.5&&M<32.5&&!(M>32.025&&M<32.075)){float nearRoad=')
    return source
HTML=_wc_reference_daylight(HTML)
PEACEFUL_HTML=_wc_reference_daylight(PEACEFUL_HTML)

# Street fixture lights: broad soft pool and physical direct illumination,
# taking day/night from the same clock as the world rather than ambient floor.
def _wc_street_night_lighting(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('street lighting anchor '+repr(a[:90]))
        source=source.replace(a,b,1)
    # Geographic modules are embedded in their own IIFE. The Classic first
    # render and online draw also use this schedule, so put the exact helper
    # in the surrounding renderer scope before either call can execute.
    night_start=b'function wcLocalStreetNight(day,hour){'
    night_end=b'\n}'
    if source.count(night_start)!=1: raise RuntimeError('street night helper anchor')
    ni=source.index(night_start)
    ne=source.index(night_end,ni)+len(night_end)
    night_helper=source[ni:ne]
    source=source[:ni]+source[ne:]
    one(b'function smoothstepReal(',night_helper+b'\nfunction smoothstepReal(')
    one(b'wcLocalBindStreetLights(p,light.level);',b'wcLocalBindStreetLights(p,light.level,light.hour);')
    one(b'wcLocalNightPools(p,light.level);',b'wcLocalNightPools(p,light.level,light.hour);')
    one(b'uniform vec4 wcLamp[8];',b'uniform vec4 wcLamp[8];uniform float wcStreetNight;')
    if b"'wcLamp[0]','wcNearShadowTex'" in source:
        one(b"'wcLamp[0]','wcNearShadowTex'",b"'wcLamp[0]','wcStreetNight','wcNearShadowTex'")
    else:
        one(b"'wcLamp[0]'])U[k]=gl.getUniformLocation",b"'wcLamp[0]','wcStreetNight'])U[k]=gl.getUniformLocation")
    one(b'gl.uniform1f(U.light,inside?(scene===\'sleep\'?sleepDay()*.65+.3:worldLightLevel()):(Math.max(.035,day)));',b'gl.uniform1f(U.light,inside?(scene===\'sleep\'?sleepDay()*.65+.3:worldLightLevel()):(Math.max(.035,day)));gl.uniform1f(U.wcStreetNight,inside?0:wcLocalStreetNight(day,lighting.hour));')
    one(b'gl.uniform1f(U.light,Math.max(.16,light.level));',b'gl.uniform1f(U.light,Math.max(.16,light.level));gl.uniform1f(U.wcStreetNight,wcLocalStreetNight(light.level,light.hour));')
    one(b'float wcAllWindowsNight=1.-smoothstep(.08,.42,light);',b'float wcAllWindowsNight=wcStreetNight;')
    one(b'a*.48*(1.-smoothstep(.20,.75,light))',b'a*.48*wcStreetNight')
    one(b'float cone=smoothstep(.9063078,.96,L.y);',b'float cone=smoothstep(.77,.94,L.y);')
    one(b'wcLamp[li].w*cone*max(0.,dot(n,L))*8./(1.+len*len);',b'wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);')
    one(b'if(M>4.5&&M<5.5)col=C*wcSurfaceTint*(interiorLight>.5?clamp(light*1.15,.22,1.):1.);',b'if(M>4.5&&M<5.5){if(M>5.22&&M<5.30){col=mix(vec3(.13,.135,.12),vec3(1.38,1.09,.68),wcStreetNight);}else col=C*wcSurfaceTint*(interiorLight>.5?clamp(light*1.15,.22,1.):1.);}')
    return source
HTML=_wc_street_night_lighting(HTML)
PEACEFUL_HTML=_wc_street_night_lighting(PEACEFUL_HTML)

# Reuse the exact original Poly Haven sky panorama already in the material
# atlas for vehicle clearcoat and panes. No new sampler, texture or scene pass.
def _wc_source_car_reflections(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('source car reflection anchor '+repr(a[:90]))
        source=source.replace(a,b,1)
    one(b'vec3 wcLinear(vec3 c){',b"""// Daylight environment for glossy source car materials. Match the rendered
// sky azimuth, elevation, weather blend and exposure, preserving procedural
// night, ground and missing-atlas fallbacks.
vec3 wcCarEnvironment(vec3 r){
 vec3 color=atmosphere(r);
 if(ivMaterialsOn>5.5){
  float weight=smoothstep(.22,.51,sunDirection.y)*smoothstep(.36,.58,light)*smoothstep(-.05,.07,r.y);
  if(weight>.001){
   float u=fract((atan(r.z,r.x)-atan(sunDirection.z,sunDirection.x))/6.28318530718+.58);
   float v=acos(clamp(r.y,-1.,1.))/3.14159265359;
   vec2 uv=vec2(.75,.75)+vec2(.01171875+u*.9765625,.005859375+v*.48828125)*.25;
   vec3 clearPhoto=texture2D(ivMaterialA,uv).rgb,cloudPhoto=texture2D(ivMaterialA,uv+vec2(0.,.125)).rgb;
   vec3 photo=mix(clearPhoto,cloudPhoto,smoothstep(.08,.75,wet))*mix(.78,1.,smoothstep(.40,.82,light));
   color=mix(color,photo,weight);
  }
 }
 return color;
}
vec3 wcLinear(vec3 c){""")
    one(b'vec3 env=wcP4Linear(atmosphere(normalize(mix(r,n,rough*.17))));',b'vec3 env=wcP4Linear(wcCarEnvironment(normalize(mix(r,n,rough*.17))));')
    one(b'vec3 c=mix(vec3(.16,.27,.32),atmosphere(reflect(-v,nn)),.25+.60*fr);float alpha=.13+.34*fr;',b'vec3 c=mix(vec3(.16,.27,.32),wcCarEnvironment(reflect(-v,nn)),.25+.60*fr);float alpha=.13+.34*fr;')
    return source
HTML=_wc_source_car_reflections(HTML)
PEACEFUL_HTML=_wc_source_car_reflections(PEACEFUL_HTML)

# Use oriented vehicle footprints at intersections instead of only a center circle.
def _wc_traffic_footprints(source):
    old=b"cars.some(o=>o!==c&&D(c,o)<3.7&&boxHit(c.x,c.z,1.05,o))"
    if source.count(old)!=1: raise RuntimeError("traffic footprint anchor")
    new=b"cars.some(o=>o!==c&&wcTrafficOverlap(c,o)>Math.max(.015,wcTrafficOverlap({...c,x:prev.x,z:prev.z,a:prev.a},o)+.01))"
    source=source.replace(old,new,1)
    old=b"function wcGeoTick(dt,p){"
    if source.count(old)!=1: raise RuntimeError("traffic footprint function anchor")
    return source.replace(old,b"""function wcTrafficOverlap(a,b){
 const ax=Math.cos(a.a||0),az=-Math.sin(a.a||0),bx=Math.cos(b.a||0),bz=-Math.sin(b.a||0);
 const aw=(a.w||2)*.5,ad=(a.d||4.3)*.5,bw=(b.w||2)*.5,bd=(b.d||4.3)*.5,dx=b.x-a.x,dz=b.z-a.z;
 let overlap=Infinity;
 for(const [x,z] of [[ax,az],[-az,ax],[bx,bz],[-bz,bx]]){
  const ra=aw*Math.abs(x*ax+z*az)+ad*Math.abs(-x*az+z*ax),rb=bw*Math.abs(x*bx+z*bz)+bd*Math.abs(-x*bz+z*bx);
  overlap=Math.min(overlap,ra+rb-Math.abs(x*dx+z*dz));if(overlap<=0)return 0;
 }return overlap;
}
function wcGeoTick(dt,p){""",1)
HTML=_wc_traffic_footprints(HTML)
PEACEFUL_HTML=_wc_traffic_footprints(PEACEFUL_HTML)
from wc_natural_traffic import apply as _wcNaturalTraffic
HTML=_wcNaturalTraffic(HTML)
PEACEFUL_HTML=_wcNaturalTraffic(PEACEFUL_HTML)

# Original CC0 source UV exterior and fitted real source cabin meshes.
from wc_texcar import apply as _wcTexCar
HTML=_wcTexCar(HTML)
PEACEFUL_HTML=_wcTexCar(PEACEFUL_HTML)
from wc_texcar_mid import apply as _wcTexCarMid
HTML=_wcTexCarMid(HTML)
PEACEFUL_HTML=_wcTexCarMid(PEACEFUL_HTML)

# Preserve real source diffuse colors under local lamps and blue night fill.
# Human mesh vertex colors are usually white, and car vertices may encode UV.
def _wc_night_source_albedo(source):
    old=b'vec3 wcFaceAlbedo=wcLeafBase;'
    if source.count(old)!=1: raise RuntimeError('source night albedo anchor')
    return source.replace(old,b"""vec3 wcFaceAlbedo=wcTexCar?wcTexCarSample.rgb*clamp(-C.b,.55,1.)*mix(vec3(1.),tint,clamp((.50-wcTexCarSample.a)/.375,0.,1.)):wcLeafBase*wcHumanPixel.rgb*(wcVehicleTint>.5&&M>2.5&&M<3.5?tint:vec3(1.));""",1)
HTML=_wc_night_source_albedo(HTML)
PEACEFUL_HTML=_wc_night_source_albedo(PEACEFUL_HTML)
# Preserve the actual unlit scanned street/facility material for local lamps,
# ambient night fill and other local lights; do not use the flat mesh vertex tint.
def _wc_urban_night_albedo(source):
    old=b'col=wcUrbanBRDF(col,n,normalize(eye-P),normalize(sunDirection),roughness,film,.90+.10*noise2(uv*4.2),wcDirectVisibility);'
    if source.count(old)!=1: raise RuntimeError('urban night albedo anchor')
    return source.replace(old,b'if(ivMaterialsOn>1.5&&interiorLight<.5) wcFaceAlbedo=col;\n '+old,1)
HTML=_wc_urban_night_albedo(HTML)
PEACEFUL_HTML=_wc_urban_night_albedo(PEACEFUL_HTML)

from wc_grass_street_lighting import apply as _wcGrassStreetLighting
HTML=_wcGrassStreetLighting(HTML)
PEACEFUL_HTML=_wcGrassStreetLighting(PEACEFUL_HTML)
from wc_window_palette import apply as _wcWindowPalette
HTML=_wcWindowPalette(HTML)
PEACEFUL_HTML=_wcWindowPalette(PEACEFUL_HTML)
from wc_traffic_occupants import apply as _wcTrafficOccupants
HTML=_wcTrafficOccupants(HTML)
PEACEFUL_HTML=_wcTrafficOccupants(PEACEFUL_HTML)
from wc_geo_vehicle_visuals import apply as _wcGeoVehicleVisuals
HTML=_wcGeoVehicleVisuals(HTML)
PEACEFUL_HTML=_wcGeoVehicleVisuals(PEACEFUL_HTML)
from wc_cabin_motion import apply as _wcCabinMotion
HTML=_wcCabinMotion(HTML)
PEACEFUL_HTML=_wcCabinMotion(PEACEFUL_HTML)

# Presentation-only Crown City rebrand. Product names use spaces, unlike
# internal IDs and storage/network keys (coast-city, wurst-city, caventra-...).
# Do not change those keys, URLs, assets, save formats, or world/region IDs.
def _wc_crown_visible_brand(data):
    return _cc49re.sub(rb'\b(?:wurst[ \t]+city|caventra[ \t]+city|coast[ \t]+city|caventra[ \t]+coast)(?:[ \t]+IV)?\b',
        lambda m:b'CROWN CITY: SV' if m.group(0).isupper() else b'Crown City: SV',data,flags=_cc49re.I)

from wc_map_display import classic as _wcMapClassic
HTML=_wcMapClassic(HTML)
PEACEFUL_HTML=_wcMapClassic(PEACEFUL_HTML)
_IV_REV=hashlib.sha256(HTML+b'\0'+PEACEFUL_HTML+repr(_IV_SLOTS).encode()+b'\0crown-city:sv:pedcontact-v1').hexdigest()[:20]
HTML,_IV_MAIN_MODULE=_iv_pack_live(HTML,'main')
PEACEFUL_HTML,_IV_PEACE_MODULE=_iv_pack_live(PEACEFUL_HTML,'peace')

# The previous U1 client already imports API 1. Upgrade only unchanged, direct
# global bindings. Never replace a function wrapped by another game system.
_IV_MODULE+=b"""
if(typeof ivLiveShell==='undefined' && typeof ivTrip!=='undefined' &&
   typeof ivRideChoice!=='undefined' && typeof ivWantedHUD==='function'){
 const mode=typeof ivLensStep==='function'?'main':'peace';
 const key=Symbol.for('caventra.iv.live.v1');
 const names=['ivWantedLevel','ivWantedHUD','updateRoute','ccIVMiniProject',
 'ccIVMiniBuildings','ccIVMiniBuilding','ccIVMiniInfo','tickFX','tickRace',
 'ccIVMusicChoice','ccIVMusicUpdate','tickAnimals','tickCustomers','worldHUD',
 'ccChatReceive','ccChatRefresh','ccChatShow','ivStations','ivDeparture',
 'ivClosestStation','ivMetroMap','ivRideLabel','ivCanRide','ivMetroTick'];
 import('/iv-live/'+mode+'-__BUILD__.mjs').then(m=>{
  if(m.api!==2||m.mode!==mode||m.rev!==ivRevision)return;
  const old=window[key];
  if(old&&old.shell!==m.shell)return;
  if(!names.every(n=>typeof m.logic[n]==='function'&&typeof window[n]==='function'&&
   (old?old.logic[n]===window[n]:String(window[n])===String(m.logic[n]))))return;
  for(const n of names)window[n]=m.logic[n];
  window[key]={shell:m.shell,logic:m.logic};
  ivStationCache=null;
 }).catch(()=>{});
}
""".replace(b'__BUILD__',_IV_REV.encode())

# Deployment gate: never expose a build missing the live intro.
if b'wcStartWithoutFlyover' not in HTML or b'wcStartWithoutFlyover' not in PEACEFUL_HTML:
    raise RuntimeError('Direct game start missing from assembled game HTML')
# Caventra City installable web app. Keep gameplay and online APIs network-first.
import struct as _pwa_struct, zlib as _pwa_zlib
def _caventra_app_icon(size):
    def chunk(tag, data):
        return _pwa_struct.pack('>I',len(data))+tag+data+_pwa_struct.pack('>I',_pwa_zlib.crc32(tag+data)&0xffffffff)
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            u,v=x/size,y/size
            color=(18,25,36)
            if .19<u<.81 and .77<v<.81:color=(115,190,224)
            for left,right,top in ((.23,.38,.43),(.42,.57,.24),(.61,.76,.35)):
                if left<u<right and top<v<.77:
                    color=(225,240,250)
                    if int((u-left)*35)%2==1 and int((v-top)*27)%3==1:color=(60,111,143)
            row.extend(color)
        rows.append(row)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',_pwa_struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',_pwa_zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
_CAVENTRA_APP_ICONS={s:_caventra_app_icon(s) for s in (180,192,512)}
CAVENTRA_APP_MANIFEST={
    'id':'/','name':'Crown City: San Velora','short_name':'Crown City: SV',
    'start_url':'/?app=1','scope':'/','display':'standalone',
    'background_color':'#121924','theme_color':'#121924',
    'icons':[{'src':'/app-icon-%d.png'%s,'sizes':'%dx%d'%(s,s),'type':'image/png','purpose':'any'} for s in (192,512)]
}
_CAVENTRA_APP_SW="const CACHE='wurst-app-v9',SHELL='/?app=1';\nlet preparedAt=0,warming=null;\nconst fallback=()=>new Response('<!doctype html><meta name=\"viewport\" content=\"width=device-width\"><title>Crown City: SV</title><p>Für den ersten Start wird Internet benötigt.</p><a href=\"/launch\">Startzentrale öffnen</a>',{headers:{'Content-Type':'text/html; charset=utf-8'}});\nconst cacheable=r=>r.ok&&r.headers.get('X-Caventra-Cache')==='public';\nasync function updateShell(c){\n const r=await fetch(SHELL,{cache:'no-cache'});\n if(cacheable(r)&&r.headers.get('Content-Type')?.includes('text/html')){try{await c.put(SHELL,r.clone())}catch(_){}}\n else if(r.status===401||r.ok){await c.delete(SHELL).catch(()=>{})}\n return r;\n}\nasync function warmEngine(c,paths){\n if(!Array.isArray(paths)||!paths.length||!paths.every(p=>/^\\/engine\\/[a-f0-9]{64}\\.js$/.test(p)))throw Error('Engine-Dateiliste fehlt.');\n await Promise.all(paths.map(async p=>{let hit=await c.match(p);if(hit&&cacheable(hit))return;let r=await fetch(p,{cache:'force-cache'});if(!cacheable(r))throw Error('Engine-Datei fehlt.');await c.put(p,r.clone())}));\n}\nasync function prepare(){\n const started=performance.now(),c=await caches.open(CACHE);\n const response=await fetch('/api/iv/launch',{cache:'no-store'});\n if(!response.ok)throw Error('Server HTTP '+response.status);\n const info=await response.json();\n if(!info.cacheAllowed)throw Error('Dieser Server erlaubt keine öffentliche Zwischenspeicherung.');\n if(!/^[a-f0-9]{20}$/.test(info.revision)||!Array.isArray(info.shellEtags))throw Error('Versionsprüfung fehlgeschlagen.');\n let shell=await c.match(SHELL),reused=!!(shell&&cacheable(shell)&&info.shellEtags.includes(shell.headers.get('ETag')));\n if(!reused){\n  shell=await fetch(SHELL,{cache:'reload'});\n  if(!cacheable(shell)||!info.shellEtags.includes(shell.headers.get('ETag'))||!shell.headers.get('Content-Type')?.includes('text/html'))throw Error('Spielversion hat sich geändert. Bitte erneut vorbereiten.');\n  await c.put(SHELL,shell.clone());\n }\n await warmEngine(c,info.enginePaths);\n const path='/iv-live/main-'+info.revision+'.mjs';\n let module=await c.match(path),moduleReused=!!(module&&cacheable(module)),moduleReady=moduleReused;\n if(!moduleReady){\n  try{module=await fetch(path,{cache:'force-cache'});if(cacheable(module)&&module.headers.get('Content-Type')?.includes('javascript')){await c.put(path,module.clone());moduleReady=true}}catch(_){}\n }\n preparedAt=Date.now();\n return {revision:info.revision,reused,moduleReused,moduleReady,bytes:info.gzipBytes,ms:Math.round(performance.now()-started)};\n}\nself.addEventListener('install',e=>{self.skipWaiting();});\nself.addEventListener('activate',e=>e.waitUntil(Promise.all([self.clients.claim(),caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('caventra-app-')&&k!==CACHE).map(k=>caches.delete(k))))])));\nself.addEventListener('message',e=>{\n if(e.data?.type!=='CC_PREPARE'||!e.ports?.[0])return;\n const port=e.ports[0];\n if(!warming)warming=prepare().finally(()=>{warming=null});\n e.waitUntil(warming.then(result=>port.postMessage({ok:true,...result}),err=>port.postMessage({ok:false,error:String(err.message||err)})));\n});\nself.addEventListener('fetch',event=>{\n const r=event.request,u=new URL(r.url);\n if(r.method!=='GET'||u.origin!==self.location.origin||r.headers.has('Authorization'))return;\n if(r.mode==='navigate'&&u.pathname==='/'&&u.search==='?app=1'){\n   const work=caches.open(CACHE).then(async c=>{\n     const cached=await c.match(SHELL);\n     const fresh=cached&&Date.now()-preparedAt<30000?Promise.resolve(null):updateShell(c).catch(()=>null);\n     return {cached,fresh};\n   });\n   event.waitUntil(work.then(v=>v.fresh).catch(()=>{}));\n   event.respondWith(work.then(async v=>v.cached||await v.fresh||fallback()).catch(()=>fetch(r).catch(fallback)));\n   return;\n }\n if(/^\\/engine\\/[a-f0-9]{64}\\.js$/.test(u.pathname)||(/^\\/iv-live\\/(main-|peace-)?[a-f0-9]{20}\\.mjs$/.test(u.pathname)&&(!u.search||u.search==='?try=0'))){\n   const key=u.pathname;\n   event.respondWith(caches.open(CACHE).then(async c=>{\n     const hit=await c.match(key);if(hit&&cacheable(hit))return hit;\n     const res=await fetch(r);if(cacheable(res)){try{await c.put(key,res.clone());const modules=(await c.keys()).filter(k=>new URL(k.url).pathname.startsWith('/iv-live/'));while(modules.length>12)await c.delete(modules.shift());const engines=(await c.keys()).filter(k=>new URL(k.url).pathname.startsWith('/engine/'));while(engines.length>48)await c.delete(engines.shift())}catch(_){}}\n     return res;\n   }).catch(()=>fetch(r)));\n }\n});".encode('utf-8')
_CAVENTRA_APP_HEAD=b"""<link rel="manifest" href="/app.webmanifest"><link rel="apple-touch-icon" href="/app-icon-180.png"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Crown City: SV"><meta name="theme-color" content="#121924"><script>if('serviceWorker' in navigator){window.addEventListener('load',()=>navigator.serviceWorker.register('/app-sw.js?v=8').catch(()=>{}));}</script>"""
if b'</head>' in HTML:
    HTML=HTML.replace(b'</head>',_CAVENTRA_APP_HEAD+b'</head>',1)
elif b'<style>' in HTML:
    if HTML.count(_WC_ACCOUNT_UI)!=1: raise RuntimeError('WC app head anchor mismatch')
    HTML=HTML.replace(_WC_ACCOUNT_UI,_CAVENTRA_APP_HEAD+_WC_ACCOUNT_UI,1)


# IV: collision-safe building exits for both gameplay variants.
def _iv_safe_door_exit(source):
    pairs = [("function exit(){if(!roomAt)return;worldLeave();", "function ccIVDoorExitPoint(s){\n const door=s.door,a=door.a||0,previous=roomAt,fx=Math.sin(a),fz=Math.cos(a),lx=Math.cos(a),lz=-Math.sin(a);\n roomAt=null;\n try{\n  const safe=(x,z)=>clearWalk(x,z)&&!cars.some(c=>boxHit(x,z,.65,c));\n  if(safe(door.x,door.z))return {x:door.x,z:door.z};\n  for(let radius=.5;radius<=8;radius+=.5){\n   for(const offset of [0,.45,-.45,.85,-.85,1.2,-1.2,Math.PI/2,-Math.PI/2]){\n    const f=radius*Math.cos(offset),l=radius*Math.sin(offset),x=door.x+fx*f+lx*l,z=door.z+fz*f+lz*l;\n    if(safe(x,z))return {x,z};\n   }\n  }\n  return null;\n }finally{roomAt=previous;}\n}\nfunction exit(){if(!roomAt)return;const safeExit=ccIVDoorExitPoint(roomAt);if(!safeExit){notice('Ausgang blockiert - bitte einen Moment warten.');resetInput();return;}worldLeave();"), ("let out=s.door;if(s.type==='explore'){let a=s.door.a||0;for(let [f,l] of [[0,0],[.7,0],[0,.7],[0,-.7],[1.4,0],[.7,1.4],[.7,-1.4]]){let x=s.door.x+Math.sin(a)*f+Math.cos(a)*l,z=s.door.z+Math.cos(a)*f-Math.sin(a)*l;if(clearWalk(x,z)){out={x,z};break;}}}", "let out=safeExit;")]
    for old,new in pairs:
        a,b=old.encode('utf-8'),new.encode('utf-8')
        if source.count(a)!=1:
            print('IV safe door exit skipped: incompatible anchor',flush=True)
            return source
    for old,new in pairs:
        source=source.replace(old.encode('utf-8'),new.encode('utf-8'),1)
    return source
HTML=_iv_safe_door_exit(HTML)
PEACEFUL_HTML=_iv_safe_door_exit(PEACEFUL_HTML)

from wc_geo_save import apply as _wcGeoSave
HTML=_wcGeoSave(HTML,"main")
PEACEFUL_HTML=_wcGeoSave(PEACEFUL_HTML,"peaceful")
from wc_tile_streaming import apply as _wcTileStreaming
HTML=_wcTileStreaming(HTML)
PEACEFUL_HTML=_wcTileStreaming(PEACEFUL_HTML)
from wc_geo_navigation import apply as _wcGeoNavigation
HTML=_wcGeoNavigation(HTML)
PEACEFUL_HTML=_wcGeoNavigation(PEACEFUL_HTML)
from wc_map_display import geo as _wcMapGeo
HTML=_wcMapGeo(HTML)
PEACEFUL_HTML=_wcMapGeo(PEACEFUL_HTML)
from wc_input_guard import apply as _wcInputGuard
HTML=_wcInputGuard(HTML)
PEACEFUL_HTML=_wcInputGuard(PEACEFUL_HTML)
from wc_geo_vehicle_access import apply as _wcGeoVehicleAccess
HTML=_wcGeoVehicleAccess(HTML)
PEACEFUL_HTML=_wcGeoVehicleAccess(PEACEFUL_HTML)
from wc_geo_pause import apply as _wcGeoPause
HTML=_wcGeoPause(HTML)
PEACEFUL_HTML=_wcGeoPause(PEACEFUL_HTML)
from wc_geo_locomotion import apply as _wcGeoLocomotion
HTML=_wcGeoLocomotion(HTML)
PEACEFUL_HTML=_wcGeoLocomotion(PEACEFUL_HTML)
from wc_geo_building_access import apply as _wcGeoBuildingAccess
HTML=_wcGeoBuildingAccess(HTML)
PEACEFUL_HTML=_wcGeoBuildingAccess(PEACEFUL_HTML)
from wc_geo_passenger_camera import apply as _wcGeoPassengerCamera
HTML=_wcGeoPassengerCamera(HTML)
PEACEFUL_HTML=_wcGeoPassengerCamera(PEACEFUL_HTML)
from wc_geo_parked_walk import apply as _wcGeoParkedWalk
HTML=_wcGeoParkedWalk(HTML)
PEACEFUL_HTML=_wcGeoParkedWalk(PEACEFUL_HTML)
from wc_geo_static_walk import apply as _wcGeoStaticWalk
HTML=_wcGeoStaticWalk(HTML)
PEACEFUL_HTML=_wcGeoStaticWalk(PEACEFUL_HTML)
from wc_city_loops import apply as _wcCityLoops
HTML=_wcCityLoops(HTML)
PEACEFUL_HTML=_wcCityLoops(PEACEFUL_HTML)
from wc_pedestrian_contact import apply as _wcPedestrianContact, apply_live as _wcPedestrianContactLive
_IV_MAIN_MODULE=_wcPedestrianContactLive(_IV_MAIN_MODULE)
_IV_PEACE_MODULE=_wcPedestrianContactLive(_IV_PEACE_MODULE)
HTML=_wcPedestrianContact(HTML)
PEACEFUL_HTML=_wcPedestrianContact(PEACEFUL_HTML)
from wc_geo_car_reflection import apply as _wcGeoCarReflection
HTML=_wcGeoCarReflection(HTML)
PEACEFUL_HTML=_wcGeoCarReflection(PEACEFUL_HTML)

# A failed WebGL/core boot must not execute the later adapters. The boot
# handler already shows the first error; later scripts otherwise dereference
# uninitialised classic-engine lexical values (scene, releaseSaved, etc.).
# Keep the normal successful path byte-identical inside each guarded block.
def _wc_guard_postboot(source):
    pattern=_cc49re.compile(rb'<script\b([^>]*)>(.*?)</script\s*>',_cc49re.S|_cc49re.I)
    matches=list(pattern.finditer(source))
    main=next((i for i,m in enumerate(matches) if len(m.group(2))>100000 and b'function makeRegion(' in m.group(2)),None)
    if main is None:raise RuntimeError('Wurst City core script missing')
    rows=matches[main+1:]
    if not rows or any(m.group(1).strip() for m in rows):raise RuntimeError('Unexpected postboot script attributes')
    for i,m in reversed(list(enumerate(rows))):
        code=b'if(window.ccReady===true){\n'+m.group(2)+b'\n}\n'
        if i==0:code+=b'else {const pending=window.ccFastOnline;if(pending&&!pending.finished)try{pending.cancel()}catch(e){console.warn("Online preparation cleanup:",e);}}\n'
        source=source[:m.start(2)]+code+source[m.end(2):]
    return source

HTML=_wc_guard_postboot(HTML)
PEACEFUL_HTML=_wc_guard_postboot(PEACEFUL_HTML)

HTML=_wc_crown_visible_brand(HTML)
PEACEFUL_HTML=_wc_crown_visible_brand(PEACEFUL_HTML)
_IV_FEATURES=_wc_crown_visible_brand(_IV_FEATURES.encode()).decode()
_IV_MODULE=_wc_crown_visible_brand(_IV_MODULE)
_IV_MAIN_MODULE=_wc_crown_visible_brand(_IV_MAIN_MODULE)
_IV_PEACE_MODULE=_wc_crown_visible_brand(_IV_PEACE_MODULE)
_WC_ACCOUNT_UI=_wc_crown_visible_brand(_WC_ACCOUNT_UI)
_IDEA_DEVELOPER_HTML=_wc_crown_visible_brand(_IDEA_DEVELOPER_HTML)
# Use the full official name in the descriptive metadata; short logo elsewhere.
HTML=HTML.replace(b'Crown City: SV is a free 3D open-world browser game.',b'Crown City: San Velora is a free 3D open-world browser game.')
PEACEFUL_HTML=PEACEFUL_HTML.replace(b'Crown City: SV is a free 3D open-world browser game.',b'Crown City: San Velora is a free 3D open-world browser game.')

# The game tab / standalone window uses the user's exact short title. Keep
# CC_ERROR title diagnostics on failed boot, but all normal title writes exact.
def _wc_crown_game_title(data):
    data,n=_cc49re.subn(rb'<title>[^<]*</title>',b'<title>CC :SV</title>',data,count=1)
    if n!=1:raise RuntimeError('Crown City game title missing')
    data,n=_cc49re.subn(rb'document\.title=(?=[^;\n]*Crown City: SV)[^;\n]*;',b"document.title='CC :SV';",data)
    if n<1:raise RuntimeError('Crown City runtime titles missing')
    return data

HTML=_wc_crown_game_title(HTML)
PEACEFUL_HTML=_wc_crown_game_title(PEACEFUL_HTML)

from wc_crown_menu import apply as _wcCrownMenu,ASSETS as _CROWN_MENU_ASSETS,serve as _wcCrownMenuAsset
HTML=_wcCrownMenu(HTML)
PEACEFUL_HTML=_wcCrownMenu(PEACEFUL_HTML)

from wc_crown_hud import apply as _wcCrownHUD
HTML=_wcCrownHUD(HTML)
from wc_geo_visual_camera import apply as _wcGeoVisualCamera
HTML=_wcGeoVisualCamera(HTML)
PEACEFUL_HTML=_wcCrownHUD(PEACEFUL_HTML)
from wc_gl_state import apply as _wcGLState
HTML=_wcGLState(HTML)
PEACEFUL_HTML=_wcGLState(PEACEFUL_HTML)
from wc_frame_rate import apply as _wcFrameRate
HTML=_wcFrameRate(HTML)
PEACEFUL_HTML=_wcFrameRate(PEACEFUL_HTML)

# Repair step 1: suspend old automobile visuals and interactions (both modes).
from wc_author_cars import apply as _wcAuthorCars,serve as _wcAuthorCarServe,FITS as _wcAuthorCarFits
HTML=_wcAuthorCars(HTML)
PEACEFUL_HTML=_wcAuthorCars(PEACEFUL_HTML)
from wc_sv_plates import apply as _wcSVPlates
HTML=_wcSVPlates(HTML)
PEACEFUL_HTML=_wcSVPlates(PEACEFUL_HTML)
from wc_author_exit import apply as _wcAuthorExit
HTML=_wcAuthorExit(HTML)
PEACEFUL_HTML=_wcAuthorExit(PEACEFUL_HTML)

from wc_cold_uploads import apply as _wcColdUploads
HTML=_wcColdUploads(HTML)
PEACEFUL_HTML=_wcColdUploads(PEACEFUL_HTML)
from wc_grass_distance import apply as _wcGrassDistance
HTML=_wcGrassDistance(HTML)
PEACEFUL_HTML=_wcGrassDistance(PEACEFUL_HTML)
from wc_classic_startup_cpu import apply as _wcClassicStartupCPU
HTML=_wcClassicStartupCPU(HTML)
PEACEFUL_HTML=_wcClassicStartupCPU(PEACEFUL_HTML)
from wc_classic_startup_textures import apply as _wcClassicStartupTextures
HTML=_wcClassicStartupTextures(HTML)
PEACEFUL_HTML=_wcClassicStartupTextures(PEACEFUL_HTML)
from wc_player_car_contact import apply as _wcPlayerCarContact
HTML=_wcPlayerCarContact(HTML)
PEACEFUL_HTML=_wcPlayerCarContact(PEACEFUL_HTML)
from wc_camera_cycle import apply as _wcCameraCycle
HTML=_wcCameraCycle(HTML)
PEACEFUL_HTML=_wcCameraCycle(PEACEFUL_HTML)
from wc_geo_upload_queue import apply as _wcGeoUploadQueue
HTML=_wcGeoUploadQueue(HTML)
PEACEFUL_HTML=_wcGeoUploadQueue(PEACEFUL_HTML)

# Main-only event vehicle adapter; peaceful edition has no dispatcher.
from wc_geo_police_events import apply as _wcGeoPoliceEvents
HTML=_wcGeoPoliceEvents(HTML)

# Main-only existing civilian event reaction and natural route presentation.
from wc_npc_reaction import apply as _wcNpcReaction
HTML=_wcNpcReaction(HTML)
from wc_newcity_night import apply as _wcNewcityNight
HTML=_wcNewcityNight(HTML)
from wc_police_presentation import apply as _wcPolicePresentation
HTML=_wcPolicePresentation(HTML)
from wc_geo_incident_context import apply as _wcGeoIncidentContext
HTML=_wcGeoIncidentContext(HTML)

from wc_geo_actor_cull import apply as _wcGeoActorCull
HTML=_wcGeoActorCull(HTML)
PEACEFUL_HTML=_wcGeoActorCull(PEACEFUL_HTML)

from wc_camera_walls import apply as _wcCameraWalls
HTML=_wcCameraWalls(HTML)
PEACEFUL_HTML=_wcCameraWalls(PEACEFUL_HTML)
from wc_geo_door_transition import apply as _wcGeoDoorTransition
HTML=_wcGeoDoorTransition(HTML)
PEACEFUL_HTML=_wcGeoDoorTransition(PEACEFUL_HTML)
from wc_traffic_spawn_admission import apply as _wcTrafficSpawnAdmission
HTML=_wcTrafficSpawnAdmission(HTML)
PEACEFUL_HTML=_wcTrafficSpawnAdmission(PEACEFUL_HTML)
from wc_visible_world_contacts import apply as _wcVisibleWorldContacts
HTML=_wcVisibleWorldContacts(HTML)
PEACEFUL_HTML=_wcVisibleWorldContacts(PEACEFUL_HTML)
from wc_ground_contacts import apply as _wcGroundContacts
HTML=_wcGroundContacts(HTML)
PEACEFUL_HTML=_wcGroundContacts(PEACEFUL_HTML)
from wc_newcity_online import apply as _wcNewcityOnline, Lobby as _WCNewcityLobby, online_meta as _wcNewcityOnlineMeta
HTML=_wcNewcityOnline(HTML)
from wc_city_posters import apply as _wcCityPosters, route as _wcCityPosterRoute
HTML=_wcCityPosters(HTML)
from wc_real_street_surface import apply as _wcRealStreetSurface
HTML=_wcRealStreetSurface(HTML)
PEACEFUL_HTML=_wcRealStreetSurface(PEACEFUL_HTML)
from wc_human_face_detail import apply as _wcHumanFaceDetail
HTML=_wcHumanFaceDetail(HTML)
PEACEFUL_HTML=_wcHumanFaceDetail(PEACEFUL_HTML)

from wc_engine_bundle import remove_dead_radio as _wcRemoveDeadRadio
HTML=_wcRemoveDeadRadio(HTML)
PEACEFUL_HTML=_wcRemoveDeadRadio(PEACEFUL_HTML)

# Two deliberately separate editions on the existing service. Family code is
# hardened before splitting and never shares the unrestricted engine paths.
from wc_editions import PREFIX as _CCSV_PREFIX, full_namespace as _wcFullNamespace, full_manifest as _wcFullManifest, family_manifest as _wcFamilyManifest, family_split as _wcFamilySplit, body_headers as _wcEditionHeaders, family_respond as _wcFamilyRespond, family_query as _wcFamilyQuery, FAMILY_SW as _WC_FAMILY_SW, FAMILY_INFO as _WC_FAMILY_INFO
from wc_family_client import apply as _wcFamilyClient
_FAMILY_FULL_HTML=_wcFamilyClient(PEACEFUL_HTML).replace(b'/assets/crown-menu-v1/',b'/assets/wurst-family-menu/').replace(b'Crown City live updates',b'Wurst City live updates').replace(b'Crown City: title presentation',b'Wurst City: title presentation')
_FAMILY_START_HTML,_FAMILY_ENGINE_ASSETS=_wcFamilySplit(_FAMILY_FULL_HTML)
_FAMILY_FULL_PAYLOAD=_wcEditionHeaders(_FAMILY_FULL_HTML)
_FAMILY_START_PAYLOAD=_wcEditionHeaders(_FAMILY_START_HTML)
_FAMILY_ENGINE_PAYLOADS={p:_wcEditionHeaders(data[0]) for p,data in _FAMILY_ENGINE_ASSETS.items()}
HTML=_wcFullNamespace(HTML)
PEACEFUL_HTML=_wcFullNamespace(PEACEFUL_HTML)
_IV_FEATURES=_wcFullNamespace(_IV_FEATURES.encode()).decode()
_IV_MODULE=_wcFullNamespace(_IV_MODULE)
_IV_MAIN_MODULE=_wcFullNamespace(_IV_MAIN_MODULE)
_IV_PEACE_MODULE=_wcFullNamespace(_IV_PEACE_MODULE)
_CAVENTRA_APP_SW=_wcFullNamespace(_CAVENTRA_APP_SW)
CAVENTRA_APP_MANIFEST=_wcFullManifest(CAVENTRA_APP_MANIFEST)

# Revisions must describe the final emitted game, not just its early core.
# Normalize only the explicitly replaceable live bodies, CSS and feature object
# when deriving compatibility. All late gameplay/menu/HUD adapters remain in
# the signature; if a late patch changed a captured body, retain it too.
def _wc_live_assets_digest(root):
    # Stream actual runtime data (including split geometry and source textures);
    # bounded 1 MiB chunks avoid keeping hundreds of MB resident on Render.
    suffixes={'.jpg','.jpeg','.png','.webp','.avif','.dds','.ktx','.ktx2','.glb','.gltf','.pack','.ccpack','.gz','.json','.bin','.whv','.ogg','.mp3','.wav','.m4a'}
    def asset(p):
        return p.is_file() and (p.suffix.lower() in suffixes or bool(_cc49re.fullmatch(r'\.part[0-9]+',p.suffix.lower())))
    paths={p for p in root.iterdir() if asset(p)}
    for directory in ('assets','city-expansion','human-v3','mount-packs','packs'):
        folder=root/directory
        if folder.is_dir():paths.update(p for p in folder.rglob('*') if asset(p))
    for name in ('wc_new_city_tiles.py','wc_world_data.py','facility_walls_backend.py','living_metropolis_shops.py','wc_texcar_mid.py'):
        p=root/name
        if p.is_file():paths.add(p)
    digest=hashlib.sha256();total=0
    for p in sorted(paths,key=lambda p:p.relative_to(root).as_posix()):
        digest.update(p.relative_to(root).as_posix().encode());digest.update(b'\0')
        part=hashlib.sha256()
        with p.open('rb') as file:
            while True:
                block=file.read(1024*1024)
                if not block:break
                part.update(block);total+=len(block)
        digest.update(part.digest())
    print('Live update asset identity: '+str(len(paths))+' files, '+str(round(total/1048576,1))+' MiB streamed',flush=True)
    return digest.digest()
_wc_live_assets=_wc_live_assets_digest(Path(__file__).parent)

def _wc_final_live_identity(mode,source,module,old_revision):
    neutral=_IV_LIVE_NEUTRAL[mode]
    old_shell=neutral['signature'].encode()
    normalized=source.replace(old_revision,b'__FINAL_REV__').replace(old_shell,b'__FINAL_SHELL__')
    for body in neutral['bodies']:
        visible=_wcFullNamespace(_wc_crown_visible_brand(body.encode()))
        if normalized.count(visible)==1:
            normalized=normalized.replace(visible,b'/* replaceable live function */',1)
    # First style is the existing live CSS; later injected styles intentionally
    # stay in the compatibility identity.
    css=_wcFullNamespace(_wc_crown_visible_brand(neutral['css'].encode()))
    tag=b'<style>'+css+b'</style>'
    if normalized.count(tag)==1:normalized=normalized.replace(tag,b'<style></style>',1)
    features=_IV_FEATURES.encode()
    if normalized.count(features)==1:normalized=normalized.replace(features,b'__features__',1)
    signature=hashlib.sha256(_wc_live_assets+b'\0'+normalized).hexdigest()[:24].encode()
    if source.count(old_shell)!=1 or module.count(old_shell)!=1:raise RuntimeError('Live shell signature anchor')
    return source.replace(old_shell,signature,1),module.replace(old_shell,signature,1)

_iv_provisional=_IV_REV.encode()
HTML,_IV_MAIN_MODULE=_wc_final_live_identity('main',HTML,_IV_MAIN_MODULE,_iv_provisional)
PEACEFUL_HTML,_IV_PEACE_MODULE=_wc_final_live_identity('peace',PEACEFUL_HTML,_IV_PEACE_MODULE,_iv_provisional)
_IV_REV=hashlib.sha256(b'\0'.join((HTML,PEACEFUL_HTML,_IV_MAIN_MODULE,_IV_PEACE_MODULE,_IV_MODULE,_wc_live_assets))).hexdigest()[:20]
_iv_final=_IV_REV.encode()
HTML=HTML.replace(_iv_provisional,_iv_final)
PEACEFUL_HTML=PEACEFUL_HTML.replace(_iv_provisional,_iv_final)
_IV_MAIN_MODULE=_IV_MAIN_MODULE.replace(_iv_provisional,_iv_final)
_IV_PEACE_MODULE=_IV_PEACE_MODULE.replace(_iv_provisional,_iv_final)
_IV_MODULE=_IV_MODULE.replace(_iv_provisional,_iv_final)

HTML_GZIP=gzip.compress(HTML,compresslevel=6,mtime=0)
HTML_ETAG='"'+hashlib.sha256(HTML).hexdigest()+'"'
HTML_GZIP_ETAG='"'+hashlib.sha256(HTML_GZIP).hexdigest()+'"'
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'


# The ordinary game URL delivers the small interactive shell first. All
# classical engine scripts keep their original order via defer, and are
# content-addressed so unchanged bytes can be cached across deployments.
from wc_engine_bundle import split as _wcEngineSplit,verified_member as _wcVerifyEngineMember
_IV_ENGINE_ASSETS={}
_IV_ENGINE_MEMBERS={}
def _iv_split_start(source):
    source,paths,assets,members=_wcEngineSplit(source,'/engine/')
    _IV_ENGINE_ASSETS.update(assets);_IV_ENGINE_MEMBERS.update(members)
    source,n=_cc49re.subn(rb'(<div id="bootmsg"><h2>).*?(</h2><div id="bootdetail">).*?(</div>)',rb'\g<1>WURST CITY\g<2>\g<3>',source,count=1,flags=_cc49re.S)
    if n!=1:raise RuntimeError('IV startup menu anchor missing')
    anchor=b'<button id="bootretry"'
    if source.count(anchor)!=1:raise RuntimeError('IV retry anchor missing')
    source=source.replace(anchor,"<style>#bootmsg{gap:12px!important;background:radial-gradient(ellipse at 70% 0,#29465b,#0c1521 70%)!important}#bootmsg h2{font-size:clamp(25px,6vw,48px)!important;letter-spacing:.07em;margin:0 12px!important;text-align:center}#ccQuickMenu,#ccQuickJoin{width:min(360px,85vw);display:grid;gap:10px}#ccQuickMenu button,#ccQuickJoin button,#ccQuickName{border:1px solid #6b879b;border-radius:12px;background:#1f3448;color:#f4f9ff;padding:14px;font:800 16px system-ui;min-height:48px;touch-action:manipulation}#ccQuickMenu button:first-child,#ccQuickJoin button[type=submit]{background:#75dfc5;color:#09221e}#ccQuickMenu button:disabled,#ccQuickJoin button:disabled{opacity:.55}#bootdetail:empty{display:none!important}#ccQuickJoin[hidden],#ccQuickMenu[hidden],#ccQuickContinue[hidden]{display:none!important}#ccQuickName{user-select:text;-webkit-user-select:text;width:100%;box-sizing:border-box}</style><div id=\"ccQuickMenu\"><button type=\"button\" data-target=\"onlineMenu\">ONLINE</button><button type=\"button\" data-target=\"releaseContinue\" id=\"ccQuickContinue\" hidden>SPIELSTAND LADEN</button><button type=\"button\" data-target=\"free\">FREIES SPIEL</button></div><form id=\"ccQuickJoin\" hidden><label for=\"ccQuickName\">Dein Spielname</label><input id=\"ccQuickName\" required minlength=\"2\" maxlength=\"20\" autocomplete=\"off\"><button type=\"submit\">OK</button><button type=\"button\" id=\"ccQuickBack\">Zurück</button></form><script>\n(()=>{let selected=null,submitted=false;const box=document.getElementById('ccQuickMenu'),detail=document.getElementById('bootdetail'),form=document.getElementById('ccQuickJoin'),name=document.getElementById('ccQuickName');if(!box||!detail||!form)return;\ntry{const saved=localStorage.getItem('coast-city-save-v1')||localStorage.getItem('coast-city-save-v1-backup');document.getElementById('ccQuickContinue').hidden=!saved;name.value=localStorage.getItem('cc12-player-name')||''}catch(_){}\nconst warm=()=>window.ccWarmOnline?.()||fetch('/api/iv/accelerator',{cache:'no-store'}).catch(()=>{});\nwarm();\nbox.addEventListener('click',e=>{const b=e.target.closest('button[data-target]');if(!b)return;selected=b.dataset.target;if(selected==='onlineMenu'){selected=null;box.hidden=true;warm();window.wcAccountPrompt().then(account=>{if(!account){box.hidden=false;return}selected='onlineMenu';name.value=account.name;form.hidden=false;form.requestSubmit()});return}for(const btn of box.querySelectorAll('button'))btn.disabled=true;detail.textContent='Ausgewählt: '+b.textContent+' …';});\ndocument.getElementById('ccQuickBack').onclick=()=>{selected=null;box.hidden=false;form.hidden=true;detail.textContent='';};\nform.onsubmit=e=>{e.preventDefault();if(submitted)return;try{const fast=window.ccPrepareOnline(name.value);submitted=true;for(const btn of form.querySelectorAll('button'))btn.disabled=true;name.disabled=true;detail.textContent='Verbinde mit Caventra City …';fast.promise.then(r=>{if(r.data)detail.textContent='Server verbunden · Spiel wird vorbereitet';else if(r.error){detail.textContent=r.error;fast.cancel();submitted=false;if(r.status===403){window.wcAccountSession=null;form.hidden=true;box.hidden=false;selected=null}name.disabled=false;for(const btn of form.querySelectorAll('button'))btn.disabled=false;}});if(window.ccReady&&window.ccRunPreparedOnline)window.ccRunPreparedOnline();}catch(err){detail.textContent=err.message}};\ndocument.addEventListener('DOMContentLoaded',()=>{if(!window.ccReady){for(const btn of box.querySelectorAll('button'))btn.disabled=false;return}if(submitted){window.ccRunPreparedOnline?.();return}const target=selected&&document.getElementById(selected);if(target){if(selected==='onlineMenu'){target.click();const input=document.querySelector('#onlinePanel input:not([hidden])');if(input&&name.value)input.value=name.value;return}if(target.hidden&&selected==='releaseContinue')return;setTimeout(()=>target.click(),0)}},{once:true});\n})();\n</script>".encode('utf-8')+anchor,1)
    return source,paths
START_HTML,_IV_ENGINE_PATHS=_iv_split_start(HTML)
START_HTML=_wcFullNamespace(_wc_crown_visible_brand(START_HTML))
START_GZIP=gzip.compress(START_HTML,compresslevel=6,mtime=0)
START_ETAG='"'+hashlib.sha256(START_HTML).hexdigest()+'"'
START_GZIP_ETAG='"'+hashlib.sha256(START_GZIP).hexdigest()+'"'

# Same-origin update manifest: exact final module/shell bytes after all brand
# and gameplay adapters, plus the content-addressed split engine file list.
def _wc_live_module_info(mode,module):
    prefix=rb'^export const api=2, shell="([a-f0-9]{24})", mode="'+mode.encode()+rb'", rev="'+_IV_REV.encode()+rb'"'
    match=_cc49re.match(prefix,module)
    if not match:raise RuntimeError('Live update module identity mismatch')
    return {'shell':match[1].decode(),'sha256':hashlib.sha256(module).hexdigest(),'bytes':len(module),'path':_CCSV_PREFIX+'/iv-live/'+mode+'-'+_IV_REV+'.mjs'}
_WC_LIVE_UPDATE_INFO={
    'rev':_IV_REV,
    'modes':{'main':_wc_live_module_info('main',_IV_MAIN_MODULE),'peace':_wc_live_module_info('peace',_IV_PEACE_MODULE)},
    'enginePaths':[_CCSV_PREFIX+p for p in _IV_ENGINE_PATHS],
    'shells':{
        'main':{'path':_CCSV_PREFIX+'/?app=1','sha256':hashlib.sha256(START_HTML).hexdigest(),'etags':[START_ETAG,START_GZIP_ETAG]},
        'peace':{'path':_CCSV_PREFIX+'/peaceful','sha256':hashlib.sha256(PEACEFUL_HTML).hexdigest(),'etags':[PEACEFUL_ETAG,PEACEFUL_GZIP_ETAG]},
    },
}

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
    return None  # automobile assets intentionally removed for repair
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(airY=num(d.get('airY'),0,100),airPitch=num(d.get('airPitch'),-100,100),airRoll=num(d.get('airRoll'),-100,100),id=txt(d['id'],29),sport=d.get('sport') if d.get('sport') in ('starter','sunset','midnight','sand','coast-lambo','coast-bolide','coast-luxury') else '',x=num(d.get('x'),-5200,5200),z=num(d.get('z'),-5200,5200),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-200,200),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,MAX_PLAYERS)))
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
    d=d.copy() if isinstance(d,dict) else {}
    d.update(car=False,seat="foot",carId="",seatIndex=-1,drive=None)
    return dict(name=txt(d.get('name'),20),x=num(d.get('x'),-5200,5200),z=num(d.get('z'),-5200,5200),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),seatIndex=int(num(d.get('seatIndex'),-1,3,-1)),hp=num(d.get('hp'),0,500,500),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,5)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,6)),dance=num(d.get('dance'),0,12.001),humanDanceStyle=int(num(d.get('humanDanceStyle'),0,2)),ivAiming=d.get('ivAiming') is True,ivMoveSpeed=num(d.get('ivMoveSpeed'),0,15),drive=car(d.get('drive')))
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
            row.update(carId=cid,prop=prop,u=num(item.get('u'),-3,3),v=num(item.get('v'),-3,3),y=num(item.get('y'),-1,4),tire=int(num(item.get('tire'),-1,3,-1)),glass=int(num(item.get('glass'),-1,3,-1)),driver=item.get('driver') is True)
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
    if d.get('op')=='board':return 409,{'error':'Automodelle voruebergehend entfernt'}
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
            account=coast_accounts.identity(d.get('account_token')) if not agent else None
            if not agent and not account:return 403,{'error':'Bitte zuerst mit deinem Crown City: SV-Konto anmelden.'}
            # IV: recover a lost join response only with the original secret nonce.
            join_nonce=d.get('joinNonce') if not agent else None
            if not isinstance(join_nonce,str) or len(join_nonce)!=32 or any(c not in '0123456789abcdef' for c in join_nonce):join_nonce=None
            if account:
                for existing_token,q in PLAYERS.items():
                    if (q.get('account') or '').casefold()!=account.casefold():continue
                    if join_nonce and q.get('joinNonce') and secrets.compare_digest(q['joinNonce'],join_nonce) and not q.get('agent'):
                        q['seen']=now
                        return 200,{'token':existing_token,'slot':q['slot'],'leader':PLAYERS[LEADER]['slot']}
                    return 409,{'error':'Name bereits online. Anderen Spitznamen wählen oder erneut versuchen.'}
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':f'Die gemeinsame Welt ist voll ({MAX_PLAYERS}/{MAX_PLAYERS}).'}
            slot=next(i for i in range(1,MAX_PLAYERS+1) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9,'account':account,'joinNonce':join_nonce,'account_token':d.get('account_token'),'accountChecked':now}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        if action=='admin-cheat':
            token=d.get('token'); p=PLAYERS.get(token) if isinstance(token,str) else None
            # Public game-only cheat code, never used for account or server administration.
            if token and not p:return 403,{'error':'Sitzung beendet.'}
            code='537300'
            given=d.get('code')
            if not isinstance(given,str) or not secrets.compare_digest(code,given.strip()):return 403,{'error':'Admin-Code falsch.'}
            cmd=d.get('cmd');amount=d.get('amount')
            if cmd=='tank':
                if p:
                    region=latest_player(p)['region'];host=island_leader(region)
                    if host and host!=token:
                        if len(PLAYERS[host]['events'])>=80:return 409,{'error':'Welt beschäftigt. Bitte erneut versuchen.'}
                        PLAYERS[host]['events'].append({'type':'adminTank','from':p['slot']})
                        return 200,{'ok':True,'queued':True}
                return 200,{'ok':True}
            if cmd=='fly':return 200,{'ok':True}
            if cmd=='grant' and type(amount)==int and 1<=amount<=1000000000:return 200,{'ok':True,'amount':amount}
            return 400,{'error':'Ungültiger Betrag.'}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if not p.get('agent') and now-p.get('accountChecked',0)>=30:
            if coast_accounts.identity(p.get('account_token'))!=p.get('account'):
                del PLAYERS[token];tidy(now);return 403,{'error':'Konto nicht mehr angemeldet.'}
            p['accountChecked']=now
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
        if p.get('account'):p['state']['name']=p['account']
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
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept','spawnCar','spawnResult'):continue
            if target['state']['region']!=p['state']['region']:continue
            if typ in ('claim','release','spawnCar') and target is not PLAYERS[regional_leader]:continue
            if typ in ('claimResult','spawnResult') and token!=regional_leader:continue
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
        return 200,{'leader':PLAYERS[regional_leader]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent')),netAt=q['last']) for k,q in PLAYERS.items() if k!=token],'world':({k:v for k,v in regional_world.items() if k!='cars'} if regional_world and d.get('knownWorld')==regional_world.get('netAt') else regional_world),'events':events,'count':len(PLAYERS),'metroTime':int(time.time()*1000),'live':_IV_REV,'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=_wc_crown_visible_brand(_city_brand(Path(__file__).with_name('dot.html').read_bytes()))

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
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':500,'color':[.65,.3,.9]});return True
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


# Real Miami has its own lobby; the Classic game uses a separate world.
import coast_accounts
MIAMI_LOCK=threading.Lock()
MIAMI_PLAYERS={}
MIAMI_MAX=30
MIAMI_TTL=18
_NEWCITY_LOBBY=_WCNewcityLobby(coast_accounts.identity,_wcAuthorCarFits)
def miami_number(v,lo,hi,default=0):
    try:
        n=float(v)
        return max(lo,min(hi,n)) if math.isfinite(n) else default
    except (TypeError,ValueError,OverflowError):
        return default
def _miami_driver(vehicle_id):
    return next((r for r in MIAMI_PLAYERS.values() if r['seat']=='driver' and r['vehicleId']==vehicle_id),None) if vehicle_id else None

def _miami_detach(r):
    r.update(seat='foot',seatIndex=-1,vehicleId='',drive=False,alt=0,v=0,carModel=None,carTint=None)

def _miami_sync_riders():
    for r in MIAMI_PLAYERS.values():
        if r['seat']!='passenger':continue
        driver=_miami_driver(r['vehicleId'])
        if driver is None:
            _miami_detach(r)
        else:
            r.update({k:driver[k] for k in ('lon','lat','heading','v','alt')})

def _miami_public(r):
    return {k:r[k] for k in ('slot','name','lon','lat','heading','v','drive','alt','seat','seatIndex','vehicleId')} | {'avatar':r.get('avatar'),'carModel':r.get('carModel') if r['seat']=='driver' else None,'carTint':r.get('carTint') if r['seat']=='driver' else None}

def _miami_request_seat(r,d,now):
    if d.get('op')=='leave':
        if r['seat']=='passenger':
            if d.get('vehicleId')!=r['vehicleId']:return 409,{'error':'Sitzplatz nicht mehr aktuell.'}
            driver=_miami_driver(r['vehicleId'])
            if driver and (abs(driver['v'])>2 or driver['alt']>.5):return 409,{'error':'Warte, bis das Fahrzeug steht.'}
            _miami_detach(r)
        r['seen']=now
        return 200,{'self':_miami_public(r)}
    if d.get('op')!='board':return 400,{'error':'Ungültige Sitzplatzanfrage.'}
    vehicle_id=d.get('vehicleId')
    if not isinstance(vehicle_id,str) or len(vehicle_id)!=24:return 400,{'error':'Ungültiges Fahrzeug.'}
    if r['seat']=='passenger' and r['vehicleId']==vehicle_id:
        r['seen']=now
        return 200,{'self':_miami_public(r)}
    if r['seat']!='foot':return 409,{'error':'Du musst neben dem Auto stehen.'}
    driver=_miami_driver(vehicle_id)
    if driver is None:return 409,{'error':'Fahrer nicht verfügbar.'}
    dx=(r['lon']-driver['lon'])*111320*math.cos(math.radians(25.780))
    dz=(r['lat']-driver['lat'])*111320
    if math.hypot(dx,dz)>9 or abs(driver['v'])>3 or driver['alt']>.5:
        return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
    taken={p['seatIndex'] for p in MIAMI_PLAYERS.values() if p['vehicleId']==vehicle_id}
    capacity=int(_wcAuthorCarFits.get(driver.get('carModel'),{}).get('seatCount',2 if driver.get('carModel') in ('sport','hyper') else 4))
    idx=next((i for i in range(1,capacity) if i not in taken),None)
    if idx is None:return 409,{'error':f'Auto voll ({capacity}/{capacity}).'}
    r.update(seat='passenger',seatIndex=idx,vehicleId=vehicle_id,drive=False,seen=now)
    _miami_sync_riders()
    return 200,{'self':_miami_public(r)}

def miami_process(action,d):
    now=time.monotonic()
    with MIAMI_LOCK:
        for k,r in list(MIAMI_PLAYERS.items()):
            if now-r['seen']>MIAMI_TTL:del MIAMI_PLAYERS[k]
        _miami_sync_riders()
        if action=='join':
            account=coast_accounts.identity(d.get('account_token'))
            if not account:return 403,{'error':'Bitte zuerst ein Coast-Konto anmelden.'}
            nonce=d.get('joinNonce')
            if not isinstance(nonce,str) or len(nonce)!=32 or any(ch not in '0123456789abcdef' for ch in nonce):nonce=None
            for token,r in MIAMI_PLAYERS.items():
                if r.get('account')!=account:continue
                if nonce and r.get('joinNonce') and secrets.compare_digest(r['joinNonce'],nonce):
                    r['seen']=now
                    return 200,{'token':token,'slot':r['slot'],'count':len(MIAMI_PLAYERS),'max':MIAMI_MAX}
                return 409,{'error':'Konto bereits online.'}
            if len(MIAMI_PLAYERS)>=MIAMI_MAX:return 409,{'error':'Miami ist voll (30/30).'}
            slot=next(i for i in range(1,MIAMI_MAX+1) if all(r['slot']!=i for r in MIAMI_PLAYERS.values()))
            name=d.get('name','')
            name=''.join(ch for ch in name if ch.isprintable()).strip()[:20] if isinstance(name,str) else ''
            token=secrets.token_urlsafe(32)
            MIAMI_PLAYERS[token]={'account':account,'account_token':d.get('account_token'),'joinNonce':nonce,'slot':slot,'name':account,'alt':0,'seen':now,'last':0,'lon':-80.1301,'lat':25.7806,'heading':10,'v':0,'drive':False,'seat':'foot','vehicleId':'','seatIndex':-1}
            return 200,{'token':token,'slot':slot,'count':len(MIAMI_PLAYERS),'max':MIAMI_MAX}
        token=d.get('token')
        r=MIAMI_PLAYERS.get(token) if isinstance(token,str) else None
        if not r:return 403,{'error':'Verbindung beendet. Bitte erneut online starten.'}
        if action!='leave' and not coast_accounts.identity(r.get('account_token')):
            MIAMI_PLAYERS.pop(token,None)
            _miami_sync_riders()
            return 403,{'error':'Konto gesperrt oder Sitzung beendet.'}
        if action=='leave':
            del MIAMI_PLAYERS[token]
            _miami_sync_riders()
            return 200,{'ok':True}
        if action=='seat' and d.get('op')=='board':return 409,{'error':'Automodelle voruebergehend entfernt'}
        if action=='seat':return _miami_request_seat(r,d,now)
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-r['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        r['seen']=r['last']=now
        avatar=d.get('avatar')
        if type(avatar) is int and avatar in (3,4,6):r['avatar']=avatar
        if r['seat']!='passenger':
            driving=False  # no road vehicles until replacement assets
            if driving and r['seat']!='driver':
                r.update(seat='driver',seatIndex=0,vehicleId=secrets.token_hex(12),carModel=None,carTint=None)
            elif not driving and r['seat']=='driver':
                _miami_detach(r)
            if driving:
                model=d.get('carModel');tint=d.get('carTint')
                if type(model) is str and model in (*_wcAuthorCarFits,'sedan','suv','black','classic','luxury','sport','hyper','van'):r['carModel']=model
                if isinstance(tint,list) and len(tint)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in tint):r['carTint']=[max(0.,min(1.,float(v))) for v in tint]
            r.update(lon=miami_number(d.get('lon'),-80.42,-79.96,r['lon']),lat=miami_number(d.get('lat'),25.58,26.06,r['lat']),heading=miami_number(d.get('heading'),0,360,r['heading']),v=miami_number(d.get('v'),-10,40,0),drive=driving,alt=miami_number(d.get('alt'),0,250,0) if driving else 0)
        _miami_sync_riders()
        peers=[_miami_public(q) for t,q in MIAMI_PLAYERS.items() if t!=token]
        return 200,{'self':_miami_public(r),'peers':peers,'count':len(MIAMI_PLAYERS),'max':MIAMI_MAX}


# County GIS building data. Fixed provider, bounded tiles, short-lived server cache.
import urllib.request, urllib.parse
from collections import OrderedDict
MIAMI_BUILDINGS_URL='https://services.arcgis.com/8Pc9XBTAsYuxx9Ny/arcgis/rest/services/BuildingFootprint2D_gdb/FeatureServer/0/query'
MIAMI_BUILDINGS_CACHE=OrderedDict()
MIAMI_BUILDINGS_LOCK=threading.Lock()
def miami_buildings(ix,iz):
    if not (-9<=ix<=5 and -8<=iz<=7):return 400,{'error':'Kachel ausserhalb der Karte'}
    k=(ix,iz)
    with MIAMI_BUILDINGS_LOCK:
        if k in MIAMI_BUILDINGS_CACHE:
            MIAMI_BUILDINGS_CACHE.move_to_end(k)
            return 200,MIAMI_BUILDINGS_CACHE[k]
    # The existing gameplay map is compressed, not 1:1 geographically.
    lon=lambda x:-80.214+x/4200
    lat=lambda z:25.780-z/4650
    x,z=ix*96,iz*96
    bounds=(lon(x),lat(z+96),lon(x+96),lat(z))
    p={'f':'geojson','where':'1=1','geometry':','.join(map(str,bounds)),'geometryType':'esriGeometryEnvelope','inSR':'4326','outSR':'4326','spatialRel':'esriSpatialRelIntersects','returnGeometry':'true','outFields':'OBJECTID,HEIGHT,TYPE','orderByFields':'OBJECTID','resultRecordCount':'1000','geometryPrecision':'6'}
    features=[]
    try:
        # Paginate instead of silently treating the first page as a complete tile.
        for off in range(0,6000,1000):
            p['resultOffset']=str(off)
            req=urllib.request.Request(MIAMI_BUILDINGS_URL+'?'+urllib.parse.urlencode(p),headers={'User-Agent':'CoastCity/15 (public building footprint visualization)','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=12) as res:
                page=json.loads(res.read(8000000))
            if page.get('error'):raise ValueError(str(page['error'])[:200])
            batch=page.get('features',[])
            if not isinstance(batch,list):raise ValueError('invalid features')
            features.extend(batch)
            if len(batch)<1000:break
        result={'features':features,'partial':len(features)>=6000,'source':'Miami-Dade County BuildingFootprint2D'}
        with MIAMI_BUILDINGS_LOCK:
            MIAMI_BUILDINGS_CACHE[k]=result
            while len(MIAMI_BUILDINGS_CACHE)>64:MIAMI_BUILDINGS_CACHE.popitem(last=False)
        return 200,result
    except Exception as e:
        print('Miami GIS tile',k,str(e)[:200],flush=True)
        return 502,{'error':'Gebäudedaten vorübergehend nicht verfügbar'}

CAVENTRA_TEST_LAB_HTML="<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta name=\"robots\" content=\"noindex,nofollow\"><title>Caventra City | Test Lab</title>\n<style>\n:root{color-scheme:dark;--bg:#0b111c;--panel:#131e30;--muted:#a9bad0;--accent:#7ce6ce;--line:#2c3c53}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 85% 0,#173652 0,transparent 40%),var(--bg);color:#edf4ff;font:15px/1.5 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:24px 18px 56px}nav{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}.brand{font-weight:850;letter-spacing:.13em}.eyebrow{font-size:12px;color:var(--accent);letter-spacing:.16em;font-weight:800}h1{font-size:clamp(34px,6vw,65px);line-height:1.04;margin:12px 0}h2{font-size:21px;margin:0 0 12px}p{color:var(--muted);margin:8px 0 14px}.hero{padding:42px 0 24px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:14px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:20px;min-width:0}.wide{margin-top:14px}.metric{font-size:32px;font-weight:780;overflow-wrap:anywhere;line-height:1.15;margin:10px 0}.muted,small{color:var(--muted)}button,input,textarea,select{font:inherit;border:1px solid var(--line);border-radius:10px;padding:11px 13px}button{background:var(--accent);color:#09221e;font-weight:750;cursor:pointer}button.secondary{color:#eef5ff;background:#21334b}button:disabled{opacity:.55;cursor:wait}.actions{display:flex;gap:9px;flex-wrap:wrap;margin-top:12px}input,textarea,select{background:#0b1423;color:#edf4ff;width:100%;margin:5px 0 13px}textarea{resize:vertical;min-height:90px}label{display:block;font-weight:600}.checks{display:grid;gap:8px}.check{display:grid;grid-template-columns:1fr minmax(100px,138px);align-items:center;gap:8px;padding:8px 0;border-bottom:1px solid var(--line)}.check select{margin:0;padding:7px}.tag{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:4px 10px;color:var(--muted);font-size:12px}.good{color:var(--accent)}.bad{color:#ffb5a8}progress{width:100%;height:12px;accent-color:var(--accent)}#notice{min-height:24px;overflow-wrap:anywhere}footer{margin-top:24px;color:var(--muted);font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;color:#c1d5e9}button:focus-visible,a:focus-visible,select:focus-visible{outline:2px solid #fff;outline-offset:3px}\n</style></head><body><main>\n<nav><span class=\"brand\">CAVENTRA CITY / IV</span><div><a href=\"/\">Zum Spiel</a> &nbsp;·&nbsp; <a href=\"/developer\">Developer Center</a></div></nav>\n<section class=\"hero\"><span class=\"eyebrow\">ENGINEERING · QUALITY ASSURANCE</span><h1>Test Lab</h1><p>Finde heraus, warum das Spiel bei dir hängt. Teste neue Versionen, dokumentiere Fehler und sende verwertbare Berichte direkt in die Entwickler-Warteschlange.</p><div class=\"actions\"><button id=\"run\">Diagnose starten</button><a href=\"/\" target=\"_blank\" rel=\"noopener\">Spiel in neuem Tab öffnen ↗</a></div></section>\n<div class=\"grid\" aria-live=\"polite\">\n<section class=\"panel\"><span class=\"tag\">LIVE /health</span><h2>Serverstatus</h2><div class=\"metric\" id=\"server\">—</div><small id=\"serverDetail\">Noch nicht getestet</small></section>\n<section class=\"panel\"><span class=\"tag\">LIVE /api/iv/live</span><h2>Build-Revision</h2><div class=\"metric\" id=\"revision\">—</div><small id=\"size\">Noch nicht getestet</small></section>\n<section class=\"panel\"><span class=\"tag\">3 Anfragen</span><h2>Antwortzeit</h2><div class=\"metric\" id=\"latency\">—</div><small id=\"latencyDetail\">HTTP-Antwortzeit, kein Multiplayer-Ping</small></section>\n<section class=\"panel\"><span class=\"tag\">Dieses Gerät</span><h2>Grafik</h2><div class=\"metric\" id=\"graphics\">—</div><small id=\"gfxDetail\">WebGL-Kompatibilität</small></section>\n<section class=\"panel\"><span class=\"tag\">Dieses Gerät</span><h2>Browserspeicher</h2><div class=\"metric\" id=\"storage\">—</div><small>Lokaler Schreib-/Lesetest, keine Garantie für gespeicherte Spielstände.</small></section>\n<section class=\"panel\"><span class=\"tag\">Browser-Test</span><h2>Bildwiederholung</h2><div class=\"metric\" id=\"frames\">—</div><small>Leere Testseite im Vordergrund, nicht die FPS des Spiels.</small></section>\n</div>\n<section class=\"panel wide\"><h2>Versionsprüfung</h2><p>Teste diese Punkte im Spiel selbst. Die Liste ist ein lokaler Testplan, keine automatische Funktionsprüfung. Bei einer neuen Revision beginnt ein neuer Durchlauf.</p><div id=\"checks\" class=\"checks\"></div><p id=\"progressText\">0 geprüft</p><progress id=\"progress\" value=\"0\" max=\"10\"></progress><div class=\"actions\"><button class=\"secondary\" id=\"reset\">Testliste zurücksetzen</button><button class=\"secondary\" id=\"export\">Testbericht herunterladen</button></div></section>\n<section class=\"panel wide\"><h2>Fehler direkt melden</h2><p>Nur Spielinformationen eingeben, keine Namen, privaten Daten, Links oder Zugangsdaten. Die Meldung wird geprüft, nicht automatisch als Code ausgeführt.</p><form id=\"report\"><label>Kategorie<select id=\"category\"><option value=\"performance\">Ladezeiten / Performance</option><option value=\"graphics\">Grafik / Wasser / Flackern</option><option value=\"world\">Stadt / U-Bahn / Gebäude</option><option value=\"gameplay\">Spielmechanik / Online / Spielstand</option><option value=\"controls\">Steuerung / Controller</option><option value=\"other\">Sonstiges</option></select></label><label>Gerät<select id=\"device\"><option>iPad / Safari</option><option>iPhone / Safari</option><option>Android</option><option>Windows / PC</option><option>Mac</option><option>Anderes Gerät</option></select></label><label>Was geht nicht? (Schritte, erwartetes und tatsächliches Verhalten)<textarea required minlength=\"15\" maxlength=\"440\" id=\"description\" placeholder=\"Beispiel: Online auswählen, Namen eingeben, bei 40 Prozent bleibt die Anzeige stehen. Erwartet: Das Spiel öffnet sich.\"></textarea></label><label><input id=\"include\" type=\"checkbox\" checked style=\"width:auto;margin:0 7px 0 0\">Technische Testergebnisse und fehlgeschlagene Prüfpunkte mitsenden</label><div class=\"actions\"><button id=\"send\" type=\"submit\">An Entwickler senden</button></div><p id=\"notice\" role=\"status\"></p></form></section>\n<footer>Test Lab · Caventra City IV · Keine Adminrechte, keine automatischen Codeänderungen. Statusmessungen gelten nur für diesen Browser und diesen Zeitpunkt.</footer></main>\n<script>\n'use strict';\nconst $=id=>document.getElementById(id);\nconst tests=['Spielstart / Intro','Online-Beitritt','Spielstand nach Neustart','Wasser / flackerfreie Map','Minimap / Wegführung','U-Bahn / Rolltreppe','Türen / begehbare Gebäude','NPCs / Verkehr','Audio / Musik','Controller / Touch'];\nconst states=['offen','ok','fehler'];const key='cc-iv-testlab-v1';let results={},rev='',checks=Array(tests.length).fill('offen'),generation=0;\nfunction save(){try{localStorage.setItem(key,JSON.stringify({rev,checks}))}catch{}}\ntry{const old=JSON.parse(localStorage.getItem(key)||'null');if(old&&Array.isArray(old.checks)&&old.checks.length===tests.length){rev=String(old.rev||'');checks=old.checks.map(v=>states.includes(v)?v:'offen')}}catch{}\nfunction render(){const root=$('checks');root.replaceChildren();tests.forEach((name,i)=>{const label=document.createElement('label');label.className='check';const t=document.createElement('span');t.textContent=name;const s=document.createElement('select');s.setAttribute('aria-label',name);states.forEach((v,j)=>{const o=document.createElement('option');o.value=v;o.textContent=['Offen','Bestanden','Fehler'][j];s.append(o)});s.value=checks[i];s.onchange=()=>{checks[i]=s.value;save();progress()};label.append(t,s);root.append(label)});progress()}\nfunction progress(){const n=checks.filter(v=>v!=='offen').length,f=checks.filter(v=>v==='fehler').length;$('progress').max=tests.length;$('progress').value=n;$('progressText').textContent=n+' von '+tests.length+' geprüft · '+f+' Fehler'}\nfunction set(id,value){$(id).textContent=value}\nfunction revision(v){if(rev&&rev!==v){checks=Array(tests.length).fill('offen')}rev=v;save();render()}\nasync function get(path){const c=new AbortController();const timer=setTimeout(()=>c.abort(),12000);const t=performance.now();try{const r=await fetch(path,{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);const data=await r.json();return {data,ms:Math.round(performance.now()-t)}}finally{clearTimeout(timer)}}\nfunction localTests(){let g='Nicht verfügbar',limit='';for(const name of ['webgl2','webgl']){try{const canvas=document.createElement('canvas'),gl=canvas.getContext(name);if(gl){g=name==='webgl2'?'WebGL 2':'WebGL 1';limit='Max. Texturgröße: '+gl.getParameter(gl.MAX_TEXTURE_SIZE);gl.getExtension('WEBGL_lose_context')?.loseContext();break}}catch{}}results.graphics=g;set('graphics',g);set('gfxDetail',limit||'Keine WebGL-Unterstützung erkannt');let storage='Blockiert';try{const k='cc-testlab-'+Math.random();localStorage.setItem(k,'ok');if(localStorage.getItem(k)==='ok')storage='OK';localStorage.removeItem(k)}catch{}results.storage=storage;set('storage',storage)}\nfunction frameTest(id){if(document.hidden){set('frames','Tab inaktiv');return}let first=0,count=0,done=false;const finish=()=>{if(!done&&id===generation){done=true;set('frames','Nicht messbar')}};setTimeout(finish,2600);function tick(t){if(done||id!==generation)return;if(document.hidden){finish();return}if(!first)first=t;else count++;if(t-first>=900){done=true;results.frames=Math.round(count*1000/(t-first));set('frames',results.frames+' Hz')}else requestAnimationFrame(tick)}requestAnimationFrame(tick)}\nasync function diagnose(){const id=++generation;$('run').disabled=true;results={};['server','revision','latency','graphics','storage','frames'].forEach(k=>set(k,'…'));set('serverDetail','Prüfung läuft');set('size','Prüfung läuft');set('latencyDetail','HTTP-Antwortzeit, kein Multiplayer-Ping');localTests();frameTest(id);const durations=[];try{for(let i=0;i<3;i++){try{const x=await get('/health');if(x.data.ok!==true)throw Error('Health nicht OK');durations.push(x.ms);results.server='Erreichbar';results.maxPlayers=x.data.maxPlayers;set('server','Erreichbar');set('serverDetail','Max. Spieler: '+x.data.maxPlayers+' · '+x.data.version);if(Number.isFinite(x.data.htmlBytes)&&Number.isFinite(x.data.gzipBytes))set('size','Spiel-HTML: '+(x.data.htmlBytes/1048576).toFixed(2)+' MiB · gzip '+(x.data.gzipBytes/1048576).toFixed(2)+' MiB')}catch(e){if(i===0){results.server='Nicht erreichbar';set('server','Fehler');set('serverDetail',e.name==='AbortError'?'Zeitüberschreitung':e.message)}}if(durations.length===0)break}if(durations.length){const sorted=durations.slice().sort((a,b)=>a-b);results.latency=sorted[Math.floor(sorted.length/2)];set('latency',results.latency+' ms');set('latencyDetail',durations.length+'/3 erfolgreich · '+durations.join(' / ')+' ms')}else set('latency','—');try{const x=await get('/api/iv/live');if(typeof x.data.rev!=='string')throw Error('Revision fehlt');results.revision=x.data.rev;revision(x.data.rev);set('revision',x.data.rev)}catch{set('revision','Nicht verfügbar')}}finally{$('run').disabled=false}}\nfunction summary(){const f=tests.filter((_,i)=>checks[i]==='fehler');return 'Revision: '+(results.revision||rev||'unbekannt')+'; Server: '+(results.server||'nicht getestet')+'; HTTP: '+(results.latency===undefined?'nicht getestet':results.latency+' ms')+'; Grafik: '+(results.graphics||'nicht getestet')+'; Speicher: '+(results.storage||'nicht getestet')+'; Fehler: '+(f.join(', ')||'keine markiert')}\n$('run').onclick=diagnose;$('reset').onclick=()=>{checks=Array(tests.length).fill('offen');save();render()};\n$('export').onclick=()=>{const report={generated:new Date().toISOString(),device:$('device').value,revision:results.revision||rev||null,diagnostics:results,manualTests:tests.map((name,i)=>({name,status:checks[i]}))};const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='caventra-testbericht.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)};\n$('report').onsubmit=async e=>{e.preventDefault();const button=$('send'),description=$('description').value.trim();if(description.length<15){set('notice','Bitte beschreibe den Fehler genauer.');return}const body=('Fehlerbericht Test Lab | '+$('device').value+' | '+description+($('include').checked?' | '+summary():'')).slice(0,800);button.disabled=true;set('notice','Wird gesendet…');const c=new AbortController(),timer=setTimeout(()=>c.abort(),15000);try{const response=await fetch('/api/iv/ideas',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:$('category').value,idea:body}),signal:c.signal});const data=await response.json();if(!response.ok)throw Error(data.error||'HTTP '+response.status);if(!data.id)throw Error('Keine Bestätigung vom Server');set('notice','Eingereicht · Ticket '+data.id+' · wartet auf Prüfung');$('description').value=''}catch(e){set('notice','Nicht bestätigt: '+(e.name==='AbortError'?'Zeitüberschreitung; bitte später erneut prüfen.':e.message))}finally{clearTimeout(timer);button.disabled=false}};\nrender();diagnose();\n</script></body></html>".encode('utf-8')

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def game_html(self, peaceful=False, fast=False, asset=None):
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
        if fast:body,etag=(START_GZIP,START_GZIP_ETAG) if zipped else (START_HTML,START_ETAG)
        if asset is not None:
            body=_IV_ENGINE_ASSETS[asset][int(zipped)]
            etag='"'+hashlib.sha256(body).hexdigest()+'"'
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/javascript; charset=utf-8' if asset is not None else 'text/html; charset=utf-8')
        self.send_header('Cache-Control','public, max-age=31536000, immutable' if asset is not None and not os.environ.get('LOBBY_PASSWORD','') else 'private, no-cache')
        if not os.environ.get('LOBBY_PASSWORD',''):self.send_header('X-Caventra-Cache','public')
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
        if mime.startswith(('text/html','text/plain','application/xml')):body=_wurst_brand(body)
        zipped=mime.startswith('application/json') and len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding','').lower()
        if zipped:body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','public, max-age=31536000, immutable' if status==200 and mime.startswith('text/javascript') and self.path.split('?')[0] in ('/iv-live/main-'+_IV_REV+'.mjs','/iv-live/peace-'+_IV_REV+'.mjs','/iv-live/'+_IV_REV+'.mjs') and not os.environ.get('LOBBY_PASSWORD','') else 'no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if status==200 and mime.startswith('text/javascript') and self.path.split('?')[0] in ('/iv-live/main-'+_IV_REV+'.mjs','/iv-live/peace-'+_IV_REV+'.mjs','/iv-live/'+_IV_REV+'.mjs') and not os.environ.get('LOBBY_PASSWORD',''):
            self.send_header('X-Caventra-Cache','public')
        if zipped:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if self.path.split('?')[0] in ('/developer','/developer/'):
            self.send_header('X-Frame-Options','DENY');self.send_header('X-Robots-Tag','noindex, nofollow');self.send_header('Content-Security-Policy',"frame-ancestors 'none'")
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
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Wurst City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path in ('/','/index.html','/peaceful','/peaceful.html'):
            q=urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query,keep_blank_values=True)
            if ('world','wurst') in q:
                query=urllib.parse.urlencode([(k,v) for k,v in q if k!='world'])
                self.send_response(302)
                self.send_header('Location',path+('?' + query if query else ''))
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Length','0')
                self.end_headers()
                return
        if path.startswith('/assets/wc-city-posters-'):
            if not getattr(self,'_ccsv_full_route',False):return self.respond(404,{'error':'Poster asset not found'})
            data=_wcCityPosterRoute(path)
            if data is None:return self.respond(404,{'error':'Poster asset not found'})
            return self.respond(200,data,'image/webp')
        if path.startswith('/api/wc-new-city/'):
            from wc_new_city_tiles import route
            status,body,mime=route(path)
            if path=='/api/wc-new-city/meta' and status==200:body=dict(body,online=_wcNewcityOnlineMeta())
            return self.respond(status,body,mime)
        if path.startswith('/api/wc-world/'):
            from wc_world_data import route
            status,body,mime=route(path)
            return self.respond(status,body,mime)
        if os.environ.get('WC_OFFLINE')=='1' and (path.startswith('/api/miami/') or path in ('/miami','/miami/','/miami.html') or 'world=miami' in self.path.partition('?')[2]):return self.respond(503,{'error':'Geodaten brauchen Internet. Starte die lokale Classic-Welt.'})
        if path in ('/developer','/developer/'):
            return self.respond(200,_IDEA_DEVELOPER_HTML,'text/html; charset=utf-8')
        if os.environ.get('CAVENTRA_DEVELOPER_ONLY')=='1' and path not in ('/health','/api/iv/ideas/review'):
            return self.respond(404,{'error':'Nur Developer Center in dieser Vorschau. Spiel ist noch nicht freigegeben.'})
        if path=='/api/iv/accelerator':
            # Prepare the real lobby and check availability without claiming a player slot.
            with LOCK:
                tidy(time.monotonic())
                available=len(PLAYERS)<MAX_PLAYERS
            return self.respond(200,{'ok':True,'revision':_IV_REV,'targetMs':2000,'hasSpace':available,'joinPath':_CCSV_PREFIX+'/api/iv/accelerator/join','phase':'prepared'})
        if path in _IV_ENGINE_ASSETS:return self.game_html(asset=path)
        if path in ('/online','/online/','/fast-online','/fast-online/'):
            return self.respond(200,CAVENTRA_ONLINE_PAGE,'text/html; charset=utf-8')
        if path in ('/launch','/launch/'):
            return self.respond(200,CAVENTRA_LAUNCH_PAGE,'text/html; charset=utf-8')
        if path=='/api/iv/launch':
            return self.respond(200,{'revision':_IV_REV,'shellEtags':[START_ETAG,START_GZIP_ETAG],'gzipBytes':len(START_GZIP)+sum(len(_IV_ENGINE_ASSETS[p][1]) for p in _IV_ENGINE_PATHS),'enginePaths':[_CCSV_PREFIX+p for p in _IV_ENGINE_PATHS],'cacheAllowed':not bool(os.environ.get('LOBBY_PASSWORD',''))})
        if path in ('/release','/release/'):
            return self.respond(200,CAVENTRA_RELEASE_PAGE,'text/html; charset=utf-8')
        if path=='/api/iv/release':return self.respond(200,_release_report())
        if path in ('/testlab','/testlab/'):
            return self.respond(200,CAVENTRA_TEST_LAB_HTML,'text/html; charset=utf-8')
        if path=='/app.webmanifest':
            return self.respond(200,json.dumps(CAVENTRA_APP_MANIFEST).encode(),'application/manifest+json; charset=utf-8')
        if path=='/app-sw.js':
            return self.respond(200,_CAVENTRA_APP_SW,'text/javascript; charset=utf-8')
        for _app_size,_app_icon in _CAVENTRA_APP_ICONS.items():
            if path=='/app-icon-%d.png'%_app_size:return self.respond(200,_app_icon,'image/png')
        if path=='/api/iv/live':return self.respond(200,dict(_WC_LIVE_UPDATE_INFO,cacheAllowed=not bool(os.environ.get('LOBBY_PASSWORD',''))))
        if path=='/iv-live/main-'+_IV_REV+'.mjs':return self.respond(200,_IV_MAIN_MODULE,'text/javascript; charset=utf-8')
        if path=='/iv-live/peace-'+_IV_REV+'.mjs':return self.respond(200,_IV_PEACE_MODULE,'text/javascript; charset=utf-8')
        if path=='/iv-live/'+_IV_REV+'.mjs':return self.respond(200,_IV_MODULE,'text/javascript; charset=utf-8')
        if path=='/api/iv/ideas/review':
            role=_idea_authorized(self.headers,self.client_address[0])
            if not role:
                return self.respond(403,{'error':'Nicht autorisiert.'})
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            status,body=_idea_export(q.get('status',['pending_review'])[0],worker=role=='worker')
            return self.respond(status,body)
        if path in ('/iv-la-preview','/iv-la-world.js'):
            if os.environ.get('CAVENTRA_IV_LA_PREVIEW')!='1':return self.respond(404,{'error':'LA-Entwicklungsansicht deaktiviert.'})
            name,mime=('iv_la_preview.html','text/html; charset=utf-8') if path=='/iv-la-preview' else ('iv_la_world.js','application/javascript; charset=utf-8')
            p=Path(__file__).with_name(name)
            if not p.is_file():return self.respond(503,{'error':'LA-Entwicklungsdatei fehlt.'})
            return self.respond(200,p.read_bytes(),mime)
        if path in ('/assets/wc-photo-v1/albedo.jpg','/assets/wc-photo-v1/normal-rough.jpg','/assets/wc-photo-v2/albedo.jpg','/assets/wc-photo-v2/normal-rough.jpg','/assets/wc-photo-v3/albedo.jpg','/assets/wc-photo-v3/normal-rough.jpg','/assets/wc-photo-v4/albedo.jpg','/assets/wc-photo-v4/normal-rough.jpg','/assets/wc-photo-v4m/albedo.jpg','/assets/wc-photo-v4m/normal-rough.jpg','/assets/wc-photo-v5/albedo.jpg','/assets/wc-photo-v5/normal-rough.jpg','/assets/wc-photo-v5m/albedo.jpg','/assets/wc-photo-v5m/normal-rough.jpg'):
            version=path.split('/')[2].rsplit('-',1)[-1]
            if path.endswith('/normal-rough.jpg'):version={'v5':'v4','v5m':'v4m'}.get(version,version)
            name=('wc_photo_albedo_' if path.endswith('/albedo.jpg') else 'wc_photo_normal_rough_')+version+'.jpg'
            p=Path(__file__).with_name(name)
            if not p.is_file():return self.respond(404,{'error':'Photo atlas missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','image/jpeg');self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','private, max-age=31536000, immutable');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
        if path.startswith('/assets/wc-newcar-'):return _wcAuthorCarServe(self,path)
        if path.startswith(('/assets/wc-reference-sedan-','/assets/wc-reference-suv-','/assets/wc-morecar-','/assets/wc-texcar-')):
            return self.respond(410,{'error':'Automodelle voruebergehend entfernt'})
        if path=='/assets/wc-foliage-v4.png':
            p=Path(__file__).with_name('wc_foliage_v4.png')
            if not p.is_file():return self.respond(503,{'error':'Foliage source texture missing'})
            return self.respond(200,p.read_bytes(),'image/png')
        if path=='/assets/wc-foliage-v3.png':
            p=Path(__file__).with_name('wc_foliage_v3.png')
            if not p.is_file():return self.respond(503,{'error':'Foliage source texture missing'})
            return self.respond(200,p.read_bytes(),'image/png')
        if path=='/assets/wc-foliage-v2.png':
            p=Path(__file__).with_name('wc_foliage_v2.png')
            if not p.is_file():return self.respond(503,{'error':'Foliage source texture missing'})
            return self.respond(200,p.read_bytes(),'image/png')
        if path=='/assets/wc-tree-leaf-v1.png':
            p=Path(__file__).with_name('wc_tree_leaf_v1.png')
            if not p.is_file():return self.respond(503,{'error':'Leaf source texture missing'})
            return self.respond(200,p.read_bytes(),'image/png')
        if path in ('/assets/wc-refprop-pistol-v1.bin','/assets/wc-refprop-long-v1.bin','/assets/wc-refprop-throw-v1.bin'):
            name=path.removeprefix('/assets/wc-refprop-').removesuffix('-v1.bin')
            p=Path(__file__).with_name('wc_refprop_'+name+'.bin.gz')
            if not p.is_file():return self.respond(503,{'error':'Reference prop asset missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Encoding','gzip')
            self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
        if path=='/assets/wc-original-v1.pack':
            p=Path(__file__).with_name('wc_original_assets.pack.gz')
            if not p.is_file():return self.respond(503,{'error':'Original asset pack missing'})
            return self.respond(200,gzip.decompress(p.read_bytes()),'application/octet-stream')
        if path in _CROWN_MENU_ASSETS:return _wcCrownMenuAsset(self,path)
        if path.startswith('/assets/human-v3/'):
            import re
            name=path.removeprefix('/assets/human-v3/')
            if not re.fullmatch(r'(?:lina|milo|niko|claude|motion|npc-0[0-9][0-9]|npc-10[01]|police-0[0-4][0-9]|npc-lod[0-3]|ref-[fmp][0-9]{2}|ref-lod|ref-police-lod)\.whv|npc-lod-atlas\.png|[a-f0-9]{16}\.(?:jpg|png)|(?:manifest|police-manifest|reference-manifest|reference-police-manifest)\.json',name):
                return self.respond(404,{'error':'Human V3 asset not found'})
            root=Path(__file__).with_name('human-v3')
            compressed=name.endswith('.whv')
            p=root/(name+'.gz' if compressed else name)
            if p.is_file():data=p.read_bytes()
            elif name=='milo.whv':
                parts=[p.with_name(p.name+f'.part{i:02d}') for i in range(8)]
                if not all(q.is_file() for q in parts):return self.respond(404,{'error':'Human V3 asset not found'})
                data=b''.join(q.read_bytes() for q in parts)
            else:return self.respond(404,{'error':'Human V3 asset not found'})
            accepts='gzip' in self.headers.get('Accept-Encoding','').lower()
            zipped=compressed and accepts
            if compressed and not zipped:data=gzip.decompress(data)
            mime='application/octet-stream' if compressed else 'image/jpeg' if name.endswith('.jpg') else 'image/png' if name.endswith('.png') else 'application/json'
            self.send_response(200);self.send_header('Content-Type',mime)
            self.send_header('Cache-Control',('private' if os.environ.get('LOBBY_PASSWORD','') else 'public')+', max-age=31536000, immutable')
            self.send_header('Content-Length',str(len(data)));self.send_header('X-Content-Type-Options','nosniff')
            if compressed:self.send_header('Vary','Accept-Encoding')
            if zipped:self.send_header('Content-Encoding','gzip')
            self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
        if path=='/assets/characters.ccpack':
            p=Path(__file__).with_name('characters.ccpack')
            if not p.is_file():return self.respond(503,{'error':'Character pack not published yet'})
            return self.respond(200,p.read_bytes(),'application/octet-stream')
        if path=='/api/miami/buildings':
            try:
                q=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                ix,iz=int(q['x'][0]),int(q['z'][0])
            except (ValueError,KeyError,IndexError):return self.respond(400,{'error':'Ungültige Kachel'})
            status,body=miami_buildings(ix,iz)
            return self.respond(status,body)
        if path in ('/miami','/miami/','/miami.html'):return self.respond(200,Path(__file__).with_name('miami.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://caventra-coast-iv.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://caventra-coast-iv.onrender.com/</loc></url><url><loc>https://caventra-coast-iv.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,_wcFullNamespace(_wc_crown_visible_brand("<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Caventra City – Deine Stadt. Deine Regeln.</title><meta name=\"description\" content=\"Willkommen in Caventra City, einem Open-World-Spiel, in dem du selbst entscheidest, wie du deine Geschichte schreibst.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://caventra-coast-iv.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Caventra City – Deine Stadt. Deine Regeln.\"><meta property=\"og:description\" content=\"Willkommen in Caventra City, einem Open-World-Spiel, in dem du selbst entscheidest, wie du deine Geschichte schreibst.\"><meta property=\"og:url\" content=\"https://caventra-coast-iv.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Caventra City\"><meta name=\"twitter:card\" content=\"summary\"><meta name=\"author\" content=\"Theo Zorbas\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\nh1{overflow-wrap:anywhere;text-wrap:balance}li::marker,strong{color:#a5e6ca}</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Caventra City\",\"alternateName\":\"Coast City OneWorld\",\"url\":\"https://caventra-coast-iv.onrender.com/\",\"description\":\"Willkommen in Caventra City, einem Open-World-Spiel, in dem du selbst entscheidest, wie du deine Geschichte schreibst.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://caventra-coast-iv.onrender.com/\"},\"creator\":{\"@type\":\"Person\",\"name\":\"Theo Zorbas\"}}</script>\n</head><body><main><header><h1>Caventra City – Deine Stadt. Deine Regeln.</h1><p>Willkommen in Caventra City, einem Open-World-Spiel, in dem du selbst entscheidest, wie du deine Geschichte schreibst.</p></header>\n<section><h2>Über das Spiel</h2>\n<p>Caventra City ist ein 3D-Open-World-Actionspiel, das eine frei erkundbare Spielwelt mit actionreichen Missionen, Fahrzeugen und realistischen Elementen verbindet. Als Spieler kannst du dich frei durch die Stadt bewegen, verschiedene Aktivitäten ausführen, Geld verdienen und deinen eigenen Weg bestimmen.</p>\n<p>Erkunde eine riesige, lebendige Spielwelt mit modernen Städten, beeindruckenden Landschaften, Flughäfen, Geschäften und zahlreichen Fahrzeugen. Erlebe spannende Missionen, rasante Verfolgungsjagden und entdecke versteckte Orte.</p></section>\n<section><h2>Spielfunktionen</h2><ul>\n<li><strong>Open World:</strong> Eine frei erkundbare und abwechslungsreiche 3D-Spielwelt.</li>\n<li><strong>Online-Modus:</strong> Erkunde die Spielwelt gemeinsam mit deinen Freunden.</li>\n<li><strong>Fahrzeuge:</strong> Fahre und kaufe verschiedene Fahrzeuge.</li>\n<li><strong>Wirtschaftssystem:</strong> Verdiene Geld und nutze es für deine persönlichen Ziele.</li>\n<li><strong>Action:</strong> Erlebe spannende Herausforderungen und Verfolgungsjagden.</li>\n<li><strong>Spielerische Freiheit:</strong> Entscheide selbst, was du wann und wo machen möchtest.</li>\n</ul></section>\n<section><h2>Entwicklung und Zukunft</h2>\n<p>Caventra City steht für Freiheit, Action, Realismus und ein einzigartiges Spielerlebnis. Das Spiel wird kontinuierlich weiterentwickelt, um die Grafik, die Spielphysik, die Spielmechaniken und die Spielwelt immer weiter zu verbessern.</p>\n<p>Ziel ist es, eine immersive und abwechslungsreiche Spielwelt zu erschaffen, in der jeder Spieler sein eigenes Abenteuer erleben kann.</p></section>\n<footer><p>Entwickelt von Theo Zorbas.</p>\n<p>Eine Stadt. Unzählige Möglichkeiten. Deine Geschichte beginnt hier.</p>\n<p><strong>WELCOME TO Caventra City.</strong></p><a class=\"play\" href=\"/\">Zur Spielseite</a></footer></main></body></html>".encode('utf-8'))),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):
            query=self.path.partition('?')[2]
            self.game_html(fast=os.environ.get('WC_OFFLINE')!='1' and path in ('/','/index.html') and 'legacy=1' not in query and 'dot=1' not in query)
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'caventra-coast-iv-dev','maxPlayers':MAX_PLAYERS,'htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if os.environ.get('WC_OFFLINE')=='1' and self.path.startswith('/api/miami/'):return self.respond(503,{'error':'Geografischer Online-Modus ist offline nicht verfuegbar.'})
        if os.environ.get('CAVENTRA_DEVELOPER_ONLY')=='1' and self.path not in ('/api/iv/ideas','/api/iv/ideas/decision'):
            self.close_connection=True
            return self.respond(404,{'error':'Nur Ideen-API in dieser Vorschau.'})
        if self.path=='/api/iv/ideas/decision':
            if not _idea_authorized(self.headers,self.client_address[0]):
                self.close_connection=True
                return self.respond(403,{'error':'Nicht autorisiert.'})
            try:
                if self.headers.get('Sec-Fetch-Site') in ('cross-site','same-site'):raise ValueError()
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json' or self.headers.get('Transfer-Encoding'):raise ValueError()
                n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
                if not 0<n<=1024:raise ValueError()
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict):raise ValueError()
            except (ValueError,OSError,UnicodeError):
                self.close_connection=True
                return self.respond(400,{'error':'Ungültige Anfrage.'})
            status,body=_idea_decide(d)
            return self.respond(status,body)
        if self.path=='/api/iv/ideas':
            try:
                if self.headers.get('Sec-Fetch-Site') in ('cross-site','same-site'):raise ValueError()
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':raise ValueError()
                if self.headers.get('Transfer-Encoding'):raise ValueError()
                n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
                if not 0<n<=8192:raise ValueError()
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict):raise ValueError()
            except (ValueError,OSError,UnicodeError):
                self.close_connection=True
                return self.respond(400,{'error':'Ungültige Anfrage.'})
            status,body=_idea_submit(d,self.client_address[0])
            return self.respond(status,body)
        if self.path in tuple('/api/account/'+a for a in ('register','login','profile','logout','pay','buy','admin')):
            try:
                n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
                if not 0<n<=4096:raise ValueError()
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict):raise ValueError()
            except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
            status,body=coast_accounts.process(self.path.rsplit('/',1)[1],d,self.client_address[0])
            return self.respond(status,body)
        if self.path in tuple('/api/wc-new-city/online/'+a for a in ('join','state','seat','leave')):
            if os.environ.get('WC_OFFLINE')=='1':return self.respond(503,{'error':'Online ist offline nicht verfuegbar.'})
            try:
                if self.headers.get('Sec-Fetch-Site') in ('cross-site','same-site') or self.headers.get('Transfer-Encoding'):raise ValueError()
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':raise ValueError()
                n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
                if not 0<n<=4096:raise ValueError()
                raw=self.rfile.read(n)
                if len(raw)!=n:raise ValueError()
                d=json.loads(raw)
                if not isinstance(d,dict):raise ValueError()
            except (ValueError,OSError,UnicodeError):
                self.close_connection=True
                return self.respond(400,{'error':'Ungültige Anfrage.'})
            status,body=_NEWCITY_LOBBY.process(self.path.rsplit('/',1)[1],d)
            return self.respond(status,body)
        if self.path in ('/api/miami/join','/api/miami/state','/api/miami/seat','/api/miami/leave'):
            try:
                n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
                if not 0<n<=4096:raise ValueError()
                d=json.loads(self.rfile.read(n))
                if not isinstance(d,dict):raise ValueError()
            except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
            status,body=miami_process(self.path.rsplit('/',1)[1],d)
            return self.respond(status,body)
        if self.path not in ('/api/iv/accelerator/join','/api/join','/api/state','/api/motion','/api/seat','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join','/api/admin-cheat'):
            self.close_connection=True
            return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            if self.headers.get('Transfer-Encoding'):raise ValueError()
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError()
            d=json.loads(raw)
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):
            self.close_connection=True
            return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process('join' if self.path=='/api/iv/accelerator/join' else self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
CAVENTRA_ONLINE_PAGE="<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Caventra City · Online Express</title><style>:root{color-scheme:dark;--a:#76e2c2}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 80% 0,#223f59,transparent 55%),#0a111c;color:#edf5ff;font:16px/1.6 system-ui,sans-serif}main{max-width:720px;margin:auto;padding:28px 20px 60px}nav{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}a{color:var(--a)}h1{font-size:clamp(42px,8vw,78px);line-height:1;letter-spacing:-.05em;margin:24px 0 16px}.hero{padding:42px 0 20px}.tag{color:var(--a);font-size:12px;font-weight:800;letter-spacing:.15em}p,small{color:#a9bad0}.panel{background:#142134;border:1px solid #344760;border-radius:20px;padding:24px;margin-top:12px}input,button{font:inherit;border-radius:10px;padding:14px;width:100%;margin:8px 0}input{background:#091320;color:#fff;border:1px solid #617089}button{background:var(--a);color:#08241f;font-weight:800;border:0;cursor:pointer}button:disabled{opacity:.55}.metric{font-size:32px;font-weight:800;line-height:1.2}.small{font-size:13px}</style></head><body><main><nav><strong>CAVENTRA CITY / IV</strong><a href=\"/launch\">Fast Launch</a></nav><section class=\"hero\"><span class=\"tag\">ONLINE EXPRESS · ZIEL 2 SEKUNDEN</span><h1>Direkt online.</h1><p>Die Verbindung zum Multiplayer beginnt, sobald die ersten Spieldateien ankommen. Der Weltaufbau läuft gleichzeitig. Der Kameraflug läuft während des Verbindungsaufbaus und endet bei erfolgreichem Beitritt.</p></section><section class=\"panel\"><div class=\"metric\" id=\"ping\">Server wird geprüft …</div><small id=\"detail\">HTTP-Antwortzeit, nicht die gesamte Ladezeit</small><form id=\"form\"><label for=\"name\">Dein Spielname</label><input id=\"name\" required minlength=\"2\" maxlength=\"20\" autocomplete=\"off\" placeholder=\"Spitzname\"><button id=\"go\">Online beitreten ⚡</button><p id=\"status\" role=\"status\"></p></form><a href=\"/\">Normaler Spielstart</a></section><section class=\"panel\"><strong>Warum es schneller sein kann</strong><p>Kein zweiter Namensdialog, keine absichtliche Wartezeit, kein zusätzlicher fest vorgegebener Online-Kameraflug. Der Server bestätigt den Beitritt wirklich, bevor das Spiel online angezeigt wird. Zwei Sekunden sind das Ziel, nicht eine Garantie; Server-Kaltstart, Netzwerk und Gerät können länger brauchen.</p></section></main><script>\nconst $=id=>document.getElementById(id);\ntry{$('name').value=localStorage.getItem('cc12-player-name')||''}catch(_){}\nconst t=performance.now(),ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),12000);\nfetch('/health',{cache:'no-store',signal:ctl.signal}).then(async r=>{const d=await r.json();if(!r.ok||!d.ok)throw Error();$('ping').textContent=Math.round(performance.now()-t)+' ms';$('detail').textContent='Server erreichbar · HTTP-Messung, kein Spiel-Ping'}).catch(()=>{$('ping').textContent='Server antwortet nicht';$('detail').textContent='Ein Kaltstart oder Verbindungsfehler kann länger dauern.'}).finally(()=>clearTimeout(timer));\n$('form').onsubmit=async e=>{e.preventDefault();const account=await window.wcAccountPrompt();if(!account)return;const name=account.name;try{const bytes=crypto.getRandomValues(new Uint8Array(16)),nonce=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');sessionStorage.setItem('cc-fast-online-v1',JSON.stringify({name,nonce,accountToken:account.token,at:Date.now()}));$('go').disabled=true;$('status').textContent='Verbindung und Spiel werden gestartet …';location.assign('/?online=1')}catch(_){$('status').textContent='Schnellbeitritt nicht verfügbar. Bitte normalen Spielstart verwenden.'}};\n</script></body></html>".encode('utf-8')
CAVENTRA_ONLINE_PAGE=CAVENTRA_ONLINE_PAGE.replace(b'</body>',_WC_ACCOUNT_UI+b'</body>',1)
CAVENTRA_LAUNCH_PAGE="<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"theme-color\" content=\"#101924\"><title>Caventra City · Fast Launch</title><style>\n:root{color-scheme:dark;--a:#76e2c2;--muted:#a9bad0}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 75% 0,#223d58,transparent 55%),#0b121d;color:#eef6ff;font:16px/1.5 system-ui,sans-serif}main{max-width:780px;margin:auto;padding:28px 20px 56px}nav{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}a{color:var(--a)}h1{font-size:clamp(42px,8vw,82px);letter-spacing:-.05em;line-height:1;margin:20px 0}p,small{color:var(--muted)}.hero{padding:42px 0 25px}.tag{color:var(--a);font-size:12px;font-weight:800;letter-spacing:.15em}.panel{padding:23px;background:#142134;border:1px solid #344760;border-radius:20px;margin-top:12px}.status{font-size:24px;font-weight:800;overflow-wrap:anywhere}progress{width:100%;height:13px;accent-color:var(--a);margin:18px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:15px;margin-top:18px}.metric{font-size:25px;font-weight:800;overflow-wrap:anywhere}.actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:20px;align-items:center}.play,button{display:inline-block;background:var(--a);color:#08241f;padding:14px 20px;border-radius:12px;text-decoration:none;font:inherit;font-weight:800;border:0;cursor:pointer}button{background:#283c56;color:#fff}button:disabled{opacity:.5}.note{font-size:13px}.ready{color:var(--a)}footer{margin-top:24px;font-size:13px;color:var(--muted)}\n</style></head><body><main><nav><strong>CAVENTRA CITY / IV</strong><a href=\"/testlab\">Test Lab</a></nav><section class=\"hero\"><span class=\"tag\">FAST LAUNCH</span><h1>Weniger warten.<br>Mehr spielen.</h1><p>Die Startzentrale bereitet die aktuelle Spielversion vor und speichert wiederverwendbare Dateien auf diesem Gerät. Sie startet keine Online-Sitzung, bevor du auf Spielen drückst.</p></section><section class=\"panel\"><div id=\"status\" class=\"status\" role=\"status\">Vorbereitung beginnt …</div><progress id=\"progress\" max=\"3\" value=\"0\" aria-label=\"Vorbereitung\"></progress><p id=\"detail\">Service Worker wird eingerichtet.</p><div class=\"grid\"><div><small>Spieldatei</small><div class=\"metric\" id=\"shell\">—</div></div><div><small>Live-Modul</small><div class=\"metric\" id=\"module\">—</div></div><div><small>Vorbereitung</small><div class=\"metric\" id=\"time\">—</div></div></div><div class=\"actions\"><a class=\"play\" id=\"play\" href=\"/?app=1\">Spielen</a><button id=\"retry\">Neu prüfen</button></div><p class=\"note\" id=\"size\">Du kannst jederzeit direkt starten. Erstmaliges Vorladen benötigt Internet.</p></section><section class=\"panel\"><strong>Was wird schneller?</strong><p>Bei einem erneuten Start kann die bereits heruntergeladene Startdatei direkt aus dem Browser-Cache kommen. Die aktuelle Version wird bei der Vorbereitung abgeglichen. Der erste Download, Grafikaufbau und Online-Verbindung benötigen weiterhin Zeit.</p><p>Spielstände werden von dieser Seite weder verändert noch gelöscht. Safari kann zwischengespeicherte Dateien bei Speicherknappheit entfernen.</p></section><footer>Die angezeigte Zeit misst die Vorbereitung, nicht die tatsächliche Ladezeit bis zum Spiel.</footer></main><script>\nconst $=id=>document.getElementById(id);let busy=false;\nconst timeout=(promise,ms)=>new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('Zeitüberschreitung')),ms);promise.then(v=>{clearTimeout(t);resolve(v)},e=>{clearTimeout(t);reject(e)})});\nfunction activeWorker(reg){return new Promise((resolve,reject)=>{const start=Date.now();const tick=()=>{const w=reg.active;if(w&&w.state==='activated'&&new URL(w.scriptURL).searchParams.get('v')==='8'&&navigator.serviceWorker.controller?.scriptURL===w.scriptURL){resolve(w);return}if(Date.now()-start>12000){reject(Error('Browser-Cache noch nicht bereit'));return}setTimeout(tick,120)};tick()})}\nfunction ask(w){return new Promise((resolve,reject)=>{const channel=new MessageChannel(),timer=setTimeout(()=>{channel.port1.close();reject(Error('Vorbereitung dauert länger als erwartet'))},45000);channel.port1.onmessage=e=>{clearTimeout(timer);channel.port1.close();e.data?.ok?resolve(e.data):reject(Error(e.data?.error||'Vorbereitung fehlgeschlagen'))};try{w.postMessage({type:'CC_PREPARE'},[channel.port2])}catch(e){clearTimeout(timer);channel.port1.close();reject(e)}})}\nasync function run(){if(busy)return;busy=true;$('retry').disabled=true;$('status').className='status';$('status').textContent='Spiel wird vorbereitet …';$('progress').value=0;$('detail').textContent='Browser-Cache wird verbunden.';for(const k of ['shell','module','time'])$(k).textContent='—';try{if(!('serviceWorker'in navigator)||!('caches'in window))throw Error('Dieser Browser unterstützt den Schnellstart-Cache nicht.');const reg=await timeout(navigator.serviceWorker.register('/app-sw.js?v=8'),15000);const worker=await activeWorker(reg);$('progress').value=1;$('detail').textContent='Aktuelle Revision und Dateien werden geprüft.';const d=await ask(worker);$('progress').value=3;$('status').textContent='Bereit zum Start';$('status').className='status ready';$('detail').textContent='Revision '+d.revision+' · '+(d.reused?'Startdatei war bereits vorhanden.':'Startdatei wurde gespeichert.');$('shell').textContent=d.reused?'Wiederverwendet':'Vorgeladen';$('module').textContent=d.moduleReady?(d.moduleReused?'Wiederverwendet':'Vorgeladen'):'Lädt im Spiel';$('time').textContent=(d.ms/1000).toFixed(2)+' s';$('size').textContent='Komprimierte Startdatei: '+(d.bytes/1048576).toFixed(2)+' MiB. Spielstart und Weltaufbau sind separate Schritte.'}catch(e){$('status').textContent='Direkter Start möglich';$('detail').textContent=e.message+' – du kannst trotzdem auf Spielen drücken.';$('progress').value=0}finally{busy=false;$('retry').disabled=false}}\n$('retry').onclick=run;run();\n</script></body></html>".encode('utf-8')
CAVENTRA_RELEASE_PAGE="<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"robots\" content=\"noindex,nofollow\"><title>Caventra City · Release Control</title><style>\n:root{color-scheme:dark;--bg:#0b111c;--panel:#142033;--line:#30415b;--green:#76e2c2;--muted:#a9bad0}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 90% 0,#223751,transparent 50%),var(--bg);color:#eff5ff;font:15px/1.55 system-ui,sans-serif}main{max-width:1000px;margin:auto;padding:26px 18px 56px}nav{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap}a{color:var(--green)}h1{font-size:clamp(34px,6vw,64px);line-height:1.04;margin:16px 0}h2{font-size:21px;margin:0 0 12px}.hero{padding:38px 0 22px}.eyebrow{font-size:12px;letter-spacing:.15em;font-weight:800;color:var(--green)}p,small{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px}.panel{padding:20px;background:var(--panel);border:1px solid var(--line);border-radius:16px;min-width:0}.big{font-size:clamp(23px,4vw,36px);font-weight:800;overflow-wrap:anywhere;line-height:1.2}.wide{margin-top:14px}.row{display:flex;gap:12px;justify-content:space-between;align-items:center;padding:11px 0;border-bottom:1px solid var(--line)}.row:last-child{border-bottom:0}.label{font-weight:700}.tag{border:1px solid var(--line);border-radius:99px;padding:4px 10px;white-space:nowrap;font-size:12px}.ok{color:var(--green)}.bad{color:#ffb6a8}.warn{color:#ffe2a0}button{background:var(--green);color:#09221e;border:0;border-radius:10px;padding:11px 15px;font:inherit;font-weight:750;cursor:pointer}button:disabled{opacity:.5}.actions{display:flex;gap:12px;align-items:center;flex-wrap:wrap}footer{margin-top:22px;font-size:13px;color:var(--muted)}.flow{display:flex;gap:9px;flex-wrap:wrap;margin:15px 0}.flow span{padding:8px 11px;background:#1e3048;border-radius:8px;font-size:13px}\n</style></head><body><main><nav><strong>CAVENTRA CITY / IV</strong><div><a href=\"/\">Spiel</a> · <a href=\"/testlab\">Test Lab</a> · <a href=\"/developer\">Developer Center</a></div></nav><section class=\"hero\"><span class=\"eyebrow\">RELEASE ENGINEERING</span><h1>Release Control</h1><p>Ein technisches Sicherheitsnetz für neue Versionen. Kritische Fehler blockieren den Serverstart, statt als fehlerhafte neue Version freigegeben zu werden.</p><div class=\"flow\"><span>1 · Code prüfen</span><span>2 · Lokalen Server testen</span><span>3 · Start freigeben</span></div><div class=\"actions\"><button id=\"refresh\">Aktualisieren</button><small id=\"updated\" role=\"status\">Lade Prüfbericht …</small></div></section><div class=\"grid\" aria-live=\"polite\"><section class=\"panel\"><h2>Freigabe</h2><div class=\"big\" id=\"status\">—</div><small>Letzter erfolgreicher Serverstart</small></section><section class=\"panel\"><h2>Build</h2><div class=\"big\" id=\"rev\">—</div><small id=\"commit\"></small></section><section class=\"panel\"><h2>Prüfungen</h2><div class=\"big\" id=\"count\">—</div><small id=\"warn\"></small></section></div><section class=\"panel wide\"><h2>Automatische Freigabeprüfungen</h2><p>Die Ergebnisse kommen direkt vom laufenden Server, nicht aus einer manuell gepflegten Liste.</p><div id=\"checks\"></div></section><section class=\"panel wide\"><h2>Was diese Freigabe nicht beweist</h2><p>Grafikqualität, echtes Multiplayer-Spiel mit mehreren Geräten, Steuerung, Spielstand und Missionen müssen weiterhin im Spiel getestet werden. Diese Seite zeigt nur den gerade laufenden Build, nicht den Verlauf gescheiterter Render-Deployments. Ein abgelehnter Build kann hier nicht selbst erscheinen.</p><a href=\"/testlab\">Manuelle Spieltests öffnen</a></section><footer>Keine Zugangsdaten, keine Spielerdaten, keine Änderungen per öffentlichem Dashboard.</footer></main><script>\nconst $=id=>document.getElementById(id);function put(id,v){$(id).textContent=v}\nasync function load(){$('refresh').disabled=true;const c=new AbortController(),t=setTimeout(()=>c.abort(),10000);try{const r=await fetch('/api/iv/release',{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);const d=await r.json();if(!Array.isArray(d.checks))throw Error('Prüfbericht fehlt');put('status',d.ready?'Freigegeben':'Nicht freigegeben');$('status').className='big '+(d.ready?'ok':'bad');put('rev',d.revision||'—');put('commit',d.commit?'Commit '+d.commit:'Commit-ID nicht verfügbar');put('count',d.checks.filter(x=>x.status==='pass').length+' / '+d.checks.length);put('warn',d.checks.filter(x=>x.status==='warning').length+' Hinweise');put('updated','Serverprüfung: '+new Date(d.checkedAt*1000).toLocaleString('de-DE'));const root=$('checks');root.replaceChildren();for(const x of d.checks){const row=document.createElement('div');row.className='row';const left=document.createElement('div'),name=document.createElement('div'),detail=document.createElement('small'),tag=document.createElement('span');name.className='label';name.textContent=x.name;detail.textContent=x.detail;left.append(name,detail);tag.className='tag '+(x.status==='pass'?'ok':x.status==='warning'?'warn':'bad');tag.textContent=x.status==='pass'?'Bestanden':x.status==='warning'?'Hinweis':'Fehler';row.append(left,tag);root.append(row)}}catch(e){put('updated','Prüfbericht nicht erreichbar.');put('status','Unbekannt');$('status').className='big';put('rev','—');put('count','—');put('commit','');put('warn','');$('checks').replaceChildren()}finally{clearTimeout(t);$('refresh').disabled=false}}$('refresh').onclick=load;load();\n</script></body></html>".encode('utf-8')

CAVENTRA_TEST_LAB_HTML=_wc_crown_visible_brand(CAVENTRA_TEST_LAB_HTML)
CAVENTRA_ONLINE_PAGE=_wc_crown_visible_brand(CAVENTRA_ONLINE_PAGE)
CAVENTRA_LAUNCH_PAGE=_wc_crown_visible_brand(CAVENTRA_LAUNCH_PAGE)
CAVENTRA_RELEASE_PAGE=_wc_crown_visible_brand(CAVENTRA_RELEASE_PAGE)


# Prefix stripping applies only to the explicitly requested Crown namespace;
# every other route is a fail-closed family allowlist.
_edition_full_get=Handler.do_GET
_edition_full_post=Handler.do_POST
_edition_send_header=Handler.send_header

def _ccsv_send_header(self,key,value):
    if key.lower()=='location' and getattr(self,'_ccsv_full_route',False) and isinstance(value,str) and value.startswith('/') and not value.startswith('//') and not value.startswith(_CCSV_PREFIX+'/'):
        value=_CCSV_PREFIX+value
    return _edition_send_header(self,key,value)

def _edition_redirect(self,location):
    self.send_response(302);self.send_header('Location',location);self.send_header('Cache-Control','no-store');self.send_header('Content-Length','0');self.end_headers()

def _edition_enter_full(self):
    url=urllib.parse.urlsplit(self.path)
    if not url.path.startswith(_CCSV_PREFIX+'/'):return None
    old=self.path;self.path=url.path[len(_CCSV_PREFIX):]+('?' + url.query if url.query else '')
    self._ccsv_full_route=True
    return old

def _edition_leave_full(self,old):
    self.path=old;self._ccsv_full_route=False

def _edition_get(self):
    url=urllib.parse.urlsplit(self.path)
    if url.path==_CCSV_PREFIX:
        return _edition_redirect(self,_CCSV_PREFIX+'/'+('?' + url.query if url.query else ''))
    old=_edition_enter_full(self)
    if old is not None:
        try:return _edition_full_get(self)
        finally:_edition_leave_full(self,old)
    if not self.allowed():return
    path=url.path
    if path in ('/','/index.html','/peaceful/','/peaceful.html','/peaceful'):
        q=_wcFamilyQuery(url.query)
        target='/peaceful'+('?' + q if q else '')
        if path!='/peaceful' or url.query!=q:return _edition_redirect(self,target)
        payload=_FAMILY_FULL_PAYLOAD if 'legacy=1' in q or os.environ.get('WC_OFFLINE')=='1' else _FAMILY_START_PAYLOAD
        return _wcFamilyRespond(self,payload,'text/html; charset=utf-8')
    if path in _FAMILY_ENGINE_PAYLOADS:
        return _wcFamilyRespond(self,_FAMILY_ENGINE_PAYLOADS[path],'text/javascript; charset=utf-8',True)
    if path=='/health':
        return self.respond(200,{'ok':True,'edition':'peaceful','maxPlayers':1})
    if path=='/app.webmanifest':
        return self.respond(200,json.dumps(_wcFamilyManifest()).encode(),'application/manifest+json; charset=utf-8')
    if path=='/app-sw.js':
        return self.respond(200,_WC_FAMILY_SW,'text/javascript; charset=utf-8')
    if path in ('/app-icon-180.png','/app-icon-192.png','/app-icon-512.png'):
        return _edition_full_get(self)
    if path in ('/spielinfo','/spielinfo/'):
        return _wcFamilyRespond(self,_wcEditionHeaders(_WC_FAMILY_INFO),'text/html; charset=utf-8')
    if path=='/robots.txt':
        return self.respond(200,b'User-agent: *\nAllow: /peaceful\n','text/plain; charset=utf-8')
    if path=='/sitemap.xml':
        return self.respond(200,b'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://wurst-city.onrender.com/peaceful</loc></url></urlset>','application/xml; charset=utf-8')
    # The existing neutral city/portrait artwork is served with an edition-local
    # alias, never a Crown-labelled URL in the family client.
    if path.startswith('/assets/wurst-family-menu/'):
        original=path.replace('/assets/wurst-family-menu/','/assets/crown-menu-v1/',1)
        if original in _CROWN_MENU_ASSETS:return _wcCrownMenuAsset(self,original)
        return self.respond(404,{'error':'Bild nicht verfügbar.'})
    # Keep neutral CC BY source credits available in the family edition without
    # exposing Crown branding or any full-edition navigation.
    if path=='/assets/wc-newcar-credits.txt':
        credits=(Path(__file__).parent/'wc_author_car_credits.txt').read_bytes().replace(b'Crown City: SV',b'WURST CITY')
        return _wcFamilyRespond(self,_wcEditionHeaders(credits),'text/plain; charset=utf-8')
    # Shared neutral render assets only. No full engine, gear, Crown menu,
    # multiplayer, unrestricted world/preview, chat, or administrative route.
    if path.startswith('/assets/') and _cc49re.fullmatch(r'/assets/[a-zA-Z0-9._/-]+',path) and '..' not in path and not _cc49re.search(r'(?:crown-menu|wc-refprop|weapon|gear|muzzle|gun|rifle|pistol|bullet|explosion|crashvoice)',path,_cc49re.I):
        return _edition_full_get(self)
    return self.respond(404,{'error':'In dieser Ausgabe nicht verfügbar.'})

def _edition_post(self):
    old=_edition_enter_full(self)
    if old is not None:
        try:return _edition_full_post(self)
        finally:_edition_leave_full(self,old)
    if not self.allowed():return
    return self.respond(403,{'error':'Diese Ausgabe ist ein Einzelspiel.'})

Handler.send_header=_ccsv_send_header
Handler.do_GET=_edition_get
Handler.do_POST=_edition_post

# Full auxiliary pages follow the same explicit prefix.
_IDEA_DEVELOPER_HTML=_wcFullNamespace(_IDEA_DEVELOPER_HTML)
DOT_HTML=_wcFullNamespace(DOT_HTML)
CAVENTRA_TEST_LAB_HTML=_wcFullNamespace(CAVENTRA_TEST_LAB_HTML)
CAVENTRA_ONLINE_PAGE=_wcFullNamespace(CAVENTRA_ONLINE_PAGE)
CAVENTRA_LAUNCH_PAGE=_wcFullNamespace(CAVENTRA_LAUNCH_PAGE)
CAVENTRA_RELEASE_PAGE=_wcFullNamespace(CAVENTRA_RELEASE_PAGE)

# Release gate: static integrity tests run during Render's existing import
# build command; read-only HTTP integration tests run before public bind.
_RELEASE_CHECKS=[]
_RELEASE_READY=False
_RELEASE_CHECKED_AT=0
def _release_check(name, detail, test, critical=True):
    try:
        if not test(): raise RuntimeError('check returned false')
    except Exception:
        _RELEASE_CHECKS.append({'name':name,'detail':detail,'status':'fail' if critical else 'warning'})
        if critical:
            raise RuntimeError('Caventra release blocked: '+name) from None
    else:
        _RELEASE_CHECKS.append({'name':name,'detail':detail,'status':'pass'})

def _release_static():
    _release_check('Spiel-HTML','Hauptspiel und friedliche Version sind vollständige HTML-Dokumente.',
        lambda: all(len(x)>100000 and b'</body>' in x.lower() and b'<!doctype html' in x[:200].lower() for x in (HTML,PEACEFUL_HTML,_FAMILY_FULL_HTML)))
    _release_check('Komprimierung','Gzip-Daten entsprechen exakt beiden Spielversionen.',
        lambda: gzip.decompress(HTML_GZIP)==HTML and gzip.decompress(PEACEFUL_GZIP)==PEACEFUL_HTML)
    _release_check('Cache-Integrität','ETags stimmen mit dem Inhalt der vier Varianten überein.',
        lambda: all(et=='"'+hashlib.sha256(data).hexdigest()+'"' for et,data in ((HTML_ETAG,HTML),(HTML_GZIP_ETAG,HTML_GZIP),(PEACEFUL_ETAG,PEACEFUL_HTML),(PEACEFUL_GZIP_ETAG,PEACEFUL_GZIP))))
    _release_check('Live-Update-Version','Revisions-ID und beide Live-Module stimmen überein.',
        lambda: len(_IV_REV)==20 and all(c in '0123456789abcdef' for c in _IV_REV) and all(_IV_REV.encode() in x and b'export const api=2' in x for x in (_IV_MAIN_MODULE,_IV_PEACE_MODULE)))
    _release_check('App-Startdateien','Manifest, Service Worker und App-Symbole sind vorhanden.',
        lambda: CAVENTRA_APP_MANIFEST.get('display')=='standalone' and CAVENTRA_APP_MANIFEST.get('start_url')=='/ccsv/?app=1' and b'addEventListener' in _CAVENTRA_APP_SW and all(_CAVENTRA_APP_ICONS.get(n,b'').startswith(bytes.fromhex('89504e470d0a1a0a')) for n in (180,192,512)))
    _release_check('Charakterpaket','Datei für zusätzliche 3D-Charaktere ist vorhanden.',
        lambda: Path(__file__).with_name('characters.ccpack').is_file(),critical=False)

_ONLINE_JOIN_BENCHMARK={}
def _release_report():
    commit=os.environ.get('RENDER_GIT_COMMIT','')
    return {'ready':_RELEASE_READY,'revision':_IV_REV,'commit':commit[:12] if len(commit)>=12 and all(c in '0123456789abcdefABCDEF' for c in commit) else '', 'checkedAt':_RELEASE_CHECKED_AT,'checks':list(_RELEASE_CHECKS),'onlineJoin':dict(_ONLINE_JOIN_BENCHMARK)}

def _release_online_script(fragment,postboot=False):
    """Check exact startup script bytes, including their delivery and boot guard."""
    fragment=_wcFullNamespace(fragment)
    if not fragment.startswith(b'<script>') or not fragment.endswith(b'</script>'):return False
    if not postboot:
        return HTML.count(fragment)==1 and START_HTML.count(fragment)==1
    body=fragment[len(b'<script>'):-len(b'</script>')]
    guarded=b'if(window.ccReady===true){\n'+body+b'\n}\n'
    return _wcVerifyEngineMember(guarded,HTML,START_HTML,_IV_ENGINE_PATHS,_IV_ENGINE_ASSETS,_IV_ENGINE_MEMBERS,_CCSV_PREFIX)

def _release_http():
    global _RELEASE_READY,_RELEASE_CHECKED_AT
    import http.client
    class _ProbeHandler(Handler):
        def log_message(self,*args):pass
    probe=LobbyServer(('127.0.0.1',0),_ProbeHandler)
    thread=threading.Thread(target=probe.serve_forever,daemon=True)
    thread.start()
    def request(path,method='GET',headers=None,body=None,family=False):
        if not family:path=_CCSV_PREFIX+path
        h=dict(headers or {})
        password=os.environ.get('LOBBY_PASSWORD','')
        if password: h['Authorization']='Basic '+base64.b64encode(('release:'+password).encode()).decode()
        conn=http.client.HTTPConnection('127.0.0.1',probe.server_port,timeout=5)
        try:
            conn.request(method,path,body=body,headers=h)
            response=conn.getresponse()
            return response.status,dict((k.lower(),v) for k,v in response.getheaders()),response.read()
        finally:conn.close()
    def join_benchmark():
        # This is the private startup probe, before the public listener exists.
        # Exercise the real join endpoint, verify idempotent retry, then leave.
        timings=[]
        for _ in range(3):
            token=None
            qa_name='qa_'+secrets.token_hex(5)
            qa_token=None
            try:
                status,qa=coast_accounts.process('register',{'name':qa_name,'password':'QA_test!123'},'qa:'+qa_name)
                if status!=200:return False
                qa_token=qa['account_token']
                payload=json.dumps({'name':qa_name,'account_token':qa_token,'joinNonce':secrets.token_hex(16)}).encode()
                t=time.perf_counter()
                st,h,b=request('/api/iv/accelerator/join',method='POST',headers={'Content-Type':'application/json'},body=payload)
                timings.append(round((time.perf_counter()-t)*1000,2))
                data=json.loads(b)
                token=data.get('token')
                if st!=200 or not token or not 1<=data.get('slot',0)<=MAX_PLAYERS:return False
                st2,h2,b2=request('/api/join',method='POST',headers={'Content-Type':'application/json'},body=payload)
                if st2!=200 or json.loads(b2).get('token')!=token:return False
            finally:
                if token:
                    st,h,b=request('/api/leave',method='POST',headers={'Content-Type':'application/json'},body=json.dumps({'token':token}).encode())
                    if st!=200:raise RuntimeError('QA session cleanup failed')
                if qa_token:
                    with coast_accounts.LOCK,coast_accounts.db() as c:
                        coast_accounts.SESSIONS.pop(qa_token,None)
                        c.execute('DELETE FROM users WHERE name=?',(qa_name,))
        _ONLINE_JOIN_BENCHMARK.update({'samplesMs':timings,'maxMs':max(timings),'targetMs':2000,'scope':'loopback HTTP join only; no rendering or internet'})
        print('Caventra IV join benchmark: '+json.dumps(_ONLINE_JOIN_BENCHMARK),flush=True)
        return True
    def family_isolated():
        for path in ('/','/?world=newcity&dot=1','/peaceful?world=miami'):
            st,h,b=request(path,family=True)
            if st!=302 or h.get('location')!='/peaceful':return False
        st,h,b=request('/peaceful',family=True)
        if st!=200 or b!=_FAMILY_START_HTML or h.get('x-wurst-peaceful')!='1':return False
        if b'connect-src' not in h.get('content-security-policy','').encode():return False
        st,h,b=request('/peaceful?legacy=1',family=True)
        if st!=200 or b!=_FAMILY_FULL_HTML:return False
        if _cc49re.search(rb'Crown City|CC :SV|CROWN CITY|/ccsv(?:/|\x27|\x22)|/assets/crown-menu-v1/',b):return False
        for path in ['/online','/launch','/dot','/dot-map','/developer','/api/iv/live','/api/iv/accelerator','/iv-live/main-'+_IV_REV+'.mjs','/assets/crown-menu-v1/background.jpeg','/assets/wc-refprop-pistol-v1.bin']+list(_IV_ENGINE_PATHS):
            if request(path,family=True)[0]!=404:return False
        st,h,b=request('/assets/wc-newcar-credits.txt',family=True)
        if st!=200 or b'Crown City' in b or b'CC BY 4.0' not in b or h.get('x-wurst-peaceful')!='1':return False
        st,h,b=request('/assets/wc-newcar-credits.txt')
        if st!=200 or b'CC BY 4.0' not in b:return False
        for path in ('/api/join','/api/state','/api/motion','/api/seat','/api/admin-cheat','/api/dot/join'):
            if request(path,method='POST',headers={'Content-Type':'application/json'},body=b'{}',family=True)[0]!=403:return False
        for path,data in _FAMILY_ENGINE_ASSETS.items():
            st,h,b=request(path,family=True)
            if st!=200 or b!=data[0] or h.get('x-wurst-peaceful')!='1':return False
            if request(path)[0]!=404:return False
        return True
    def health():
        status,h,b=request('/health')
        d=json.loads(b)
        return status==200 and d.get('ok') is True and d.get('maxPlayers')==MAX_PLAYERS
    def shell():
        status,h,b=request('/')
        return status==200 and 'text/html' in h.get('content-type','') and b==START_HTML
    def cache():
        status,h,b=request('/',headers={'Accept-Encoding':'gzip'})
        if status!=200 or h.get('content-encoding')!='gzip' or gzip.decompress(b)!=START_HTML:return False
        return request('/',headers={'Accept-Encoding':'gzip','If-None-Match':h.get('etag','')})[0]==304
    def live():
        status,h,b=request('/api/iv/live')
        if status!=200:return False
        info=json.loads(b)
        if info!=dict(_WC_LIVE_UPDATE_INFO,cacheAllowed=not bool(os.environ.get('LOBBY_PASSWORD',''))):return False
        for mode,expected in (('main',_IV_MAIN_MODULE),('peace',_IV_PEACE_MODULE)):
            st,hd,body=request('/iv-live/'+mode+'-'+_IV_REV+'.mjs')
            if st!=200 or 'javascript' not in hd.get('content-type','') or body!=expected:return False
        return True
    def app():
        status,h,b=request('/app.webmanifest')
        if status!=200 or json.loads(b)!=CAVENTRA_APP_MANIFEST:return False
        st,hd,body=request('/app-sw.js')
        return st==200 and 'javascript' in hd.get('content-type','') and body==_CAVENTRA_APP_SW
    try:
        _release_check('HTTP-Server','Health-Endpunkt meldet einen funktionsfähigen Server.',health)
        _release_check('Developer Center','Nicht autorisierte Abrufe privater Ideen werden abgelehnt.',
            lambda: request('/api/iv/ideas/review')[0]==403)
        if os.environ.get('CAVENTRA_DEVELOPER_ONLY')!='1':
            _release_check('Spielstart über HTTP','Startseite liefert den vollständigen Spielcode.',shell)
            _release_check('HTTP-Cache','Komprimierte Startseite und 304-Antwort funktionieren.',cache)
            _release_check('Schnellstart-Menü','Kleine Startseite und alle ausgelagerten Engine-Dateien sind erreichbar.',
                lambda: len(START_HTML)<len(HTML)//2 and b'ccQuickMenu' in START_HTML and all(request(p)[0]==200 and request(p)[2]==_IV_ENGINE_ASSETS[p][0] for p in _IV_ENGINE_PATHS))
            _release_check('Live-Update über HTTP','Revisions-Endpunkt und beide Live-Module liefern die erwarteten Inhalte.',live)
            _release_check('App über HTTP','Manifest und Service Worker sind erreichbar.',app)
            _release_check('Ungültige Multiplayer-Anfrage','Fehlerhafte JSON-Anfragen werden ohne Beitritt abgelehnt.',
                lambda: request('/api/join',method='POST',headers={'Content-Type':'application/json'},body=b'{')[0]==400)
            _release_check('Test Lab','Diagnoseseite ist über HTTP erreichbar.',
                lambda: request('/testlab')[0]==200)
            _release_check('Release-Dashboard','Diese Seite und ihr JSON-Bericht sind erreichbar.',
                lambda: request('/release')[0]==200 and request('/api/iv/release')[0]==200)
            _release_check('Fast Launch','Startzentrale und aktuelle Cache-Revision sind erreichbar.',
                lambda: request('/launch')[0]==200 and json.loads(request('/api/iv/launch')[2]).get('shellEtags')==[START_ETAG,START_GZIP_ETAG])
            _release_check('Online Express','Online-Startseite und beide Schnellbeitritt-Skripte sind vorhanden.',
                lambda: family_isolated() and request('/online')[0]==200 and _release_online_script(_FAST_ONLINE_EARLY) and _release_online_script(_FAST_ONLINE_LATE,postboot=True))
            _release_check('Normaler Online-Beitritt','Zeitmessung und integrierter Schnellbeitritt sind im normalen Spiel vorhanden.',lambda: _release_online_script(_NATIVE_ONLINE_TIMING,postboot=True) and b'window.ccNativeOnlineStart=performance.now()' in HTML)
            _release_check('Multiplayer-Beitritt','Drei echte lokale Beitritte, Wiederholungen und Abmeldungen funktionieren.',join_benchmark)
            _release_check('Online Accelerator','Automatische Startverbindung und früher Namensdialog sind vorhanden.',lambda: request('/api/iv/accelerator')[0]==200 and b'ccQuickJoin' in START_HTML and b'ccPrepareOnline' in START_HTML)
            def background_preflight():
                before=len(PLAYERS)
                status,h,b=request('/api/iv/accelerator')
                d=json.loads(b)
                return status==200 and d.get('phase')=='prepared' and d.get('revision')==_IV_REV and len(PLAYERS)==before and b'ccOnlineBackground' in START_HTML
            _release_check('Hintergrund-Multiplayer','Lobby-Vorbereitung beim Seitenaufruf ohne Belegung eines Spielerplatzes.',background_preflight)
            _release_check('Online-Serverbudget','Maximale lokale HTTP-Beitrittszeit liegt unter 2000 ms; keine Aussage über das Gerät.',lambda: _ONLINE_JOIN_BENCHMARK.get('maxMs',2001)<2000,critical=False)
        _RELEASE_READY=True
        _RELEASE_CHECKED_AT=int(time.time())
        print('Caventra Release Guard: passed '+str(len(_RELEASE_CHECKS))+' checks (including optional warnings)',flush=True)
    finally:
        probe.shutdown()
        probe.server_close()
        thread.join(timeout=2)
        with _IDEA_AUTH_LOCK:
            _IDEA_AUTH_FAILURES.pop('127.0.0.1',None)

_release_static()

if __name__=='__main__':
    _release_http()
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);LobbyServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
