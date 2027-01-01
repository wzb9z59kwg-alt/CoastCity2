"""Verify the actual emitted New City pause UI/handler and whole game frame."""
import json,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeographicPause(unittest.TestCase):
    def test_local_pause_preserves_world_both_modes(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            lines=s.splitlines()
            start=s.index('/* New City local pause:')
            end=s.index('// The legacy geographic title return stays unchanged for Miami.',start)
            data={'module':s[start:end],'returnMenu':next(l for l in lines if l.startswith('function wcGeoReturnToMenu(){')),'listener':next(l for l in lines if l.startswith("$g('pause').addEventListener('click',e=>{if(!activated)return;e.stopImmediatePropagation();if(wcNewCity")), 'frame':next(l for l in lines if l.startswith('function frame(now){'))}
            self.assertIn('if(window.wcGeoLocalPaused?.()){acc=0;ht=0;wcPadTick(dt);',data['frame'])
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'geo.json';f.write_text(json.dumps(data))
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_pause.cjs')),str(f)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'const wcGeoPauseState=' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
