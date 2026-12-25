"""Legacy graphics startup defaults patches."""


def apply_graphics_default_patches(HTML: bytes) -> bytes:
    """Preserve the 9.2 patch order and strict anchor counts."""
    # Coast City 9.2 start every new page session in HIGH graphics; do not restore old graphics from saves.
    for _old, _new, _count in [
        ("id=\"quality\">GRAFIK: AUTO", "id=\"quality\">GRAFIK: HIGH", 1),
        ("scale=.85,quality=0,fps=60", "scale=1,quality=2,fps=60", 1),
        ("quality=clamp(d.quality||0,0,2);scale=[.85,.55,1][quality];", "scale=[.85,.55,1][quality];", 1),
        ("Coast City OneWorld 9.1 – 3D-Open-World-Spiel", "Coast City OneWorld 9.2 – 3D-Open-World-Spiel", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('9.2 graphics patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML
