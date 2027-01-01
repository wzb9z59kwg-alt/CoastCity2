"""Keep New City traffic out of Classic graph simulation and prefer a close real door."""
def apply(source):
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        if source.count(a)!=1:raise RuntimeError('Geo door transition anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # Geo cars are deliberately route-based, with e=null. Old Classic
    # interior physics can continue after an exit changes roomAt in the
    # same callback. It must not simulate Classic graph traffic/pedestrians.
    one('const oldPhysics=physics,oldRender=render,oldDrawMap=drawMap,oldRelease=releaseTick,oldHud=hud;',
        'window.wcGeoRuntimeActive=()=>activated===true;\nconst oldPhysics=physics,oldRender=render,oldDrawMap=drawMap,oldRelease=releaseTick,oldHud=hud;')
    one('function traffic(dt){','function traffic(dt){if(window.wcGeoRuntimeActive?.())return;')
    one('if(!roomAt&&!race){traffic(dt);','if(!roomAt&&!race&&!window.wcGeoRuntimeActive?.()){traffic(dt);')
    # A player standing at an actual accessible building door should not
    # be diverted into a nearby parked vehicle. Retain the existing normal
    # car/touch/peer entry priority everywhere else.
    one('else{if(wcNewCity){const c=WCGeoVehicleAccess.find(player,wcGeoVehicleAccessEnv()),peer=geoNearbyDriver();',
        'else{const place=geoNearby();if(wcNewCity&&place&&D(place.door,player)<=2){enter(place.obj);return;}if(wcNewCity){const c=WCGeoVehicleAccess.find(player,wcGeoVehicleAccessEnv()),peer=geoNearbyDriver();')
    one('if(c&&wcGeoEntryBegin(c))return;}const place=geoNearby();if(place){enter(place.obj);return;}',
        'if(c&&wcGeoEntryBegin(c))return;}if(place){enter(place.obj);return;}')
    one('const candidate=wcNewCity&&!car&&!geoRide&&!wcGeoEntry&&geoFindCar(),driver=geoNearbyDriver(),boardDriver=wcNewCity&&driver&&(!candidate||D(driver,player)<D(candidate,player)),localCar=candidate&&!boardDriver?candidate:null,near=!car&&!geoRide&&!localCar&&!boardDriver&&geoNearby();',
        'const doorCandidate=!car&&!geoRide&&!wcGeoEntry&&geoNearby(),doorFirst=wcNewCity&&doorCandidate&&D(doorCandidate.door,player)<=2,candidate=wcNewCity&&!car&&!geoRide&&!wcGeoEntry&&!doorFirst&&geoFindCar(),driver=doorFirst?null:geoNearbyDriver(),boardDriver=wcNewCity&&driver&&(!candidate||D(driver,player)<D(candidate,player)),localCar=candidate&&!boardDriver?candidate:null,near=!car&&!geoRide&&!localCar&&!boardDriver&&doorCandidate;')
    return source
