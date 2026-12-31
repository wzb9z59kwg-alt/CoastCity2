"""Actual HTTP entrypoint: source actors, vegetation and game prop data."""
import http.client,json,threading,unittest,gzip
from pathlib import Path
import server
class SourceRoutes(unittest.TestCase):
 def test_original_asset_routes(self):
  with server.LobbyServer(('127.0.0.1',0),server.Handler) as s:
   t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
   try:
    for m in ['reference-manifest.json','reference-police-manifest.json']:
     man=json.loads((Path('human-v3')/m).read_text());self.assertEqual(self.get(s,'/assets/human-v3/'+m),(Path('human-v3')/m).read_bytes())
     for item in man['actors']:
      for fname in [item['id']+'.whv',item['texture']]:
       p=Path('human-v3')/(fname+'.gz' if fname.endswith('.whv') else fname)
       self.assertEqual(self.get(s,'/assets/human-v3/'+fname),(gzip.decompress(p.read_bytes()) if fname.endswith('.whv') else p.read_bytes()),fname)
    for route,f in [('wc-foliage-v2.png','wc_foliage_v2.png'),('wc-foliage-v3.png','wc_foliage_v3.png'),('wc-foliage-v4.png','wc_foliage_v4.png'),('wc-refprop-pistol-v1.bin','wc_refprop_pistol.bin.gz'),('wc-refprop-long-v1.bin','wc_refprop_long.bin.gz'),('wc-refprop-throw-v1.bin','wc_refprop_throw.bin.gz')]:
     self.assertEqual(self.get(s,'/assets/'+route),Path(f).read_bytes())
    for p in Path('.').glob('wc_morecar_*_*.bin.gz'):
     route='/assets/'+p.name.removesuffix('.bin.gz').replace('_','-')+'-v1.bin'
     self.assertEqual(self.get(s,route),p.read_bytes(),route)
   finally:s.shutdown();t.join(timeout=3)
 def get(self,s,path):
  c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=10)
  try:
   c.request('GET',path);r=c.getresponse();self.assertEqual(r.status,200,path);return r.read()
  finally:c.close()
