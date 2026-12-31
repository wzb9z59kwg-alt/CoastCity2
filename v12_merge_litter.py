"""Preserve all original detail rows and append non-overlapping validated litter rows."""
import argparse,collections,hashlib,json,math
from pathlib import Path
from scipy.spatial import cKDTree
import numpy as np

def main(root):
 old=root/'details/placements';new=root/'dense-details/placements';out=root/'litter/placements';out.mkdir(parents=True,exist_ok=True)
 cat=json.loads((root/'details/catalog.json').read_text())['catalog'];r=np.array([a['radius'] for a in cat]);om=json.loads((old/'manifest.json').read_text());nm=json.loads((new/'manifest.json').read_text());rows=collections.defaultdict(list);oldrows=[];newrows=[]
 for m,p,target in [(om,old,oldrows),(nm,new,newrows)]:
  for f in m['files']:
   for a in json.loads((p/f['file']).read_text()):target.append(a)
 assert len(oldrows)==om['details'] and len(newrows)==nm['details']
 pts=np.array([[a[1],a[3]] for a in oldrows]);rs=r[[a[0] for a in oldrows]];tree=cKDTree(pts);accepted=[]
 for a in newrows:
  p=np.array([a[1],a[3]]);ids=tree.query_ball_point(p,r[a[0]]+rs.max()+.03)
  if any(np.linalg.norm(pts[i]-p)<rs[i]+r[a[0]]+.03 for i in ids):continue
  accepted.append(a)
 final=oldrows+accepted;p=np.array([[a[1],a[3]] for a in final]);ra=r[[a[0] for a in final]];pairs=cKDTree(p).query_pairs(2*ra.max()+.03,output_type='ndarray');dist=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1);assert not np.any(dist<ra[pairs[:,0]]+ra[pairs[:,1]]+.03-1e-8)
 for a in final:rows[math.floor(a[1]/512),math.floor(a[3]/512)].append(a)
 files=[];counts=collections.Counter();kinds=collections.Counter()
 for (i,j),q in sorted(rows.items()):
  name=f'details-{i}-{j}.json';b=json.dumps(q,separators=(',',':'),allow_nan=False).encode();(out/name).write_bytes(b);files.append(dict(file=name,key=f'{i},{j}',origin=[i*512,0,j*512],count=len(q),sha256=hashlib.sha256(b).hexdigest()));counts.update('sidewalk' if a[-1]==0 else 'asphalt' for a in q);kinds.update(cat[a[0]]['kind'] for a in q)
 m=dict(tileSize=512,allowRoadLitter=True,details=len(final),original=len(oldrows),added=len(accepted),rejectedOverlap=len(newrows)-len(accepted),variants=len({a[0] for a in final}),counts=dict(counts),kinds=dict(kinds),surfaceOffsetM=.002,files=files);(out/'manifest.json').write_text(json.dumps(m,separators=(',',':')));print({k:v for k,v in m.items() if k not in ('files','kinds')});print('Cigarettes',sum(v for k,v in kinds.items() if k in ('Zigarettenfilter','cigarette_butt')))
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
