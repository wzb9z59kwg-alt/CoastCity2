"""Validate simulated vehicle center and footprint corners against actual asphalt triangles."""
import argparse,json,collections
from pathlib import Path
import numpy as np,shapely as s
from shapely import STRtree
from v12_grade_integrated import parts

def audit(paving,poses):
 rows=json.loads(poses.read_text());points=np.asarray([[p['center'],*p['corners']] for p in rows],float).reshape(-1,2);tile=np.floor(points/512).astype(int);groups=collections.defaultdict(list)
 for i,(x,z) in enumerate(tile):groups[x,z].append(i)
 ok=np.zeros(len(points),bool);heights=np.full(len(points),np.nan)
 for (x,z),ids in groups.items():
  p=paving/f'paving-{x}-{z}.glb'
  if not p.exists():continue
  origin,ps=parts(p);t=ps['Asphalt'][1];xz=t[:,:,[0,2]];poly=s.polygons(xz);tree=STRtree(poly);local=points[ids]-[x*512,z*512];j,i=tree.query(s.points(local),predicate='intersects');v=t[i];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);q=local[j];h=v[:,0,1]-(n[:,0]*(q[:,0]-v[:,0,0])+n[:,2]*(q[:,1]-v[:,0,2]))/n[:,1];idx=np.asarray(ids)[j];ok[idx]=True;heights[idx]=h
 bad=np.flatnonzero(~ok);badrows=sorted(set(bad//5));report=dict(poses=len(rows),points=len(points),tiles=len(groups),pointsOutsideAsphalt=len(bad),posesOutsideAsphalt=len(badrows),centersOutside=int((bad%5==0).sum()),turnPosesOutside=sum(rows[i]['turn'] for i in badrows),examples=[dict(row=int(i),**rows[i]) for i in badrows[:10]])
 print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paving',type=Path);p.add_argument('poses',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(audit(a.paving,a.poses),indent=2))
