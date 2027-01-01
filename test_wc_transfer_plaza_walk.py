"""Actual transfer plaza pedestrian pavement and obstacle certificate."""
import json,re,math,sys,subprocess,tempfile,threading,urllib.request
from pathlib import Path
from shapely.geometry import Polygon,box,LineString
from shapely.ops import unary_union
from shapely.affinity import rotate,translate
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
def prove():
 w=world();t=w.tile(14,0,0);rows=json.loads(re.search(r'const WC_TRANSFER_PLAZA_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1))
 land=unary_union([Polygon(p) for p in t['land']]);road=unary_union([LineString([a[:2],b[:2]]).buffer(width/2+3) for a,b,width,_ in t['roadMask']]);house=unary_union([translate(rotate(box(-w/2,-d/2,w/2,d/2),-a,use_radians=True),x,z).buffer(3) for _,x,z,a,w,h,d,*rest in t['houses']])
 # Parse the actual authored shelter placement, conservatively exclude
 # the entire roof/bench/collider envelope + one metre (not just posts).
 src=(ROOT/'wc_local_world.js').read_text();s=src[src.index('function wcNewCityTransferPlazas('):src.index('function wcFacilityColliderGrid(')]
 shelters=[tuple(map(float,r)) for r in re.findall(r'add\((\d+),(\d+),([\d.]+),([\d.]+)\)',s)]
 assert len(shelters)==4, shelters
 shelter=unary_union([box(x-W/2-1,z-D/2-1,x+W/2+1,z+D/2+1) for x,z,W,D in shelters]);pave=[Polygon(p) for p in t['accessPlazas']]
 assert 'poly(ground,[p],.025' in src and 'wcLocalReserved(x,z,2)' in src and "wcLocalReserved(x,z,.6)" in src
 assert len(pave)==2
 paths=[]
 for site,p in rows:
  line=LineString(p);c=line.buffer(.46);idx=0 if site=='airport' else 1
  assert pave[idx].covers(c) and land.covers(c) and road.disjoint(c) and house.disjoint(c) and shelter.disjoint(c),(site,p)
  paths.append(line)
 gap=min(a.distance(b) for i,a in enumerate(paths) for b in paths[i+1:]);assert gap>1.8
 print('PASS actual authored transfer plaza paving/land, rotated',len(t['houses']),'lot envelopes,',len(t['roadMask']),'road masks +3m, four shelter envelopes;',len(rows),'patrols',sum(q.length for q in paths),'m; minimum gap',gap)
 return t
def run_http(t):
 import server
 http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);fixture=tmp/'tile.json';fixture.write_text(json.dumps(t))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'WC_TRANSFER_PLAZA_WALKS' in x),None);assert src is not None,mode
    p=tmp/('entry_'+mode+'.js');p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node',str(ROOT/'test_wc_transfer_plaza_walk.cjs'),str(p),str(fixture)],cwd=ROOT,check=True)
    print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
if __name__=='__main__':
 t=prove()
 if '--source-only' not in sys.argv:run_http(t)
