"""Generate a replacement, organically connected expansion for Wurst City V12.

Use the original, UNEXPANDED world-data root (frontage + traffic-roads) and
the original terrain GLB. Do not stack this over the rectangular expansion.
Produces the same additive delta format as v12_expand_city.py.
"""
import argparse
import hashlib
import json
import math
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import Voronoi, cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from matplotlib.tri import Triangulation, LinearTriInterpolator
from v12_source_geometry import load_mainland

ZONES = [(8700, -16900, 19400, -4300), (28500, -11200, 35200, -4300)]
AIRPORT = (27000, -23000, 36500, -19700)
COLLAR = 1650.
SEED = 1282026
PITCH = 64.
ROAD_WIDTH = 6.5
WALK = 2.3
EXTENT = ROAD_WIDTH / 2 + WALK + .15


def load(p):
    return json.loads(p.read_text())


def save(p, data):
    p.write_text(json.dumps(data, separators=(',', ':'), allow_nan=False))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def validate_reference(root, terrain, reference):
    """Refuse to replace an archive against a different or already expanded base."""
    expected = load(reference)
    for name, path in [('baseCatalogSha256',root/'frontage/catalog.json'),
                       ('baseRoadsSha256',root/'traffic-roads.json'),
                       ('baseFrontageSha256',root/'frontage/manifest.json'),
                       ('terrainSha256',terrain)]:
        if expected.get(name) != sha(path):
            raise ValueError(f'Cannot replace existing expansion: {name} mismatch')


def audit_new_graph(old, new):
    """Check crossing topology, endpoint identity, grade and base reachability."""
    all_roads = old + new
    lines = np.array([s.LineString(np.asarray(r['points'])[:,[0,2]]) for r in all_roads],object)
    pairs = STRtree(lines).query(lines[len(old):],predicate='intersects')
    for a,b in zip(*pairs):
        a += len(old)
        if a==b or (b>=len(old) and a>b):continue
        ra,rb=all_roads[a],all_roads[b]
        shared={ra['a'],ra['b']}&{rb['a'],rb['b']}
        inter=lines[a].intersection(lines[b])
        if not shared or inter.geom_type!='Point':
            raise ValueError(f'Unconnected crossing: roads {ra["id"]} and {rb["id"]}')
    endpoints={}
    for r in old:
        endpoints[r['a']]=np.asarray(r['points'][0])
        endpoints[r['b']]=np.asarray(r['points'][-1])
    roots=set(endpoints)
    graph=defaultdict(set)
    max_grade=0.
    for r in new:
        p=np.asarray(r['points'])
        for key,pos in ((r['a'],p[0]),(r['b'],p[-1])):
            if key in endpoints and np.max(np.abs(endpoints[key]-pos))>.001:
                raise ValueError(f'Junction height/position mismatch: {key}')
            endpoints[key]=pos
        length=np.linalg.norm(np.diff(p[:,[0,2]],axis=0),axis=1)
        if np.any(length<=0):raise ValueError('Zero-length road segment')
        grade=float(np.max(abs(np.diff(p[:,1]))/length))
        max_grade=max(max_grade,grade)
        if grade>.102:raise ValueError(f'Road {r["id"]} has excessive grade {grade}')
        graph[r['a']].add(r['b']);graph[r['b']].add(r['a'])
    seen=roots & graph.keys();queue=deque(seen)
    while queue:
        for k in graph[queue.popleft()]:
            if k not in seen:seen.add(k);queue.append(k)
    if graph.keys()-seen:raise ValueError('Unconnected expansion component')
    return {'unconnectedCenterlineCrossings':0,'unconnectedNewNodes':0,'maxGrade':max_grade}


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def signed_distance(p, zones=ZONES):
    """Negative inside; Euclidean distance beyond corners, not a sector ID."""
    p = np.asarray(p)
    distances = []
    for x0, z0, x1, z1 in zones:
        q = np.abs(p - [(x0+x1)/2, (z0+z1)/2]) - [(x1-x0)/2, (z1-z0)/2]
        distances.append(np.linalg.norm(np.maximum(q, 0), axis=-1) +
                         np.minimum(np.maximum(q[..., 0], q[..., 1]), 0))
    return np.min(distances, axis=0)


def boundary_wave(p):
    x, z = np.asarray(p).T
    return (420*np.sin(x/610+z/1020) + 280*np.cos(z/470-x/1300)
            + 220*np.sin((x-z)/295))


def district_influence(p, zones=ZONES):
    """A wide, irregular transition field; never a hard rectangular cutoff."""
    return 1 - smoothstep((signed_distance(p, zones) - boundary_wave(p) + 480) / COLLAR)


