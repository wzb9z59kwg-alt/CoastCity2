"""Legacy terrain, stunt park access and map boundary patches."""


def apply_terrain_patches(HTML: bytes) -> bytes:
    """Preserve the 8.6 terrain patch order and expected replacement counts."""
    # Coast City 8.6 separate mountains from the stunt park.
    for _old, _new, _count in [
        ("xx=-430-35*Math.sin(i*.87+region)", "xx=(region===0?-630:-430)-35*Math.sin(i*.87+region)", 1),
        ("chunks.push({x:-430,z:0,farScenery:true,m:hills.upload()});", "chunks.push({x:region===0?-630:-430,z:0,farScenery:true,m:hills.upload()});", 1),
        ("if(p.x< -180)draw(sceneryMeshes.mountains);", "if(p.x< -180)draw(sceneryMeshes.mountains,regionIndex===0?-220:0,0,0);", 1),
        ("const MAPSPAN=760, MAPCENTER=-95;", "const MAPSPAN=1000, MAPCENTER=-125;", 1),
        ("extraGPS({x:-349,z:38});notice('STUNTPARK WEST · GPS zum Eingang. Fahre vom West Hills nach Westen.');", "extraGPS({x:-385,z:38});notice('STUNTPARK WEST · Folge dem GPS durch die westliche Einfahrt.');", 1),
        ("b.floor(-520,-76,-360,132,-.004,asphalt,1);", "b.floor(-520,-76,-360,132,.009,asphalt,1);", 1),
        ("b.floor(-370,26,-345,50,.03,[.29,.31,.32],1);", "b.floor(-380,30,-340,46,.065,[.25,.26,.27],32);for(const z of [30,45.8])b.floor(-380,z,-340,z+.16,.071,yellow);", 1),
        ("for(let z=20;z<90;z+=12)for(const x of [-515,-375])b.box(x,0,z,.5,.75,.5,yellow);", "for(let z=20;z<90;z+=12)b.box(-515,0,z,.5,.75,.5,yellow);for(let z=-68;z<130;z+=5)if(z<24||z>52)b.box(-363,0,z,.25,.7,.25,yellow);", 1),
        ("*MAPSPAN+MAPCENTER,-360,175)", "*MAPSPAN+MAPCENTER,regionIndex===0?-1650:-360,175)", 2),
        ("Coast City OneWorld 8.5 – 3D-Open-World-Spiel", "Coast City OneWorld 8.6 – 3D-Open-World-Spiel", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('8.6 stunt terrain patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML
