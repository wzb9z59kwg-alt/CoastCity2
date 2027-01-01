"""Actual new-city ordinary sidewalk swept footprint regression.

Uses the real generated main/peace engine, actual backend tiles and emitted
Mesh sidewalk triangles + actual registered static collider rings. GL upload
only is stubbed. Shapely is a test dependency, never used in gameplay.
"""
import json,re,subprocess,tempfile,threading,urllib.request
from pathlib import Path
from shapely import Polygon,LineString,STRtree
from shapely.ops import unary_union
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
R=.46
def certify(data):
 counts={};ntri=nprops=nroads=0;all_paths=[]
 for r in data:
  roads=[LineString(p).buffer(w/2,quad_segs=8) for p,w in r['roads']];roadtree=STRtree(roads)
  props=[Polygon(p).buffer(0) for p in r['props'] if len(p)>=3];ot=STRtree(props)
  walk=[Polygon(p) for p in r['walk'] if len(p)==3 and Polygon(p).area>1e-10];wt=STRtree(walk)
  land=unary_union([Polygon(p) for p in r['land']]);ntri+=len(walk);nprops+=len(props);nroads+=len(roads)
  for p in r['paths']:
   path=LineString(p);all_paths.append(path);c=path.buffer(R,quad_segs=8)
   assert not any(c.intersection(roads[i]).area>1e-6 for i in roadtree.query(c)),('asphalt',p)
   assert not any(c.intersection(props[i]).area>1e-6 for i in ot.query(c)),('static collider',p)
   assert land.buffer(.001).covers(c),('land/tile',p)
   # Local union of actual emitted source triangles; no whole-map heavy union.
   pave=unary_union([walk[i] for i in wt.query(c)])
   assert c.difference(pave.buffer(.002)).area<=.002,('uncovered paving',p)
  assert r['n']<=140 and r['cars']==78
  counts[(r['tx'],r['tz'])]=len(r['paths'])
 assert counts=={(0,0):125,(-1,-1):133,(0,-1):131,(-1,0):140},counts
 # Reserve disjoint path capsules so normal walkers (two .46m people)
 # can follow any animation phase and never cross each other's route.
 # Includes all 4 tiles together, not just same-tile spawned neighbors.
 tree=STRtree(all_paths);nearest=min(p.distance(q) for i,p in enumerate(all_paths) for q in all_paths[i+1:])
 assert nearest>=.94-1e-6,nearest
 for i,p in enumerate(all_paths):
  assert all(j<=i or p.distance(all_paths[j])>=.94-1e-6 for j in tree.query(p.buffer(.94)))
 print('PASS all',len(all_paths),'ordinary patrols mutually separated; closest complete route distance',nearest,'m')
 print('PASS all city building-owning tiles',sum(counts.values()),'ordinary patrols,',ntri,'actual pavement triangles,',nprops,'static source collider rings,',nroads,'road masks; no full-body asphalt, collision, land or pavement overlap')
if __name__=='__main__':
 import server
 w=world();http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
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
    src=next((x for x in scripts if b'function wcGeoSourceSidewalkRoute' in x),None);assert src is not None,mode
    p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    data=tmp/(mode+'.json')
    subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_ordinary_corridors.cjs'),str(p),str(tiles),str(meta),str(data)],cwd=ROOT,check=True)
    certify(json.loads(data.read_text()))
    print('PASS actual HTTP',mode,len(src),'engine bytes')
 finally:http.shutdown()
