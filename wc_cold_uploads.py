"""Schedule cold source uploads once, before each actual game draw."""
def apply(source):
    anchor=b'if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){render();'
    if source.count(anchor)!=1:
        raise RuntimeError("cold upload frame hook anchor mismatch")
    hook=b'if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){if(scene===\'play\'){const used=wcOriginalColdFrame(regionWorld,roomAt===home?home?.door:null,(++wcSourceColdTurn%2)===0);window.wcHumanColdFrame?.(!!used);}render();'
    source=source.replace(anchor,hook,1)
    marker=b'function frame(now){'
    if source.count(marker)!=1:raise RuntimeError('cold upload turn anchor mismatch')
    source=source.replace(marker,b'let wcSourceColdTurn=0;\n'+marker,1)
    pressure=b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,Math.min(quality,cc43Quality(null,quality)+1),wcTireRuntime)'
    selected=b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,quality,wcTireRuntime)'
    if source.count(pressure)!=1:raise RuntimeError('fixed grass preset anchor mismatch')
    return source.replace(pressure,selected,1)
