"""Independently verify every signal against the corrected sidewalk mesh and graph."""
import collections,json,math,sys
from pathlib import Path
import numpy as np
import shapely as s
from scipy.spatial import cKDTree
from v12_signal_layout import sidewalk_tile,RADIUS,SIZE

def audit(roadsfile,paving,signals):
 roads=json.loads(roadsfile.read_text())['roads'];by={r['id']:r for r in roads};degree=collections.Counter(k for r in roads for k in (r['a'],r['b']));m=json.loads((signals/'manifest.json').read_text());seen=set();points=[];max_error=0.;max_heading=0.;min_clearance=float('inf');n=0
 for entry in m['files']:
  rows=json.loads((signals/entry['file']).read_text());assert len(rows)==entry['count'];x0,_,z0=entry['origin'];o,t,polys,tree=sidewalk_tile(paving/f'paving-{x0//SIZE}-{z0//SIZE}.glb');assert o==entry['origin']
  for node,edge,x,y,z,heading in rows:
   assert degree[node]>=3 and (node,edge) not in seen;seen.add((node,edge));r=by[edge];assert node in (r['a'],r['b']);a,b=np.array(r['points'][0]),np.array(r['points'][-1]);d=(b-a if node==r['a'] else a-b)[[0,2]];err=abs(math.atan2(math.sin(heading-math.atan2(d[0],d[1])),math.cos(heading-math.atan2(d[0],d[1]))));max_heading=max(max_heading,err);assert err<1e-10
   u,v=x-x0,z-z0;p=s.Point(u,v);disc=s.buffer(p,RADIUS,quad_segs=8);ids=tree.query(disc,predicate='intersects');assert s.covers(s.union_all(polys[ids]),disc);ids=tree.query(p,predicate='intersects');tri=t[ids];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);h=tri[:,0,1]-(normal[:,0]*(u-tri[:,0,0])+normal[:,2]*(v-tri[:,0,2]))/normal[:,1];error=float(abs(y-h.max()));assert error<1e-8;max_error=max(max_error,error);points.append([x,z]);n+=1
 missing={tuple(r) for r in json.loads((signals/'missing.json').read_text())};selected=set(m['controlledNodes']) if m.get('policyVersion')==1 else {node for node in degree if degree[node]>=3};expected={(node,r['id']) for r in roads for node in (r['a'],r['b']) if node in selected};assert len(seen)==m['placed'] and len(missing)==m['missing'] and not seen&missing and seen|missing==expected
 if m.get('policyVersion')==1:
  major={node for r in roads if r['lanes']==4 for node in (r['a'],r['b'])};assert selected<=major and not missing and len(selected)==m['controlledJunctions'];positions={node:p for r in roads for node,p in ((r['a'],r['points'][0]),(r['b'],r['points'][-1]))};centers=[(positions[node][0],positions[node][2]) for node in selected];assert len(centers)<2 or cKDTree(centers).query(centers,k=2)[0][:,1].min()>=m['minSpacingM']-1e-8
 distances=cKDTree(points).query(points,k=2)[0][:,1] if len(points)>1 else np.array([float('inf')]);assert distances.min()>=.9-1e-8
 report=dict(verified=n,missing=len(missing),tiles=len(m['files']),minimumPoleSpacingM=float(distances.min()) if len(points)>1 else None,maxHeightErrorM=max_error,maxHeadingErrorRadians=max_heading,footprintRadiusM=RADIUS)
 (signals/'geometry-audit.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
if __name__=='__main__':audit(*map(Path,sys.argv[1:4]))
