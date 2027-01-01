"""Install New City local driver's reachable-door placement, preserving other modes."""
from pathlib import Path

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo vehicle access anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    anchor=b'function geoFindCar(){return cars.filter('
    module=Path(__file__).with_name('wc_geo_vehicle_access.js').read_bytes()+b'\n'
    one(anchor,module+b'function geoFindCar(){if(wcNewCity)return WCGeoVehicleAccess.find(player,wcGeoVehicleAccessEnv());return cars.filter(')
    old=b"let found=false;for(const side of [-1,1]){const x=car.x+Math.cos(car.a)*2.1*side,z=car.z-Math.sin(car.a)*2.1*side;if(geoDry(x,z)){player.x=x;player.z=z;found=true;break;}}"
    new=b"let found=false;if(wcNewCity){const exitAt=WCGeoVehicleAccess.exit(car,wcGeoVehicleAccessEnv());if(exitAt){player.x=exitAt.x;player.z=exitAt.z;found=true;}}else for(const side of [-1,1]){const x=car.x+Math.cos(car.a)*2.1*side,z=car.z-Math.sin(car.a)*2.1*side;if(geoDry(x,z)){player.x=x;player.z=z;found=true;break;}}"
    one(old,new)
    return source
