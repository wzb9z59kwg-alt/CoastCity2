"""Certify and derive actual harbor outer sidewalks from original source triangles.
Run from complete repo with NumPy/Shapely. Runtime has no dependencies.
No route exists across the west entrance or east shipping channel.
"""
import hashlib,json,math,re,sys
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box,LineString
from shapely.ops import unary_union
from shapely import prepare
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import HARBOR_CENTER,HARBOR_SHIFT
from facility_walls_backend import _load
ROOT=Path(__file__).parent
DT=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))])
R=.46 # buffered polygon circumscribes the required .45m pedestrian radius

def length(p):return sum(math.dist(a,b) for a,b in zip(p,p[1:]))
def point_at(points,dist):
 for a,b in zip(points,points[1:]):
  L=math.dist(a,b)
  if dist<=L:return [a[i]+(b[i]-a[i])*max(0,dist)/L for i in range(2)]
  dist-=L
 return points[-1][:]
def trim(points,a,b):
 out=[point_at(points,a)];d=0
 for x,y in zip(points,points[1:]):
  d+=math.dist(x,y)
  if a+1e-8<d<b-1e-8:out.append(y)
 out.append(point_at(points,b));return [[round(v,5) for v in x] for x in out]
def split_tiles(points):
 out=[];tile=None;row=[]
 for a,b in zip(points,points[1:]):
  ts=[0.,1.]
  for i in (0,1):
   if abs(b[i]-a[i])<1e-9:continue
   for k in range(math.floor(min(a[i],b[i])/512)+1,math.ceil(max(a[i],b[i])/512)):
    t=(k*512-a[i])/(b[i]-a[i])
    if 1e-9<t<1-1e-9:ts.append(t)
  ts=sorted(ts)
  for u,v in zip(ts,ts[1:]):
   A=[a[i]+(b[i]-a[i])*u for i in (0,1)];B=[a[i]+(b[i]-a[i])*v for i in (0,1)];key=tuple(math.floor((A[i]+B[i])*.5/512) for i in (0,1))
   if tile!=key:
    if row:out.append((tile,row))
    tile=key;row=[A,B]
   else:row.append(B)
 if row:out.append((tile,row))
 return out

def derive():
 _,idx=pack_index(ROOT/'wc_landmarks.pack');pav=[];road=[];obs=[];audit=[]
 for k in idx:
  if not k.startswith('harbor/'):continue
  raw=asset_blob('landmark',k);a=np.frombuffer(raw,dtype=DT);v=a['v'].astype(float)*[.1,.01,.1]+[HARBOR_CENTER[0],0,HARBOR_CENTER[1]];lo=v.min(1);hi=v.max(1)
  audit.append((k,len(a),hashlib.sha256(raw).hexdigest()))
  for i in range(len(a)):
   rgb=tuple(a['rgb'][i]);L=lo[i];H=hi[i];flat=H[1]-L[1]<.005
   if flat and rgb==(128,133,133) and abs(L[1]-.33)<.0001:pav.append(Polygon(v[i][:,[0,2]]));continue
   if flat and rgb==(17,20,22) and L[1]>.19:road.append(Polygon(v[i][:,[0,2]]));continue
   if H[1]>.39 and L[1]<2.35:obs.append(box(L[0],L[2],H[0],H[2]).buffer(.015))
 assert len(audit)==4 and sum(x[1] for x in audit)==54307
 P=unary_union(pav);B=unary_union(road+obs);prepare(P);prepare(B)
 walls=unary_union([LineString([(x,z),(X,Z)]).buffer(.26) for key in ('0/0','0/-1','1/0','1/-1') for x,z,X,Z in _load().get(key,[]) if (x,z)!=(X,Z)]);prepare(walls)
 C=HARBOR_CENTER
 def land(p):
  X,Z=p[0]-C[0],p[1]-C[1]
  return (X/310)**2+(Z/200)**2<=1 and not((X/215)**2+(Z/119)**2<1 or (X>190 and abs(Z)<49))
 def safe(q):return P.covers(q) and B.disjoint(q) and walls.disjoint(q) and all(land(p) for p in q.exterior.coords)
 # Actual offset sidewalk follows the authored outer road ellipse. Only its
 # contiguous collision-free polygon sections pass; no geometry constructed.
 pp=[[round(C[0]+296*math.cos(math.radians(a)),3),round(C[1]+186*math.sin(math.radians(a)),3)] for a in range(361)]
 good=[i for i,(a,b) in enumerate(zip(pp,pp[1:])) if safe(LineString([a,b]).buffer(R))]
 arcs=[r for r in np.split(good,np.flatnonzero(np.diff(good)!=1)+1) if len(r)>=3]
 rows=[];total=0
 for r in arcs:
  points=pp[int(r[0]):int(r[-1])+2];arc=length(points);total+=arc
  assert safe(LineString(points).buffer(R))
  for key,route in split_tiles(points):
   L=length(route);walkable=L-1
   if walkable<12:continue
   n=max(1,math.floor(walkable/35))
   for i in range(n):
    a=.5+walkable*i/n+1;b=.5+walkable*(i+1)/n-1
    if b-a<10:continue
    q=trim(route,a,b);assert safe(LineString(q).buffer(R))
    assert all(key[0]*512+.45<=x<=(key[0]+1)*512-.45 and key[1]*512+.45<=z<=(key[1]+1)*512-.45 for x,z in q),key
    rows.append([*key,q])
 print('Source SHA/triangles',audit,'complete safe arcs',[(int(r[0]),int(r[-1])+1) for r in arcs],'length',round(total,3),'patrol paths',len(rows),'meters',round(sum(length(q) for _,_,q in rows),3),'obstacle source triangles',len(obs))
 assert total>1300 and len(rows)>=30
 paths=[LineString(q) for _,_,q in rows];gap=min(a.distance(b) for i,a in enumerate(paths) for b in paths[i+1:]);assert gap>1.8,gap;print('Minimum distinct patrol corridor centerline gap',gap,'m')
 return rows
if __name__=='__main__':
 rows=derive()
 if len(sys.argv)>1 and sys.argv[1]=='--generate':print(json.dumps(rows,separators=(',',':')))
 else:
  declared=json.loads(re.search(r'const WC_HARBOR_EXTERIOR_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1));assert rows==declared
  print('PASS original harbor sidewalk polygons, wall/obstacle/road/water clearance, exact streamed tile ownership')
