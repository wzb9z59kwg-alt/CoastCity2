"""Install New City local checkpoints after the geographic/runtime transformations."""
from pathlib import Path

def apply(source, mode):
    if mode not in ('main', 'peaceful'):
        raise ValueError('Geo save mode')
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo save anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'window.wcSelectMainCharacter=function(value){',b'window.wcSelectMainCharacter=function(value,persist=true){')
    one(b'window.wcPendingMainCharacter=value;updateChoice();modelAt(value);',b'window.wcPendingMainCharacter=value;if(persist)updateChoice();else if(expansion)expansion.avatar=value===3?0:3+value;modelAt(value);')
    one(b'function geoStart(){if(!readyGeo)return;let start=spawn.slice(),spawnHeading=0;const tile=need(...spawn);if(wcLocalWorld){',
        b'function geoStart(saved=null,atSpawn=false){if(!readyGeo)return false;let start=spawn.slice(),spawnHeading=0;const tile=need(...(saved&&!atSpawn?[saved.position.x,saved.position.z]:spawn));if(!tile)return false;if(saved&&!atSpawn){start=[saved.position.x,saved.position.z];spawnHeading=saved.position.a;}else if(wcLocalWorld){')
    one(b'wcLocalChooseSpawn(tile,spawn,(x,z)=>!collides(x,z)&&!wetAt(x,z))',
        b"wcLocalChooseSpawn(tile,spawn,(x,z)=>wcNewCity?WCGeoSave.locationStatus({x,z},{within,loaded:(x,z)=>!!need(x,z),clear:geoClear,dry:(x,z)=>!wetAt(x,z)})==='safe':!collides(x,z)&&!wetAt(x,z))")
    one(b'activated=true;free=true;releaseStarted=true;scene=',b'if(saved&&!window.wcSelectMainCharacter?.(saved.lead.active,false))return false;activated=true;free=true;releaseStarted=true;scene=')
    one(b'if(window.wcLeadEnterWorld){window.wcLeadEnterWorld();}else{cash=accountProfile?.coins??10000;weapon=0;}cars=[];',
        b'if(saved){window.wcLeadRestore({leadProfiles:saved.lead});}else if(wcNewCity&&window.wcLeadBegin){window.wcLeadBegin(true);}else if(window.wcLeadEnterWorld){window.wcLeadEnterWorld();}else{cash=accountProfile?.coins??10000;weapon=0;}cars=[];')
    end=b"'ECHTES MIAMI \xc2\xb7 Freie Erkundung');}\nsoloButton.onclick"
    one(end,end.replace(b');}',b');return true;}'))
    one(b'readyGeo=true;soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;',b'readyGeo=true;soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;wcGeoSaveController?.refresh();')
    anchor=b'// Use the original pause control only to return to the real-world menu.'
    module=Path(__file__).with_name('wc_geo_save.js').read_bytes()+b'\nconst wcGeoSaveController=wcNewCity?wcInstallGeoSave('+repr(mode).encode()+b'):null;\n'
    one(anchor,module+anchor)
    one(b'if(!activated)return;e.stopImmediatePropagation();leave();',b'if(!activated)return;wcGeoSaveController?.checkpoint();e.stopImmediatePropagation();leave();')
    return source
