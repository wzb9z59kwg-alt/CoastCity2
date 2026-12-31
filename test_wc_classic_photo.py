import re, subprocess, tempfile, unittest
import server

class ClassicPhoto(unittest.TestCase):
 def test_original_city_uses_distinct_facade_materials(self):
  for page in [server.HTML,server.PEACEFUL_HTML]:
   self.assertEqual(page.count(b'float wcFamily=clamp(floor((M-2.)*10.+.5),0.,3.);'),1)
   self.assertIn(b'col,2+wcFamily*.10);',page)
   self.assertIn(b'float wcCityDist=length(eye-P);',page)
   self.assertIn(b'float wcReveal=1.-smoothstep',page)
   self.assertIn(b'float wcSill=',page)
   self.assertIn(b'float wcPaneSky=',page)
 def test_assembly_scripts(self):
  for page in [server.HTML,server.PEACEFUL_HTML]:
   for source in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',page,re.S):
    if b'float wcFamily=clamp' in source:
     with tempfile.NamedTemporaryFile(suffix='.mjs') as f:
      f.write(source);f.flush();subprocess.run(['node','--check',f.name],check=True)
