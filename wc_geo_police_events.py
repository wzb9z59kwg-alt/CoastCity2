"""Main-only fictional event vehicle lifecycle; ordinary police-free mode unchanged."""
from pathlib import Path

def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('geo police event anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 anchor=b'function wcGeoTick(dt,p){'
 one(anchor,Path(__file__).with_suffix('.js').read_bytes()+b'\n'+anchor)
 one(b"cars=cars.filter(c=>!c.geoTraffic||c===car||c.mode==='player'||active.has(c));wcGeoPedestrians=ped;",b"cars=cars.filter(c=>!c.geoTraffic||c===car||c.mode==='player'||active.has(c)||wcPoliceVehicles.has(c));wcGeoPedestrians=ped;")
 one(b'function wcNaturalRank(opts,c,q){',b'function wcNaturalRank(opts,c,q){const callout=wcPoliceRank(opts,c);if(callout)return callout;')
 one(b"if(!geoCarClear(c,c.x,c.z,c.a)||near.some(o=>wcNaturalContactWorsens(c,o,prev))||wcPedContact(c,c,typeof wcGeoPedestrians!==\'undefined\'?wcGeoPedestrians:[],prev,typeof wcGeoPlayerHull===\'function\'?wcGeoPlayerHull:null)){",b"if(!geoCarClear(c,c.x,c.z,c.a)||near.some(o=>wcNaturalContactWorsens(c,o,prev))||wcPedContact(c,c,typeof wcGeoPedestrians!==\'undefined\'?wcGeoPedestrians:[],prev,typeof wcGeoPlayerHull===\'function\'?wcGeoPlayerHull:null)){if(c.wcPoliceVehicle){const contact=wcPoliceShapeContact(c,prev,near);if(contact){c.wcPoliceContactV=c.v;wcPoliceBumpPair(c,contact);}}")
 one(b'\n}\nfunction drawGeoLife(t,p,now){',b'\n wcPoliceTick(dt,p,newCity,wcNaturalGroups,wcNaturalRoadGraph,ped);\n}\nfunction drawGeoLife(t,p,now){')
 one(b'physics=function(dt){if(!activated||roomAt)return oldPhysics(dt);clock+=dt;',b'physics=function(dt){if(!activated||roomAt){wcPoliceClear();return oldPhysics(dt);}clock+=dt;')
 one(b'damageCar(car,impact,other);damageCar(other,impact,car);car.v=0;break;',b'damageCar(car,impact,other);damageCar(other,impact,car);wcPoliceBumped(other);car.v=0;break;')
 one(b'function wcTrafficRoster(c,key){let roster=wcTrafficOccupantsCache.get(c);',b'function wcTrafficRoster(c,key){let roster=wcTrafficOccupantsCache.get(c);if(c.wcPoliceVehicle){if(!roster){roster=[{i:0,driver:true,wcPoliceIndex:c.wcPoliceIndex,wcV2Seed:c.wcPoliceIndex+203000,civilian:true}];wcTrafficOccupantsCache.set(c,roster);}return roster;}')
 one(b"if(c.wcDriverOut||(c.mode!=='traffic'&&!c.wcCabinApproachOccupied)||c===car||!window.wcV3DrawCabinOccupant)return false;",b"if(c.wcDriverOut||(c.mode!=='traffic'&&!c.wcPoliceVehicle&&!c.wcCabinApproachOccupied)||c===car||!window.wcV3DrawCabinOccupant)return false;")
 return source
