"""Exact frozen server HTML, independent overlay, nine actual New City road tiles + all facility source wall tiles."""
import json,re,subprocess,tempfile,types,sys
from pathlib import Path
from wc_new_city_tiles import world
from facility_walls_backend import _load
from wc_visible_world_contacts import apply
ROOT=Path(__file__).parent
server=types.ModuleType('server');server.__file__=str(ROOT/'server.py');sys.modules['server']=server
base=subprocess.check_output(['git','show','HEAD:server.py'],cwd=ROOT)
exec(compile(base,server.__file__,'exec'),server.__dict__)
def candidate(data):
 return data if b'function wcGeoColliderPresent(f)' in data else apply(data)
w=world(); ks=set(w.roads[14])|{tuple(map(int,k.split('/'))) for k in _load()}
with tempfile.TemporaryDirectory() as td:
 p=Path(td); tiles=p/'tiles.json';tiles.write_text(json.dumps([w.tile(14,x,z) for x,z in sorted(ks)]));meta=p/'meta.json';meta.write_text(json.dumps(w.meta()))
 for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
  doc=p/(name+'.html');data=candidate(data);doc.write_bytes(data)
  for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
  subprocess.run(['node',str(ROOT/'test_wc_visible_world_contacts.cjs'),str(doc),str(tiles)],cwd=ROOT,check=True)
  script=p/'script.js';script.write_bytes(next(js for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S) if b'The large hand-drawn V14 world' in js));subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_visible_furniture_links.cjs'),str(script),str(tiles),str(meta)],cwd=ROOT,check=True)
  print(name,'source roads/static walking, actual emitted physics, syntax PASS',flush=True)
 server.HTML=candidate(server.HTML);server.PEACEFUL_HTML=candidate(server.PEACEFUL_HTML);server._release_http()
