"""Keep pedestrian contact solid, bounded and stable in both world modes."""
from pathlib import Path

def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('pedestrian contact anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 anchor=b'function wcCanImpact(p){'
 one(anchor,Path(__file__).with_suffix('.js').read_bytes()+b'\n'+anchor)
 one(b'c.v=Math.sign(c.v)*Math.max(0,speed-4/3.6);',b'c.v=0;')
 one(b'const r=p.wcRagdoll;if(!r)return false;wcRagdollStep(r,dt,clear);',b'const r=p.wcRagdoll;if(!r)return false;if(r.wcSettled)return true;wcRagdollStep(r,dt,clear);')
 one(b'if(r.age>1.3&&(r.settle>.35||r.age>5)){p.wcRagdoll=null;',b'if(r.age>1.3&&(r.settle>.35||r.age>5)){if(p!==player){r.wcSettled=true;r.car=null;for(const n of r.nodes)n.vx=n.vy=n.vz=0;return true;}p.wcRagdoll=null;')
 one(b'function wcCoast(c,dt,clear){',b'function wcCoast(c,dt,clear,actors=[],hull=null){')
 one(b'if(clear(c,x,z,a)){c.x=x;c.z=z;c.a=a;}else c.v*=.35;',b'if(clear(c,x,z,a)&&!wcPedContact(c,{x,z,a},actors,c,hull)){c.x=x;c.z=z;c.a=a;}else c.v*=.35;')
 one(b'wcCoast(c,dt,(c,x,z,a)=>clearCar(c,x,z,a));',b'wcCoast(c,dt,(c,x,z,a)=>clearCar(c,x,z,a),[...people,...guards]);')
 one(b'if(wcCoast(c,dt,geoCarClear))continue;',b'if(wcCoast(c,dt,geoCarClear,ped,newCity?wcGeoPlayerHull:null))continue;')
 one(b'function tickNPC(){const f=ivLiveFns?.tickNPC;',b'function tickNPC(){if(arguments[0]?.wcRagdoll)return wcTickRagdoll(arguments[0],arguments[1],clearWalk);const f=ivLiveFns?.tickNPC;')
 one(b'for(const p of [...people,...guards])if(wcCanImpact(p)&&boxHit(p.x,p.z,.4,{...car,x,z,a}))contactNPC(p,car,{...car,x,z,a});',b'if(wcPedContact(car,{x,z,a},[...people,...guards]))break;')
 one(b'for(const q of wcGeoPedestrians)if(wcCanImpact(q)&&boxHit(q.x,q.z,.4,{...car,x,z,a}))wcVehicleImpact(q,car,{...car,x,z,a});',b'if(wcPedContact(car,{x,z,a},wcGeoPedestrians,car,wcGeoSourceCollisionActive(car)?wcGeoPlayerHull:null))break;')
 one(b'for(const p of [...people,...guards])if(wcCanImpact(p)&&D(p,c)<3&&boxHit(p.x,p.z,.35,c))wcVehicleImpact(p,c,c);',b'')
 one(b'if(urbanSafeSpeed(c,crossSpeed)<.5||!clearCar(c,x,z,h,true)){',b'if(urbanSafeSpeed(c,crossSpeed)<.5||!clearCar(c,x,z,h,true)||wcPedContact(c,{x,z,a:h,v:crossSpeed},[...people,...guards])){')
 one(b'if(!cars.some(o=>o!==c&&D(o,q)<4.8)&&clearCar(c,q.x,q.z,q.a,true)){',b'if(!cars.some(o=>o!==c&&D(o,q)<4.8)&&clearCar(c,q.x,q.z,q.a,true)&&!wcPedContact(c,q,[...people,...guards])){')
 one(b'if(newCity){wcNaturalStep(c,dt,wcNaturalRoadGraph,wcNaturalRoadGrid);for(const q of ped)if(wcCanImpact(q)&&boxHit(q.x,q.z,.35,c))wcVehicleImpact(q,c,c);continue;}',b'if(newCity){wcNaturalStep(c,dt,wcNaturalRoadGraph,wcNaturalRoadGrid);continue;}')
 one(b'if(!geoCarClear(c,c.x,c.z,c.a)||near.some(o=>wcNaturalContactWorsens(c,o,prev))){',b'if(!geoCarClear(c,c.x,c.z,c.a)||near.some(o=>wcNaturalContactWorsens(c,o,prev))||wcPedContact(c,c,typeof wcGeoPedestrians!==\'undefined\'?wcGeoPedestrians:[],prev,typeof wcGeoPlayerHull===\'function\'?wcGeoPlayerHull:null)){')
 one(b'for(const q of ped)if(wcCanImpact(q)&&boxHit(q.x,q.z,.35,c))wcVehicleImpact(q,c,c);',b'if(wcPedContact(c,c,ped,prev)){Object.assign(c,{x:prev.x,z:prev.z,a:prev.a,wcS:prev.s,wcRoute:prev.route,wcDir:prev.dir,wcJoin:prev.join,v:0});continue;}')
 # Keep visible settled NPCs inside the existing total cap without consuming a
 # route's walking slot or holding all other virtual residents on that circuit.
 one(b'if(live.length>=cap)break;const r=q.wcCityLoop,n=counts.get(r)||0;',b'if(live.length>=cap)break;if(q.wcRagdoll){selected.add(q);live.push(q);continue;}const r=q.wcCityLoop,n=counts.get(r)||0;')
 one(b'if(live.some(o=>o.wcCityLoop===r&&Math.hypot(o.x-q.x,o.z-q.z)<1.02))continue;',b'if(live.some(o=>!o.wcRagdoll&&o.wcCityLoop===r&&Math.hypot(o.x-q.x,o.z-q.z)<1.02))continue;')
 one(b'o!==q&&o.wcCityLive&&Math.hypot(o.x-next.x,o.z-next.z)<.94',b'o!==q&&o.wcCityLive&&!o.wcRagdoll&&Math.hypot(o.x-next.x,o.z-next.z)<.94')
 # Render progress through existing matched modern actor rig. Preserve the same
 # nearby full model selection while falling and while resting.
 one(b'const m=p===player?modelAt(selection):wcNPCModel(p);\n if(!m)return;\n const h=p.wcRagdoll.nodes[0],head=p.wcRagdoll.nodes[2];',b'const m=p===player?modelAt(selection):wcNPCModel(p,wcHumanNearby(p));\n if(!m)return;\n const h=p.wcRagdoll.nodes[0],head=p.wcRagdoll.nodes[2];')
 one(b'const a=Math.atan2(head.x-h.x,head.z-h.z);\n try{WCHumanV3.render(m,p,{time:performance.now()/1000,dead:true,fall:1},[h.x,Math.max(0,h.y-.14),h.z,a,[1,1,1],0,0]);}',b'const phase=Math.max(.001,Math.min(1,p.wcRagdoll.age/.64)),target=Math.atan2(head.x-h.x,head.z-h.z),base=p.a||0,a=base+Math.atan2(Math.sin(target-base),Math.cos(target-base))*phase;\n try{WCHumanV3.render(m,p,{time:performance.now()/1000,dead:true,fall:phase},[h.x,Math.max(0,h.y-.94),h.z,a,[1,1,1],0,0]);}')
 return source


def apply_live(source):
 """Repair the independent hot-loaded classic physics copy as well."""
 old=b'for(const p of [...people,...guards])if(wcCanImpact(p)&&boxHit(p.x,p.z,.4,{...car,x,z,a}))contactNPC(p,car,{...car,x,z,a});'
 if source.count(old)!=1:raise RuntimeError('live pedestrian contact anchor '+str(source.count(old)))
 return source.replace(old,b'if(wcPedContact(car,{x,z,a},[...people,...guards]))break;',1)
