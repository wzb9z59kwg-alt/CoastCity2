"""Run exact source-road spawn/admission checks in both generated game editions."""
import json,re,subprocess,tempfile
from pathlib import Path
import server
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as td:
    out=Path(td);tiles=out/'tiles.json';w=world()
    tiles.write_text(json.dumps([w.tile(14,x,z) for x in [-1,0,1] for z in [-1,0,1]]))
    for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
        doc=out/(name+'.html');doc.write_bytes(data)
        subprocess.run(['node',str(ROOT/'test_wc_traffic_spawn_admission.cjs'),str(doc),str(tiles)],cwd=ROOT,check=True)
        for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
        print(name,'actual traffic admission + syntax PASS',flush=True)
server._release_http()
