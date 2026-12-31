import gzip,http.client,threading,unittest
from pathlib import Path
import server
class SourceCarRoutes(unittest.TestCase):
 def test_source_car_asset_paths(self):
  s=server.LobbyServer(('127.0.0.1',0),server.Handler)
  t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
  try:
   for key in ('black','classic','luxury','sport','hyper','van','sedan','suv'):
    for lod in ('near','mid','tiny'):
     c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=10)
     c.request('GET',f'/assets/wc-morecar-{key}-{lod}-v1.bin');r=c.getresponse();data=r.read()
     self.assertEqual(r.status,200);self.assertEqual(r.getheader('Content-Encoding'),'gzip')
     name='wc_reference_'+key if key in ('sedan','suv') and lod=='near' else f'wc_morecar_{key}_{lod}'
     self.assertEqual(data,Path(name+'.bin.gz').read_bytes());self.assertEqual(len(gzip.decompress(data))%42,0);c.close()
  finally:s.shutdown();s.server_close();t.join(timeout=3)
if __name__=='__main__':unittest.main()
