"""Guard real New City exterior door interactions using reachable dry geometry."""
from pathlib import Path

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo building access anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    module=Path(__file__).with_name('wc_geo_building_access.js').read_bytes()+b'\n'
    one(b'function geoNearby(){\n const special=geoPlaces.find(g=>D(g.door,player)<3.5);',
        module+b'function geoNearby(){\n const special=geoPlaces.find(g=>D(g.door,player)<3.5&&(!wcNewCity||wcGeoDoorApproach(g.door)));')
    one(b'if(d>=dist||!geoClear(p.x,p.z)||wetAt(p.x,p.z))continue;best=f;dist=d;',
        b'if(d>=dist||!geoClear(p.x,p.z)||wetAt(p.x,p.z)||wcNewCity&&!wcGeoDoorApproach(p))continue;best=f;dist=d;')
    one(b'function ccIVDoorExitPoint(s){\n const door=s.door,',b'function ccIVDoorExitPoint(s){\n const geoExit=window.wcGeoBuildingExit?.(s);if(geoExit!==undefined)return geoExit;\n const door=s.door,')
    return source
