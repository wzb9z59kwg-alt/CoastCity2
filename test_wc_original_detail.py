import json,unittest,struct
from pathlib import Path
import wc_world_data as w
class OriginalDetail(unittest.TestCase):
 def test_source_geometry(self):
  manifest=json.loads((w.HERE/'wc_world_detail.json').read_text())
  self.assertEqual(len(manifest['models']),383)
  self.assertEqual(sum(m['triangles'] for m in manifest['models'].values()),1718384)
  self.assertEqual(len(manifest['missing']),6)
  self.assertEqual(set(map(int,manifest['models'])),set(w.detail_models()))
  for id,m in manifest['models'].items():
   self.assertTrue(all(.999<r<1.001 for r in m['scale']),id)
   raw=w.asset_blob('detail',id);self.assertEqual(len(raw),22*m['triangles']);self.assertTrue(all(1<=tag<=6 for tag in raw[21::22]))
 def test_routes(self):
  status,meta,_=w.route('/api/wc-world/meta');self.assertEqual(status,200);self.assertEqual(len(meta['detailModels']),383)
  for id in (0,100,200,382):
   status,raw,_=w.route('/api/wc-world/detail/'+str(id));self.assertEqual(status,200);self.assertEqual(len(raw)%22,0)
  self.assertEqual(w.route('/api/wc-world/detail/348')[0],404)
if __name__=='__main__':unittest.main()
