"""Run exact emitted geo save installer and actual geoStart from both game modes."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
import server

class NewCitySave(unittest.TestCase):
    def test_actual_generated_checkpoint_and_start(self):
        for mode, html in [('main',server.HTML),('peaceful',server.PEACEFUL_HTML)]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                s=html.decode()
                self.assertIn("const wcGeoSaveController=wcNewCity?wcInstallGeoSave('"+mode+"'):null;",s)
                self.assertIn('if(!activated)return;wcGeoSaveController?.checkpoint();e.stopImmediatePropagation();leave();', s)
                self.assertIn('if(persist)updateChoice();else if(expansion)expansion.avatar=',s)
                start=next(line for line in s.splitlines() if line.startswith('function geoStart(saved=null,atSpawn=false)'))
                # This function is emitted by the actual game server, including all map-specific logic.
                a=s.index('/* Local single-player New City checkpoints')
                b=s.index('const wcGeoSaveController=',a)
                helper=Path(d)/'geo.js';helper.write_text(s[a:b])
                entry=Path(d)/'start.js';entry.write_text(start)
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_save.cjs')),str(helper),str(entry)],check=True)
                # The whole generated script, not only the isolated harness, must compile.
                scripts=re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S)
                script=next(x for x in scripts if 'function geoStart(saved=null,atSpawn=false)' in x)
                complete=Path(d)/'game.js';complete.write_text(script)
                subprocess.run(['node','--check',str(complete)],check=True)

if __name__=='__main__':unittest.main()
