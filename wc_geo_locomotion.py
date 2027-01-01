"""Use the existing V4 sprint action in New City; avoid unsupported Classic wall latches."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo locomotion anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # Geographic outdoor physics owns its own clock instead of running the
    # Classic core. Advance the existing action cooldown once on that path,
    # including its early-return states. Delegated Classic/indoor physics
    # already advances the same timer; leave that path untouched.
    one(b'clock+=dt;wcGeoTick(dt,car||player);tickFX(dt);',
        b'clock+=dt;shot=Math.max(0,shot-dt);wcGeoTick(dt,car||player);tickFX(dt);')
    one(b's=geoSwim(player)?2.8:5.7,px=player.x,pz=player.z;',
        b's=geoSwim(player)?2.8:wcNewCity&&wcPad.sprint?9:5.7,px=player.x,pz=player.z;')
    # Sprint raises the maximum step to 0.30 m at the normal fixed timestep.
    # Preserve geographic axis sliding but subdivide only New City sprint,
    # including diagonal motion, so a thin wall cannot be skipped by that step.
    one(b'let x=px+dx*dt*s,z=pz+dz*dt*s;if(geoClear(x,pz))player.x=x;if(geoClear(player.x,z))player.z=z;',
        b'const walkSteps=wcNewCity&&s>5.7?Math.max(1,Math.ceil(Math.hypot(dx,dz)*dt*s/.04)):1;for(let i=0;i<walkSteps;i++){const x=player.x+dx*dt*s/walkSteps,z=player.z+dz*dt*s/walkSteps;if(geoClear(x,player.z))player.x=x;if(geoClear(player.x,z))player.z=z;}')
    one(b'window.wcV3GeoActive=()=>activated&&!roomAt;',
        b'window.wcV3GeoActive=()=>activated&&!roomAt;window.wcGeoClimbUnavailable=()=>wcNewCity&&activated&&!roomAt;')
    one(b'if(b[5]&&!car&&!roomAt&&!race){if(!wcPad.wall&&!jump){let best=null;',
        b"""const wcNoGeoClimb=window.wcGeoClimbUnavailable?.()===true;
 if(wcNoGeoClimb&&edge(5)&&!car&&!roomAt&&!wcPad.geoClimbWarned){wcPad.geoClimbWarned=true;notice('Klettern in der neuen Stadt noch nicht verfuegbar');}
 if(!wcNoGeoClimb&&b[5]&&!car&&!roomAt&&!race){if(!wcPad.wall&&!jump){let best=null;""")
    return source
