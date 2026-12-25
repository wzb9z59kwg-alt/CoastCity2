"""Legacy island layout, boundary and region-transition patches."""


def apply_island_patches(HTML: bytes) -> bytes:
    """Preserve the original 8.3 patch order and strict anchor checks."""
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
    return HTML
