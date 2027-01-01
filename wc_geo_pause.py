"""True local New City pause with independent title exit; no change to other modes."""
from pathlib import Path

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo pause anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'return {checkpoint,refresh};',b'return {checkpoint,refresh,button};')
    anchor=b'// Use the original pause control only to return to the real-world menu.'
    module=Path(__file__).with_name('wc_geo_pause.js').read_bytes()+b'\n'
    one(anchor,module+anchor)
    old=b"""// Use the original pause control only to return to the real-world menu.
$g('pause').addEventListener('click',e=>{if(!activated)return;wcGeoSaveController?.checkpoint();e.stopImmediatePropagation();leave();if(roomAt)exit();for(const q of geoPlaces)q.obj.door=q.original;geoPlaces=[];geoFlight=false;flightHeight=flightTarget=0;flyBtn.style.display='none';adminBtn.style.display='none';miniToggle.style.display='none';activated=false;scene='menu';menu.style.display='flex';$g('hud').style.display='none';$g('bigmap').style.display='none';mapOpen=false;phoneOpen=false;resetInput();},true);"""
    new=b"""// The legacy geographic title return stays unchanged for Miami.
function wcGeoReturnToMenu(){leave();if(roomAt)exit();for(const q of geoPlaces)q.obj.door=q.original;geoPlaces=[];geoFlight=false;flightHeight=flightTarget=0;flyBtn.style.display='none';adminBtn.style.display='none';miniToggle.style.display='none';activated=false;scene='menu';menu.style.display='flex';$g('hud').style.display='none';$g('bigmap').style.display='none';mapOpen=false;phoneOpen=false;resetInput();}
$g('pause').addEventListener('click',e=>{if(!activated)return;e.stopImmediatePropagation();if(wcNewCity&&(wcGeoPauseState.paused||wcGeoPause()))return;wcGeoSaveController?.checkpoint();wcGeoReturnToMenu();},true);"""
    one(old,new)
    # The paused local simulation advances neither physics nor global gameplay
    # helpers. Continue polling the V4 menu action and the existing audio path.
    one(b'last=now;try{cc85Smooth(now,dt);',
        b"""last=now;try{if(window.wcGeoLocalPaused?.()){acc=0;ht=0;wcPadTick(dt);if(soundEnabled&&now-soundRetryFrame>85){soundRetryFrame=now;try{tickSound()}catch(e){soundFailed=true;console.warn('Audio deaktiviert:',e.message)}}return;}cc85Smooth(now,dt);""")
    return source
