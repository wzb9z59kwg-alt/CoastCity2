"""Densify the actual enclosed blocks of the marked V12 districts using original models.
Run: python v12_block_infill.py TERRAIN.glb MARKED_DIR OUTPUT_DIR
"""
import argparse, collections, json, math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from shapely.ops import polygonize
from matplotlib.tri import Triangulation, LinearTriInterpolator
from v12_marked_infill import target, protected, dump
from v12_source_geometry import load_mainland

LANE=4.; ROW=32.; CROSS=75.; MARGIN=.25

def run(terrain_file,source,out):
    rd=json.loads((source/'v12-graded-roads.json').read_text()); roads=rd['roads']
    front=json.loads((source/'v12-frontage.json').read_text()); cat=json.loads((source/'v12-asset-catalog.json').read_text())
    old_count=front['report']['markedInfill']['originalBuildingsRetained']; old=np.asarray(front['placements'],float)
    dims=np.array([[a['width'],a['depth']] for a in cat]); houses=np.array([i for i,a in enumerate(cat) if a['kind']=='house' and a['width']<=13 and a['depth']<=13.8]); verts,faces=load_mainland(terrain_file); h=LinearTriInterpolator(Triangulation(verts[:,0],verts[:,2],faces),verts[:,1]);rng=np.random.default_rng(1282027)
    def height(p):return np.ma.filled(h(p[...,0],p[...,1]),np.nan)
    def dry(p,g):return np.isfinite(g)&(g>.3)&~protected(p[...,0],p[...,1],g)
    unit=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
    def poly(rows,margin=MARGIN):
        d=dims[rows[:,0].astype(int)]/2+margin; u=unit[None,:,:]*d[:,None,:]; c=np.cos(rows[:,6,None]); sn=np.sin(rows[:,6,None]);return s.polygons(np.stack([rows[:,3,None]+u[:,:,0]*c+u[:,:,1]*sn,rows[:,5,None]-u[:,:,0]*sn+u[:,:,1]*c],2))
    lines=s.linestrings([np.asarray(r['points'])[[0,-1]][:,[0,2]] for r in roads]); road_tree=STRtree(lines); rt=STRtree(s.buffer(lines,[r['width']/2+r['sidewalk']+.3 for r in roads]));op=poly(old); original_tree=STRtree(op[:old_count]); old_tree=STRtree(op)
    all_blocks=list(polygonize(lines)); blocks=[p for p in all_blocks if target(p.centroid.x,p.centroid.y) and p.area<=350000];blocks.sort(key=lambda p:(p.centroid.x,p.centroid.y))
    lanes=[];lane_polys=[];data=[];owners=[]; skipped=0; rejected=0;removed=set()
    for bi,block in enumerate(blocks):
        edge=np.diff(np.asarray(block.minimum_rotated_rectangle.exterior.coords),axis=0);u=edge[np.argmax(np.linalg.norm(edge,axis=1))];u=u/np.linalg.norm(u);v=np.array([-u[1],u[0]]);basis=np.stack([u,v]); origin=np.array([block.centroid.x,block.centroid.y]); coords=(np.asarray(block.exterior.coords)-origin)@basis.T; lo=coords.min(0);hi=coords.max(0)
        ys=np.arange(math.ceil(lo[1]/ROW)*ROW,hi[1],ROW);xs=np.arange(math.ceil(lo[0]/CROSS)*CROSS,hi[0],CROSS); row_segments=[]
        for axis,values in ((1,ys),(0,xs)):
            for k in values:
                ends=np.zeros((2,2));ends[:,axis]=k;ends[:,1-axis]=[lo[1-axis]-1,hi[1-axis]+1]
                cut=block.intersection(s.LineString(origin+ends@basis))
                for line in s.get_parts(cut):
                    if line.geom_type!='LineString' or line.length<16:continue
                    a,b=np.asarray(line.coords)[[0,-1]];d=(b-a)/line.length;n=np.array([-d[1],d[0]]);points=np.linspace(a,b,math.ceil(line.length/4)+1);probe=points[:,None,:]+np.array([-LANE/2,0,LANE/2])[None,:,None]*n;g=height(probe);strip=line.buffer(LANE/2,cap_style='flat')
                    if not dry(probe,g).all() or np.max(np.abs(np.diff(g,axis=0))/(line.length/(len(points)-1)))>.15 or len(original_tree.query(strip,predicate='intersects')):rejected+=1;continue
                    lanes.append({'block':bi,'width':LANE,'points':np.round(np.c_[points[:,0],g[:,1]+.035,points[:,1]],3).tolist()});lane_polys.append(strip)
                    removed.update(int(i) for i in old_tree.query(strip,predicate='intersects') if i>=old_count)
                    if axis==1:row_segments.append((line,k))
        if not row_segments:skipped+=1;continue
        for line,k in row_segments:
            t=(np.asarray(line.coords)[[0,-1]]-origin)@basis.T;left,right=sorted(t[:,0])
            for side in (-1,1):
                at=left+5
                while at<right-5:
                    aid=int(rng.choice(houses));w,d=dims[aid];center=origin+np.array([at+w/2,k+side*(LANE/2+d/2+1.)])@basis; yaw=math.atan2(-u[1],u[0])+(math.pi if side<0 else 0)
                    data.append([aid,0,side,center[0],0,center[1],yaw,1.]);owners.append(bi);at+=w+float(rng.uniform(1.0,2.0))
    p=np.asarray(data); owners=np.asarray(owners); q=poly(p); keep=s.covers(np.asarray(blocks,dtype=object)[owners],q)
    remain=np.ones(len(old),bool);remain[list(removed)]=False; ot=STRtree(op[remain]);lt=STRtree(lane_polys)
    for tree in (rt,ot,lt):keep[tree.query(q,predicate='intersects')[0]]=False
    ix=np.flatnonzero(keep); q=q[ix]; corners=s.get_coordinates(s.get_exterior_ring(q)).reshape(-1,5,2)[:,:4]; probes=np.concatenate([corners,(corners+np.roll(corners,1,axis=1))/2,corners.mean(1)[:,None,:]],1);g=height(probes);valid=dry(probes,g).all(1)&(np.ptp(g,axis=1)<=2.);ix=ix[valid];q=q[valid];g=g[valid]
    pairs=STRtree(q).query(q,predicate='intersects');adj=collections.defaultdict(list)
    for i,j in zip(*pairs):
        if i<j:adj[int(i)].append(int(j))
    reject=np.zeros(len(q),bool);chosen=[]
    for i in range(len(q)):
        if not reject[i]:chosen.append(i);reject[adj[i]]=True
    chosen=np.asarray(chosen,int); ix=ix[chosen];p=p[ix];g=g[chosen];p[:,4]=g.max(1)+.025
    real=s.get_coordinates(s.get_exterior_ring(poly(p,0))).reshape(-1,5,2)[:,:4];actual=height(real);p[:,4]=np.maximum(p[:,4],actual.max(1)+.025)
    nearest=road_tree.nearest(s.points(p[:,3],p[:,5]));p[:,1]=[roads[i]['id'] for i in nearest];final=poly(p)
    for tree in (rt,ot,lt):assert tree.query(final,predicate='intersects').shape[1]==0
    pair=STRtree(final).query(final,predicate='intersects');assert np.all(pair[0]==pair[1]);assert np.isfinite(actual).all()
    rows=[[int(r[0]),int(r[1]),int(r[2]),*r[3:].tolist()] for r in np.c_[p,actual]]
    front['placements']=[r for i,r in enumerate(front['placements']) if remain[i]]+rows
    report={'blocksSelected':len(blocks),'blocksBuilt':len(set(owners[ix])),'oversizedBlocksSkipped':sum(target(b.centroid.x,b.centroid.y) and b.area>350000 for b in all_blocks),'blocksWithoutAccessLanes':skipped,'accessLanes':len(lanes),'rejectedAccessLanes':rejected,'newInteriorBuildings':len(rows),'relocatedFrontageRemoved':len(removed),'netAdditionalBuildings':len(rows)-len(removed),'totalBuildings':len(front['placements']),'originalBuildingsRetained':old_count,'newFootprintAreaM2':round(float(s.area(poly(p,0)).sum()),2),'selectedBlockAreaM2':round(sum(b.area for b in blocks),2),'overlaps':0,'catalogVariantsUsed':len(set(p[:,0].astype(int)))}
    front['report'].update(accepted=len(front['placements']),counts=dict(collections.Counter(cat[r[0]]['kind'] for r in front['placements'])),roadsWithBuildings=len({r[1] for r in front['placements']}),blockInfill=report)
    out.mkdir(parents=True,exist_ok=True);dump(out/'v12-frontage.json',front);dump(out/'v12-block-access.json',{'width':LANE,'lanes':lanes});dump(out/'v12-block-infill-audit.json',report);dump(out/'v12-graded-roads.json',rd);dump(out/'v12-asset-catalog.json',cat);print(json.dumps(report,indent=2,default=lambda v:v.item()),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('terrain',type=Path);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.terrain,a.source,a.output)
