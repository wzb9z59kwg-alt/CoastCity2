"""Continuous original-blade coverage on verified grass terrain. 4x4 edge masks.
A cell stores terrain plane at its southwest corner and a 16-bit mask.
No grass on building, road, curb, plaza, or current shop parking surfaces.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_plaza_layout import footprint, surfaces
from v12_source_geometry import load_mainland
SIZE=512; MARGIN=.075; SUB=4
DT=np.dtype([('h','<f4'),('dx','<f4'),('dz','<f4'),('mask','<u2'),('pad','<u2')])

def verified_forest_tiles(root,roadsfile,requested):
 if not requested:return set()
 if roadsfile is None:raise ValueError('Full revised road graph required for forest tiles')
 roads=json.loads(roadsfile.read_text())['roads'];bm=json.loads((root/'frontage/manifest.json').read_text());trees=json.loads((root/'trees/placements/manifest.json').read_text());buildings={tuple(f['origin'][::2]) for f in bm['files']};forest={f['key']:f for f in trees['files']};result=set()
 for tx,tz in requested:
  x,z=tx*SIZE,tz*SIZE;key=f'{tx},{tz}';entry=forest.get(key)
  if (x,z) in buildings or not entry or not any(r[-1]==1 for r in json.loads((root/'trees/placements'/entry['file']).read_text())):raise ValueError('Not a verified unbuilt forest tile '+key)
  for road in roads:
   pp=road['points'];p=road['width']/2+road['sidewalk']+1
   if max(v[0] for v in pp)+p>=x and min(v[0] for v in pp)-p<=x+SIZE and max(v[2] for v in pp)+p>=z and min(v[2] for v in pp)-p<=z+SIZE:raise ValueError('Road corridor intersects forest tile '+key)
  result.add((x,z))
 return result

def terrain_tiles(mapfile):
 """Enumerate every mainland land tile, independently of road/forest manifests."""
 v,faces=load_mainland(mapfile)
 tri=v[faces]
 result=set()
 for t in tri:
  if t[:,1].max()<=.3:continue
  p=s.Polygon(t[:,[0,2]])
  if p.is_empty or p.area<=1e-8:continue
  x0,z0,x1,z1=p.bounds
  for i in range(int(np.floor(x0/SIZE)),int(np.floor(x1/SIZE))+1):
   for j in range(int(np.floor(z0/SIZE)),int(np.floor(z1/SIZE))+1):
    if p.intersection(s.box(i*SIZE,j*SIZE,(i+1)*SIZE,(j+1)*SIZE)).area>1e-8:
     result.add((i*SIZE,j*SIZE))
 return result

def build(root,mapfile,out,only=None,extra=()):
 out.mkdir(exist_ok=True,parents=True)
 pm=json.loads((root/'paving/manifest.json').read_text());bm=json.loads((root/'frontage/manifest.json').read_text());cat=json.loads((root/'frontage/catalog.json').read_text());tiles=terrain_tiles(mapfile)|set(extra);near=s.union_all([s.box(x-30,z-30,x+SIZE+30,z+SIZE+30) for x,z in tiles]);blocks=[]
 for f in bm['files']:
  x,_,z=f['origin']
  if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):blocks.extend(footprint(r,cat[r[0]]) for r in json.loads((root/'frontage'/f['file']).read_text()))
 for f in pm['files']:
  o,parts=surfaces(root/'paving'/f['file']);blocks.extend(s.polygons(np.concatenate(list(parts.values()))[:,:,[0,2]]+np.asarray(o)[[0,2]]))
 for name in ('plazas','parking'):
  for f in json.loads((root/name/'manifest.json').read_text())['files']:blocks.extend(s.Polygon(q['polygon']) for q in f['sites'])
 blocks=np.asarray(blocks,dtype=object);bt=STRtree(blocks)
 v,faces=load_mainland(mapfile);tri=v[faces];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);good=(np.abs(n[:,1])>1e-8)&(np.hypot(n[:,0],n[:,2])/np.maximum(np.abs(n[:,1]),1e-12)<=1.5);tri=tri[good];n=n[good];tp=s.polygons(tri[:,:,[0,2]]);tt=STRtree(tp);a=tri[:,0];dx=-n[:,0]/n[:,1];dz=-n[:,2]/n[:,1]
 def query(x,z):
  q,k=tt.query(s.points(x,z),predicate='intersects');h=np.full(len(x),-np.inf);hh=a[k,1]+dx[k]*(x[q]-a[k,0])+dz[k]*(z[q]-a[k,2]);np.maximum.at(h,q,hh);src=np.full(len(x),-1,dtype=np.int32);keep=hh>=h[q]-1e-8;src[q[keep]]=k[keep];return h,src
 files=[];area=full=partial=0
 for x,z in sorted(tiles):
  if only is not None and (x//SIZE,z//SIZE) not in only:continue
  ids=bt.query(s.box(x-1,z-1,x+SIZE+1,z+SIZE+1),predicate='intersects');ob=s.union_all(blocks[ids]);s.prepare(ob)
  i,j=np.indices((SIZE,SIZE));px=x+i.ravel();pz=z+j.ravel();h,src=query(px+.5,pz+.5);ok=(src>=0)&(h>.3);idx=np.flatnonzero(ok);p=src[idx];y=h[idx]-.5*(dx[p]+dz[p]);valid=(y+np.minimum(dx[p],0)+np.minimum(dz[p],0)>.3);idx=idx[valid];p=p[valid];y=y[valid]
  # Whole padded cell valid on the source triangle, OR independently sample eight points
  # across triangle seams and accept only near-coplanar joins (<= 3 cm error).
  b=s.box(px[idx]-MARGIN,pz[idx]-MARGIN,px[idx]+1+MARGIN,pz[idx]+1+MARGIN);same=s.covers(tp[p],b);seam=np.flatnonzero(~same);safe=same.copy()
  if len(seam):
   good=np.ones(len(seam),bool);q=idx[seam];k=p[seam]
   for u,w in [(-MARGIN,-MARGIN),(1+MARGIN,-MARGIN),(-MARGIN,1+MARGIN),(1+MARGIN,1+MARGIN),(.5,0),(.5,1),(0,.5),(1,.5)]:
    g,_=query(px[q]+u,pz[q]+w);good&=(g>.3)&(np.abs(g-(y[seam]+dx[k]*u+dz[k]*w))<=.03)
   safe[seam]=good
  idx=idx[safe];p=p[safe];y=y[safe];b=b[safe]
  clear=~s.intersects(ob,b);mask=np.zeros(len(idx),np.uint16);mask[clear]=65535
  border=np.flatnonzero(~clear&~s.covers(ob,b));q=idx[border]
  for u in range(SUB):
   for w in range(SUB):
    bb=s.box(px[q]+u/SUB-MARGIN,pz[q]+w/SUB-MARGIN,px[q]+(u+1)/SUB+MARGIN,pz[q]+(w+1)/SUB+MARGIN)
    mask[border]|=(~s.intersects(ob,bb)).astype(np.uint16)<<(u*SUB+w)
  arr=np.zeros(SIZE*SIZE,dtype=DT);arr['h'][idx]=y+.006;arr['dx'][idx]=dx[p];arr['dz'][idx]=dz[p];arr['mask'][idx]=mask
  count=int((mask==65535).sum());part=int(((mask>0)&(mask!=65535)).sum());bits=int(np.unpackbits(mask.view('u1')).sum());name=f'grass-coverage-{x//SIZE}-{z//SIZE}.bin';raw=arr.tobytes();(out/name).write_bytes(raw);files.append(dict(key=f'{x//SIZE},{z//SIZE}',origin=[x,0,z],file=name,full=count,partial=part,subcells=bits,sha256=hashlib.sha256(raw).hexdigest()));area+=bits/16;full+=count;partial+=part;print(name,count,part,bits/16,flush=True)
 if only is not None:return
 m=dict(version=2,tileSize=SIZE,cellSize=1,subdivisions=SUB,margin=MARGIN,stride=DT.itemsize,forestTiles=[f'{x//SIZE},{z//SIZE}' for x,z in sorted(extra)],full=full,partial=partial,areaM2=area,files=files,asset='grass/Wurst_City_Gras_10x10.glb');(out/'manifest.json').write_text(json.dumps(m,separators=(',',':')));print('coverage',full,partial,area,flush=True)
def finalize(root,out,mapfile,extra=()):
 pm=json.loads((root/'paving/manifest.json').read_text());files=[];area=full=partial=0
 for tile in sorted([dict(origin=[x,0,z]) for x,z in terrain_tiles(mapfile)|set(extra)],key=lambda t:t['origin']):
  x,_,z=tile['origin'];name=f'grass-coverage-{x//SIZE}-{z//SIZE}.bin';raw=(out/name).read_bytes()
  if len(raw)!=SIZE*SIZE*DT.itemsize:raise ValueError('Incomplete grass tile '+name)
  arr=np.frombuffer(raw,dtype=DT);mask=arr['mask'];valid=mask>0
  assert np.isfinite(arr['h'][valid]).all() and np.isfinite(arr['dx'][valid]).all() and np.isfinite(arr['dz'][valid]).all()
  count=int((mask==65535).sum());part=int((valid&(mask!=65535)).sum());bits=int(np.unpackbits(mask.copy().view('u1')).sum());files.append(dict(key=f'{x//SIZE},{z//SIZE}',origin=tile['origin'],file=name,full=count,partial=part,subcells=bits,sha256=hashlib.sha256(raw).hexdigest()));area+=bits/16;full+=count;partial+=part
 m=dict(version=2,tileSize=SIZE,cellSize=1,subdivisions=SUB,margin=MARGIN,stride=DT.itemsize,forestTiles=[f'{x//SIZE},{z//SIZE}' for x,z in sorted(extra)],full=full,partial=partial,areaM2=area,files=files,asset='grass/Wurst_City_Gras_10x10.glb');(out/'manifest.json').write_text(json.dumps(m,separators=(',',':')));print('coverage',full,partial,area,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('map',type=Path);p.add_argument('out',type=Path);p.add_argument('--tile',nargs=2,type=int,action='append');p.add_argument('--finalize',action='store_true');p.add_argument('--forest-tile',nargs=2,type=int,action='append');p.add_argument('--global-roads',type=Path);a=p.parse_args()
 extra=verified_forest_tiles(a.root,a.global_roads,a.forest_tile)
 if a.finalize:finalize(a.root,a.out,a.map,extra)
 else:build(a.root,a.map,a.out,set(map(tuple,a.tile)) if a.tile else None,extra)
