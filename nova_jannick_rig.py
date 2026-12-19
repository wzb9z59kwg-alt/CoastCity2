"""NOVA #13: atomic, optional Jannick rig patch for the generated HTML.

Call apply(HTML) after the character pack is inserted. Do not enable until
CORE has coordinated the shared server.py hook and browser/device tests.
"""

PATCHES = (
    (b"const j=bones[i],m=mats[j],v=pos[i].map((q,a)=>q-joints[j].o[a]),normal=nor[i],o=origins[j],start=(frame*n+i)*6;",
     b"const j=bones[i],m=mats[j],v=pos[i].map((q,a)=>q-joints[j].o[a]),normal=nor[i],o=origins[j],start=(frame*n+i)*6; if(i>=faceStart&&i<faceEnd&&(name==='idle'||name==='dance')){const px=pos[i][0]-.044,py=pos[i][1],w=Math.max(0,1-Math.abs(py-1.397)/.047)*Math.max(0,1-Math.abs(px)/.105),pulse=name==='idle'?.5+.5*Math.sin(t):.5+.5*Math.sin(4*t);v[1]+=.008*w*pulse*(.35+.65*Math.min(1,Math.abs(px)/.07));}"),
    (b"set(1,2.2*Math.sin(t),8*Math.sin(t),3.2*Math.cos(t))",
     b"set(1,3.8*Math.sin(t)+.9*Math.sin(2*t),8*Math.sin(t),5.4*Math.cos(t)+1.1*Math.sin(2*t))"),
    (b"[.47,b],[.55,b],[.62,b]",
     b"[.47,b],[.55,sg===1?14:15],[.62,sg===1?14:15]"),
    (b"[.36,k],[.23,k]",
     b"[.36,k],[.23,sg===1?16:17]"),
    (b"set(k,55*lift);set(f,-18*lift);bob=.075",
     b"set(k,55*lift);set(wr,12*hit,sg*10*cross,sg*8*Math.cos(beat));set(an,-10*lift,0,sg*5*cross);set(f,-18*lift);bob=.075"),
)


def apply(html: bytes) -> bytes:
    """Fail closed on missing/ambiguous anchors; never partially patch."""
    start = b"function makeJannick(){"
    end = b"let jannick=null;"
    if html.count(start) != 1 or html.count(end) != 1:
        return html
    lo = html.index(start)
    hi = html.index(end)
    if hi <= lo:
        return html
    rig = html[lo:hi]
    if any(rig.count(old) != 1 or new in rig for old, new in PATCHES):
        return html
    for old, new in PATCHES:
        rig = rig.replace(old, new, 1)
    return html[:lo] + rig + html[hi:]
