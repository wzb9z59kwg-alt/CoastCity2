"""Certify actual authored Central Park and Luna walking paths.
Geometry fixture comes from the real engine Mesh and current source prop pack.
Run from complete repo with NumPy/Shapely + Node (verification only).
"""
import json,math,re,subprocess,sys,tempfile,threading,urllib.request
from pathlib import Path
from shapely.geometry import Polygon,box,LineString
from shapely.ops import unary_union
ROOT=Path(__file__).parent
R=.46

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

def derive(fixture,lands):
 data=json.loads(Path(fixture).read_text());land=json.loads(Path(lands).read_text());land={k:unary_union([Polygon(p) for p in v]) for k,v in land.items()}
 # Source geometry actual top paved triangles with precise heights/materials.
 P={};blocks={};counts={}
 for kind in ('park','luna'):
  rows=[r for r in data['rows'] if r['kind']==kind];paved=[];plaza=[];board=[];blocked=[];n=0
  for r in rows:
   for tri in r['tris']:
    p=tri['p'];ys=[v[1] for v in p];xz=[(v[0],v[2]) for v in p];flat=max(ys)-min(ys)<1e-7;y=ys[0];m=tri['m'];poly=Polygon(xz)
    if kind=='park' and flat and abs(y-.055)<1e-6 and abs(m-33.5)<1e-6:paved.append(poly);continue
    if kind=='park' and flat and abs(y-.072)<1e-6 and abs(m-9.6)<1e-6:plaza.append(poly);continue
    if kind=='luna' and flat and abs(y-.021)<1e-6 and abs(m-33.5)<1e-6:plaza.append(poly);continue
    if kind=='luna' and flat and (abs(y-.012)<1e-6 or abs(y-.027)<1e-6) and abs(m-33.5)<1e-6:board.append(poly);continue
    # Raised physical authored fountain, carousel, rail, kiosks and ride
    # triangles, plus low portions of original source trees/furniture below.
    if max(ys)>(.12 if kind=='park' else .07) and min(ys)<2.20:
     x,z=zip(*xz);blocked.append(box(min(x),min(z),max(x),max(z)).buffer(.012));n+=1
   for x,z,X,Z,name in r['props']:blocked.append(box(x,z,X,Z).buffer(.015))
   for ring in r['colliders']:blocked.append(Polygon(ring).buffer(.015))
  if kind=='luna':blocked.extend(box(*q) for q in data['lunaGreen'])
  P[kind]={'loop':unary_union(paved),'plaza':unary_union(plaza),'board':unary_union(board).intersection(box(166.4,185.55,172.45,247.8))};blocks[kind]=unary_union(blocked);counts[kind]=(sum(len(r['tris']) for r in rows),sum(len(r['props']) for r in rows),sum(len(r['colliders']) for r in rows),n)
 out=[]
 def add(kind,typ,y,path,step):
  for key,route in split_tiles(path):
   L=length(route);walkable=L-1
   if walkable<8:continue
   n=max(1,math.floor(walkable/step))
   for i in range(n):
    a=.5+walkable*i/n+1;b=.5+walkable*(i+1)/n-1
    if b-a<6:continue
    q=trim(route,a,b);cor=LineString(q).buffer(R)
    assert P[kind][typ].covers(cor),(kind,typ,'pave',q)
    assert blocks[kind].disjoint(cor),(kind,typ,'blocker',q,blocks[kind].intersection(cor).bounds)
    assert land[f'{key[0]},{key[1]}'].covers(cor),(kind,typ,'land',q)
    assert all(key[0]*512+.45<=x<=(key[0]+1)*512-.45 and key[1]*512+.45<=z<=(key[1]+1)*512-.45 for x,z in q),key
    out.append([kind,*key,y,q])
 add('park','loop',.055,data['loop'],17)
 C=data['parkCenter'];arc=lambda a,b:[[C[0]+6.65*math.cos(math.radians(t)),C[1]+6.65*math.sin(math.radians(t))] for t in range(a,b+1,5)]
 add('park','plaza',.072,arc(15,165),25);add('park','plaza',.072,arc(195,345),25)
 add('luna','board',.027,[[169.75,186.6],[169.75,247.0]],18)
 add('luna','plaza',.021,[[138.5,216.7],[165.3,216.7]],18)
 paths=[LineString(q) for _,_,_,_,q in out];gap=min(a.distance(b) for i,a in enumerate(paths) for b in paths[i+1:]);assert gap>1.8,gap
 print('Actual source tris, original lower LOD bounds, colliders, raised obstacle tris',counts,'paths',len(out),'minimum path gap',gap,'walking length',sum(length(q) for _,_,_,_,q in out))
 return out
def verify(rows):
 declared=json.loads(re.search(r'const WC_LANDMARK_EXTERIOR_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1));assert rows==declared
 print('PASS actual authored landmark pavement, original source prop bounds, rides, walls, water/land and exact tile ownership')
def run():
 import server
 from wc_new_city_tiles import world
 W=world();http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);fixture=tmp/'mesh.json';land=tmp/'land.json';land.write_text(json.dumps({f'{x},{z}':W.tile(14,x,z)['land'] for x,z in [(-1,-1),(0,-1),(0,0)]}))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'WC_LANDMARK_EXTERIOR_WALKS' in x),None);assert src is not None,mode
    p=tmp/('entry_'+mode+'.js');p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node',str(ROOT/'test_wc_landmark_source_mesh.cjs'),str(fixture),str(p)],cwd=ROOT,check=True)
    verify(derive(fixture,land));subprocess.run(['node',str(ROOT/'test_wc_landmark_exterior_walk.cjs'),str(p)],cwd=ROOT,check=True)
    print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--fixture':
  rows=derive('landmark_mesh_fixture.json','landmark_land_fixture.json')
  if '--generate' in sys.argv:print(json.dumps(rows,separators=(',',':')))
  else:verify(rows)
 else:run()
