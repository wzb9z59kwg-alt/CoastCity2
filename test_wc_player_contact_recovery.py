"""Actual generated player-collision tests against the authored New City source map."""
import json, os, re, subprocess, tempfile
from pathlib import Path
import server
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as td:
    out=Path(td); tiles=out/'tiles.json'; w=world()
    tiles.write_text(json.dumps([w.tile(14,x,z) for x in [-1,0] for z in [-1,0]]))
    for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
        doc=out/(name+'.html');doc.write_bytes(data)
        args=['node',str(ROOT/'test_wc_player_contact_recovery.cjs'),str(doc),str(tiles)]
        if os.getenv('WC_CLASSIC_BLOCKS'):args.append(os.environ['WC_CLASSIC_BLOCKS'])
        subprocess.run(args,cwd=ROOT,check=True)
        for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
        print(name,'actual emitted source collision/road and syntax PASS',flush=True)
server._release_http()
