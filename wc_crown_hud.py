"""Crown City compact input-aware HUD. Presentation and input modality only.
Keep all existing game actions and save/network protocols authoritative.
"""
from pathlib import Path
ROOT=Path(__file__).parent
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Crown HUD anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # The actual canvas retains native map drawing, zoom and full-map actions.
    one(b'<canvas id="mini" width="160" height="160">',b'<canvas id="mini" width="240" height="160">')
    one(b"ctx.rotate(a);ctx.fillStyle='white';ctx.beginPath();ctx.moveTo(10,0);",b"ctx.rotate(a);ctx.fillStyle=mini?'#ffd36d':'white';ctx.beginPath();ctx.moveTo(10,0);")
    one(b"g.save();g.fillStyle='white';g.strokeStyle='#14222a';g.lineWidth=1.5;g.lineJoin='round';g.beginPath();g.moveTo(mx+dx*len",b"g.save();g.fillStyle=mini?'#ffd36d':'white';g.strokeStyle='#14222a';g.lineWidth=1.5;g.lineJoin='round';g.beginPath();g.moveTo(mx+dx*len")
    # Identify legacy controls for styling, without altering permissions or handlers.
    one(b"const adminHud=btn($('hud'),'ADMIN',()=>form('menu'));",b"const adminHud=btn($('hud'),'ADMIN',()=>form('menu'));adminHud.id='wcCrownClassicAdmin';")
    one(b"const adminBtn=document.createElement('button');adminBtn.textContent='ADMIN';",b"const adminBtn=document.createElement('button');adminBtn.id='wcCrownGeoAdmin';adminBtn.textContent='ADMIN';")
    one(b"const miniToggle=document.createElement('button');miniToggle.textContent='",b"const miniToggle=document.createElement('button');miniToggle.id='wcCrownMiniToggle';miniToggle.textContent='")
    one(b"const flyBtn=document.createElement('button');flyBtn.textContent='FLUG';",b"const flyBtn=document.createElement('button');flyBtn.id='wcCrownFly';flyBtn.textContent='FLUG';")
    # Read the same dead-zoned axes as the existing controller. Never infer
    # a device from presence/connection alone; the late helper checks intent.
    one(b"const playing=active(),used=Math.hypot(lx,ly,rx,ry)>.01||b.some(Boolean);",b"const playing=active(),used=Math.hypot(lx,ly,rx,ry)>.01||b.some(Boolean);window.wcCrownPadInput?.(p,b,lx,ly,rx,ry);")
    # A full-deflection touch joystick is an additional sprint request. Do
    # not mutate the controller flag or change its established L1 binding.
    one(b"mix(1.7,wcPad.sprint?9:6.5,",b"mix(1.7,(wcPad.sprint||window.wcCrownTouchSprint?.())?9:6.5,")
    one(b"let running=(held||pace===3)&&!exhausted;",b"const touchRun=!!window.wcCrownTouchSprint?.();let running=(held||pace===3||touchRun)&&!exhausted;")
    one(b"let max=pace===2?1.35:pace===1?2.3:running?8.3:4.8;",b"let max=touchRun&&running?8.3:pace===2?1.35:pace===1?2.3:running?8.3:4.8;")
    one(b"if(exhausted&&(held||pace===3))max=4.2;",b"if(exhausted&&(held||pace===3||touchRun))max=4.2;")
    one(b"wcNewCity&&wcPad.sprint?9:5.7",b"(wcNewCity&&wcPad.sprint||window.wcCrownTouchSprint?.())?9:5.7")
    one(b"===true&&!wcPad.sprint&&!state.carry&&!state.aim",b"===true&&!wcPad.sprint&&!window.wcCrownTouchSprint?.()&&!state.carry&&!state.aim")
    # Only the existing canvas tap path is gated. Desktop/gamepad controls are unchanged.
    one(b"t.el===cv&&t.fireAllowed&&!t.moved&&e.type==='pointerup'&&active())shoot()",b"t.el===cv&&t.fireAllowed&&!t.moved&&e.type==='pointerup'&&active()&&(e.pointerType==='mouse'||(aim&&weapon>0)))shoot()")
    one(b"if(!active()||car||![0,2].includes(e.button))return;\n  e.preventDefault();e.stopImmediatePropagation();",b"if(!active()||car||![0,2].includes(e.button)||window.wcCrownIgnoreCompatMouse?.(e))return;\n  e.preventDefault();e.stopImmediatePropagation();")
    # The native capture-phase desktop handler consumes WASD and action keys
    # before later listeners run. Record modality before it stops propagation.
    one(b"const wcDesktopKeys={KeyW:'w',KeyA:'a',KeyS:'s',KeyD:'d',ArrowUp:'arrowup',ArrowDown:'arrowdown',ArrowLeft:'arrowleft',ArrowRight:'arrowright'};\n window.addEventListener('keydown',e=>{",b"const wcDesktopKeys={KeyW:'w',KeyA:'a',KeyS:'s',KeyD:'d',ArrowUp:'arrowup',ArrowDown:'arrowdown',ArrowLeft:'arrowleft',ArrowRight:'arrowright'};\n window.addEventListener('keydown',e=>{\n  window.wcCrownKeyInput?.(e);")
    # Move the old dance action into the existing overflow menu instead of
    # keeping a sixth overlapping touch button. Keyboard T and pad binding remain.
    one("add('Stadtführer','cc7book');".encode(),"add('Stadtführer','cc7book');add('Tanzen','cc49DanceButton');".encode())
    # Keep the existing overflow keyboard binding even though its separate
    # touch button is removed from the HUD. Long-press/RMB Pause also opens it.
    one(b"const actions={Period:()=>{const b=[...document.querySelectorAll('button')]",b"const actions={Period:()=>{const b=$('cc76more')||[...document.querySelectorAll('button')]")
    css=ROOT.joinpath('wc_crown_hud.css').read_bytes()
    js=ROOT.joinpath('wc_crown_hud.js').read_bytes()
    one(b'</body>',b'<style>'+css+b'</style><script>'+js+b'</script></body>')
    return source
