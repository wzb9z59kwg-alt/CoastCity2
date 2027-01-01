"""Offline deterministic V14 street frontage infill. Original map stays immutable.
Requires numpy, scipy, matplotlib for generation only; game server has no extra dependencies.
"""
from pathlib import Path
from collections import defaultdict, Counter
import sys, gzip, json, math, hashlib, time
import numpy as np
from scipy.spatial import cKDTree
from matplotlib.path import Path as PolyPath
ROOT=Path(__file__).resolve().parent
MAP=ROOT/'wc_world_v14.json.gz'

def on_land(points, land):
    out=np.zeros(len(points),bool)
    for tri in land:
        lo=tri.min(axis=0);hi=tri.max(axis=0)
        idx=np.flatnonzero(~out & (points[:,0]>=lo[0]) & (points[:,0]<=hi[0]) & (points[:,1]>=lo[1]) & (points[:,1]<=hi[1]))
        if len(idx):out[idx]=PolyPath(np.vstack([tri,tri[0]])).contains_points(points[idx],radius=1e-5)
    return out

def box(x,z,a,w,d):
    c=math.cos(a);s=math.sin(a); return (x,z,c,s,w/2,d/2)

def overlap(a,b,pad=.12):
    x,z,c,s,w,d=a;X,Z,C,S,W,D=b;X-=x;Z-=z
    # SAT on both oriented rectangles' axes. Small minimum separation avoids z-fighting.
    cc=abs(c*C+s*S);ss=abs(c*S-s*C)
    return not (abs(X*c-Z*s)>=w+W*cc+D*ss+pad or abs(X*s+Z*c)>=d+W*ss+D*cc+pad or abs(X*C-Z*S)>=W+w*cc+d*ss+pad or abs(X*S+Z*C)>=D+w*ss+d*cc+pad)

def road_hit(o,road,extra=2.0):
    x,z,c,s,w,d=o;ax,az,bx,bz,rw=road;ax-=x;az-=z;bx-=x;bz-=z
    A=(ax*c-az*s,ax*s+az*c);B=(bx*c-bz*s,bx*s+bz*c);mar=rw/2+extra
    lim=(w+mar,d+mar);lo,hi=0.,1.
    for a,b,v in zip(A,B,lim):
        dv=b-a
        if abs(dv)<1e-10:
            if abs(a)>v:return False
        else:
            p=(-v-a)/dv;q=(v-a)/dv;lo=max(lo,min(p,q));hi=min(hi,max(p,q))
            if lo>hi:return False
    return True

class Boxes:
    def __init__(self):self.grid=defaultdict(list);self.items=[]
    @staticmethod
    def keys(o,pad=.15):
        x,z,c,s,w,d=o;rx=abs(c)*w+abs(s)*d+pad;rz=abs(s)*w+abs(c)*d+pad
        return [(X,Z) for X in range(math.floor((x-rx)/16),math.floor((x+rx)/16)+1) for Z in range(math.floor((z-rz)/16),math.floor((z+rz)/16)+1)]
    def add(self,o):
        idx=len(self.items);self.items.append(o)
        for k in self.keys(o):self.grid[k].append(idx)
    def hit(self,o):
        seen=set()
        for k in self.keys(o):
            for i in self.grid.get(k,()):
                if i in seen:continue
                seen.add(i)
                if overlap(o,self.items[i]):return True
        return False

def coverage(roads, rows, meta):
    # Sample actual street centerline every segment and separately measure each side.
    # Only ordinary urban segments already served by a building are counted.
    A=roads[:,:2]/100;B=roads[:,3:5]/100;M=(A+B)/2;du=B-A;L=np.linalg.norm(du,axis=1);u=du/L[:,None];n=np.stack([-u[:,1],u[:,0]],1)
    H=rows[:,1:3]/100;tree=cKDTree(H);ids=tree.query_ball_point(M,40);counts=np.zeros((len(M),2),bool)
    widths=np.asarray(meta[rows[:,0],2],float)*rows[:,4]/10000;depths=np.asarray(meta[rows[:,0],4],float)*rows[:,5]/10000
    a=rows[:,3]/100000;vx=np.stack([np.cos(a),-np.sin(a)],1);vz=np.stack([np.sin(a),np.cos(a)],1)
    for i,inds in enumerate(ids):
        if not len(inds):continue
        inds=np.array(inds);v=H[inds]-M[i];along=v@u[i];side=v@n[i];half_u=np.abs(vx[inds]@u[i])*widths[inds]/2+np.abs(vz[inds]@u[i])*depths[inds]/2;half_n=np.abs(vx[inds]@n[i])*widths[inds]/2+np.abs(vz[inds]@n[i])*depths[inds]/2
        # A facade/footprint must actually be alongside this segment, not merely nearby.
        valid=(np.abs(along)<L[i]/2+half_u)&(np.abs(side)-half_n<roads[i,6]/200+5)&(np.abs(side)>roads[i,6]/200+1)
        counts[i]=[np.any(valid&(side<0)),np.any(valid&(side>0))]
    return counts

