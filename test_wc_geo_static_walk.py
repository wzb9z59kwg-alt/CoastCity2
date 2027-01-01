"""Run actual emitted New City physics against actual generated property rings."""
import json,re,subprocess,tempfile,os
from pathlib import Path
import server
import wc_new_city_tiles
ROOT=Path(__file__).parent
MODE=os.getenv('WC_STATIC_BASELINE')=='1'
if os.getenv('WC_STATIC_OVERLAY')=='1':
 import wc_geo_static_walk
else:wc_geo_static_walk=None
for mode,raw in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 if wc_geo_static_walk:raw=wc_geo_static_walk.apply(raw)
 s=raw.decode();i=s.index('physics=function(dt){if(!activated||roomAt)');j=s.index('releaseTick=function',i)
 # Use exact emitted helper region with known function boundaries.
 base='\n'.join(re.search(r'^function '+n+r'\([^\n]*',s,re.M).group(0) for n in ('inRing','inside','collides','geoClear'))
 if 'function wcGeoStaticPlayerCandidates' in s:
  a=s.index('// Actual static rings (including narrow trees');b=s.index('function geoWet',a) if 'function geoWet' in s[a:] else s.index('function geoDry',a)
  base+='\n'+s[a:b]
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td);main=tmp/'main.js';script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'physics=function(dt){if(!activated||roomAt)' in x);main.write_text(script);subprocess.run(['node','--check',str(main)],check=True)
  w=wc_new_city_tiles.world();tiles=tmp/'tiles.json';meta=tmp/'meta.json';tiles.write_text(json.dumps([w.tile(14,x,z) for x,z in [(0,0),(-1,-1),(0,-1),(-1,0)]]));meta.write_text(json.dumps(w.meta()));data=tmp/'source.json'
  subprocess.run(['node','--expose-internals',str(Path(server.__file__).with_name('test_wc_ordinary_corridors.cjs')),str(main),str(tiles),str(meta),str(data)],cwd=Path(server.__file__).parent,check=True)
  p=tmp/'physics.json';p.write_text(json.dumps({'helpers':base,'physics':s[i:j],'baseline':MODE}));subprocess.run(['node',str(ROOT/'test_wc_geo_static_walk.cjs'),str(p),str(data)],check=True)
 print('PASS actual emitted',mode,len(script),'bytes, original source rings + extracted physics',flush=True)
