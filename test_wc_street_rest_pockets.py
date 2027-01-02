"""Actual generated New City runtime + real world tiles and CC0 source pack."""
import json,re,subprocess,tempfile
from pathlib import Path
import server
from wc_new_city_tiles import world

ROOT=Path(__file__).parent
if __name__=='__main__':
 w=world()
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);tiles=p/'tiles.json';meta=p/'meta.json';tiles.write_text(json.dumps([w.tile(14,x,z) for x,z in [(-1,0),(-2,-1),(-3,1),(0,-2),(1,1)]]));meta.write_text(json.dumps(w.meta()))
  for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
   script=p/'script.js';script.write_bytes(next(js for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S) if b'The large hand-drawn V14 world' in js));subprocess.run(['node','--check',str(script)],check=True);subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_street_rest_pockets.cjs'),str(script),str(tiles),str(meta)],cwd=ROOT,check=True);print(name,'actual runtime PASS',flush=True)
  server._release_http()
