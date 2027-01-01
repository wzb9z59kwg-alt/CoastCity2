"""Install New City geographic map navigation without changing Classic map input."""
from pathlib import Path

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo navigation anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    anchor=b'const mapCache=new WeakMap();let mapRaf=0;'
    module=Path(__file__).with_name('wc_geo_navigation.js').read_bytes()+b'\nconst wcGeoNavOldStart=geoStart;geoStart=function(...args){const result=wcGeoNavOldStart.apply(this,args);if(wcNewCity&&result)wcGeoNavClear();return result;};\n'
    one(anchor,module+anchor)
    dot=b'function dot(o,col){const [x,y]=pr(o.x,o.z);'
    one(dot,b'if(wcNewCity)wcGeoNavPaint(g,pr,p,mini);'+dot)
    one(b"['pointerdown','pointermove','pointerup','pointercancel','wheel','click'])mapCanvas.addEventListener",
        b"['pointerdown','pointermove','pointerup','pointercancel','lostpointercapture','wheel','click'])mapCanvas.addEventListener")
    one(b"if(type==='pointerdown'){mapCanvas.setPointerCapture?.(e.pointerId);",
        b"if(type==='pointerdown'){if(wcNewCity)wcGeoNavTap.down(e.pointerId,e.clientX,e.clientY,e.button===0||e.pointerType!=='mouse');mapCanvas.setPointerCapture?.(e.pointerId);")
    one(b"else if(type==='pointermove'&&pointers.has(e.pointerId)){pointers.set(e.pointerId,pos(e));",
        b"else if(type==='pointermove'&&pointers.has(e.pointerId)){if(wcNewCity)wcGeoNavTap.move(e.pointerId,e.clientX,e.clientY);pointers.set(e.pointerId,pos(e));")
    one(b"else if(type==='pointerup'||type==='pointercancel'){pointers.delete(e.pointerId);previous=gesture();}",
        b"else if(type==='pointerup'||type==='pointercancel'||type==='lostpointercapture'){if(wcNewCity){if(type==='pointerup'&&wcGeoNavTap.up(e.pointerId,e.clientX,e.clientY)&&mapOpen)wcGeoNavSelect(e);else if(type!=='pointerup')wcGeoNavTap.cancel(e.pointerId);}pointers.delete(e.pointerId);previous=gesture();}")
    hint=b"const hint=$g('bigmap').querySelector('span');if(hint)hint.textContent="
    one(hint,b"$g('clear').addEventListener('click',e=>{if(!activated||!wcNewCity)return;e.stopImmediatePropagation();wcGeoNavClear();scheduleMap();notice('GPS-Ziel entfernt');},true);"+hint)
    return source
