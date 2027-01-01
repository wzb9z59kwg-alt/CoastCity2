"""Exact generated HUD integration check, no browser/physical device FPS claim."""
import re, subprocess, threading, urllib.request
from pathlib import Path
import server
for key,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
    s=doc.decode()
    assert s.count('<canvas id="mini" width="240" height="160">')==1,key
    assert s.count("window.wcCrownPadInput?.(p,b,lx,ly,rx,ry);")==1,key
    assert s.count("window.wcCrownKeyInput?.(e);")==1,key
    assert "add('Tanzen','cc49DanceButton')" in s and '#cc49DanceButton,#punchbtn' in s,key
    assert '#sideActions,body[data-crown-hud] #hud :is(#prompt,#toast,#objective,#realInfo)' in s,key
    assert "if(window.wcV3GeoActive?.())" in s and "setText(by('cc76where')" in s,key
    assert 'let max=touchRun&&running?8.3:' in s,key
    assert '(wcNewCity&&wcPad.sprint||window.wcCrownTouchSprint?.())?9:5.7' in s,key
    assert s.count("window.wcCrownTouchSprint?.()")>=4,key
    assert s.count("t.el===cv&&t.fireAllowed&&!t.moved&&e.type==='pointerup'&&active()&&(e.pointerType==='mouse'||(aim&&weapon>0))")==1,key
    assert all(x in s for x in ('wcCrownClassicAdmin','wcCrownGeoAdmin','wcCrownMiniToggle','wcCrownFly','wcCrownHudInstalled','crownDriving','crownPlay','sourceCapabilities?.firesTouchEvents')),key
    assert "g.strokeStyle='#c148ff'" in s,key # real New City GPS path
    assert "g.fillStyle=mini?'#ffd36d':'white'" in s,key
    assert "ctx.fillStyle=mini?'#ffd36d':'white'" in s,key
    assert 'width:clamp(5px,.9vmin,7px)!important;height:clamp(5px,.9vmin,7px)!important;border-radius:50%' in s,key
    assert "aim&&!car&&!!weapon&&!wheelOpen&&active()?'block':'none'" in s,key
    # Actual game projection: same world-unit scale along both axes, at
    # correct 240x160 centre. No square bitmap stretched into a rectangle.
    m=re.search(r'function ivBase_ccIVMiniProject\([^)]*\)\s*\{[^}]+\}',s);assert m,key
    source=m.group(0)+"""
const p={x:10,z:20}; const k=.72;
const center=ivBase_ccIVMiniProject(10,20,0,p,0,k,240,160);
const a=ivBase_ccIVMiniProject(20,20,0,p,0,k,240,160);
const b=ivBase_ccIVMiniProject(10,30,0,p,0,k,240,160);
if(center[0]!==120||center[1]!==80||Math.abs(Math.hypot(a[0]-120,a[1]-80)-7.2)>1e-8||Math.abs(Math.hypot(b[0]-120,b[1]-80)-7.2)>1e-8)throw Error('distorted aspect');
"""
    subprocess.run(['node','-e',source],check=True)
    for script in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',doc,re.S):
        subprocess.run(['node','--check'],input=script,check=True)
    print(key,'actual minimap projection, source hooks, syntax PASS',flush=True)
server._release_http()
print('PASS actual generated main + Peaceful HUD and 23 readiness gates')
