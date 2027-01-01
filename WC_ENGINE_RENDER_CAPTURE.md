# Reproducible static actual game renderer audit
These tools reproduce an offline street viewpoint with the game's shader and actual warmed tile-draw commands, not an image generator or live gameplay. Source vehicle meshes and sampled source actors are rendered from actual tile-population positions. No FPS claim; graphics calls during selection are CPU-captured, then the actual generated game shaders are executed on offscreen Mesa GLES. Real source textures, shadow geometry and transparent car glass are used. The actor poses are sampled from existing game walk animations, rather than a live game recording.

From the game checkout, regenerate fixtures:
```sh
mkdir -p /tmp/wc-audit
COAST_ACCOUNT_DB=:memory: PYTHONDONTWRITEBYTECODE=1 python -B - <<'PY'
import re,json,server,wc_new_city_tiles
from pathlib import Path
p=Path('/tmp/wc-audit')
(p/'main.js').write_text(max(re.findall(r'<script(?: [^>]*)?>(.*?)</script>',server.HTML.decode(),re.S),key=len))
w=wc_new_city_tiles.world()
(p/'meta.json').write_text(json.dumps(w.meta()))
(p/'tiles.json').write_text(json.dumps([w.tile(14,x,z) for x,z in [(-1,-1),(-1,0),(0,-1),(0,0),(1,-1),(2,4)]]))
PY
node --expose-internals wc_engine_capture.cjs /tmp/wc-audit/main.js /tmp/wc-audit/tiles.json /tmp/wc-audit/meta.json /tmp/wc-audit/scene '[-127.3,1.67,25]' '[-98,2.4,13.4]'
python wc_engine_render_capture.py /tmp/wc-audit/scene /tmp/wc-audit/scene.jpg
```
The raw generated capture can be tens of MB; it is deliberately not checked in. Python requires NumPy, Pillow and system Mesa libEGL/libGLESv2. The viewpoint and target are optional real map coordinates; use actual walkable positions. Test both generated shader modes with human_v3_shader_check.py. Browser and device validation are separate. The audit imports the complete emitted geographic traffic module, including source-route readiness and capacity helpers, so it remains compatible with source-population changes. Static terrain/collider queries use the decoded original tile; separately streamed facility meshes are not marked ready by this fixture. A view with no nearby vehicle may have no resident source UV atlas; choose another real sidewalk camera if a close source-textured vehicle is required.

For a source damage diagnostic, repeat the same capture camera with
`WC_CRASH_PREVIEW='{"x":-127.48,"z":-15.7,"levels":[6,0,4,0],"flat":2,"burn":false}'`
before the node command, selecting a real car nearest the specified map
coordinates. The actual damage mesh builder and glass shader are used;
the scene is still offline and the specified damage state is a sample.
