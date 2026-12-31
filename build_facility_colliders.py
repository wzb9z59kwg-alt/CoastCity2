"""Offline geometry-derived facility wall slices, not room/vertical-floor collision.
Index every segment's expanded footprint into all overlapped 512m tiles.
"""
from pathlib import Path
import math,json,sys,gzip
from collections import defaultdict
import numpy as np
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import AIR_CENTER,HARBOR_CENTER
HERE=Path(__file__).parent
DT=np.dtype([('p','<i2',(3,3)),('rgb','u1',(3,))])
def slices(raw,center):
    a=np.frombuffer(raw,dtype=DT)['p']
    ys=a[:,:,1]
    # Human-height section, 1.10m above base ground (original source units cm).
    f=(ys.min(1)<110)&(ys.max(1)>110)
    a=a[f].astype(np.float64)/[10,100,10]
    if not len(a):return []
    u=a[:,1]-a[:,0];v=a[:,2]-a[:,0];N=np.cross(u,v);L=np.linalg.norm(N,axis=1)
    f=(L>1e-5)&(np.abs(N[:,1])<.50*L)
    a=a[f];ys=a[:,:,1]
    hit=[]
    for i,j in [(0,1),(1,2),(2,0)]:
        p=a[:,i];q=a[:,j];dy=q[:,1]-p[:,1]
        ok=((p[:,1]<=1.1)&(q[:,1]>1.1))|((q[:,1]<=1.1)&(p[:,1]>1.1))
        t=np.divide(1.1-p[:,1],dy,out=np.zeros_like(dy),where=np.abs(dy)>1e-10)
        value=p[:,[0,2]]+(q[:,[0,2]]-p[:,[0,2]])*t[:,None]
        value[~ok]=np.nan;hit.append(value)
    hit=np.stack(hit,axis=1)
    output=[]
    for r in hit:
        pts=r[np.isfinite(r[:,0])]
        if len(pts)!=2:continue
        p,q=pts;d=np.linalg.norm(p-q)
        if d<.28:continue
        # Round to 5cm, much finer than source quantization of XZ (10cm).
        ends=tuple(sorted((tuple(np.round((p+center)*20).astype(int)),tuple(np.round((q+center)*20).astype(int)))))
        if ends[0]!=ends[1]:output.append(ends)
    return output
def main(root):
    root=Path(root);segments=set();counts={}
    for name,center,files,prefix in [('airport',AIR_CENTER,sorted(root.glob('wc_airport_v4_*.pack')),''),('harbor',HARBOR_CENTER,[root/'wc_landmarks.pack'],'harbor/')]:
        old=len(segments)
        for f in files:
            base,idx=pack_index(f)
            for k,(off,length,n) in idx.items():
                if prefix and not k.startswith(prefix):continue
                with f.open('rb') as s:s.seek(base+off);raw=gzip.decompress(s.read(length))
                segments.update(slices(raw,np.asarray(center)))
        counts[name]=len(segments)-old
    tiles=defaultdict(list)
    for (a,b) in sorted(segments):
        x,z=a[0]/20,a[1]/20;X,Z=b[0]/20,b[1]/20;pad=.26
        for i in range(math.floor((min(x,X)-pad)/512),math.floor((max(x,X)+pad)/512)+1):
            for j in range(math.floor((min(z,Z)-pad)/512),math.floor((max(z,Z)+pad)/512)+1):tiles[f'{i}/{j}'].append([x,z,X,Z])
    output={'schema':'wc-facility-wall-slices-v1','height':1.1,'halfWidth':.18,'counts':counts,'tiles':dict(tiles)}
    raw=json.dumps(output,separators=(',',':')).encode();(HERE/'wc_facility_colliders.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    print('Generated unique conservative wall segment slices:',counts,'tile references',sum(map(len,tiles.values())),'json bytes',len(raw))
if __name__=='__main__':main(sys.argv[1])
