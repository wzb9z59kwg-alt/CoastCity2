"""Legacy compatibility stage: engine_aim_gate."""


def apply_aim_gate_patches(HTML: bytes) -> bytes:
    """Preserve the original stage in order."""
    # Coast City 10.3 aim-only firing.
    for _old, _new, _count in [
        ("requestAnimationFrame(frame);\n</script>", "\n/* 10.3: aim before firing, all local and multiplayer shots. */\nconst cc103Shoot=shoot;\nshoot=function(){if(typeof ccPeaceTakePhoto==='undefined'&&weapon>0&&!aim){input.fire=false;notice('Erst ZIELEN aktivieren');return;}return cc103Shoot();};\n\nrequestAnimationFrame(frame);\n</script>", 1),
        ("Coast City OneWorld 10.2 – 3D-Open-World-Spiel", "Coast City OneWorld 10.3 – 3D-Open-World-Spiel", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('10.3 patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML
