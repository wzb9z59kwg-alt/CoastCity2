"""Regression tests for the assembled graphics and boot pipeline."""
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import server


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = None
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            self.active = [dict(attrs).get('type', ''), '']

    def handle_endtag(self, tag):
        if tag == 'script' and self.active is not None:
            self.scripts.append(self.active)
            self.active = None

    def handle_data(self, data):
        if self.active is not None:
            self.active[1] += data


class PhotorealismRegression(unittest.TestCase):
    def test_shader_features_survive_assembly(self):
        for page in (server.HTML, server.PEACEFUL_HTML):
            with self.subTest(page_size=len(page)):
                self.assertEqual(page.count(b'float wcDirectVisibility='), 1)
                self.assertIn(b'float wetFilm,float micro,float shadow)', page)
                self.assertIn(b'float vis=(urbanRoad||urbanPaving||urbanConcrete||urbanBrick)?1.', page)
                self.assertIn(b'ccIVShadowTexel', page)
                self.assertIn(b'float wcPaneSky=', page)
                self.assertIn(b'&& !(M>=33.2&&M<33.6)', page)
                self.assertIn(b'level=.035+.965', page)
                self.assertNotIn(b'float patch=noise2(roadUV*.45)', page)
                self.assertEqual(page.count(b'gamePolishFrame(now,dt);wcPadTick(dt);'), 1)
                self.assertNotIn(b'ccPadTick(dt);gamePolishFrame(now,dt);wcPadTick(dt);', page)

    def test_post_pass_remains_bounded_and_connected(self):
        page = server.HTML
        self.assertEqual(page.count(b'const ivFinishFS='), 1)
        self.assertIn(b'vec2 tangent=vec2(-gradient.y,gradient.x)', page)
        self.assertIn(b'float knee=smoothstep(.70,.96,l)', page)
        self.assertIn(b'c-local', page)
        self.assertEqual(page.count(b'ivFinishFrame(now);try{ivLensStep(now);'), 1)
        self.assertIn(b'fps<33', page)
        self.assertIn(b'now-st.recoverAt<2000', page)

    def test_phase2_captures_both_renderers(self):
        for page in (server.HTML, server.PEACEFUL_HTML):
            self.assertEqual(page.count(b'const wcP2Frame=wcP2Begin('), 2)
            self.assertEqual(page.count(b'wcP2Frame?wcP2Frame.vp:'), 2)
            self.assertEqual(page.count(b'wcP2Install();'), 1)
            self.assertIn(b'gl.DEPTH_ATTACHMENT', page)
            self.assertIn(b'previousVP*vec4(world,1.)', page)
            self.assertIn(b'if(frame)wcP2End(frame)', page)
            self.assertGreater(page.rindex(b'wcP2Install();'), page.rindex(b'render=function()'))

    def test_phase3_photo_reference_integrated(self):
        for page in (server.HTML, server.PEACEFUL_HTML):
            self.assertEqual(page.count(b'const wcP3FinishFS='), 1)
            self.assertIn(b'wcP3Wall(buildingsMesh,a,q,y,top', page)
            self.assertIn(b'wcP3ClassicBalconies(b,o,col);', page)
            self.assertIn(b'wcP3Capture>.5&&M>6.5&&M<7.5', page)
            self.assertIn(b'wcP3Present(frame,st.hist[write])', page)
            self.assertIn(b'priorExposure', page)
            self.assertIn(b'P.xz/vec2(.48,.62)', page)

    def test_phase4_hdr_and_closeup_assets(self):
        for page in (server.HTML, server.PEACEFUL_HTML):
            self.assertIn(b'gl.RGBA16F', page)
            self.assertIn(b'EXT_color_buffer_float', page)
            self.assertIn(b'wcP4HDR>.5?wcP4Linear(outc)', page)
            self.assertIn(b'wcP3Measure(frame,st.color,true)', page)
            self.assertIn(b'wcP4Tone(c,e)', page)
            self.assertIn(b'wcP4Paint(C*tint', page)
            self.assertIn(b'wcP4Tree(b,X,0,Z', page)
            self.assertIn(b'wcP4Tree(details,x,y,z', page)
            self.assertIn(b'b.v[tire]=35.48', page)
            self.assertIn(b'wcP4Drain(details,cx', page)
            self.assertIn(b'photo-scale plaster microtexture', page)

    @unittest.skipUnless(shutil.which('node'), 'Node not installed')
    def test_phase2_frame_lifecycle(self):
        path = Path(__file__).with_name('test_photorealism_phase2.js')
        result = subprocess.run(['node', str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node not installed')
    def test_inline_scripts_parse(self):
        for name, page in [('main', server.HTML), ('peaceful', server.PEACEFUL_HTML)]:
            parser = Scripts()
            parser.feed(page.decode('utf-8'))
            self.assertIsNone(parser.active)
            with tempfile.TemporaryDirectory() as directory:
                for i, (kind, script) in enumerate(parser.scripts):
                    if kind not in ('', 'module', 'text/javascript', 'application/javascript') or not script.strip():
                        continue
                    with self.subTest(page=name, script=i):
                        path = Path(directory) / ('script.mjs' if kind == 'module' else 'script.js')
                        path.write_text(script, encoding='utf-8')
                        result = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
