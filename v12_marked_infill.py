"""Expand the two marked V12 mainland districts; preserve original roads and parcels.
Usage: python v12_marked_infill.py TERRAIN.glb STAGE2_DIR OUTPUT_DIR
Output is a new road document, frontage document and audit; never edits source files.
"""
import argparse, collections, json, math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import Voronoi
from matplotlib.tri import Triangulation, LinearTriInterpolator
from v12_source_geometry import load_mainland

# Open the two previously excluded districts, not the unmarked airport or mountain core.
def target(x,z):
    return ((x<17600)&(z>-16900))|((x>28500)&(x<35200)&(z>-11200))

def protected(x,z,h):
    return ((x>27000)&(x<36500)&(z>-23000)&(z<-19700))|((np.hypot(x-12833.333,z+7333.333)<1600))|(h>=200)

def dump(path,obj):
    path.write_text(json.dumps(obj,separators=(',',':'),default=lambda v:v.item()))

def run(terrain_file,source,out):
    road_doc=json.loads((source/'v12-graded-roads.json').read_text()); old=road_doc['roads']
    front=json.loads((source/'v12-frontage.json').read_text()); existing=front['placements']
    cat=json.loads((source/'v12-asset-catalog.json').read_text())
    v,f=load_mainland(terrain_file); h=LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1])
    def height(p):return np.ma.filled(h(p[...,0],p[...,1]),np.nan)
    # Reconstruct the original deterministic Voronoi sites so new streets join
    # the existing network at its actual surveyed junctions, not arbitrary grids.
    rng=np.random.default_rng(1262027); lo=v[:,[0,2]].min(0); hi=v[:,[0,2]].max(0)
    step=245.; xs=np.arange(lo[0]-1000,hi[0]+1000,step);zs=np.arange(lo[1]-1000,hi[1]+1000,step)
    xx,zz=np.meshgrid(xs,zs);sites=np.c_[xx.ravel(),zz.ravel()];sites[:,0]+=np.repeat(np.arange(len(zs))%2,len(xs))*step*.5;sites+=rng.uniform(-.39*step,.39*step,sites.shape)
    x,z=sites.T;sites[:,0]+=110*np.sin(z/810)+90*np.sin((x+z)/1230);sites[:,1]+=130*np.sin(x/1050)+75*np.cos(z/720)
    sites=sites[rng.random(len(sites))>np.where((x>21000)&(x<30000)&(z>-22000)&(z<-13000),.08,.24)];vor=Voronoi(sites)
    nodes={};old_pairs=set()
    for r in old:
        a,b=r['a'],r['b'];old_pairs.add(tuple(sorted((a,b))))
        for k,p in ((a,r['points'][0]),(b,r['points'][-1])):
            if k in nodes and np.max(np.abs(np.asarray(nodes[k])-p))>.002:raise ValueError('Existing junction mismatch')
            nodes[k]=p
    if any(k>=len(vor.vertices) or np.linalg.norm(vor.vertices[k]-np.asarray(p)[[0,2]])>.002 for k,p in nodes.items()):raise ValueError('Source network does not match reconstructed sites')
    dims=np.array([[a['width'],a['depth']] for a in cat]); kinds=np.array([a['kind'] for a in cat]); houses=np.flatnonzero(kinds=='house');shops=np.flatnonzero(kinds=='shop')
    unit=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
    def polygons(rows,margin=.25):
        p=np.asarray(rows,float);d=dims[p[:,0].astype(int)]/2+margin;u=unit[None,:,:]*d[:,None,:];c=np.cos(p[:,6,None]);sn=np.sin(p[:,6,None]);return s.polygons(np.stack([p[:,3,None]+u[:,:,0]*c+u[:,:,1]*sn,p[:,5,None]-u[:,:,0]*sn+u[:,:,1]*c],2))
    ot=STRtree(polygons(existing))
    candidates=[]
    for ids in vor.ridge_vertices:
        if len(ids)!=2 or min(ids)<0 or tuple(sorted(ids)) in old_pairs:continue
        a,b=ids;p,q=vor.vertices[ids];d=q-p;L=np.linalg.norm(d)
        if not 12<=L<=1300:continue
        mid=(p+q)/2
        if not (target(*p) or target(*q) or target(*mid)):continue
        d/=L;n=np.array([-d[1],d[0]]);lanes=4 if L>220 and abs(np.sin(mid[0]/1100+mid[1]/1700)+.35*d[0])>.89 else 2
        width=lanes*3.25;walk=3. if lanes==4 else 2.3;extent=width/2+walk+.5
        center=np.linspace(p,q,max(2,int(math.ceil(L/8))+1));probe=center[:,None,:]+np.array([-extent,0,extent])[None,:,None]*n;g=height(probe)
        if not np.isfinite(g).all() or g.min()<=.3 or protected(probe[...,0],probe[...,1],g).any():continue
        if np.max(np.abs(np.diff(g,axis=0))/(L/(len(center)-1)))>.10 or np.max(np.abs(g[:,2]-g[:,0])/(2*extent))>.12:continue
        corridor=s.LineString([p,q]).buffer(width/2+walk+.3)
        if len(ot.query(corridor,predicate="intersects")):continue
        y=g.max(1)+.09
        candidates.append((a,b,lanes,width,walk,center,y))
    # New node heights agree across all accepted streets; existing nodes are immutable.
    ends={k:p[1] for k,p in nodes.items()}
    for a,b,_,_,_,_,y in candidates:
        for k,value in ((a,y[0]),(b,y[-1])):
            if k not in nodes:ends[k]=max(ends.get(k,-math.inf),value)
    valid=[]
    for a,b,lanes,width,walk,center,y in candidates:
        if ends[a]+.002<y[0] or ends[b]+.002<y[-1]:continue
        y=y.copy();y[0]=ends[a];y[-1]=ends[b]
        points=np.round(np.c_[center[:,0],y,center[:,1]],3)
        if a in nodes:points[0]=nodes[a]
        if b in nodes:points[-1]=nodes[b]
        if np.max(np.abs(np.diff(points[:,1]))/np.linalg.norm(np.diff(points[:,[0,2]],axis=0),axis=1))>.102:continue
        valid.append(dict(a=a,b=b,lanes=lanes,width=width,sidewalk=walk,points=points.tolist()))
    adjacency=collections.defaultdict(list)
    for i,r in enumerate(valid):
        for k in (r['a'],r['b']):adjacency[k].append(i)
    seen=set(nodes);queue=collections.deque(nodes);accepted=set()
    while queue:
        k=queue.popleft()
        for i in adjacency[k]:
            accepted.add(i);r=valid[i];other=r['b'] if r['a']==k else r['a']
            if other not in seen:seen.add(other);queue.append(other)
    new=[valid[i] for i in sorted(accepted)]
    for i,r in enumerate(new,max(r['id'] for r in old)+1):r['id']=i
    if not new:raise ValueError('No connected new roads')
    roads=old+new
    for r in new:
        assert not len(ot.query(s.LineString(np.asarray(r['points'])[[0,-1]][:,[0,2]]).buffer(r['width']/2+r['sidewalk']+.3),predicate='intersects'))
    # Dense original-model frontages, retaining the existing catalog IDs and
    # twelve-column native-runtime format. Never overlap pavement or other houses.
    corridors=s.buffer(s.linestrings([np.asarray(r['points'])[[0,-1]][:,[0,2]] for r in roads]),np.array([r['width']/2+r['sidewalk']+.3 for r in roads]));rt=STRtree(corridors)
    data=[];corners=[]
    for r in new:
        a,b=np.asarray(r['points'])[[0,-1]][:,[0,2]];d=b-a;L=np.linalg.norm(d);d/=L;n=np.array([-d[1],d[0]])
        for side in (-1,1):
            at=max(12.,r['width']+r['sidewalk']);yaw=math.atan2(-side*d[1],side*d[0]);basis=np.stack([side*d,side*n])
            while at<L-12:
                aid=int(rng.choice(shops if rng.random()<.08 else houses));w,dep=dims[aid];gap=float(rng.uniform(.8,2.));setback=float(rng.uniform(.8,2.5))
                if at+w>L-12:break
                c=a+(at+w/2)*d+side*(r['width']/2+r['sidewalk']+setback+dep/2)*n
                corners.append(c+(unit*np.array([w,dep])/2)@basis);data.append([aid,r['id'],side,c[0],0,c[1],yaw,setback]);at+=w+gap
    p=np.asarray(data);c=np.asarray(corners);poly=polygons(p);blocked=np.zeros(len(p),bool)
    for tree in (rt,ot):blocked[tree.query(poly,predicate='intersects')[0]]=True
    ix=np.flatnonzero(~blocked);q=c[ix];probes=np.concatenate([q,(q+np.roll(q,1,axis=1))/2,q.mean(1)[:,None,:]],1);g=height(probes)
    good=np.isfinite(g).all(1)&(g.min(1)>.3)&(np.ptp(g,axis=1)<=2)&~protected(probes[...,0],probes[...,1],g).any(1);ix=ix[good];g=g[good]
    tree=STRtree(poly[ix]);pairs=tree.query(poly[ix],predicate='intersects');adj=collections.defaultdict(list)
    for a,b in zip(*pairs):
        if a<b:adj[int(a)].append(int(b))
    reject=np.zeros(len(ix),bool);selected=[]
    for i in range(len(ix)):
        if not reject[i]:selected.append(i);reject[adj[i]]=True
    selected=np.asarray(selected,int);pp=p[ix[selected]].copy();g=g[selected];pp[:,4]=g.max(1)+.025
    rows=[[int(r[0]),int(r[1]),int(r[2]),*r[3:].tolist()] for r in np.c_[pp,g[:,:4]]]
    final=polygons(rows);assert not rt.query(final,predicate='intersects').shape[1];assert not ot.query(final,predicate='intersects').shape[1];pairs=STRtree(final).query(final,predicate='intersects');assert np.all(pairs[0]==pairs[1])
    report={'newRoads':len(new),'newRoadKm':round(sum(np.linalg.norm(np.diff(np.asarray(r['points'])[:,[0,2]],axis=0),axis=1).sum() for r in new)/1000,3),'newBuildings':len(rows),'districtRoads':{'mountainSurroundings':sum(np.mean(np.asarray(r['points'])[:,0])<17600 for r in new),'formerMilitary':sum(np.mean(np.asarray(r['points'])[:,0])>28500 for r in new)},'buildingKinds':dict(collections.Counter(cat[r[0]]['kind'] for r in rows)),'originalRoadsRetained':len(old),'originalBuildingsRetained':len(existing),'overlapIntersections':0,'newRoadOldBuildingIntersections':0,'maxNewRoadGrade':float(max(np.max(np.abs(np.diff(np.asarray(r['points'])[:,1]))/np.linalg.norm(np.diff(np.asarray(r['points'])[:,[0,2]],axis=0),axis=1)) for r in new)),'protectedMountainRadiusM':1600,'airportUnchanged':True}
    road_doc['roads']=roads;road_doc['report'].update(roads=len(roads),fourLaneRoads=sum(r['lanes']==4 for r in roads),lengthKm=round(sum(np.linalg.norm(np.diff(np.asarray(r['points'])[:,[0,2]],axis=0),axis=1).sum() for r in roads)/1000,3),markedInfill=report)
    front['placements']=existing+rows;front['report'].update(accepted=len(front['placements']),counts=dict(collections.Counter(cat[r[0]]['kind'] for r in front['placements'])),roadsWithBuildings=len({r[1] for r in front['placements']}),markedInfill=report)
    out.mkdir(parents=True,exist_ok=True);dump(out/'v12-graded-roads.json',road_doc);dump(out/'v12-frontage.json',front);dump(out/'v12-asset-catalog.json',cat);dump(out/'v12-marked-infill-audit.json',report);print(json.dumps(report,indent=2,default=lambda v:v.item()),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('terrain',type=Path);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.terrain,a.source,a.output)
