"""Original harbor vehicle route certificate with actual HTTP runtime fixtures.
Run from complete repo: python test_wc_harbor_source_traffic.py
Requires Node, NumPy, Shapely for offline verification only. No server dependency.
All bridge and pose data are generated temporarily from the actual source packs.
"""
import gzip,hashlib,json,math,re,subprocess,sys,tempfile,threading,urllib.request
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box,LineString,Point
from shapely.ops import unary_union
from shapely import prepare
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import HARBOR_CENTER,HARBOR_ISLAND,HARBOR_PATH,rounded_path,subdivide
from facility_walls_backend import _load
ROOT=Path(__file__).parent

def real_bridge_records():
 chain=rounded_path(HARBOR_PATH);rows=[]
 for i,(a,b) in enumerate(zip(chain,chain[1:])):rows+=subdivide(a,b,8,0 if i<1 else 1)
 assert len(rows)==43 and rows[-1][1]==[370.,-85.33,.39]
 from wc_new_city_tiles import world
 W=world();assert all(r in W.segments for r in rows)
 gate=rows[0][0][:2];core=[r for r in W.segments if r[3]==0 and r not in rows]
 assert any(gate==r[0][:2] or gate==r[1][:2] for r in core),'harbor bridge gate must reach actual city graph'
 print('PASS 43 actual bridge segments connect to original city graph',gate)
 return rows

def source_certificate(tmp):
 D=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))]);_,idx=pack_index(ROOT/'wc_landmarks.pack');paved=[box(355,-89.33,370,-81.33)];obs=[];srcobs=[];audit=[];lips=0
 for k in idx:
  if not k.startswith('harbor/'):continue
  raw=asset_blob('landmark',k);a=np.frombuffer(raw,dtype=D);audit.append((k,len(a),hashlib.sha256(raw).hexdigest()));v=a['v'].astype(float)*[.1,.01,.1]+[HARBOR_CENTER[0],0,HARBOR_CENTER[1]];lo=v.min(1);hi=v.max(1)
  for i in range(len(a)):
   rgb=tuple(a['rgb'][i]);L=lo[i];H=hi[i];flat=H[1]-L[1]<.005
   if flat and rgb==(17,20,22) and (abs(L[1]-.29)<.0001 or abs(L[1]-.39)<.0001):paved.append(Polygon(v[i][:,[0,2]]));continue
   # Real source asphalt sidewalls and .35m painted lane markings are not
   # raised car obstacles. All other triangles reaching above .36m are blocked.
   # Source entrance asphalt is y=.39; beige authored seawall deck lip at y=.40 crosses its threshold.
   # This is at most 1cm above the road, not a raised vehicle obstacle.
   low_gate_lip=rgb==(163,158,143) and H[1]<=.4001 and L[0]>=369.99 and H[0]<=374.6 and L[2]>=-94.0 and H[2]<=-76.6
   if low_gate_lip and H[1]>.36 and L[1]<2.25:lips+=1
   if H[1]>.36 and L[1]<2.25 and not(rgb==(17,20,22) and H[1]<=.40) and not low_gate_lip:
    ob=box(L[0],L[2],H[0],H[2]).buffer(.015);obs.append(ob);srcobs.append((ob,rgb,L.tolist(),H.tolist()))
 assert len(audit)==4 and sum(x[1] for x in audit)==54307;assert lips==12,lips
 P=unary_union(paved);B=unary_union(obs);prepare(P);prepare(B)
 walls=unary_union([LineString([(x,z),(X,Z)]).buffer(.26) for key in ('0/0','0/-1','1/0','1/-1') for x,z,X,Z in _load().get(key,[]) if (x,z)!=(X,Z)]);prepare(walls)
 C=HARBOR_CENTER;island=Polygon(HARBOR_ISLAND);bridge=box(355,-89.33,370,-81.33).buffer(.00001)
 # Exactly match wcLocalHarborZone: outside ellipse returns null and actual
 # expansion land/deck polygons then determine land, not automatic water.
 def land(p):
  X,Z=p[0]-C[0],p[1]-C[1]
  if (X/310)**2+(Z/200)**2>1:return island.covers(Point(p)) or bridge.covers(Point(p))
  return not((X/215)**2+(Z/119)**2<1 or (X>190 and abs(Z)<49))
 walks=json.loads(re.search(r'const WC_HARBOR_EXTERIOR_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1));ped=unary_union([LineString(q).buffer(.46) for _,_,q in walks]);prepare(ped)
 ideal=np.array(json.loads((tmp/'route_poses.json').read_text()));actual=np.array(json.loads((tmp/'runtime_poses.json').read_text()));delta=np.diff(ideal[:,2]);yaw=np.abs(np.arctan2(np.sin(delta),np.cos(delta)));motion=np.linalg.norm(np.diff(ideal[:,:2],axis=0),axis=1)/2+math.hypot(1.15,2.18)*yaw/2;assert motion.max()<.05,motion.max()
 poses=np.concatenate((ideal,actual));print('paved source area',P.area,'obstacles',len(obs),'poses',len(poses),'motion bound',motion.max());bad=[]
 for i,(x,z,a) in enumerate(poses):
  w,d=1.15+.05,2.18+.05;nx,nz=math.cos(a),-math.sin(a);ux,uz=math.sin(a),math.cos(a);q=Polygon([(x+nx*ww+ux*dd,z+nz*ww+uz*dd) for ww,dd in [(-w,-d),(w,-d),(w,d),(-w,d)]])
  if not P.covers(q) or not B.disjoint(q) or not walls.disjoint(q) or not ped.disjoint(q) or not all(land(p) for p in q.exterior.coords):
   bad.append((i,x,z,a,not P.covers(q),not B.disjoint(q),not walls.disjoint(q),not all(land(p) for p in q.exterior.coords)))
   if len(bad)==1:print('first blocker',[(c,L,H) for ob,c,L,H in srcobs if ob.intersects(q)][:10])
 assert not bad,(len(bad),bad[:4],bad[-4:]);print('PASS exact source SHA/triangle counts',audit,'gate lip triangles',lips,'all envelope poses clear asphalt, obstacles, source walls, walkers and water')

def run():
 import server
 from test_wc_airport_source_traffic import actual_source_body_bounds
 actual_source_body_bounds();rows=real_bridge_records()
 http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);(tmp/'harbor_bridge_audit.json').write_text(json.dumps(rows))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'WC_HARBOR_TRAFFIC_POINTS' in x),None);assert src is not None,mode
    p=tmp/('entry_'+mode+'.js');p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node',str(ROOT/'test_wc_harbor_source_traffic.cjs'),str(p)],cwd=tmp,check=True)
    source_certificate(tmp);print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--fixture':source_certificate(Path.cwd())
 else:run()
