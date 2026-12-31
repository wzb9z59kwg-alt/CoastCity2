import gzip,http.client,json,threading,unittest,io,hashlib
from pathlib import Path
from PIL import Image
import server,wc_texcar
class SourceUVCarRoutes(unittest.TestCase):
 def test_original_uv_assets(self):
  s=server.LobbyServer(('127.0.0.1',0),server.Handler)
  t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
  def get(path):
   c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=10)
   try:c.request('GET',path);r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
   finally:c.close()
  try:
   rows=json.loads(Path('wc_texcar_manifest.json').read_text())['vehicles']
   self.assertEqual(len(rows),8)
   mids={x['key']:x for x in json.loads(Path('wc_texcar_mid_manifest.json').read_text())}
   self.assertEqual(set(mids),set(x['key'] for x in rows))

   self.assertIn(b'wcTexCarAssetRev=',server.HTML)
   self.assertIn(b'wcTexCarAssetRev=',server.PEACEFUL_HTML)

   for row in rows:
    k=row['key']
    code,blob,h=get('/assets/wc-texcar-'+k+'-near-v1.bin?v='+wc_texcar.asset_revision(k));self.assertEqual(code,200)
    self.assertEqual(h['Content-Encoding'],'gzip');self.assertEqual(blob,Path('wc_texcar_'+k+'_near.bin.gz').read_bytes())
    self.assertEqual(len(gzip.decompress(blob)),row['triangles']*45+row['cabin_triangles']*42);self.assertEqual(hashlib.sha256(blob).hexdigest(),row['mesh_sha256'])
    mid=mids[k]
    code,mdata,h=get('/assets/wc-texcar-'+k+'-mid-v1.bin?v='+wc_texcar.asset_revision(k));self.assertEqual(code,200)
    self.assertEqual(h['Content-Encoding'],'gzip');self.assertEqual(mdata,Path('wc_texcar_'+k+'_mid.bin.gz').read_bytes())
    self.assertEqual(len(mdata),mid['gzip_bytes']);self.assertEqual(hashlib.sha256(mdata).hexdigest(),mid['sha256'])
    self.assertEqual(len(gzip.decompress(mdata)),mid['triangles']*45+mid['cabin_triangles']*42)
    code,img,h=get('/assets/wc-texcar-'+k+'-v1.webp?v='+wc_texcar.asset_revision(k));self.assertEqual(code,200);self.assertEqual(h['Content-Type'],'image/webp')
    self.assertEqual(img,Path('wc_texcar_'+k+'.webp').read_bytes());self.assertEqual(hashlib.sha256(img).hexdigest(),row['texture_sha256'])
    with Image.open(io.BytesIO(img)) as a:
     self.assertEqual(a.size,(1024,1024));self.assertEqual(a.mode,'RGBA');lo,hi=a.getchannel('A').getextrema();self.assertLess(lo,128);self.assertGreater(hi,191)
   self.assertEqual(get('/assets/wc-texcar-invalid-near-v1.bin')[0],404)
   self.assertEqual(get('/assets/wc-texcar-invalid-mid-v1.bin')[0],404)
   self.assertEqual(get('/assets/wc-texcar-black-near-v1.webp')[0],404)
  finally:s.shutdown();s.server_close();t.join(timeout=3)
if __name__=='__main__':unittest.main()
