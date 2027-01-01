"""Verify actual emitted New City physics and V4 controller wall/sprint behavior."""
import json,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeographicLocomotion(unittest.TestCase):
    def test_sprint_and_ghost_wall_guard_both_modes(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            a=s.index('physics=function(dt){if(!activated||roomAt)')
            b=s.index('releaseTick=function',a)
            p=s.index('const wcPad={id:null');q=s.index('function wcClimbStep(dt)',p)
            data={'physics':s[a:b],'pad':s[p:q]}
            self.assertIn('window.wcGeoClimbUnavailable=()=>wcNewCity&&activated&&!roomAt;',s)
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'geo.json';f.write_text(json.dumps(data))
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_locomotion.cjs')),str(f)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'const wcNoGeoClimb=' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
