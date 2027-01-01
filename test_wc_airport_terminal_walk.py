"""Original-source airport public terminal frontage pedestrian certificate.
Only western exterior pavement strips are used; no airside, terminal interior,
second roundabout crossing or invented access path. Per-tile narrow scans avoid
building a giant terminal-wide obstacle union. NumPy/Shapely are test-only.
"""
import hashlib,json,math,re,sys,subprocess,tempfile,threading,urllib.request
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box,LineString
from shapely.ops import unary_union
from shapely import prepare
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import AIR_CENTER,AIR_SHIFT,AIR_ISLAND
from facility_walls_backend import _load
ROOT=Path(__file__).parent
DT=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))])
R=.46

def derive():
 # Actual public-facing source road western outer and inner sidewalks.
 # Inner strip x1078.2..1080.2 lies OUTSIDE west terminal footprint x>=1081.
 X=[1068.8,1079.2];rows=[];audit=[];total=0;cells=0;obs_count=0;all_runs=[]
 keymap={}
 for f in sorted(ROOT.glob('wc_airport_v4_*.pack')):
  _,idx=pack_index(f)
  for k in idx:
   x,z=map(int,k.split('/'));tx=x+AIR_SHIFT[0]//512;tz=z+AIR_SHIFT[1]//512
   if tx==2 and tz in (3,4,5):keymap[tz]=k
 assert len(keymap)==3,keymap
 island=Polygon(AIR_ISLAND)
 for tz,key in sorted(keymap.items()):
  raw=asset_blob('airport',key);a=np.frombuffer(raw,dtype=DT);audit.append((key,len(a),hashlib.sha256(raw).hexdigest()))
  # Select candidate triangles in exact source integer decimetres using only
  # their X,Z columns. Decode only a narrow subset, not the million-triangle
  # terminal buffer into a huge float64 array or a global polygon union.
  vv=a['v'];xlo=vv[:,:,0].min(1);xhi=vv[:,:,0].max(1);zlo=vv[:,:,2].min(1);zhi=vv[:,:,2].max(1)
  z0=max(1941,tz*512+1);z1=min(2704,(tz+1)*512-1)
  for x in X:
   sel=(xlo<=(x+R-AIR_CENTER[0])*10+.2)&(xhi>=(x-R-AIR_CENTER[0])*10-.2)&(zlo<=(z1+R-AIR_CENTER[1])*10+.2)&(zhi>=(z0-R-AIR_CENTER[1])*10-.2)
   ids=np.flatnonzero(sel);v=vv[ids].astype(float)*[.1,.01,.1]+[AIR_CENTER[0],0,AIR_CENTER[1]];rgb=a['rgb'][ids];lo=v.min(1);hi=v.max(1)
   paved={.30:[],.31:[]};road=[];obs=[]
   for i in range(len(v)):
    c=tuple(rgb[i]);L=lo[i];H=hi[i];flat=H[1]-L[1]<.005;y=round(L[1],3)
    if flat and c==(165,167,167) and y in paved:paved[y].append(Polygon(v[i][:,[0,2]]));continue
    if flat and c==(94,100,103) and y in (.28,.29,.31,.32):road.append(Polygon(v[i][:,[0,2]]));continue
    # Actual source obstacles reaching >.35m and below human head height;
    # all solid source AABBs in narrow swept width. No need for heavy union.
    if H[1]>.35 and L[1]<2.35 and L[0]-.015<=x+R and H[0]+.015>=x-R:obs.append((L[2]-.015-R,H[2]+.015+R))
   obs_count+=len(obs)
   for u,z,U,Z in _load().get(f'2/{tz}',[]):
    if min(u,U)-.26<=x+R and max(u,U)+.26>=x-R:obs.append((min(z,Z)-.26-R,max(z,Z)+.26+R))
   Ps={y:unary_union(p) for y,p in paved.items()};Rds=unary_union(road);prepare(Rds)
   for P in Ps.values():prepare(P)
   obs=np.asarray(obs).reshape(-1,2)
   # Every whole 1m longitudinal interval and all .46m swept radius corners
   # certified against actual source top pavement polygon and asphalt.
   good={.30:[],.31:[]}
   for z in range(z0,z1):
    if len(obs) and np.any((obs[:,0]<=z+1)&(obs[:,1]>=z)):continue
    q=box(x-R,z-R,x+R,z+1+R)
    if not Rds.disjoint(q) or not island.covers(q):continue
    for y in (.31,.30):
     if Ps[y].covers(q):good[y].append(z);break
   for y,ok in good.items():
    for r in np.split(ok,np.flatnonzero(np.diff(ok)!=1)+1) if ok else []:
     if len(r)<10:continue
     A,B=int(r[0]),int(r[-1])+1;all_runs.append((tz,x,y,A,B));total+=B-A;cells+=len(r)
     # Independent whole merged-path proof incl entire rectangle and source
     # obstacles: no point-wise interpolation or guessed road placement.
     q=box(x-R,A-R,x+R,B+R);assert Ps[y].covers(q) and Rds.disjoint(q) and island.covers(q)
     assert not len(obs) or not np.any((obs[:,0]<=B)&(obs[:,1]>=A))
     n=max(1,math.floor((B-A)/44))
     for i in range(n):
      S=A+(B-A)*i/n+1;E=A+(B-A)*(i+1)/n-1
      if E-S>=8:rows.append([2,tz,y,[[x,round(S,5)],[x,round(E,5)]]])
 print('Source SHA/triangles',audit,'whole safe strips',all_runs,'total certified',total,'meters','patrols',len(rows),'source blockers narrow scans',obs_count)
 assert len(rows)==26 and total==885
 paths=[LineString(q) for _,_,_,q in rows];gap=min(a.distance(b) for i,a in enumerate(paths) for b in paths[i+1:]);assert gap>1.8,gap
 assert all(x+R<1081 and z>1940 for _,_,_,q in rows for x,z in q);print('Minimum distinct path centerline gap',gap,'m, patrol distance',sum(p.length for p in paths),'m; all outside terminal west wall')
 return rows
def verify(rows):
 declared=json.loads(re.search(r'const WC_AIRPORT_TERMINAL_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1));assert rows==declared
 print('PASS actual terminal exterior source sidewalk top heights, original asphalt/obstacle/wall/land clearance, no airside or unknown connection')
def run_http():
 import server
 http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td)
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'WC_AIRPORT_TERMINAL_WALKS' in x),None);assert src is not None,mode
    p=tmp/('entry_'+mode+'.js');p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node',str(ROOT/'test_wc_airport_terminal_walk.cjs'),str(p)],cwd=ROOT,check=True)
    print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
if __name__=='__main__':
 rows=derive()
 if '--generate' in sys.argv:print(json.dumps(rows,separators=(',',':')))
 else:
  verify(rows)
  if '--source-only' not in sys.argv:run_http()
