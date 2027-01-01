"""Exercise the actual geographic map painter in both emitted game modes."""
import re, subprocess, tempfile, unittest
from pathlib import Path
import server
class MapMarker(unittest.TestCase):
    def test_actual_emitted_marker(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            src=next(s for s in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',html.decode(),re.S) if 'function paintMap(c,mini)' in s)
            with tempfile.TemporaryDirectory() as d:
                js=Path(d)/'game.js';js.write_text(src)
                subprocess.run(['node','--check',str(js)],check=True)
                subprocess.run(['node','--expose-internals',str(Path(__file__).with_name('test_wc_player_marker.cjs')),str(js)],check=True)
if __name__=='__main__':unittest.main()