def main():
    started=time.time();raw=MAP.read_bytes();doc=json.loads(gzip.decompress(raw));meta=np.asarray(doc['meta'],object);rows=np.asarray(doc['rows'],dtype=np.int64);roads=np.asarray(doc['roads'],dtype=np.int64);land=np.asarray(doc['land'],float)/100
    p=rows[:,1:3]/100;orig_tree=cKDTree(p)
    A=roads[:,:2]/100;B=roads[:,3:5]/100;M=(A+B)/2;length=np.linalg.norm(B-A,axis=1);width=roads[:,6]/100
    near=orig_tree.query(M)[0];urban=(roads[:,7]==0)&(width>=5)&(width<=25)&(length>=7)&(length<=40)&(near<30)
    R=np.flatnonzero(urban);print('urban segments',len(R),flush=True)
    # Use both 1/4 and 3/4 positions on 17.7 m segments, a continuous 8.8 m frontage cadence.
    # Keep road graph, existing model placements, shorelines, and landmarks unchanged.
    ar=np.repeat(R,4);side=np.tile([-1,1,-1,1],len(R));fraction=np.tile([.25,.25,.75,.75],len(R));small=length[ar]<13;keep=~small|(fraction==.25);ar=ar[keep];side=side[keep];fraction=np.where(small[keep],.5,fraction[keep]);
    u=(B[ar]-A[ar])/length[ar,None];n=np.stack([-u[:,1],u[:,0]],1)*side[:,None];front=A[ar]+(B[ar]-A[ar])*fraction[:,None];angle=np.arctan2(-n[:,0],-n[:,1]);
    house_ids=np.flatnonzero(meta[:,1]=='house');# Use only source models actually registered in this map.
    house_ids=np.intersect1d(house_ids,np.unique(rows[:,0]));
    # Stable model variation per frontage, never mirror an identical facade intentionally.
    seed=(ar.astype(np.uint64)*np.uint64(2246822519)+((side+1)*137).astype(np.uint64)+(fraction*1000).astype(np.uint64)*np.uint64(2654435761))%np.uint64(4294967296)
    mid=house_ids[(seed%len(house_ids)).astype(int)];depth=np.asarray(meta[mid,4],float);native_w=np.asarray(meta[mid,2],float);
    target_w=np.minimum(8.45,np.maximum(6.6,length[ar]/np.where(length[ar]<13,1,2)-.30));target_w*=.96+.04*(seed%101)/100
    # Keep model depth unchanged unless a particularly deep model would cause avoidable crowding.
    target_d=np.clip(depth,7.2,11.8);sx=np.rint(target_w/native_w*10000).astype(int);sz=np.rint(target_d/depth*10000).astype(int);target_w=native_w*sx/10000;target_d=depth*sz/10000
    center=front+n*(width[ar]/2+2.55+target_d/2)[:,None];xy=np.rint(center*100).astype(np.int64);center=xy/100;ai=np.rint(angle*100000).astype(np.int64);angle=ai/100000
    cand=np.column_stack([mid,xy,ai,sx,sz]);orig_dist=orig_tree.query(center)[0];keep=orig_dist>=3.8
    # All four corners and the facade center must remain on the existing island.
    idx=np.flatnonzero(keep);c=np.cos(angle[idx]);s=np.sin(angle[idx]);C=center[idx];valid=np.ones(len(idx),bool)
    for w,d in [(-1,-1),(1,-1),(-1,1),(1,1),(0,-1),(0,0)]:
        a=(target_w[idx]/2+.10)*w;b=(target_d[idx]/2+.10)*d;P=C+np.stack([c*a+s*b,-s*a+c*b],1);valid&=on_land(P,land)
    keep[idx]&=valid
    # No building in airport, stunt park, harbor or their approaches.
    for cx,cz,rx,rz in [(13461,10095,950,2100),(18600,-2133.33,400,280),(15000,-8200,320,240)]:keep&=~((np.abs(center[:,0]-cx)<rx+15)&(np.abs(center[:,1]-cz)<rz+15))
    idx=np.flatnonzero(keep);print('candidate count after land and original centre rejection',len(idx),flush=True)
    # Spatial road index; very long noncity segments are checked separately.
    normal=np.flatnonzero(length<80);long=np.flatnonzero(length>=80);road_tree=cKDTree(M[normal]);rn=road_tree.query_ball_point(center[idx],72)
    roadinfo=np.column_stack([A,B,width]).tolist();boxes=Boxes()
    for row in rows:
        i,x,z,a,sx0,sz0=map(int,row);boxes.add(box(x/100,z/100,a/100000,float(meta[i,2])*sx0/10000,float(meta[i,4])*sz0/10000))
    add=[];reasons=Counter()
    # Round-robin orientation is deterministic (stable original road order). Exact collision with imported and new footprints.
    for k,i in enumerate(idx):
        o=box(*center[i],angle[i],target_w[i],target_d[i]);
        if boxes.hit(o):reasons['building_overlap']+=1;continue
        # Preselect short nearby segments then exact oriented rectangle / road-corridor test.
        if any(road_hit(o,roadinfo[normal[j]]) for j in rn[k]) or any(road_hit(o,roadinfo[j]) for j in long):reasons['road_or_sidewalk']+=1;continue
        boxes.add(o);add.append(cand[i].tolist())
        if len(add)%20000==0:print('placed',len(add),'elapsed',round(time.time()-started,1),flush=True)
    added=np.asarray(add,dtype=np.int64);print('placed',len(add),reasons,flush=True)
    before=coverage(roads[R],rows,meta);after=coverage(roads[R],np.concatenate([rows,added],axis=0),meta);eligible=before.any(axis=1);report={'source_sha256':hashlib.sha256(raw).hexdigest(),'original_buildings':len(rows),'added_buildings':len(add),'total_buildings':len(rows)+len(add),'urban_road_segments':int(eligible.sum()),'both_sides_before':int(before[eligible].all(axis=1).sum()),'both_sides_after':int(after[eligible].all(axis=1).sum()),'at_least_one_side_after':int(after[eligible].any(axis=1).sum()),'rejected':dict(reasons),'sidewalk_width_m':2.0,'minimum_frontage_setback_m':.55}
    data={'version':1,'report':report,'rows':add};(ROOT/'wc_world_frontages.json.gz').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),compresslevel=9,mtime=0));print(report,flush=True)
if __name__=='__main__':main()
