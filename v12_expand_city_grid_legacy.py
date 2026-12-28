import json,sys,math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from matplotlib.tri import Triangulation,LinearTriInterpolator
from v12_source_geometry import load_mainland
root=Path(sys.argv[1]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
cat=json.loads((root/'frontage/catalog.json').read_text());m=json.loads((root/'frontage/manifest.json').read_text());old=json.loads((root/'traffic-roads.json').read_text())['roads']
v,f=load_mainland(Path(sys.argv[2]));interp=LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1]);rng=np.random.default_rng(1282026)
def H(p):return np.asarray(interp(p[...,0],p[...,1]).filled(np.nan))
zones=[(8700,-16900,19400,-4300),(28500,-11200,35200,-4300)];near=s.union_all([s.box(*b) for b in zones]).buffer(180)
def fp(rr):
 rr=np.asarray(rr);a=rr[:,0].astype(int);w=np.array([cat[i]['width'] for i in a])/2+.25;d=np.array([cat[i]['depth'] for i in a])/2+.25;c=np.cos(rr[:,6]);sn=np.sin(rr[:,6]);u=w[:,None]*[-1,1,1,-1];q=d[:,None]*[-1,-1,1,1];return s.polygons(np.stack([rr[:,3,None]+c[:,None]*u+sn[:,None]*q,rr[:,5,None]-sn[:,None]*u+c[:,None]*q],-1))
ob=[];on={};br=[]
for r in old:
 p=np.array(r['points'])[:,[0,2]]
 if not near.intersects(s.box(p[:,0].min(),p[:,1].min(),p[:,0].max(),p[:,1].max())):continue
 ob.append(s.LineString(p).buffer(r['width']/2+r['sidewalk']+.3));on[r['a']]=p[0];on[r['b']]=p[-1]
for t in m['files']:
 x,_,z=t['origin']
 if near.intersects(s.box(x,z,x+512,z+512)):
  rows=json.loads((root/'frontage'/t['file']).read_text())
  if rows:br.extend(fp(rows))
ot=STRtree(ob);bt=STRtree(br)
pts=[];edges=[]
for x0,z0,x1,z1 in zones:
 x,z=np.meshgrid(np.arange(x0+10,x1-10,68.),np.arange(z0+10,z1-10,68.),indexing='ij');p=np.stack([x+9*np.sin(z/370)+6*np.sin(x/210+z/430),z+10*np.sin(x/390)+5*np.sin(z/170+x/510)],-1)+rng.uniform(-3,3,x.shape+(2,));ids=np.arange(x.size).reshape(x.shape)+len(pts);pts.extend(p.reshape(-1,2));edges.extend(np.stack([ids[:-1,:].ravel(),ids[1:,:].ravel()],1));edges.extend(np.stack([ids[:,:-1].ravel(),ids[:,1:].ravel()],1))
pts=np.array(pts);edges=np.array(edges);ab=pts[edges];d=ab[:,1]-ab[:,0];L=np.linalg.norm(d,axis=1);n=np.stack([-d[:,1],d[:,0]],1)/L[:,None];p=ab[:,0,None,:]+d[:,None,:]*np.linspace(0,1,9)[None,:,None];h=H(p);l=H(p+n[:,None]*5.6);r=H(p-n[:,None]*5.6)
keep=np.isfinite(h).all(1)&np.isfinite(l).all(1)&np.isfinite(r).all(1)&(np.minimum(np.minimum(h,l),r).min(1)>.6)&(h.max(1)<190)&(np.max(np.abs(np.diff(h,axis=1)),axis=1)<=L/8*.10)&(np.max(abs(l-r),axis=1)<1.12)
i=np.flatnonzero(keep);corr=s.buffer(s.linestrings(ab[i]),5.6);bad=np.zeros(len(i),bool)
for tree in (ot,bt):bad[tree.query(corr,predicate='intersects')[0]]=True
i=i[~bad];edges=edges[i];p=p[i];h=h[i];corr=corr[~bad];print('roads candidates',len(edges),flush=True)
node0=max(max(r['a'],r['b']) for r in old)+1;road0=max(r['id'] for r in old)+1;u=np.unique(edges);oid=np.array(list(on));op=np.array(list(on.values()));dist,j=cKDTree(op).query(pts[u]);nt=STRtree(corr);links=[];lc=[]
for k in np.argsort(dist):
 dd=dist[k]
 if dd>140:break
 if dd<12:continue
 a,b=pts[u[k]],op[j[k]];q=a+(b-a)*np.linspace(0,1,17)[:,None];hh=H(q);shape=s.LineString([a,b]).buffer(5.6);mid=s.LineString([a+(b-a)*min(.44,14/dd),b-(b-a)*min(.44,14/dd)]).buffer(5.6)
 if not np.isfinite(hh).all() or hh.min()<=.6 or np.max(abs(np.diff(hh)))>dd/16*.1 or len(bt.query(shape,predicate='intersects')) or len(ot.query(mid,predicate='intersects')) or len(nt.query(mid,predicate='intersects')) or any(shape.intersects(t) for t in lc):continue
 links.append((int(u[k]+node0),int(oid[j[k]]),q,hh));lc.append(shape)
