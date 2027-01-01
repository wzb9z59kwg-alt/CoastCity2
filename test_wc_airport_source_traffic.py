"""Actual source-only airport traffic integration and geometry certificate.
Run from complete repository: python test_wc_airport_source_traffic.py
Requires Node, NumPy, Shapely for offline verification only (not the game server).
All pose/bridge fixtures are temporary and derived from actual HTTP scripts / source.
"""
import gzip,hashlib,json,math,re,subprocess,tempfile,threading,urllib.request
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box,LineString
from shapely.ops import unary_union
from shapely import prepare
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import AIR_CENTER,AIR_SHIFT,AIR_PATH,rounded_path,subdivide
from facility_walls_backend import _load
ROOT=Path(__file__).parent
DT=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))])
def actual_source_body_bounds():
 # Inspect actual binary mesh vertex coordinates, not only manifest declarations.
 keys=('black','classic','luxury','sport','hyper','van','sedan','suv')
 def check(raw,stride):
  v=np.frombuffer(raw,dtype=np.dtype([('xyz','<i2',(3,)),('rest','u1',(stride-6,))]))['xyz']
  assert abs(v[:,0]).max()<=1150 and abs(v[:,2]).max()<=2180 and v[:,1].max()<=1860,(v.min(0),v.max(0))
  return len(v)
 count=0
 for key in keys:
  paths=list(ROOT.glob('wc_morecar_'+key+'_*.bin.gz'))+list(ROOT.glob('wc_reference_'+key+'.bin.gz'))
  assert len(paths)==3,(key,paths)
  for p in paths:count+=check(gzip.decompress(p.read_bytes()),14)
 for level,manifest in [('near',json.loads((ROOT/'wc_texcar_manifest.json').read_text())['vehicles']),('mid',json.loads((ROOT/'wc_texcar_mid_manifest.json').read_text()))]:
  assert {x['key'] for x in manifest}==set(keys)
  for item in manifest:
   data=gzip.decompress((ROOT/f"wc_texcar_{item['key']}_{level}.bin.gz").read_bytes());ext=item['triangles']*3*15
   count+=check(data[:ext],15);count+=check(data[ext:],14)
 print('PASS 8 actual source models, all 40 mesh LODs,',count,'vertices inside 2.30×4.36×1.86m envelope')
def real_bridge_records():
 chain=rounded_path(AIR_PATH);rows=[]
 for i,(a,b) in enumerate(zip(chain,chain[1:])):rows+=subdivide(a,b,10,0 if i<1 else 1)
 assert len(rows)==108 and rows[-1][1]==[1138.,525.,.13]
 from wc_new_city_tiles import world
 W=world();assert all(r in W.segments for r in rows)
 gate=rows[0][0][:2];core=[r for r in W.segments if r[3]==0 and r not in rows]
 assert any(gate==r[0][:2] or gate==r[1][:2] for r in core),'bridge gate must be connected to actual city'
 print('PASS actual 108-segment bridge reaches existing city graph',gate)
 return rows
def source_certificate(tmp):
 # First 16m of real existing approach is x1138±5, ending at source gate z525.
 paved=[box(1133,509,1143,525)];obs=[];audit=[]
 for path in sorted(ROOT.glob('wc_airport_v4_*.pack')):
  _,idx=pack_index(path)
  for k in idx:
   x,z=map(int,k.split('/'));tx=x+AIR_SHIFT[0]//512;tz=z+AIR_SHIFT[1]//512
   if tx!=2 or tz not in [1,2]:continue
   raw=asset_blob('airport',k);a=np.frombuffer(raw,dtype=DT);v=a['v'].astype(float)*[.1,.01,.1]+[AIR_CENTER[0],0,AIR_CENTER[1]]
   audit.append((k,len(a),hashlib.sha256(raw).hexdigest()));lo=v.min(1);hi=v.max(1)
   sel=(lo[:,0]<1174)&(hi[:,0]>1102)&(lo[:,2]<1330)&(hi[:,2]>520)
   for i in np.flatnonzero(sel):
    rgb=tuple(a['rgb'][i]);L=lo[i];H=hi[i]
    if H[1]-L[1]<.005 and .27<=L[1]<.4 and rgb==(94,100,103):paved.append(Polygon(v[i][:,[0,2]]));continue
    if H[1]>.34 and L[1]<2.2:obs.append(box(L[0],L[2],H[0],H[2]).buffer(.015))
 assert len(audit)==2
 P=unary_union(paved);B=unary_union(obs);prepare(P);prepare(B)
 ideal=np.array(json.loads((tmp/'route_poses.json').read_text()));actual=np.array(json.loads((tmp/'runtime_poses.json').read_text()))
 # Half-chord plus angular movement bound is smaller than the tested margin.
 d=np.linalg.norm(np.diff(ideal[:,:2],axis=0),axis=1);delta=np.diff(ideal[:,2]);yaw=np.abs(np.arctan2(np.sin(delta),np.cos(delta)));motion=d/2+math.hypot(1.15,2.18)*yaw/2
 assert motion.max()<.05,motion.max()
 walls=unary_union([LineString([(x,z),(X,Z)]).buffer(.26) for key in ('2/1','2/2') for x,z,X,Z in _load().get(key,[]) if (x,z)!=(X,Z)]);prepare(walls)
 for x,z,a in np.concatenate((ideal,actual)):
  w,d=1.20,2.23;nx,nz=math.cos(a),-math.sin(a);ux,uz=math.sin(a),math.cos(a)
  q=Polygon([(x+nx*ww+ux*dd,z+nz*ww+uz*dd) for ww,dd in [(-w,-d),(w,-d),(w,d),(-w,d)]])
  assert P.covers(q) and B.disjoint(q) and walls.disjoint(q),(x,z,a)
 print('PASS exact source tile SHA',audit,'paved source area',round(P.area,2),'blockers',len(obs),'full vehicle-envelope poses',len(ideal)+len(actual),'max half movement bound',motion.max())
def run():
 import server
 actual_source_body_bounds();rows=real_bridge_records()
 http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);(tmp/'airport_bridge_audit.json').write_text(json.dumps(rows))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'WC_AIRPORT_TRAFFIC_POINTS' in x),None);assert src is not None,mode
    p=tmp/('entry_'+mode+'.js');p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node',str(ROOT/'test_wc_airport_source_traffic.cjs'),str(p)],cwd=tmp,check=True)
    source_certificate(tmp);print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
if __name__=='__main__':run()
