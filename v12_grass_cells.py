"""1 m grass availability masks derived from exact world geometry, not painted pixels.
Every accepted cell including a 7.5 cm margin is inside one original terrain face
and outside all building, paving (including curbs), plaza and parking surfaces.
The original blade model is not simplified or changed by this process.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np,shapely as s
from shapely import STRtree
from v12_plaza_layout import footprint,surfaces
from v12_source_geometry import load_mainland
SIZE=512;MARGIN=.075

def build(root,mapfile,out):
 out.mkdir(exist_ok=True,parents=True);pm=json.loads((root/'paving/manifest.json').read_text());bm=json.loads((root/'frontage/manifest.json').read_text());cat=json.loads((root/'frontage/catalog.json').read_text());blocks=[];tiles={tuple(f['origin'][::2]) for f in pm['files']};near=s.union_all([s.box(x-30,z-30,x+SIZE+30,z+SIZE+30) for x,z in tiles])
 for f in bm['files']:
  x,_,z=f['origin']
  if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):blocks.extend(footprint(r,cat[r[0]]) for r in json.loads((root/'frontage'/f['file']).read_text()))
 for f in pm['files']:
  o,parts=surfaces(root/'paving'/f['file']);blocks.extend(s.polygons(np.concatenate(list(parts.values()))[:,:,[0,2]]+np.asarray(o)[[0,2]]))
 for name in ('plazas','parking'):
  for f in json.loads((root/name/'manifest.json').read_text())['files']:blocks.extend(s.Polygon(q['polygon']) for q in f['sites'])
 obstacle=STRtree(blocks);v,faces=load_mainland(mapfile);tri=v[faces];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);good=(np.abs(n[:,1])>1e-8)&(np.hypot(n[:,0],n[:,2])/np.maximum(np.abs(n[:,1]),1e-12)<.30);tri=tri[good];n=n[good];tt=STRtree(s.polygons(tri[:,:,[0,2]]));files=[];count=0
 for x,z in sorted(tiles):
  # Include only fully verified cells, rejecting a narrow strip at terrain triangle seams.
  i,j=np.indices((SIZE,SIZE));px=x+i.ravel();pz=z+j.ravel();box=s.box(px-MARGIN,pz-MARGIN,px+1+MARGIN,pz+1+MARGIN);bad=np.zeros(len(box),bool);bad[obstacle.query(box,predicate='intersects')[0]]=True;idx=np.flatnonzero(~bad);q,k=tt.query(box[idx],predicate='within');u,first=np.unique(q,return_index=True);ids=idx[u];src=k[first];a=tri[src,0];nn=n[src];dx=-nn[:,0]/nn[:,1];dz=-nn[:,2]/nn[:,1];y=a[:,1]+dx*(px[ids]-a[:,0])+dz*(pz[ids]-a[:,2]);ok=(y+np.minimum(dx,0)+np.minimum(dz,0)>.30)&np.isfinite(y);ids=ids[ok];arr=np.full((SIZE*SIZE,3),np.nan,dtype='<f4');arr[ids]=np.c_[y[ok]+.006,dx[ok],dz[ok]];name=f'grass-cells-{x//SIZE}-{z//SIZE}.bin';raw=arr.tobytes();(out/name).write_bytes(raw);count+=len(ids);files.append(dict(key=f'{x//SIZE},{z//SIZE}',origin=[x,0,z],file=name,cells=len(ids),sha256=hashlib.sha256(raw).hexdigest()));print(name,len(ids),flush=True)
 m=dict(tileSize=SIZE,cellSize=1,radius=10,margin=MARGIN,cells=count,files=files,asset='grass/Wurst_City_Gras_10x10.glb');(out/'manifest.json').write_text(json.dumps(m,separators=(',',':')));print('Validated grass cells',count)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('map',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.root,a.map,a.out)