_,lab=connected_components(coo_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(pts),len(pts))).tocsr(),directed=False);joined={lab[a-node0] for a,b,q,h0 in links};good=np.isin(lab[edges[:,0]],list(joined));edges=edges[good];p=p[good];h=h[good];corr=corr[good];print('connected roads',len(edges),'links',len(links),flush=True);assert len(edges)
roads=[]
for a,b,q,hh in [(int(a+node0),int(b+node0),q,hh) for (a,b),q,hh in zip(edges,p,h)]+links:
 roads.append(dict(id=road0+len(roads),a=a,b=b,lanes=2,width=6.5,sidewalk=2.3,points=np.round(np.c_[q[:,0],hh,q[:,1]],4).tolist()))
el=[i for i,c in enumerate(cat) if c['kind'] in ('house','shop') and 5<=c['width']<=15 and 5<=c['depth']<=12];rows=[]
for road in roads[:len(edges)]:
 a,b=np.array(road['points'])[[0,-1]][:,[0,2]];d=b-a;L=np.linalg.norm(d);t=d/L;n=np.array([-t[1],t[0]])
 for side in (-1,1):
  at=15.;yaw=math.atan2(-t[1],t[0])+(math.pi if side<0 else 0)
  while at<L-15:
   i=el[int(rng.integers(len(el)))];w,dep=cat[i]['width'],cat[i]['depth']
   if at+w>L-15:break
   x,z=a+t*(at+w/2)+n*side*(5.55+.38+dep/2);rows.append([i,road['id'],side,x,0,z,yaw,0,0,0,0,0]);at+=w+.55
rr=np.array(rows);pp=fp(rr);rt=STRtree(list(corr)+lc);bad=np.zeros(len(rr),bool)
for tree in (ot,bt,rt):bad[tree.query(pp,predicate='intersects')[0]]=True
rr=rr[~bad];pp=pp[~bad];hh=H(s.get_coordinates(pp).reshape(-1,5,2)[:,:4]);mid=H(rr[:,[3,5]]);ok=np.isfinite(hh).all(1)&np.isfinite(mid)&(hh.min(1)>.6)&(np.ptp(hh,axis=1)<1.5)&(hh.max(1)<190);rr=rr[ok];pp=pp[ok];hh=hh[ok];rr[:,4]=np.maximum(hh.max(1),mid[ok]);rr[:,8:]=hh;rr[:,7]=rr[:,4]-hh.min(1)
pa=STRtree(pp).query(pp,predicate='intersects');bad=np.zeros(len(rr),bool)
for a,b in zip(*pa):
 if a<b and not bad[a]:bad[b]=True
rr=rr[~bad];pp=pp[~bad];pa=STRtree(pp).query(pp,predicate='intersects');assert np.all(pa[0]==pa[1]);assert not len(rt.query(pp,predicate='intersects')[0]);print('buildings',len(rr),flush=True)
chunks={}
for r in rr:chunks.setdefault((math.floor(r[3]/512),math.floor(r[5]/512)),[]).append([int(r[0]),int(r[1]),int(r[2]),*np.round(r[3:],6).tolist()])
files=[]
for (x,z),rows in sorted(chunks.items()):
 name=f'frontage-{x}-{z}.json';(out/name).write_text(json.dumps(rows,separators=(',',':')));files.append(dict(key=f'{x},{z}',origin=[x*512,0,z*512],file=name,count=len(rows)))
(out/'roads.json').write_text(json.dumps({'roads':roads},separators=(',',':')));report=dict(zones=zones,newRoads=len(roads),connections=len(links),newBuildings=len(rr),chunks=len(files),files=files,roadKm=round(sum(np.linalg.norm(np.diff(np.asarray(r['points'])[:,[0,2]],axis=0),axis=1).sum() for r in roads)/1000,3),airportUntouched=True,overlapAudit=0);(out/'manifest.json').write_text(json.dumps(report,separators=(',',':')));print({k:v for k,v in report.items() if k!='files'},flush=True)

