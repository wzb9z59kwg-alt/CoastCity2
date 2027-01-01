"""Install actual New City car interaction, reachable approach and native touch control."""
from pathlib import Path

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Geo vehicle access anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    anchor=b'function geoFindCar(){return cars.filter('
    module=Path(__file__).with_name('wc_geo_vehicle_access.js').read_bytes()+b'\n'
    one(anchor,module+b'function geoFindCar(){if(wcNewCity)return wcGeoEntryChoice();return cars.filter(')
    old=b"let found=false;for(const side of [-1,1]){const x=car.x+Math.cos(car.a)*2.1*side,z=car.z-Math.sin(car.a)*2.1*side;if(geoDry(x,z)){player.x=x;player.z=z;found=true;break;}}"
    new=b"let found=false;if(wcNewCity){const exitAt=WCGeoVehicleAccess.exit(car,wcGeoVehicleAccessEnv());if(exitAt){player.x=exitAt.x;player.z=exitAt.z;found=true;}}else for(const side of [-1,1]){const x=car.x+Math.cos(car.a)*2.1*side,z=car.z-Math.sin(car.a)*2.1*side;if(geoDry(x,z)){player.x=x;player.z=z;found=true;break;}}"
    one(old,new)
    one(b"if(!active()||geoSeatBusy)return;if(geoRide){",b"if(!active()||geoSeatBusy)return;if(wcNewCity&&wcGeoEntry){wcGeoEntryCancel();return;}if(geoRide){")
    one(b"else{const place=geoNearby();if(place){enter(place.obj);return;}const driver=geoNearbyDriver();",b"else{if(wcNewCity){const c=WCGeoVehicleAccess.find(player,wcGeoVehicleAccessEnv()),peer=geoNearbyDriver();if(peer&&(!c||D(peer,player)<D(c,player))){geoBoard(peer);return;}if(c&&wcGeoEntryBegin(c))return;}const place=geoNearby();if(place){enter(place.obj);return;}const driver=geoNearbyDriver();")
    one(b"let near=geoFindCar();if(!near){notice('Gehe zu einem Auto oder Geb\xc3\xa4ude');return;}car=near;car.mode='player';yaw=car.a;",b"let near=geoFindCar();if(!near){notice('Gehe zu einem stehenden Auto oder Geb\xc3\xa4ude');return;}if(wcNewCity){if(!wcGeoEntryBegin(near))notice('Geh zur freien Autot\xc3\xbcr');return;}car=near;car.mode='player';yaw=car.a;")
    one(b"clock+=dt;wcGeoTick(dt,car||player);tickFX(dt);",b"clock+=dt;wcGeoTick(dt,car||player);tickFX(dt);if(wcNewCity&&wcGeoEntryTick(dt))return;")
    old=b"const near=!car&&!geoRide&&geoNearby(),driver=geoNearbyDriver();$g('act').textContent=car||geoRide?'AUS':near?'BETRETEN':'EIN';$g('prompt').textContent=geoRide?'MITFAHREN \xc2\xb7 PLATZ '+(geoRide.seatIndex+1)+'/4':driver?'Mitfahren \xc2\xb7 EIN':near?near.label+' \xc2\xb7 BETRETEN':!car&&geoFindCar()?'Auto \xc2\xb7 EIN':' ';"
    new=b"const candidate=wcNewCity&&!car&&!geoRide&&!wcGeoEntry&&geoFindCar(),driver=geoNearbyDriver(),boardDriver=wcNewCity&&driver&&(!candidate||D(driver,player)<D(candidate,player)),localCar=candidate&&!boardDriver?candidate:null,near=!car&&!geoRide&&!localCar&&!boardDriver&&geoNearby();$g('act').textContent=car||geoRide?'AUS':wcGeoEntry?'ABBRUCH':near?'BETRETEN':'EIN';$g('prompt').textContent=geoRide?'MITFAHREN \xc2\xb7 PLATZ '+(geoRide.seatIndex+1)+'/4':wcGeoEntry?'ZUR AUTOT\xc3\x9cR \xc2\xb7 ABBRUCH':localCar?'Auto \xc2\xb7 EIN':driver?'Mitfahren \xc2\xb7 EIN':near?near.label+' \xc2\xb7 BETRETEN':!car&&geoFindCar()?'Auto \xc2\xb7 EIN':' ';"
    one(old,new)
    old=b"$('act').addEventListener('pointerdown',e=>{input.fire=false;touch.delete(e.pointerId);e.stopPropagation()});$('act').onclick=e=>{if(e)e.stopPropagation();action()};"
    new=b"let wcActPointer=null,wcActTouchAt=-Infinity;$('act').addEventListener('pointerdown',e=>{input.fire=false;touch.delete(e.pointerId);e.stopPropagation();if(e.pointerType==='touch'||e.pointerType==='pen'){wcActPointer={id:e.pointerId,x:e.clientX,y:e.clientY};try{$('act').setPointerCapture(e.pointerId)}catch(_){}}});$('act').addEventListener('pointercancel',()=>{wcActPointer=null});$('act').addEventListener('pointerup',e=>{if(!wcActPointer||wcActPointer.id!==e.pointerId)return;const p=wcActPointer;wcActPointer=null;e.stopPropagation();if(Math.hypot(e.clientX-p.x,e.clientY-p.y)>18)return;e.preventDefault();wcActTouchAt=performance.now();action()});$('act').onclick=e=>{if(e)e.stopPropagation();if(e&&performance.now()-wcActTouchAt<500&&e.detail>0)return;action()};"
    one(old,new)
    return source