def street_candidates(zones=ZONES, seed=SEED, pitch=PITCH):
    """Staggered, heavily jittered Voronoi sites with smoothly varying density."""
    rng = np.random.default_rng(seed)
    sites = []
    for x0, z0, x1, z1 in zones:
        x, z = np.meshgrid(np.arange(x0-COLLAR-4*pitch, x1+COLLAR+4*pitch, pitch),
                           np.arange(z0-COLLAR-4*pitch, z1+COLLAR+4*pitch, pitch),
                           indexing='xy')
        x[1::2] += pitch/2
        p = np.c_[x.ravel(), z.ravel()]
        p += rng.uniform(-.45*pitch, .45*pitch, p.shape)
        xx, zz = p.T.copy()
        p[:, 0] += 18*np.sin(zz/173) + 25*np.sin((xx+zz)/281)
        p[:, 1] += 20*np.cos(xx/211) + 28*np.sin((xx-zz)/320)
        influence = district_influence(p, zones)
        texture = .5+.5*np.sin(xx/213+zz/380)*np.cos(zz/167)
        # Smaller blocks in some pockets; larger courts near the old fabric.
        keep = rng.random(len(p)) < (.48+.37*influence+.12*texture)
        sites.extend(p[keep])
    vor = Voronoi(np.asarray(sites))
    edges = np.asarray([e for e in vor.ridge_vertices if len(e)==2 and min(e)>=0])
    pts = vor.vertices
    ab = pts[edges]
    length = np.linalg.norm(ab[:,1]-ab[:,0], axis=1)
    mid = ab.mean(1)
    influence = district_influence(mid, zones)
    # Continuous taper with irregular fingers, not a contour around a rectangle.
    # Retain short edges too: deleting them would break the Voronoi junctions.
    keep = (length >= 11) & (length <= 220) & (influence > .08)
    return pts, edges[keep]


def footprint(rows, dims):
    rr = np.asarray(rows, float).reshape(-1, 12)
    d = dims[rr[:,0].astype(int)]/2+.25
    c, sn = np.cos(rr[:,6]), np.sin(rr[:,6])
    u = d[:,0,None]*[-1,1,1,-1]
    v = d[:,1,None]*[-1,-1,1,1]
    return s.polygons(np.stack([rr[:,3,None]+c[:,None]*u+sn[:,None]*v,
                                rr[:,5,None]-sn[:,None]*u+c[:,None]*v], -1))


def terrain_roads(ab, height, samples=17):
    d = ab[:,1]-ab[:,0]
    length = np.linalg.norm(d, axis=1)
    n = np.c_[-d[:,1],d[:,0]] / length[:,None]
    p = ab[:,0,None,:]+d[:,None,:]*np.linspace(0,1,samples)[None,:,None]
    h, l, r = height(p), height(p+n[:,None]*EXTENT), height(p-n[:,None]*EXTENT)
    good = (np.isfinite(h).all(1)&np.isfinite(l).all(1)&np.isfinite(r).all(1)
            &(np.minimum(np.minimum(h,l),r).min(1)>.6)&(h.max(1)<190)
            &(np.max(np.abs(np.diff(h,axis=1)),axis=1)<=length/(samples-1)*.10)
            &(np.max(abs(l-r),axis=1)<1.12))
    return p,h,good


def nonoverlap(polys):
    pairs = STRtree(polys).query(polys, predicate='intersects')
    blocked = np.zeros(len(polys), bool)
    for a,b in zip(*pairs):
        if a<b and not blocked[a]:
            blocked[b] = True
    return ~blocked


