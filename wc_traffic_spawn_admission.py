"""Traffic streaming admission uses the actual moving actor and rendered camera."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Traffic admission anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'function trafficSpawn(center,minDist,maxDist,reuse=null){',b'''// Shared live spawn gate. Existing initial scene population remains intact.
let wcTrafficView=null;
function wcTrafficSpawnCapture(c,w,h){
 if(scene!=='play'||!c?.e||!c?.t){wcTrafficView=null;return;}
 const dx=c.t[0]-c.e[0],dz=c.t[2]-c.e[2],d=Math.hypot(dx,dz);
 if(d<1e-5){wcTrafficView=null;return;}
 const half=Math.min(1.48,Math.atan(Math.tan((c.fov||57)*Math.PI/360)*Math.max(.5,w/Math.max(1,h)))+.12);
 wcTrafficView={x:c.e[0],z:c.e[2],fx:dx/d,fz:dz/d,half,geo:!!window.wcV3GeoActive?.(),region:regionIndex,heading:car?(car.a||0)+gameLookYaw:yaw};
}
function wcTrafficSpawnCone(x,z,view,r){
 const dx=x-view.x,dz=z-view.z,d=Math.hypot(dx,dz);
 if(d<r)return true;
 const front=dx*view.fx+dz*view.fz,side=Math.abs(dx*view.fz-dz*view.fx);
 return front>=-r&&side<=Math.max(0,front)*Math.tan(view.half)+r;
}
function wcTrafficSpawnAllowed(c,center,initial=false,starter=false){
 if(!center||!Number.isFinite(c.x+c.z+center.x+center.z))return false;
 const r=Math.hypot(c.w||2.1,c.d||4.3)*.5+1,d=D(c,center);
 if(initial)return d>=3.2;
 const safe=(starter?17:32)+r+Math.min(34,Math.abs(center.v||0)*1.35);
 if(d<safe)return false;
 if(d>180+r+4)return true; // outside existing vehicle render distance
 const view=wcTrafficView;
 if(!view||view.geo!==!!window.wcV3GeoActive?.()||view.region!==regionIndex)return false;
 if(wcTrafficSpawnCone(c.x,c.z,view,r))return false;
 const heading=car?(car.a||0)+gameLookYaw:yaw;
 if(Math.abs(Math.atan2(Math.sin(heading-view.heading),Math.cos(heading-view.heading)))>.16&&wcTrafficSpawnCone(c.x,c.z,{x:center.x,z:center.z,fx:Math.sin(heading),fz:Math.cos(heading),half:view.half},r))return false;
 return true;
}
function trafficSpawn(center,minDist,maxDist,reuse=null,initial=false){
 if(reuse&&cars.includes(reuse)&&D(reuse,center)<190)return false;''')
    one(b'let c=reuse||makeCar(q.x,q.z,q.a);if(!clearCar(c,q.x,q.z,q.a)||cars.some(o=>o!==c&&D(o,q)<8))continue;',b'let c=reuse||makeCar(q.x,q.z,q.a);if(!wcTrafficSpawnAllowed({...c,x:q.x,z:q.z},center,initial)||!clearCar(c,q.x,q.z,q.a)||cars.some(o=>o!==c&&D(o,q)<8))continue;')
    one(b'function cc40ParkSpawn(center,minDist,maxDist){',b'function cc40ParkSpawn(center,minDist,maxDist,initial=false){')
    one(b'const c=makeCar(q.x,q.z,q.a);if(!clearCar(c,q.x,q.z,q.a)||cars.some(o=>D(o,q)<7)||people.some(o=>D(o,q)<2.5))continue;',b'const c=makeCar(q.x,q.z,q.a);if(!wcTrafficSpawnAllowed(c,center,initial)||!clearCar(c,q.x,q.z,q.a)||cars.some(o=>D(o,q)<7)||people.some(o=>D(o,q)<2.5))continue;')
    one(b'for(let i=0;i<30;i++)trafficSpawn(center,14,140);',b'for(let i=0;i<30;i++)trafficSpawn(center,14,140,null,true);')
    one(b'for(let i=0;i<TRAFFIC_MAX-TRAFFIC_NEAR;i++)trafficSpawn(center,120,2400);',b'for(let i=0;i<TRAFFIC_MAX-TRAFFIC_NEAR;i++)trafficSpawn(center,120,2400,null,true);')
    one(b'for(let i=0;i<CC40_PARK_MAX;i++)cc40ParkSpawn(center,i<9?12:110,i<9?150:2300);',b'for(let i=0;i<CC40_PARK_MAX;i++)cc40ParkSpawn(center,i<9?12:110,i<9?150:2300,true);')
    one(b'let c=wcClassicWallCamera(camera()),outside=sleepExterior(),inside=',b'let c=wcClassicWallCamera(camera());wcTrafficSpawnCapture(c,w,h);let outside=sleepExterior(),inside=')
    # Full edition uses the shoulder wall camera; Peaceful has the same source
    # camera wall sweep but no shoulder composition.
    if b'if(composedView===baseView)wcGeoShoulderWallCam.reset();wcOriginalEye=c.e;' in source:
        one(b'if(composedView===baseView)wcGeoShoulderWallCam.reset();wcOriginalEye=c.e;',b'if(composedView===baseView)wcGeoShoulderWallCam.reset();wcTrafficSpawnCapture(c,w,h);wcOriginalEye=c.e;')
    else:
        one(b'const c=camera();wcOriginalEye=c.e;',b'const c=camera();wcTrafficSpawnCapture(c,w,h);wcOriginalEye=c.e;')
    one(b'const px=player?.x||0,pz=player?.z||0,tx=Math.floor(px/180),ty=Math.floor(pz/180),target=wcAuthorTileKeys(tx,ty);',b'const focus=car||player,px=focus?.x||0,pz=focus?.z||0,tx=Math.floor(px/180),ty=Math.floor(pz/180),target=wcAuthorTileKeys(tx,ty);')
    one(b'const live=new Set(cars),tx=Math.floor(player.x/180),ty=Math.floor(player.z/180),zone=tx+\'|\'+ty;',b"const focus=car||player,live=new Set(cars),tx=Math.floor(focus.x/180),ty=Math.floor(focus.z/180),zone=tx+'|'+ty;")
    a=source.index(b'function wcAuthorProgressTraffic(t,v){');b=source.index(b'function lifeFor(t){',a);part=source[a:b]
    part=part.replace(b'D(c,player)<=300',b'D(c,focus)<=300').replace(b'q.a[0]-player.x,q.a[1]-player.z',b'q.a[0]-focus.x,q.a[1]-focus.z').replace(b'q.b[0]-player.x,q.b[1]-player.z',b'q.b[0]-focus.x,q.b[1]-focus.z')
    old=b'  const key=region.find(k=>!prepared.has(k)&&wcAuthorFamilyReady(k)&&wcAuthorLoadPlan.includes(k));if(!key)return;\n  prepared.add(key);';new=b'''  const retry=v.wcAuthorSpawnRetry||(v.wcAuthorSpawnRetry=new Map());
  if(v.wcAuthorSpawnClock!=null&&clock+.01<v.wcAuthorSpawnClock)retry.clear();v.wcAuthorSpawnClock=clock;
  const key=region.find(k=>!prepared.has(k)&&wcAuthorFamilyReady(k)&&wcAuthorLoadPlan.includes(k)&&(retry.get(k)||0)<=clock);if(!key)return;
  retry.set(key,clock+1.0);'''
    assert part.count(old)==1;part=part.replace(old,new)
    old=b'let added=0;\n  for(let i=0;i<Math.min(n,100)&&added<target&&v.traffic.length<78;i++)';new=b'''let added=v.traffic.filter(c=>c.wcSourceModel===key&&c.wcAirportSourceId==null&&c.wcHarborSourceId==null).length;
  if(added>=target||v.traffic.length>=78){prepared.add(key);return;}
  for(let i=0;i<Math.min(n,100)&&added<target&&v.traffic.length<78;i++)'''
    assert part.count(old)==1;part=part.replace(old,new)
    old=b'if(wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||v.traffic.some(o=>D(o,c)<5.5)||D(c,player)<3.5)continue;';new=b'if(!wcTrafficSpawnAllowed(c,focus)||wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||!wcGeoSpawnBodyClear(c)||v.traffic.some(o=>D(o,c)<5.5))continue;'
    assert part.count(old)==1;part=part.replace(old,new)
    end=part.rfind(b'}');assert end>=0 and not part[end+1:].strip();part=part[:end]+b'  if(added>=target||v.traffic.length>=78)prepared.add(key);\n'+part[end:]
    source=source[:a]+part+source[b:]
    one(b'function wcAuthorParkStarter(tile,p){',b'''function wcGeoSpawnBodyClear(c){
 const poly=wcGeoPlayerHull(c,c.x,c.z,c.a),box=wcGeoHullBox(poly);
 if(!poly.every(([x,z])=>within(x,z)&&!!need(x,z))||wcGeoPlayerCarContacts(c,c.x,c.z,c.a).size)return false;
 for(const o of cars){if(o===c||!wcVehicleCollisionPresent(o)||Math.abs(o.x-c.x)>6||Math.abs(o.z-c.z)>6)continue;const q=wcGeoPlayerHull(o,o.x,o.z,o.a);if(wcGeoBoxOverlap(box,wcGeoHullBox(q))&&wcGeoOverlapArea(q,poly)>1e-6)return false;}
 return true;
}
let wcAuthorStarterRetry=0;
function wcAuthorParkStarter(tile,p,initial=false){''')
    one(b'if(d<3.2||d>25||wetAt(x,z)||!geoCarClear(c,x,z,heading))continue;',b'if(d<3.2||d>25||!wcTrafficSpawnAllowed(c,p,initial,true)||wetAt(x,z)||!geoCarClear(c,x,z,heading)||!wcGeoSpawnBodyClear(c))continue;')
    one(b'wcAuthorStarterPending=!wcAuthorParkStarter(tile,player);',b'wcAuthorStarterRetry=0;wcAuthorStarterPending=!wcAuthorParkStarter(tile,player,true);')
    one(b"if(wcAuthorStarterPending&&!car&&wcAuthorNearReady('fastback')){const tile=need(p.x,p.z);if(tile){wcAuthorStarterPending=false;if(wcAuthorParkStarter(tile,p))notice('Erstes Fahrzeug bereit \xc2\xb7 EIN');}}",b"if(wcAuthorStarterPending&&!car&&clock>=wcAuthorStarterRetry&&wcAuthorNearReady('fastback')){wcAuthorStarterRetry=clock+1;const tile=need(p.x,p.z);if(tile&&wcAuthorParkStarter(tile,p)){wcAuthorStarterPending=false;notice('Erstes Fahrzeug bereit \xc2\xb7 EIN');}}")
    one(b'trafficRange=newCity?(quality>=3?240:quality===2?195:150):240,',b'trafficRange=newCity?(quality>=3?240:195):240,')
    one(b'const active=new Set(),routes=[],ped=[],wcNaturalGroups=[],newCity=',b'let admitted=0;const active=new Set(),routes=[],ped=[],wcNaturalGroups=[],newCity=')
    one(b'active.add(c);if(!cars.includes(c)&&!cars.some(o=>D(o,c)<5))cars.push(c);',b'''if(cars.includes(c)){active.add(c);continue;}
 if(admitted>=6||!wcTrafficSpawnAllowed(c,p)||!wcGeoSpawnBodyClear(c)||cars.some(o=>D(o,c)<5))continue;
 cars.push(c);active.add(c);admitted++;''')
    if b'function wcPoliceSpawn(p,groups,ped){' in source:
        one(b"if(cars.some(o=>D(o,v)<Math.max(5.5,(o.d+v.d)*.5+1))||ped.some(q=>q.hp>0&&D(q,v)<3.5))continue;",b"if(!wcTrafficSpawnAllowed(v,p)||!wcGeoSpawnBodyClear(v)||cars.some(o=>D(o,v)<Math.max(5.5,(o.d+v.d)*.5+1))||ped.some(q=>q.hp>0&&D(q,v)<3.5))continue;")
    return source
