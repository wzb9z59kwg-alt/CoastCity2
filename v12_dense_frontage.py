"""Conservative gap filling with original buildings, directly behind actual sidewalks.
Returns additional frontage rows; caller must rebuild dependent vegetation and grass.
"""
import math
import numpy as np
import shapely as s
from shapely import STRtree
from v12_plaza_layout import footprint

def fill_gaps(roads, catalog, existing, pavement, reserved, height, eligible, max_grade=.65):
    """height(x,z) returns terrain height or None; eligible contains original asset indices.
    pavement includes every paved surface; reserved includes plazas, parking and protected land.
    """
    fixed=list(pavement)+list(reserved)+[footprint(r,catalog[r[0]]) for r in existing]
    index=STRtree(fixed)
    added=[]; occupied={}
    def keys(p):
        a,b,c,d=p.bounds
        return [(i,j) for i in range(math.floor(a/32),math.floor(c/32)+1)
                      for j in range(math.floor(b/32),math.floor(d/32)+1)]
    def clear(p):
        return not len(index.query(p,predicate='intersects')) and not any(
            p.intersects(q) for k in keys(p) for q in occupied.get(k,()))
    assets=sorted(eligible,key=lambda i:catalog[i]['width'])
    if not assets:return added
    for road in sorted(roads,key=lambda r:r['id']):
        points=np.asarray(road['points'],float)[:,[0,2]]
        for a,b in zip(points[:-1],points[1:]):
            length=float(np.linalg.norm(b-a))
            if length<8:continue
            t=(b-a)/length
            for side in (-1,1):
                n=np.array([-t[1],t[0]])*side
                yaw=math.atan2(-t[1],t[0])+(math.pi if side<0 else 0)
                at=3.
                while at<length-3:
                    placed=False
                    for aid in assets:
                        m=catalog[aid];w=m['width'];d=m['depth']
                        if at+w>length-3:continue
                        center=a+t*(at+w/2)+n*(road['width']/2+road['sidewalk']+d/2+.35)
                        x,z=map(float,center);c=math.cos(yaw);sn=math.sin(yaw)
                        corners=[(x+c*u+sn*v,z-sn*u+c*v) for u,v in
                                 [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
                        hs=[height(*p) for p in corners+[tuple(center)]]
                        if any(v is None or not math.isfinite(v) or v<=.3 for v in hs):continue
                        if max(hs)-min(hs)>max_grade:continue
                        y=max(hs);row=[aid,road['id'],side,x,y,z,yaw,y-min(hs),*hs[:4]]
                        poly=footprint(row,m)
                        if not clear(poly):continue
                        added.append(row)
                        for k in keys(poly):occupied.setdefault(k,[]).append(poly)
                        at+=w+.55;placed=True;break
                    if not placed:at+=.5
    return added
