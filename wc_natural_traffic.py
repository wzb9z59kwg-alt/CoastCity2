"""Late opt-in Wurst City geographic traffic patch. Legacy classic traffic unchanged."""
from pathlib import Path

def apply(source):
    def rep(old,new,count=1):
        nonlocal source
        if source.count(old)!=count:raise RuntimeError('natural traffic anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,count)
    rep(b'const people=[],traffic=[],segments=[];let n=0;',b'const people=[],traffic=[],segments=[],routeSegments=[];let n=0;')
    rep(b'if(L<8)continue;const dir=Math.atan2(b[0]-a[0],b[1]-a[1]);segments.push({a,b,L,dir,w:r.w,bridge:!!r.bridge,airport:!!r.airport});',b'if(L<.25)continue;const dir=Math.atan2(b[0]-a[0],b[1]-a[1]),q={a,b,L,dir,w:r.w,bridge:!!r.bridge,airport:!!r.airport};routeSegments.push(q);if(L>=8)segments.push(q);')
    rep(b'const v={people,traffic,segments};',b'const v={people,traffic,segments,routeSegments};',2)
    rep(b'function wcGeoTick(dt,p){',Path(__file__).with_name('wc_natural_traffic.js').read_bytes()+b'\nfunction wcGeoTick(dt,p){')
    rep(b'const active=new Set(),routes=[],ped=[],newCity=',b'const active=new Set(),routes=[],ped=[],wcNaturalGroups=[],newCity=')
    rep(b'for(const seg of v.segments)routes.push(seg);',b'if(newCity)wcNaturalGroups.push(v.routeSegments||v.segments);else for(const seg of v.segments)routes.push(seg);')
    rep(b'for(const c of active){if(c===car)continue;',b'const wcNaturalRoadGraph=newCity?wcNaturalGraph(wcNaturalGroups):null,wcNaturalRoadGrid=newCity?wcNaturalGrid(cars):null;\n for(const c of active){if(c===car)continue;')
    rep(b"if(c.mode!=='traffic'||!cars.includes(c))continue;\n const lead=",b"if(c.mode!=='traffic'||!cars.includes(c))continue;\n if(newCity){wcNaturalStep(c,dt,wcNaturalRoadGraph,wcNaturalRoadGrid);for(const q of ped)if(wcCanImpact(q)&&boxHit(q.x,q.z,.35,c))wcVehicleImpact(q,c,c);continue;}\n const lead=")
    return source
