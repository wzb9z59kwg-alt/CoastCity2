"""Optional NOVA #13 jump launch refinement; apply after rig patch."""
PATCHES = (
    (b"launch=Math.sin(PI*Math.min(1,u0/.42)),asym=sg===1?1:.70;",
     b"launch=ease(u0/.12)*(1-ease((u0-.12)/.30)),asym=sg===1?1:.70;"),
    (b"set(b,-36*lift,0,-sg*(8+13*lift));set(wr,18*lift,sg*12*lift,0);set(u,-40*lift*asym);",
     b"set(b,-36*lift-12*launch,0,-sg*(8+13*lift));set(wr,18*lift,sg*12*lift,0);set(u,-40*lift*asym);"),
)

def apply(html: bytes) -> bytes:
    start, end = b"function makeJannick(){", b"let jannick=null;"
    if html.count(start) != 1 or html.count(end) != 1:
        return html
    lo, hi = html.index(start), html.index(end)
    if hi <= lo:
        return html
    rig = html[lo:hi]
    if any(rig.count(a) != 1 or b in rig for a, b in PATCHES):
        return html
    for a, b in PATCHES:
        rig = rig.replace(a, b, 1)
    return html[:lo] + rig + html[hi:]
