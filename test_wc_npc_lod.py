import gzip,struct,json,unittest,subprocess
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).parent
class ModernLODTest(unittest.TestCase):
 def test_all_actors(self):
  ids=[];counts=[]
  with Image.open(ROOT/'human-v3/npc-lod-atlas.png') as im:self.assertEqual(im.size,(2048,2048));self.assertEqual(im.mode,'RGBA')
  for group in range(4):
   data=gzip.decompress((ROOT/f'human-v3/npc-lod{group}.whv.gz').read_bytes())
   magic,n=struct.unpack_from('<4sI',data);self.assertEqual(magic,b'WCLD')
   h=json.loads(data[8:8+n]);self.assertEqual(h['version'],1)
   for id,(offset,len_) in h['models'].items():
    ids.append(id);d=data[8+n+offset:8+n+offset+len_];self.assertEqual(len(d),len_)
    magic,m=struct.unpack_from('<4sI',d);self.assertEqual(magic,b'WHV3');meta=json.loads(d[8:8+m]);self.assertEqual(meta['id'],id);self.assertTrue(meta['lod']);self.assertLessEqual(len(meta['parts']),2)
    raw=d[8+m:];tri=0
    for p in meta['parts']:
     self.assertEqual(p['texture'],'npc-lod-atlas.png');self.assertLessEqual(p['offset']+32*p['vertices'],len(raw));self.assertLessEqual(p['indexOffset']+p['indices']*2,len(raw));self.assertEqual(p['indices']%3,0)
     self.assertTrue(all(i[0]<p['vertices'] for i in struct.iter_unpack('<H',raw[p['indexOffset']:p['indexOffset']+2*p['indices']])))
     self.assertTrue(all(sum(raw[i+26:i+30]) in range(252,259) for i in range(p['offset'],p['offset']+32*p['vertices'],32)))
     tri+=p['indices']//3
    self.assertLessEqual(tri,1800);counts.append(tri)
  self.assertEqual(set(ids),{f'npc-{i:03d}' for i in range(102)}|{f'police-{i:03d}' for i in range(50)});self.assertEqual(len(ids),152)
  print('Verified 152 modern actor LODs, triangles',min(counts),max(counts))
 def test_generated_scripts(self):
  import server
  for source in [server.HTML,server.PEACEFUL_HTML]:
   self.assertIn(b'if(p.wcRagdoll){wcDrawRagdoll(p);return;}if(!own&&!peer&&!model)return;',source);self.assertIn(b'window.wcV3DrawDriver?.(c',source);self.assertNotIn(b'if(!own&&!peer&&!model){return wcOriginalNPC',source)
 def test_runtime_requests(self):
  subprocess.run(['node',str(ROOT/'test_wc_npc_lod_runtime.js')],cwd=ROOT,check=True)
if __name__=='__main__':unittest.main()
