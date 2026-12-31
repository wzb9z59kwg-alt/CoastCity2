import unittest,re,subprocess,tempfile
import server
class DirectStart(unittest.TestCase):
 def test_no_aerial_intro(self):
  for source in [server.HTML,server.PEACEFUL_HTML]:
   self.assertIn(b'wcStartWithoutFlyover=true',source)
   self.assertNotIn(b'ivLiveIntro',source)
   self.assertNotIn(b'caventra.iv.intro.v4.',source)
   for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',source,re.S):
    if b'wcStartWithoutFlyover' in js:
     with tempfile.NamedTemporaryFile(suffix='.mjs') as f:f.write(js);f.flush();subprocess.run(['node','--check',f.name],check=True)
