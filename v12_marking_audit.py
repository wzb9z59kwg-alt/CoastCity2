"""Check every exported paint triangle against its source asphalt plane."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_markings import asphalt
from v12_source_geometry import glb

def audit(paving,marking):
 manifest=json.loads((marking/'manifest.json').read_text());count=0;worst=0.;degen=0
 for f in manifest['files']:
  origin,src=asphalt(paving/f['file'].replace('marking-','paving-'));d,b=glb(marking/f['file']);assert np.allclose(origin,d['nodes'][0]['translation']);a=d['accessors'][d['meshes'][0]['primitives'][0]['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];t=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float);assert len(t)==f['triangles'];p=s.polygons(src[:,:,[0,2]]);tree=STRtree(p);xz=t[:,:,[0,2]];pairs=tree.query(s.points(xz.mean(1)),predicate='intersects');assert len(set(pairs[0]))==len(t)
  j,i=pairs;src0=src[i];normal=np.cross(src0[:,1]-src0[:,0],src0[:,2]-src0[:,0]);q=xz[j];y=src0[:,0,1,None]-(normal[:,0,None]*(q[:,:,0]-src0[:,0,0,None])+normal[:,2,None]*(q[:,:,1]-src0[:,0,2,None]))/normal[:,1,None];err=np.max(np.abs(t[j,:,1]-y-.018),axis=1);best=np.full(len(t),np.inf);np.minimum.at(best,j,err);worst=max(worst,float(best.max()));assert best.max()<.003, best.max();n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);degen+=int((n[:,1]<=0).sum());count+=len(t)
 assert degen==0 and count==manifest['triangles'];r=dict(tiles=manifest['tiles'],triangles=count,worstHeightErrorM=worst,degenerateOrDownward=degen);print(r);(marking/'audit.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]))
