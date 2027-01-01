"""Probe actual streamed entry scripts in both editions, then execute source state machine."""
import json,re,subprocess,tempfile,threading,urllib.request
from pathlib import Path
from wc_new_city_tiles import world
ROOT=Path(__file__).parent
if __name__=='__main__':
 import server
 w=world();http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
 try:
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);tile=tmp/'tile.json';meta=tmp/'meta.json';tile.write_text(json.dumps(w.tile(14,0,0)));meta.write_text(json.dumps(w.meta()))
   for mode,path in [('main','/?world=newcity&offline=1'),('peace','/peaceful?world=newcity&offline=1')]:
    p=tmp/('entry_'+mode+'.js');r=urllib.request.urlopen(base+path,timeout=10);b=r.read();assert r.status==200
    scripts=[]
    for m in re.finditer(rb'<script\b([^>]*)>(.*?)</script\s*>',b,re.S|re.I):
     q=re.search(rb'src="([^"]+)"',m.group(1))
     if q and q.group(1).startswith(b'/engine/'):
      r=urllib.request.urlopen(base+q.group(1).decode(),timeout=10);assert r.status==200;scripts.append(r.read())
     else:scripts.append(m.group(2))
    src=next((x for x in scripts if b'function wcGeoTick' in x),None);assert src is not None,mode
    p.write_bytes(src);subprocess.run(['node','--check',str(p)],check=True)
    subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_geo_police_events.cjs'),str(p),mode,str(tile),str(meta)],cwd=ROOT,check=True)
    print('PASS actual HTTP',mode,len(src),'engine bytes',flush=True)
 finally:http.shutdown();http.server_close()
