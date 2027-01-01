"""Regression on real emitted geographic physics and stationary vehicle footprints."""
import json,os,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeoParkedWalk(unittest.TestCase):
    def test_parked_body_collision(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode();a=s.index('physics=function(dt){if(!activated||roomAt)');b=s.index('releaseTick=function',a)
            data={'physics':s[a:b],'baseline':'const parked=wcNewCity&&s>2.8&&(dx||dz)?' not in s[a:b]}
            self.assertEqual(data['baseline'],os.environ.get('WC_PARKED_WALK_BASELINE')=='1')
            with tempfile.TemporaryDirectory() as d:
                file=Path(d)/'geo.json';file.write_text(json.dumps(data));subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_parked_walk.cjs')),str(file)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'physics=function(dt){if(!activated||roomAt)' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
