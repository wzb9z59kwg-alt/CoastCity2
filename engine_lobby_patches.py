"""Legacy 30-player lobby and delta traffic snapshot patches."""


def apply_lobby_patches(HTML: bytes) -> bytes:
    """Preserve the 8.7 lobby patch order and expected replacement counts."""
    # Coast City 8.7 30-player lobby and delta traffic snapshots.
    for _old, _new, _count in [
        ("owCount+' / 8 Spieler'", "owCount+' / 30 Spieler'", 1),
        ("owCount+'/8'", "owCount+'/30'", 1),
        ("bis zu 8 Spieler. Keine Codes", "bis zu 30 Spieler. Keine Codes", 1),
        ("bis zu acht Spieler", "bis zu 30 Spieler", 2),
        ("let d={token:session.token,state:mpStateExtras(onlineState()),events:", "let d={token:session.token,knownWorld:mpRegion===regionIndex?cc85WorldSeen:-1,state:mpStateExtras(onlineState()),events:", 1),
        ("if(mpRegion!==regionIndex||cc85WorldSeen!==stamp||cc85WorldLeader!==owLeader){", "if(Array.isArray(q.world.cars)&&(mpRegion!==regionIndex||cc85WorldSeen!==stamp||cc85WorldLeader!==owLeader)){", 1),
        ("Coast City OneWorld 8.6 – 3D-Open-World-Spiel", "Coast City OneWorld 8.7 – 3D-Open-World-Spiel", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('8.7 lobby patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML
