"""Place original centimetre-scale details on a single real corrected surface face.
Reject road-paint overlaps, signal foundations and ambiguous/sliver surface support.
"""
import argparse,collections,hashlib,json,math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from v12_source_geometry import glb
SIZE=512

def surfaces(path):
 d,b=glb(path);o=np.array(d['nodes'][0]['translation']);out={}
 for p in d['meshes'][0]['primitives']:
  name=d['materials'][p['material']]['name'];a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];t=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float);out[name]=t
 return o,out

def build(roadsfile,paving,markings,signals,details):
 roads=json.loads(roadsfile.read_text())['roads'];catalog=json.loads((details/'catalog.json').read_text())['catalog'];radii=np.array([a['radius'] for a in catalog]);litter={'Zigarettenfilter','cigarette_butt','Aludose','soda_can','crushed_can','paper_scrap','receipt','wrapper','Papiertaschentuch','Bonbonpapier','Plastikflasche','plastic_bottle','Glasflasche','glass_bottle','Kronkorken','Flaschendeckel','fallen_leaves','Blatt'};walk=np.array([a['id'] for a in catalog if a['surface']=='sidewalk' and a['kind'] in litter]);road=np.array([a['id'] for a in catalog if a['kind'] in litter or a['surface']=='asphalt']);rng=np.random.default_rng(1262047);candidates=collections.defaultdict(list)
 sm=json.loads((signals/'manifest.json').read_text());sig=np.array([[r[2],r[4]] for f in sm['files'] for r in json.loads((signals/f['file']).read_text())]);st= cKDTree(sig)
 for r in roads:
  a=np.array(r['points'][0][::2]);b=np.array(r['points'][-1][::2]);d=b-a;L=np.linalg.norm(d);d/=L;n=np.array([-d[1],d[0]]);half=r['width']/2;start=max(9.,half+4.);end=L-start
  if end<=start:continue
  for side in (-1,1):
   for surface,ids,step in [(0,walk,4.5),(1,road,22.)]:
    for along in np.arange(start+rng.uniform(0,min(step,end-start)),end,step):
     id=int(rng.choice(ids));rad=radii[id];t=along+rng.uniform(-min(5.,step*.2),min(5.,step*.2));t=np.clip(t,start,end)
     if surface==0:offset=half+rng.uniform(rad+.23,r['sidewalk']-rad-.15)
     else:offset=half-rng.uniform(rad+.36,rad+.65)
     x,z=a+t*d+side*offset*n;yaw=math.atan2(d[0],d[1]) if catalog[id]['kind']=='drain_grate' else rng.uniform(-math.pi,math.pi);candidates[math.floor(x/SIZE),math.floor(z/SIZE)].append([id,float(x),float(z),float(yaw),surface])
 out=details/'placements';out.mkdir(exist_ok=True);rawdir=details/'placement-staging';rawdir.mkdir(exist_ok=True)
 fingerprint={str(k):hashlib.sha256(k.read_bytes()).hexdigest() for k in (roadsfile,paving/'manifest.json',markings/'manifest.json',signals/'manifest.json',details/'catalog.json')};marker=rawdir/'inputs.json'
 if marker.exists():assert json.loads(marker.read_text())==fingerprint,'Staging inputs changed; use a new staging directory'
 else:
  assert not list(rawdir.glob('details-*.json')),'Unidentified staging; remove or archive before rebuilding'
  marker.write_text(json.dumps(fingerprint,sort_keys=True))
 files=[];counts=collections.Counter();used=set();rejected=collections.Counter();accepted_positions=[];accepted_radii=[]
 for (tx,tz),raw in sorted(candidates.items()):
  cached=rawdir/f'details-{tx}-{tz}.json'
  if cached.exists():
   try:rows=json.loads(cached.read_text());assert isinstance(rows,list) and all(len(r)==9 for r in rows)
   except Exception:cached.unlink();rows=None
   if rows is not None:
    if rows:
     accepted_positions.extend([[r[1],r[3]] for r in rows]);accepted_radii.extend([radii[r[0]] for r in rows]);files.append(dict(file=cached.name,key=f'{tx},{tz}',origin=[tx*SIZE,0,tz*SIZE],count=len(rows)))
    rejected['resumedCandidates']+=len(raw);continue
  path=paving/f'paving-{tx}-{tz}.glb'
  if not path.exists():rejected['missingTile']+=len(raw);continue
  origin,ps=surfaces(path);a=np.asarray(raw,float);ids=a[:,0].astype(int);rad=radii[ids]+.02;xz=a[:,1:3]-origin[[0,2]];inside=(xz.min(1)>rad)&(xz.max(1)<SIZE-rad);dist=st.query(a[:,1:3],k=1)[0];clear=inside&(dist>rad+.24);rejected['tileOrSignal']+=int((~clear).sum());disc=s.buffer(s.points(xz),rad,quad_segs=12);rows=[]
  for kind,mat in [(0,'Gehweg'),(1,'Asphalt')]:
   if mat not in ps:continue
   ix=np.flatnonzero(clear&(a[:,4]==kind));t=ps[mat];polys=s.polygons(t[:,:,[0,2]]);tree=STRtree(polys);pairs=tree.query(disc[ix],predicate='within');j,k=pairs;unique,first=np.unique(j,return_index=True);selected=ix[unique];src=t[k[first]];rejected['notSingleFace']+=len(ix)-len(selected)
   if not len(selected):continue
   if kind==1:
    paint=markings/f'marking-{tx}-{tz}.glb'
    if paint.exists():
     _,m=surfaces(paint);p=np.concatenate(list(m.values()));bad=STRtree(s.polygons(p[:,:,[0,2]])).query(disc[selected],predicate='intersects')[0];keep=np.ones(len(selected),bool);keep[bad]=False;rejected['roadPaint']+=int((~keep).sum());selected=selected[keep];src=src[keep]
   if not len(selected):continue
   n=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0]);n/=np.linalg.norm(n,axis=1)[:,None];p=xz[selected];y=src[:,0,1]-(n[:,0]*(p[:,0]-src[:,0,0])+n[:,2]*(p[:,1]-src[:,0,2]))/n[:,1];valid=n[:,1]>.95;rejected['steep']+=int((~valid).sum())
   for i,h,normal in zip(selected[valid],y[valid],n[valid]):
    id=int(a[i,0]);rows.append([id,float(a[i,1]),float(h+.002),float(a[i,2]),float(a[i,3]),*normal.tolist(),kind])
  # Intra-tile and cross-tile separation is handled by a global final pass below.
  cached.write_text(json.dumps(rows,separators=(',',':'),allow_nan=False))
  if rows:
   f=cached;accepted_positions.extend([[r[1],r[3]] for r in rows]);accepted_radii.extend([radii[r[0]] for r in rows]);files.append(dict(file=f.name,key=f'{tx},{tz}',origin=origin.tolist(),count=len(rows)))
 p=np.array(accepted_positions);rad=np.array(accepted_radii);pairs=cKDTree(p).query_pairs(float(2*rad.max()+.03),output_type='ndarray');d=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1);pairs=pairs[d<rad[pairs[:,0]]+rad[pairs[:,1]]+.03];adj=collections.defaultdict(list)
 for i,j in pairs:adj[int(min(i,j))].append(int(max(i,j)))
 bad=np.zeros(len(p),bool)
 for i in range(len(p)):
  if not bad[i]:bad[adj[i]]=True
 rejected['otherDetail']=int(bad.sum());cursor=0;entries=[]
 for f in files:
  path=out/f['file'];rows=json.loads((rawdir/f['file']).read_text());n=len(rows);rows=[r for r,k in zip(rows,bad[cursor:cursor+n]) if not k];cursor+=n
  if not rows:path.unlink(missing_ok=True);continue
  raw=json.dumps(rows,separators=(',',':'),allow_nan=False).encode();path.write_bytes(raw);entries.append({**f,'count':len(rows),'sha256':hashlib.sha256(raw).hexdigest()});used.update(r[0] for r in rows);counts.update('sidewalk' if r[-1]==0 else 'asphalt' for r in rows)
 report=dict(tileSize=SIZE,details=sum(counts.values()),variants=len(used),counts=dict(counts),candidateCount=sum(map(len,candidates.values())),resumedCandidates=rejected.pop('resumedCandidates',0),rejectedThisRun=dict(rejected),surfaceOffsetM=.002,files=entries);(out/'manifest.json').write_text(json.dumps(report,separators=(',',':')));print({k:v for k,v in report.items() if k!='files'},flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('roads',type=Path);p.add_argument('paving',type=Path);p.add_argument('markings',type=Path);p.add_argument('signals',type=Path);p.add_argument('details',type=Path);a=p.parse_args();build(a.roads,a.paving,a.markings,a.signals,a.details)
