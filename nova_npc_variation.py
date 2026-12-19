"""Optional NPC visual variation; no gameplay or network changes."""
OLD = b"st={tint:[.83+.17*u(11),.83+.17*u(31),.83+.17*u(53)],width:.92+.16*u(71),height:.94+.12*u(89)}"
NEW = b"st={tint:[.72+.28*u(11),.72+.28*u(31),.72+.28*u(53)],width:.88+.24*u(71),height:.92+.16*u(89)}"

def apply(html: bytes) -> bytes:
    start = b"function wcOriginalNPC(p,phase,kind,tilt){"
    end = b"human=function(p,phase=0,kind=0,tilt=0){"
    if html.count(start) != 1:
        return html
    lo = html.index(start)
    hi = html.find(end, lo)
    if hi < 0:
        return html
    block = html[lo:hi]
    if block.count(OLD) != 1 or NEW in block:
        return html
    return html[:lo] + block.replace(OLD, NEW, 1) + html[hi:]
