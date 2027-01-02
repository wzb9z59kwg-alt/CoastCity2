"""Exact emitted dual-mode collision and environmental particle regressions."""
import json,re,subprocess,tempfile
from pathlib import Path
import server
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
if __name__=='__main__':
 w=world()
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);fixture=p/'source-lots.json';rows=[h for h in w.tile(14,-1,0)['houses'] if h[7] and 6<h[4]<35 and 6<h[6]<35][:24];fixture.write_text(json.dumps(rows))
  scripts=[]
  for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
   script=p/(name+'.js');script.write_bytes(next(js for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S) if b'The large hand-drawn V14 world' in js));scripts.append(str(script));subprocess.run(['node','--check',str(script)],check=True);subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_ground_contacts.cjs'),str(script),str(fixture)],cwd=ROOT,check=True);print(name,'actual game contact PASS',flush=True)
  subprocess.run(['node',str(ROOT/'test_wc_crash_particle_ground.cjs'),str(ROOT/'wc_crash_particles.js'),*scripts],cwd=ROOT,check=True)
  server._release_http()
