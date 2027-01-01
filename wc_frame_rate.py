"""Attach an actual successful render-submission rate to both game modes."""
from pathlib import Path
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('render FPS anchor '+repr(a[:100]))
        source=source.replace(a,b,1)
    anchor=b'function frame(now){'
    module=Path(__file__).with_name('wc_frame_rate.js').read_bytes()+b'\n'
    one(anchor,module+anchor)
    one(b'if(document.hidden||cc50ContextLost)return;',b'if(document.hidden||cc50ContextLost){wcRenderedFPS.reset();frames=ft=0;return;}')
    # Measure after actual render+finish completed. A skipped map/title/metro
    # never registers as a successful rendered frame. The pre-existing adaptive
    # logic is preserved, including floors and hysteresis.
    normal=b'render();ivFinishFrame(now);try{ivLensStep(now);}catch(_){}window.cc36LastRender=now;'
    peaceful=b'render();window.cc36LastRender=now;'
    gate=b'if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){'
    render=normal if gate+normal+b'}' in source else peaceful
    a=b'frames++;ft+=raw;if(ft>1){fps=frames/ft;if(!mapOpen&&scene===\'play\'&&!phoneOpen){'
    b=gate+render+b'const wcRate=wcRenderedFPS.complete(performance.now());frames++;ft+=raw;if(ft>1){fps=wcRate??fps;if(wcRate!==null&&!mapOpen&&scene===\'play\'&&!phoneOpen){'
    one(a,b)
    one(b'frames=ft=0}'+gate+render+b'}',b'frames=ft=0}}else{wcRenderedFPS.reset();frames=ft=0;}')
    before=b"Math.round(fps)+' FPS'"
    n=source.count(before)
    if n not in (1,2):raise RuntimeError('render FPS legacy label anchor')
    source=source.replace(before,b"wcRenderFPSLabel()+' FPS'")
    one(b'if(Number.isFinite(fps))averageFPS=averageFPS===null?fps:smooth(averageFPS,limit(fps,1,240),1.5,dt);',b'averageFPS=wcRenderFPSValue();')
    one(b"fpsEl.textContent=averageFPS===null?'\xe2\x80\x93':Math.round(averageFPS);",b'fpsEl.textContent=wcRenderFPSLabel();')
    return source
