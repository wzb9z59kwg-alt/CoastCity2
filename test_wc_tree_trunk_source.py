"""Exact original tree trunk LOD-independent collider proof.
Uses real packed wood geometry (source tag 2), clipping every triangle at
local y=.60m, and actual generated main/peace original placements/colliders.
"""
import gzip,struct,json,re,subprocess,tempfile,threading,urllib.request,hashlib,math
from pathlib import Path
import numpy as np
from shapely import MultiPoint,Polygon
from shapely.affinity import affine_transform
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
DT=np.dtype([('pos','<u2',(3,)),('norm','i1',(3,)),('color','u1',(3,)),('tag','u1')])
def source_hull():
 buf=gzip.open(ROOT/'wc_original_assets.pack.gz','rb').read();n=struct.unpack_from('<I',buf)[0];meta=json.loads(buf[4:4+n]);points=[];counts=[]
 for m in meta:
  if not m['name'].startswith('tree_'):continue
  assert m['span'][1]==4.556740760803223
  a=np.frombuffer(buf,dtype=DT,offset=4+n+m['offset'],count=m['count'])
  p=a['pos'].astype(float)*np.asarray(m['span'])/65535;p[:,0]-=m['span'][0]/2;p[:,2]-=m['span'][2]/2
  p=p.reshape(-1,3,3);tag=a['tag'].reshape(-1,3);clip=[]
  for tri in p[np.all(tag==2,axis=1)]:
   for A,B in zip(tri,np.roll(tri,-1,axis=0)):
    if A[1]<=.60:clip.append(A[[0,2]])
    if (A[1]<=.60)!=(B[1]<=.60):clip.append((A+(.60-A[1])/(B[1]-A[1])*(B-A))[[0,2]])
  points.extend(clip);counts.append((m['name'],m['count'],len(clip)))
 assert len(counts)==5
 h=MultiPoint(points).convex_hull
 src=(ROOT/'wc_local_world.js').read_text()
 # JS numerical literals allow leading dots; parse using regex pairs.
 text=re.search(r'const WC_TREE_TRUNK_HULL=(\[.*?\]);',src).group(1)
 ring=[list(map(float,p)) for p in re.findall(r'\[([-.\d]+),([-.\d]+)\]',text)]
 P=Polygon(ring);assert P.is_valid and len(ring)==16
 assert P.covers(h.buffer(.00799,join_style=2)) and h.buffer(.00801,join_style=2).covers(P)
 print('PASS actual original source tree all LOD lower woody hull',counts,'source SHA256',hashlib.sha256(buf).hexdigest(),'area',P.area)
 return h
def certify(data,h):
 counts={};old_miss=0;old_excess=0.;new_excess=0.
 for tile in data:
  for row in tile['rows']:
   a=row['a'];kind=row['kind'];counts[kind]=counts.get(kind,0)+1
   s=a['h']/4.556740760803223;A=a['a'];C=math.cos(A)*s;S=math.sin(A)*s
   real=affine_transform(h,[C,S,-S,C,a['x'],a['z']]);p=Polygon(row['ring'])
   assert p.covers(real) and real.buffer(.015*s,join_style=2).covers(p),(tile['tx'],tile['tz'],a)
   if kind=='ordinary':old=Polygon([(a['x']+.20*math.cos(i*math.pi/6),a['z']+.20*math.sin(i*math.pi/6)) for i in range(12)])
   else:
    r=.22 if kind=='park' else .18
    old=Polygon([(a['x']-r,a['z']-r),(a['x']+r,a['z']-r),(a['x']+r,a['z']+r),(a['x']-r,a['z']+r)])
   if not old.covers(real):old_miss+=1
   old_excess+=old.difference(real).area;new_excess+=p.difference(real).area
 assert counts.get('ordinary',0)>100 and counts.get('park',0)>0 and counts.get('luna',0)>0
 print('PASS all actual city trees source render transform and collider',counts,'old undersized trees',old_miss,'old excess area',old_excess,'new padded excess area',new_excess)
if __name__=='__main__':
 import server
 h=source_hull();w=world();http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);tiles=tmp/'tiles.json';meta=tmp/'meta.json';tiles.write_text(json.dumps([w.tile(14,x,z) for x,z in [(0,0),(-1,-1),(0,-1),(-1,0)]]));meta.write_text(json.dumps(w.meta()))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    p=tmp/('entry_'+mode+'.js');r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'function wcLocalTreeTrunk' in x),None);assert src is not None,mode
    p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    data=tmp/(mode+'.json')
    subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_tree_trunk_source.cjs'),str(p),str(tiles),str(meta),str(data)],cwd=ROOT,check=True)
    certify(json.loads(data.read_text()),h)
    print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
