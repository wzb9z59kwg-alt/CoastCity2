"""Certify actual emitted closed resident circuits and execute a full lap per route."""
import json,re,subprocess,tempfile,os
from pathlib import Path
import server
import wc_new_city_tiles
ROOT=Path(__file__).parent
if os.getenv('WC_LOOP_OVERLAY')=='1':import wc_city_loops
else:wc_city_loops=None
for mode,raw in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 if wc_city_loops:raw=wc_city_loops.apply(raw)
 s=raw.decode()
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td);main=tmp/'main.js';script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'physics=function(dt){if(!activated||roomAt)' in x);main.write_text(script);subprocess.run(['node','--check',str(main)],check=True)
  w=wc_new_city_tiles.world();tiles=tmp/'tiles.json';meta=tmp/'meta.json';tiles.write_text(json.dumps([w.tile(14,x,z) for x,z in [(0,0),(-1,-1),(0,-1),(-1,0)]]));meta.write_text(json.dumps(w.meta()));data=tmp/'source.json'
  subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_city_loop_runtime.cjs'),str(main),str(tiles),str(meta),str(data)],cwd=Path(server.__file__).parent,check=True)
  result=json.loads(data.read_text());ids=[i for r in result for i in r['ids']];assert len(ids)==len(set(ids))==1000;assert sum(len(r['paths']) for r in result)==222
  assert sum(sum(r['routeCaps']) for r in result)==309
  assert all(r['maxActive']<=140 for r in result)
  if os.getenv('WC_LOOP_GEOMETRY')=='1':
   from shapely import Polygon,LineString,STRtree,union_all
   paths=[]
   for r in result:
    roads=[LineString(p).buffer(w/2,quad_segs=8) for p,w in r['roads']];roadtree=STRtree(roads)
    props=[Polygon(p).buffer(0) for p in r['props'] if len(p)>=3];ot=STRtree(props)
    walk=[Polygon(p) for p in r['walk'] if len(p)==3 and Polygon(p).area>1e-10];wt=STRtree(walk)
    land=union_all([Polygon(p) for p in r['land']]);
    for p in r['paths']:
     path=LineString(p);assert path.is_ring and path.length>=24;paths.append(path);c=path.buffer(.46,quad_segs=8)
     assert not any(c.intersection(roads[i]).area>1e-6 for i in roadtree.query(c))
     assert not any(c.intersection(props[i]).area>1e-6 for i in ot.query(c))
     assert land.buffer(.002).covers(c)
     pave=union_all([walk[i] for i in wt.query(c)],grid_size=.001)
     assert c.difference(pave.buffer(.005)).area<=.002
   assert min(p.distance(q) for i,p in enumerate(paths) for q in paths[i+1:])>=.94-1e-6
  print('PASS actual emitted',mode,len(script),'bytes, residents',len(ids),'routes 222, full lap simulation steps',sum(r['steps'] for r in result),'active peaks',[r['maxActive'] for r in result],flush=True)