def generate(root, terrain, out, zones=ZONES, seed=SEED):
    out.mkdir(parents=True, exist_ok=False)
    cat = load(root/'frontage/catalog.json')
    m = load(root/'frontage/manifest.json')
    old = load(root/'traffic-roads.json')['roads']
    if not old:
        raise ValueError('Existing road graph is required')
    dims = np.array([[a['width'],a['depth']] for a in cat])
    v,f = load_mainland(terrain)
    interp = LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1])
    rng = np.random.default_rng(seed)
    def H(p):
        return np.asarray(interp(p[...,0], p[...,1]).filled(np.nan))
    near = s.union_all([s.box(*b) for b in zones]).buffer(COLLAR+900)
    airport = s.box(*AIRPORT)
    ob, br, on = [], [], {}
    for road in old:
        p = np.asarray(road['points'])
        xz = p[:,[0,2]]
        if not near.intersects(s.box(xz[:,0].min(),xz[:,1].min(),xz[:,0].max(),xz[:,1].max())):
            continue
        ob.append(s.LineString(xz).buffer(road['width']/2+road['sidewalk']+.3))
        on[road['a']],on[road['b']] = p[0],p[-1]
    for chunk in m['files']:
        x,_,z = chunk['origin']
        if near.intersects(s.box(x,z,x+512,z+512)):
            rows = load(root/'frontage'/chunk['file'])
            if rows:
                br.extend(footprint(rows,dims))
    ot, bt = STRtree(ob), STRtree(br)
    pts,edges = street_candidates(zones,seed)
    ab = pts[edges]
    p,h,good = terrain_roads(ab,H)
    i = np.flatnonzero(good)
    corr = s.buffer(s.linestrings(ab[i]), EXTENT)
    bad = s.intersects(corr,airport)
    for tree in (ot,bt):
        bad[tree.query(corr,predicate='intersects')[0]] = True
    i=i[~bad];edges=edges[i];p=p[i];h=h[i];corr=corr[~bad]
    print('organic road candidates',len(edges),flush=True)
    if not len(edges) or not on:
        raise ValueError('No valid expansion roads or nearby original junctions')
    node0=max(max(r['a'],r['b']) for r in old)+1
    road0=max(r['id'] for r in old)+1
    u=np.unique(edges)
    oid=np.array(list(on))
    op=np.array(list(on.values()))
    dist,j=cKDTree(op[:,[0,2]]).query(pts[u],k=min(8,len(op)))
    if dist.ndim==1:dist,j=dist[:,None],j[:,None]
    nt=STRtree(corr)
    links,lc,pending=[],[],[]
    link_index=STRtree([])
    used_old=set()
    # The nearest viable old junction, not just the nearest geometrical point.
    for k in np.argsort(dist[:,0]):
        if dist[k,0]>210:break
        for dd,oi in zip(dist[k],j[k]):
            if dd>210:break
            if dd<12 or int(oid[oi]) in used_old:continue
            a,b=pts[u[k]],op[oi,[0,2]]
            q,hh,g=terrain_roads(np.array([[a,b]]),H)
            if not g[0]:continue
            q,hh=q[0],hh[0]
            hh+=np.linspace(0,op[oi,1]-hh[-1],len(hh))
            if np.max(abs(np.diff(hh)))>dd/(len(hh)-1)*.102:continue
            shape=s.LineString([a,b]).buffer(EXTENT)
            trim=min(.44,15/dd)
            mid=s.LineString([a+(b-a)*trim,b-(b-a)*trim]).buffer(EXTENT)
            if (shape.intersects(airport) or len(bt.query(shape,predicate='intersects'))
                or len(ot.query(mid,predicate='intersects'))
                or len(nt.query(mid,predicate='intersects'))
                or len(link_index.query(shape,predicate='intersects'))
                or any(shape.intersects(t) for t in pending)):continue
            links.append((int(u[k]+node0),int(oid[oi]),q,hh))
            lc.append(shape);pending.append(shape)
            used_old.add(int(oid[oi]))
            if len(pending)>=64:
                link_index=STRtree(lc);pending=[]
            break
    _,lab=connected_components(coo_matrix((np.ones(len(edges)*2),
        (np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),
        shape=(len(pts),len(pts))).tocsr(),directed=False)
    joined={lab[a-node0] for a,b,q,h0 in links}
    good=np.isin(lab[edges[:,0]],list(joined))
    edges=edges[good];p=p[good];h=h[good];corr=corr[good]
    if not len(edges) or not links:raise ValueError('No connected expansion')
    print('connected organic roads',len(edges),'links',len(links),flush=True)
    roads=[]
    for a,b,q,hh in [(int(a+node0),int(b+node0),q,hh)
                     for (a,b),q,hh in zip(edges,p,h)]+links:
        points=np.round(np.c_[q[:,0],hh,q[:,1]],4)
        if b in on:points[-1]=on[b]  # exact original road endpoint
        roads.append(dict(id=road0+len(roads),a=a,b=b,lanes=2,width=ROAD_WIDTH,
                          sidewalk=WALK,points=points.tolist()))
    graph_audit=audit_new_graph(old,roads)
    eligible=np.array([i for i,c in enumerate(cat) if c['kind'] in ('house','shop')
                       and 5<=c['width']<=15 and 5<=c['depth']<=12])
    if not len(eligible):raise ValueError('No original house/shop prototypes')
    rows=[]
    for road in roads:
        a,b=np.asarray(road['points'])[[0,-1]][:,[0,2]]
        d=b-a;L=np.linalg.norm(d);t=d/L;n=np.array([-t[1],t[0]])
        # Locally variable setbacks soften the visual seam between older blocks.
        blend=float(district_influence(np.array([(a+b)/2]),zones)[0])
        for side in (-1,1):
            at=10.+rng.uniform(0,3)
            yaw=math.atan2(-t[1],t[0])+(math.pi if side<0 else 0)
            while at<L-10:
                i=int(rng.choice(eligible));w,dep=dims[i]
                if at+w>L-10:break
                setback=rng.uniform(.45,1.3+2.7*(1-blend))
                x,z=a+t*(at+w/2)+n*side*(ROAD_WIDTH/2+WALK+setback+dep/2)
                rows.append([i,road['id'],side,x,0,z,yaw,0,0,0,0,0])
                at+=w+rng.uniform(.65,1.3+1.6*(1-blend))
    rr=np.asarray(rows,float).reshape(-1,12)
    pp=footprint(rr,dims);rt=STRtree(list(corr)+lc)
    bad=s.intersects(pp,airport)
    for tree in (ot,bt,rt):
        bad[tree.query(pp,predicate='intersects')[0]]=True
    rr=rr[~bad];pp=pp[~bad]
    corners=s.get_coordinates(pp).reshape(-1,5,2)[:,:4]
    hh=H(corners);mid=H(rr[:,[3,5]])
    ok=(np.isfinite(hh).all(1)&np.isfinite(mid)&(hh.min(1)>.6)
        &(np.ptp(hh,axis=1)<1.5)&(hh.max(1)<190))
    rr=rr[ok];pp=pp[ok];hh=hh[ok]
    rr[:,4]=np.maximum(hh.max(1),mid[ok])
    # Native foundation corners must be the true model corners, not padded audit bounds.
    real_dims=dims[rr[:,0].astype(int)]/2
    c,sn=np.cos(rr[:,6]),np.sin(rr[:,6])
    ux=real_dims[:,0,None]*[-1,1,1,-1];vz=real_dims[:,1,None]*[-1,-1,1,1]
    actual=H(np.stack([rr[:,3,None]+c[:,None]*ux+sn[:,None]*vz,
                       rr[:,5,None]-sn[:,None]*ux+c[:,None]*vz],-1))
    valid=np.isfinite(actual).all(1)&(actual.min(1)>.6)
    rr,pp,actual=rr[valid],pp[valid],actual[valid]
    rr[:,4]=np.maximum(rr[:,4],actual.max(1));rr[:,8:]=actual
    rr[:,7]=rr[:,4]-actual.min(1)
    keep=nonoverlap(pp);rr=rr[keep];pp=pp[keep]
    # Independent old/new obstacle and overlap audit.
    pairs=STRtree(pp).query(pp,predicate='intersects')
    assert np.all(pairs[0]==pairs[1])
    assert all(not len(tree.query(pp,predicate='intersects')[0]) for tree in (ot,bt,rt))
    assert len(rr)>0
    print('organic buildings',len(rr),flush=True)
    chunks={}
    for r in rr:
        chunks.setdefault((math.floor(r[3]/512),math.floor(r[5]/512)),[]).append(
            [int(r[0]),int(r[1]),int(r[2]),*np.round(r[3:],6).tolist()])
    files=[]
    for (x,z),records in sorted(chunks.items()):
        name=f'frontage-{x}-{z}.json';save(out/name,records)
        files.append(dict(key=f'{x},{z}',origin=[x*512,0,z*512],file=name,
                          count=len(records),sha256=sha(out/name)))
    save(out/'roads.json',{'roads':roads})
    mids=np.asarray([np.mean(np.asarray(r['points'])[:,[0,2]],axis=0) for r in roads])
    report=dict(layout='organic-voronoi-v1',zones=zones,transitionCollarM=COLLAR,
        newRoads=len(roads),connections=len(links),newBuildings=len(rr),chunks=len(files),
        files=files,roadKm=round(sum(np.linalg.norm(np.diff(np.asarray(r['points'])[:,[0,2]],axis=0),axis=1).sum() for r in roads)/1000,3),
        roadsOutsideOriginalBoxes=int(np.sum(signed_distance(mids,zones)>0)),
        buildingsOutsideOriginalBoxes=int(np.sum(signed_distance(rr[:,[3,5]],zones)>0)),
        airportUntouched=True,overlapAudit=0,graphAudit=graph_audit,
        baseCatalogSha256=sha(root/'frontage/catalog.json'),
        baseRoadsSha256=sha(root/'traffic-roads.json'),
        baseFrontageSha256=sha(root/'frontage/manifest.json'),
        roadsSha256=sha(out/'roads.json'),terrainSha256=sha(terrain))
    save(out/'manifest.json',report)
    print({k:v for k,v in report.items() if k!='files'},flush=True)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path);parser.add_argument('terrain',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--replace-from',type=Path,help='Exact old expansion manifest; refuse mismatched base')
    a=parser.parse_args()
    if a.replace_from:validate_reference(a.base,a.terrain,a.replace_from)
    generate(a.base,a.terrain,a.output)


if __name__=='__main__':
    main()
