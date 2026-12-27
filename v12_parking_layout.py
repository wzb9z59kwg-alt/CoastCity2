"""Generate and audit static off-street parking bays beside verified sidewalks.
Shop-only variant: parking courts must sit behind a sidewalk and in front of a nearby
original shop model, never at residential or unrelated buildings.
Sidewalk frontage checked, but driveways and curb cuts are NOT installed; not yet driveable parking.
Keep all original car assets and use shared car packs at runtime.
"""
import argparse, collections, json, math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_plaza_layout import footprint, surfaces
from v12_source_geometry import load_mainland, write_glb
SIZE=512


def _box_along(front, tangent, normal, u0, u1, w0, w1):
    return s.Polygon([front+tangent*u+normal*w for u,w in [(u0,w0),(u1,w0),(u1,w1),(u0,w1)]])


def build(root, mapfile, out):
    out.mkdir(parents=True,exist_ok=True)
    roads=json.loads((root/'stage7b/local-roads.json').read_text())['roads']
    pm=json.loads((root/'paving/manifest.json').read_text()); tiles={tuple(f['origin'][::2]):f for f in pm['files']}
    near=s.union_all([s.box(x-45,z-45,x+SIZE+45,z+SIZE+45) for x,z in tiles])
    cat=json.loads((root/'frontage/catalog.json').read_text()); bm=json.loads((root/'frontage/manifest.json').read_text())

    buildings=[]; building_meta=[]; obstacles=[]
    for f in bm['files']:
        x,_,z=f['origin']
        if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):
            rows=json.loads((root/'frontage'/f['file']).read_text())
            for row in rows:
                poly=footprint(row,cat[row[0]])
                buildings.append(poly)
                building_meta.append({'asset': int(row[0]), 'centroid': list(poly.centroid.coords)[0]})
                obstacles.append(poly)
    building_tree=STRtree(buildings)

    tm=json.loads((root/'trees/placements/manifest.json').read_text())
    for f in tm['files']:
        x,_,z=f['origin']
        if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):
            obstacles.extend(s.Point(r[1],r[3]).buffer(tm['maxRadius']+.15) for r in json.loads((root/'trees/placements'/f['file']).read_text()))
    plaza=json.loads((root/'plazas/manifest.json').read_text())
    obstacles.extend(s.Polygon(q['polygon']) for f in plaza['files'] for q in f['sites'])
    obstacle=STRtree(obstacles)

    asphalt=[];walk=[];walkt=[]
    for f in pm['files']:
        o,ps=surfaces(root/'paving'/f['file'])
        for k,dest in [('Asphalt',asphalt),('Gehweg',walk)]:
            if k not in ps:continue
            v=ps[k]+np.asarray(o);dest.extend(s.polygons(v[:,:,[0,2]]))
            if k=='Gehweg':walkt.extend(v)
    paved=STRtree(asphalt+walk);walktree=STRtree(walk);walkt=np.asarray(walkt);wn=np.cross(walkt[:,1]-walkt[:,0],walkt[:,2]-walkt[:,0])
    v,f=load_mainland(mapfile);tri=v[f];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);good=np.abs(n[:,1])>1e-8;tri=tri[good];n=n[good];terrain=s.polygons(tri[:,:,[0,2]]);tt=STRtree(terrain)

    def height(p):
        ids=tt.query(s.Point(*p),predicate='intersects')
        if not len(ids):return None
        a=tri[ids,0];nn=n[ids];return float(np.max(a[:,1]-(nn[:,0]*(p[0]-a[:,0])+nn[:,2]*(p[1]-a[:,2]))/nn[:,1]))

    def wh(p):
        ids=walktree.query(s.Point(*p),predicate='intersects')
        if not len(ids):return None
        a=walkt[ids,0];nn=wn[ids];return float(np.max(a[:,1]-(nn[:,0]*(p[0]-a[:,0])+nn[:,2]*(p[1]-a[:,2]))/nn[:,1]))

    def patch(poly,offset):
        ids=tt.query(poly,predicate='intersects');p,i=s.get_parts(s.intersection(terrain[ids],poly),return_index=True);keep=(s.get_type_id(p)==3)&(s.area(p)>1e-8);p=p[keep];i=i[keep]
        if not len(p):return None
        t,j=s.get_parts(s.constrained_delaunay_triangles(p),return_index=True);keep=s.area(t)>1e-8;t=t[keep];j=j[keep]
        if not len(t) or abs(float(s.area(t).sum())-poly.area)>1e-4:return None
        a=s.get_coordinates(t).reshape(-1,4,2)[:,:3];src=tri[ids[i[j]],0];nn=n[ids[i[j]]];y=src[:,1,None]-(nn[:,0,None]*(a[:,:,0]-src[:,0,None])+nn[:,2,None]*(a[:,:,1]-src[:,2,None]))/nn[:,1,None];vv=np.stack([a[:,:,0],y+offset,a[:,:,1]],axis=2);nr=np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]);flip=nr[:,1]<0;vv[flip]=vv[flip][:,[0,2,1]]
        slope=np.hypot(nr[:,0],nr[:,2])/np.abs(nr[:,1]);return vv,float(slope.max())

    def nearest_building_for(poly, front, tangent, normal):
        # Search directly behind the parking court. Accept only if a building sits in the parcel behind it.
        search=_box_along(front,tangent,normal,-5.2,5.2,6.85,18.0)
        ids=building_tree.query(search,predicate='intersects')
        best=None
        for i in ids:
            if cat[building_meta[i]['asset']]['kind']!='shop': continue
            b=buildings[i]
            dist=poly.distance(b)
            if dist>3.0: # at most 3 metres from the padded actual building footprint
                continue
            cx,cz=building_meta[i]['centroid']
            rel=np.array([cx-front[0], cz-front[1]])
            depth=float(rel@normal)
            along=float(abs(rel@tangent))
            if depth<6.4 or depth>22.0 or along>8.5:
                continue
            score=(dist, along, depth)
            if best is None or score<best[0]:
                best=(score, i, dist)
        return None if best is None else {
            'asset': building_meta[best[1]]['asset'],
            'centroid': building_meta[best[1]]['centroid'],
            'distance': float(best[2])
        }

    cars=json.loads((root/'cars/catalog.json').read_text())['catalog'];eligible=[a for a in cars if a['width']<=2.45 and a['length']<=5.4];assert eligible
    groups=collections.defaultdict(list);occupied=[];reject=collections.Counter();accepted=[]
    for r in sorted(roads,key=lambda r:r['id']):
        a=np.array(r['points'][0][::2]);b=np.array(r['points'][-1][::2]);d=b-a;L=np.linalg.norm(d)
        if L<26:continue
        d/=L;right=np.array([-d[1],d[0]]);half=r['width']/2+r['sidewalk']
        for side in (-1,1):
            zaxis=right*side
            for at in np.arange(12,L-12,18):
                front=a+d*at+zaxis*(half+.08);center=front+zaxis*3.4;key=tuple((np.floor(center/SIZE)*SIZE).astype(int))
                if key not in tiles:continue
                poly=_box_along(front,d,zaxis,-3.4,3.4,0,6.8)
                if not s.box(key[0]+.1,key[1]+.1,key[0]+SIZE-.1,key[1]+SIZE-.1).covers(poly):continue
                if len(paved.query(poly,predicate='intersects')) or len(obstacle.query(poly.buffer(.15),predicate='intersects')) or any(p.distance(poly)<1.0 for p in occupied):reject['occupied']+=1;continue
                house=nearest_building_for(poly, front, d, zaxis)
                if house is None:
                    reject['detached']+=1
                    continue
                probes=[(wh(front+d*u-zaxis*.18),height(front+d*u)) for u in (-2.5,0,2.5)]
                if any(h is None or g is None or abs(h-g-.035)>.30 for h,g in probes):reject['access']+=1;continue
                p=patch(poly,.035)
                if p is None or p[1]>.12 or p[0][:,:,1].min()<.3:reject['slope']+=1;continue
                surface,grade=p;mark=[];valid=True
                def rect(u0,u1,w0,w1):return _box_along(front,d,zaxis,u0,u1,w0,w1)
                for u in (-3.22,0,3.22):
                    q=patch(rect(u-.045,u+.045,.12,6.68),.053)
                    if q is None:valid=False;break
                    mark.append(q[0])
                if not valid:continue
                q=patch(rect(-3.265,3.265,6.59,6.68),.053)
                if q is None:continue
                mark.append(q[0]);rows=[];colliders=[]
                yaw=math.atan2(zaxis[0],zaxis[1]);c=math.cos(yaw);sn=math.sin(yaw)
                for slot,u in enumerate((-1.65,1.65)):
                    if (r['id']+int(at)+slot+side)%5==0:continue
                    asset=eligible[(r['id']*17+int(at)*3+slot+side)%len(eligible)];pos=front+d*u+zaxis*3.55
                    x,z=pos;corners=[(x+c*i+sn*j,z-sn*i+c*j) for i in (-asset['width']/2,asset['width']/2) for j in (-asset['length']/2,asset['length']/2)]
                    footprint0=s.Polygon([corners[i] for i in (0,1,3,2)])
                    if not poly.buffer(-.12).covers(footprint0):continue
                    ground=[]
                    for i,j in asset['contacts']:
                        h=height((x+c*i+sn*j,z-sn*i+c*j));ground.append(h+.035 if h is not None else np.nan)
                    if not np.isfinite(ground).all():continue
                    M=np.c_[np.array(asset['contacts']),np.ones(4)];coeff=np.linalg.lstsq(M,ground,rcond=None)[0]
                    if np.max(np.abs(M@coeff-ground))>.025 or math.hypot(*coeff[:2])>.12:continue
                    rows.append(dict(asset=asset['id'],x=float(x),z=float(z),heading=yaw,contacts=ground));colliders.append([float(x),float(z),asset['width'],asset['length'],yaw]);accepted.append(footprint0)
                if not rows:continue
                occupied.append(poly);groups[key].append((surface,np.concatenate(mark),rows,colliders,dict(road=r['id'],polygon=s.get_coordinates(poly).tolist(),center=center.tolist(),area=poly.area,grade=grade,access='curb-cut-pending',bays=2,buildingAsset=house['asset'],buildingCentroid=house['centroid'],buildingDistance=house['distance'],buildingKind='shop')))
    files=[];tot=collections.Counter()
    for key,rows in sorted(groups.items()):
        o=[int(key[0]),0,int(key[1])];ident=f'{key[0]//SIZE}-{key[1]//SIZE}';sf=f'plaza-surface-{ident}.glb';ff=f'plaza-furniture-{ident}.glb'
        write_glb(out/sf,[('ParkingAsphalt',(.105,.115,.12),np.concatenate([q[0] for q in rows])-o)],o);write_glb(out/ff,[('ParkingPaint',(.83,.82,.76),np.concatenate([q[1] for q in rows])-o)],o)
        cars0=[v for q in rows for v in q[2]];colliders=[v for q in rows for v in q[3]];sites=[q[4] for q in rows];files.append(dict(origin=o,key=f'{key[0]//SIZE},{key[1]//SIZE}',surface=sf,furniture=ff,sites=sites,colliders=colliders,cars=cars0));tot.update(dict(sites=len(rows),bays=2*len(rows),parkedCars=len(cars0)))
    
    for p in (occupied,accepted):
        if not p: continue
        pairs=STRtree(p).query(p,predicate='intersects');assert np.all(pairs[0]==pairs[1])
    assert not len(obstacle.query(occupied,predicate='intersects')[0]) and not len(paved.query(occupied,predicate='intersects')[0])
    report=dict(tileSize=SIZE,tiles=len(files),**dict(tot),maxGrade=max((q[4]['grade'] for rows in groups.values() for q in rows),default=0),rejected=dict(reject),access='Static only; driveways and curb cuts pending',placement='shop-only',files=files)
    (out/'manifest.json').write_text(json.dumps(report,separators=(',',':'),allow_nan=False));print({k:v for k,v in report.items() if k!='files'},flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('map',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.root,a.map,a.out)
