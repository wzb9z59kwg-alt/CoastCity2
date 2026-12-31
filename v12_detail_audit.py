"""Independent surface, paint, pole and spacing checks on all original detail placements."""
import collections,hashlib,json,sys
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from v12_detail_layout import surfaces

def audit(paving,markings,signals,details,offset=0,limit=500):
 c=json.loads((details/'catalog.json').read_text())['catalog'];r=np.array([a['radius'] for a in c]);root=details/'placements';m=json.loads((root/'manifest.json').read_text());sm=json.loads((signals/'manifest.json').read_text());sig=np.array([[p[2],p[4]] for f in sm['files'] for p in json.loads((signals/f['file']).read_text())]);st=cKDTree(sig);n=0;worst=0.;normalerr=0.;counts=collections.Counter();used=set();allrows=[]
 for f in m['files'][offset:offset+limit]:
  raw=(root/f['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256'];a=np.asarray(json.loads(raw),float);assert len(a)==f['count'] and np.isfinite(a).all();ids=a[:,0].astype(int);assert np.array_equal(a[:,0],ids);o,ps=surfaces(paving/f['file'].replace('details-','paving-').replace('.json','.glb'));assert np.array_equal(o,f['origin']);xz=a[:,[1,3]]-o[[0,2]];assert (st.query(a[:,[1,3]])[0]>r[ids]+.02+.24).all();disc=s.buffer(s.points(xz),r[ids]+.02,quad_segs=12)
  for k,mat in [(0,'Gehweg'),(1,'Asphalt')]:
   ix=np.flatnonzero(a[:,-1]==k);counts[mat]+=len(ix)
   if not len(ix):continue
   assert all(c[j]['surface']==('sidewalk' if k==0 else 'asphalt') for j in ids[ix]);t=ps[mat];polys=s.polygons(t[:,:,[0,2]]);j,l=STRtree(polys).query(disc[ix],predicate='within');assert len(set(j))==len(ix);src=t[l];normal=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None];q=xz[ix[j]];h=src[:,0,1]-(normal[:,0]*(q[:,0]-src[:,0,0])+normal[:,2]*(q[:,1]-src[:,0,2]))/normal[:,1];err=np.maximum(np.abs(h+.002-a[ix[j],2]),np.max(np.abs(normal-a[ix[j],5:8]),axis=1));best=np.full(len(ix),np.inf);np.minimum.at(best,j,err);worst=max(worst,float(best.max()));assert best.max()<1e-8
   if k==1:
    paint=markings/f['file'].replace('details-','marking-').replace('.json','.glb')
    if paint.exists():
     _,p=surfaces(paint);tt=np.concatenate(list(p.values()));assert STRtree(s.polygons(tt[:,:,[0,2]])).query(disc[ix],predicate='intersects').shape[1]==0
  assert np.all(a[:,6]>.95);used.update(ids.tolist());n+=len(a);allrows.extend(a[:,[0,1,3]].tolist())
 report=dict(offset=offset,tiles=min(limit,len(m['files'])-offset),verified=n,maxHeightOrNormalError=worst,counts=dict(counts),variants=sorted(used),rows=allrows);(root/f'audit-{offset:04}.json').write_text(json.dumps(report,separators=(',',':')));print({k:v for k,v in report.items() if k not in ('rows','variants')},flush=True)

def finish(details):
 root=details/'placements';m=json.loads((root/'manifest.json').read_text());c=json.loads((details/'catalog.json').read_text())['catalog'];r=np.array([a['radius'] for a in c]);reports=sorted((json.loads(p.read_text()) for p in root.glob('audit-*.json')),key=lambda x:x['offset']);cursor=0;rows=[];used=set();worst=0.;counts=collections.Counter()
 for q in reports:
  assert q['offset']==cursor;cursor+=q['tiles'];rows.extend(q['rows']);used.update(q['variants']);worst=max(worst,q['maxHeightOrNormalError']);counts.update(q['counts'])
 assert cursor==len(m['files']) and len(rows)==m['details'] and len(used)==300;a=np.asarray(rows,float);ids=a[:,0].astype(int);p=a[:,1:];rad=r[ids];pairs=cKDTree(p).query_pairs(float(2*rad.max()+.03),output_type='ndarray');gaps=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1)-rad[pairs[:,0]]-rad[pairs[:,1]];assert (gaps>=.03-1e-8).all();out=dict(verified=len(rows),tiles=cursor,variants=len(used),counts=dict(counts),maxHeightOrNormalError=worst,surfacePaintOrPoleConflicts=0,detailOverlaps=0);(root/'audit.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='finish':finish(Path(sys.argv[2]))
 else:audit(*map(Path,sys.argv[1:5]),*map(int,sys.argv[5:7]))
