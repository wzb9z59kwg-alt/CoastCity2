"""Independent global vegetation footprint and source-terrain audit."""
import collections,hashlib,json,sys
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from matplotlib.tri import Triangulation,LinearTriInterpolator
from v12_tree_layout import frontage_footprints
from v12_source_geometry import load_mainland

def audit(mapfile,roadsfile,frontage,trees):
 c=json.loads((trees/'catalog.json').read_text())['catalog'];r=np.array([a['radius'] for a in c]);root=trees/'placements';m=json.loads((root/'manifest.json').read_text());rr=[]
 for entry in m['files']:
  raw=(root/entry['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==entry['sha256'];a=np.asarray(json.loads(raw),float);assert len(a)==entry['count'] and np.isfinite(a).all() and (np.floor(a[:,1]/512)==entry['origin'][0]/512).all() and (np.floor(a[:,3]/512)==entry['origin'][2]/512).all();rr.append(a)
 a=np.concatenate(rr);ids=a[:,0].astype(int);assert np.array_equal(a[:,0],ids) and set(ids)==set(range(201)) and len(a)==m['trees'];p=a[:,[1,3]];radius=r[ids];pairs=cKDTree(p).query_pairs(float(2*radius.max()+.8),output_type='ndarray');gaps=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1)-radius[pairs[:,0]]-radius[pairs[:,1]];assert (gaps>=.8-1e-8).all()
 roads=json.loads(roadsfile.read_text())['roads'];lines=s.linestrings(np.array([[q['points'][0][::2],q['points'][-1][::2]] for q in roads]));rt=STRtree(s.buffer(lines,[q['width']/2+q['sidewalk']+.3 for q in roads],quad_segs=8));bt=STRtree(frontage_footprints(frontage));v,f=load_mainland(mapfile);h=LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1]);maxerr=0.;roads_hits=0;building_hits=0;water=0;angles=np.arange(8)*np.pi/4;offset=np.c_[np.cos(angles),np.sin(angles)]
 for i in range(0,len(a),12000):
  pp=p[i:i+12000];rad=radius[i:i+12000];disc=s.buffer(s.points(pp),rad+.4,quad_segs=8);roads_hits+=rt.query(disc,predicate='intersects').shape[1];building_hits+=bt.query(disc,predicate='intersects').shape[1];height=np.ma.filled(h(pp[:,0],pp[:,1]),np.nan);maxerr=max(maxerr,float(np.max(np.abs(height-a[i:i+12000,2]))));q=pp[:,None,:]+(rad+.4)[:,None,None]*offset[None,:,:];g=np.ma.filled(h(q[:,:,0],q[:,:,1]),np.nan);water+=int((~np.isfinite(g).all(1)|(g.min(1)<=.3)).sum())
 assert roads_hits==building_hits==water==0 and maxerr<1e-6
 report=dict(trees=len(a),variants=len(set(ids)),tiles=len(m['files']),roadOrSidewalkOverlaps=roads_hits,buildingOverlaps=building_hits,waterOrInvalidCanopyProbes=water,treeOverlaps=0,minCanopyGapM=float(gaps.min()),maxGroundErrorM=maxerr,forest=int(a[:,-1].sum()),urban=int(len(a)-a[:,-1].sum()),scope='Conservative projected canopy and sampled terrain; not dynamic branch collision or true forest ecology')
 (root/'audit.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
if __name__=='__main__':audit(*map(Path,sys.argv[1:5]))
