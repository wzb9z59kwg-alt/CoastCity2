"""Regression on the actual emitted V4 controller, joystick and reset functions."""
import json,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class ControllerLifecycle(unittest.TestCase):
    def test_generated_v4_lifecycle_both_modes(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            a=s.index('const wcPad={id:null');b=s.index('function wcClimbStep(dt)',a)
            def line(prefix):return next(l for l in s.splitlines() if l.startswith(prefix))
            code={'pad':s[a:b],'reset':line('function resetInput(){'),'joy':line('function joy(x,y){'),'restore':line('function restoreMovement(){')}
            self.assertEqual(s.count('gamePolishFrame(now,dt);wcPadTick(dt);'),1)
            self.assertNotIn('ccPadTick(dt);gamePolishFrame(now,dt);wcPadTick(dt);',s)
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'pad.json';f.write_text(json.dumps(code))
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_input_guard.cjs')),str(f)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'function wcPadInvalidate()' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
