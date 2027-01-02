"""Install the audited ground-contact response in both emitted game editions.
No change to the original damage calculations, wrecks, stunt or flight code.
"""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('ground contact anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 a=source.index(b'function cc84Crash(c,x,z,a){');b=source.index(b'\nfunction cc84AirStep',a)
 source=source[:a]+JS+b'''\nfunction cc84Crash(c,x,z,a){
 if(c.airborne||c.loop||race)return false;
 const test={x,z,a,w:c.w,d:c.d},wall=blocks.find(o=>(o.h??1)>.18&&cc101Blocks(c,test,o,true)),other=cars.find(o=>o!==c&&wcVehicleCollisionPresent(o)&&cc101Blocks(c,test,o,true));
 const contact=wall||other;if(!contact)return false;
 wcGroundContactMotion(c,x,z,a,wcGroundContactRectangle(contact),(X,Z,A)=>cc93Land(X,Z)&&clearCar(c,X,Z,A,false)&&!wcPedContact(c,{x:X,z:Z,a:A},[...people,...guards]));
 c.cc77Heading=a;return true;
}'''+source[b:]
 # Geo collision callbacks share the same loaded, dry, real source hull and
 # pedestrian motion authority as the existing step; never step through them.
 one(b'if(!wcGeoPlayerCarClear(car,x,z,a)){damageCar(car,Math.abs(car.v));car.v=0;break;}',b'''if(!wcGeoPlayerCarClear(car,x,z,a)){
 const contacts=wcGeoSourceCollisionActive(car)?wcGeoPlayerCarContacts(car,x,z,a,true):null;
 let obstacle=null,biggest=0;if(contacts)for(const [f,area] of contacts)if(area>biggest){biggest=area;obstacle=f;}
 const ring=obstacle?.rings?.[0],normal=wcGroundContactNormal(car.x,car.z,x-car.x,z-car.z,ring);
 if(obstacle)car.wcContactVfx={other:obstacle,zone:wcGroundContactZone(car,normal)};
 try{damageCar(car,Math.abs(car.v));}finally{delete car.wcContactVfx;}
 if(wcGroundContactMotion(car,x,z,a,ring,(X,Z,A)=>wcGeoPlayerCarLoaded(car,X,Z,A)&&wcGeoPlayerCarClear(car,X,Z,A)&&!geoFootprint(car,X,Z,A,geoWet)&&!wcGeoPlayerVehicleContact(car,X,Z,A)&&!wcPedContact(car,{x:X,z:Z,a:A},wcGeoPedestrians,car,wcGeoSourceCollisionActive(car)?wcGeoPlayerHull:null))&&geoFootprint(car,car.x,car.z,a,geoDry))geoLastSafe={x:car.x,z:car.z,a:car.a};
 break;}''')
 contact=b'damageCar(car,impact,other);damageCar(other,impact,car);'
 police=b'wcPoliceBumped(other);' if contact+b'wcPoliceBumped(other);car.v=0;break;' in source else b''
 one(contact+police+b'car.v=0;break;',contact+police+b'''
 const ring=wcGeoSourceCollisionActive(car)?wcGeoPlayerHull(other,other.x,other.z,other.a):wcGroundContactRectangle(other);
 if(wcGroundContactMotion(car,x,z,a,ring,(X,Z,A)=>wcGeoPlayerCarLoaded(car,X,Z,A)&&wcGeoPlayerCarClear(car,X,Z,A)&&!geoFootprint(car,X,Z,A,geoWet)&&!wcGeoPlayerVehicleContact(car,X,Z,A)&&!wcPedContact(car,{x:X,z:Z,a:A},wcGeoPedestrians,car,wcGeoSourceCollisionActive(car)?wcGeoPlayerHull:null))&&geoFootprint(car,car.x,car.z,a,geoDry))geoLastSafe={x:car.x,z:car.z,a:car.a};
 break;''')
 # The approved local New City has no source-authored vehicle stunt zone.
 # Do not place artificial ramps in public roads merely because the player
 # started nearby. Existing Classic authored ramps and nonlocal Miami stay.
 one(b'function geoInitRamps(){geoRamps=[];geoStunt=null;geoStuntHeight=0;const t=need(player.x,player.z);',b'function geoInitRamps(){geoRamps=[];geoStunt=null;geoStuntHeight=0;if(wcNewCity)return;const t=need(player.x,player.z);')
 # Expose only loaded, already-rendered genuine terrain through the same
 # tire decal surface certificate. The old height adapter remains unchanged.
 one(b'wcGeoRules={active:()=>activated,swimming:geoSwim,heightAt:(x,z)=>need(x,z)?heightAt(x,z):null};',b'wcGeoRules={active:()=>activated,swimming:geoSwim,heightAt:(x,z)=>need(x,z)?heightAt(x,z):null};wcGeoRules.surfaceAt=(x,z)=>wcLocalWorld?wcTireGeoSurface((u,v)=>need(u,v),wcLocalOnLand,wcLocalReserved,wcPointRing,x,z,true):null;wcGeoRules.airborne=()=>geoFlight||flightHeight+geoStuntHeight>.12;')
 return source
