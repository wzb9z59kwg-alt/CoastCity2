"""Deterministic mainland tree planting using all original tree variants and real terrain.
Reject the full conservative canopy footprint against road/sidewalk and building footprints.
Military and airfield exclusions follow the previously approved approximate road-generator zones.
"""
import argparse,collections,hashlib,json,math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from matplotlib.tri import Triangulation,LinearTriInterpolator
from v12_source_geometry import load_mainland
from v12_densify import footprints
SIZE=512

def frontage_footprints(root):
 c=json.loads((root/'catalog.json').read_text());m=json.loads((root/'manifest.json').read_text());return np.concatenate([footprints(json.loads((root/f['file']).read_text()),c) for f in m['files']])

def generate(mapfile,roadsfile,frontage,trees):
 catalog=json.loads((trees/'catalog.json').read_text())['catalog'];assert len(catalog)==201
 radii=np.array([a['radius'] for a in catalog]);v,f=load_mainland(mapfile);h=LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1]);bounds=v[:,[0,2]];lo=bounds.min(0);hi=bounds.max(0)
 roads=json.loads(roadsfile.read_text())['roads'];lines=s.linestrings(np.array([[r['points'][0][::2],r['points'][-1][::2]] for r in roads]));rt=STRtree(s.buffer(lines,[r['width']/2+r['sidewalk']+.3 for r in roads],quad_segs=8));bt=STRtree(frontage_footprints(frontage));rng=np.random.default_rng(1262037)
 # Jittered samples with spatially varying planting probability. Wider natural spaces get clusters.
 step=32.;xs=np.arange(lo[0],hi[0],step);zs=np.arange(lo[1],hi[1],step);xx,zz=np.meshgrid(xs,zs);pts=np.c_[xx.ravel(),zz.ravel()]+rng.uniform(-13,13,(xx.size,2));x,z=pts.T
 mountain=(x<17600)&(z>-16900);military=(x>28500)&(x<35200)&(z>-11200);airport=(x>27000)&(x<36500)&(z>-23000)&(z<-19700);g=np.ma.filled(h(x,z),np.nan)
 forest=(mountain|(g>200));density=np.clip(.5+.18*np.sin(x/260+z/390)+.16*np.sin(x/670-z/310),.14,.90);prob=np.where(forest,np.clip(density+.28,.5,1.),density);keep=np.isfinite(g)&(g>1.)&(g<1700)&~military&~airport&(rng.random(len(pts))<prob)
 pts=pts[keep];g=g[keep];forest=forest[keep];ids=rng.integers(0,len(catalog),len(pts));yaw=rng.uniform(-math.pi,math.pi,len(pts));radius=radii[ids];accepted=[];rejected=collections.Counter();angles=np.arange(8)*math.pi/4;offset=np.c_[np.cos(angles),np.sin(angles)]
 for start in range(0,len(pts),12000):
  p=pts[start:start+12000];r=radius[start:start+12000];gg=g[start:start+12000];rr=r+.4;discs=s.buffer(s.points(p),rr,quad_segs=8);bad=np.zeros(len(p),bool);q=rt.query(discs,predicate='intersects')[0];bad[q]=True;rejected['roadOrSidewalk']+=len(np.unique(q));valid=np.flatnonzero(~bad);q=bt.query(discs[valid],predicate='intersects')[0];bad[valid[q]]=True;rejected['building']+=len(np.unique(q));valid=np.flatnonzero(~bad)
  pp=p[valid,None,:]+rr[valid,None,None]*offset[None,:,:];hg=np.ma.filled(h(pp[:,:,0],pp[:,:,1]),np.nan);trunk=p[valid,None,:]+.5*offset[None,:,:];ht=np.ma.filled(h(trunk[:,:,0],trunk[:,:,1]),np.nan);ok=np.isfinite(hg).all(1)&(hg.min(1)>.3)&np.isfinite(ht).all(1)&(np.ptp(ht,axis=1)<.65);rejected['terrain']+=int((~ok).sum());accepted.extend((valid[ok]+start).tolist())
 accepted=np.array(accepted,dtype=int);p=pts[accepted];r=radius[accepted];# Greedy rejection using actual canopy circle radii, no overlapping trees.
 pairs=cKDTree(p).query_pairs(float(2*r.max()+.8),output_type='ndarray');dist=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1);pairs=pairs[dist<(r[pairs[:,0]]+r[pairs[:,1]]+.8)];adj=collections.defaultdict(list)
 for i,j in pairs:adj[int(min(i,j))].append(int(max(i,j)))
 blocked=np.zeros(len(p),bool);selected=[]
 for i in range(len(p)):
  if not blocked[i]:selected.append(i);blocked[adj[i]]=True
 rejected['otherTree']=len(p)-len(selected);idx=accepted[np.asarray(selected,int)];rows=[];chunks=collections.defaultdict(list)
 for i in idx:
  x,z=pts[i];row=[int(ids[i]),float(x),float(g[i]),float(z),float(yaw[i]),int(forest[i])];chunks[math.floor(x/SIZE),math.floor(z/SIZE)].append(row);rows.append(row)
 assert len({r[0] for r in rows})==201;files=[];out=trees/'placements';out.mkdir(exist_ok=True)
 for (x,z),rr in sorted(chunks.items()):
  name=f'trees-{x}-{z}.json';b=json.dumps(rr,separators=(',',':'),allow_nan=False).encode();(out/name).write_bytes(b);files.append(dict(file=name,key=f'{x},{z}',origin=[x*SIZE,0,z*SIZE],count=len(rr),sha256=hashlib.sha256(b).hexdigest()))
 result=dict(tileSize=SIZE,trees=len(rows),variants=201,forest=sum(r[-1] for r in rows),urban=sum(not r[-1] for r in rows),candidateCount=len(pts),rejected=dict(rejected),maxRadius=float(radii.max()),files=files);(out/'manifest.json').write_text(json.dumps(result,separators=(',',':')));print({k:v for k,v in result.items() if k!='files'},flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('map',type=Path);p.add_argument('roads',type=Path);p.add_argument('frontage',type=Path);p.add_argument('trees',type=Path);a=p.parse_args();generate(a.map,a.roads,a.frontage,a.trees)
