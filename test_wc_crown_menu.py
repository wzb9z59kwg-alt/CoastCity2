"""Title menu structural and real local HTTP asset regression (no WebGL device/FPS claim).
Run from the root: COAST_ACCOUNT_DB=/tmp/crown-menu-test.sqlite3 python -B test_wc_crown_menu.py
"""
import hashlib,threading,urllib.request
from pathlib import Path
import server
from wc_crown_menu import ASSETS
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
    assert doc.count(b'if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){render();')==1,name
    assert doc.count(b'window.wcCrownTitleActive=()=>scene===')==1,name
    assert all(x in doc for x in (b'wcCrownGeoOnline',b'wcCrownGeoFree',b'wcCrownGeoLoad',b'wcCrownClassic',b'wcCrownAccount',b'nativeCards',b'ccchar-choice',b'releaseContinue',b'releaseGuide')),name
    assert doc.index(b'id="bootmsg"') < doc.index(b'root.id=\'wcCrownTitle\''),name
    assert b'CROWN CITY: SV' in doc and b'crown-menu-v1/background.jpeg' in doc,name
    assert b'<title>CC :SV</title>' in doc,name
# Unmodified user-authorized photographic background, actual rendered hero assets.
assert hashlib.sha256(Path('crown_menu_background.jpeg').read_bytes()).hexdigest()=='89811d1730a35678c0a5b9fc72e4c65358115eaee1ed58825ae663442489c4ee'
probe=server.LobbyServer(('127.0.0.1',0),server.Handler)
thread=threading.Thread(target=probe.serve_forever,daemon=True);thread.start()
try:
    host='http://127.0.0.1:'+str(probe.server_address[1])
    for url,(filename,mime) in ASSETS.items():
        with urllib.request.urlopen(host+url,timeout=10) as r:
            assert r.status==200 and r.headers['Content-Type']==mime and r.read()==Path(filename).read_bytes(),url
finally:
    probe.shutdown();probe.server_close();thread.join(timeout=2)
print('PASS exact main+Peaceful title wiring, initial loader separation, original background and all five real menu asset routes')
