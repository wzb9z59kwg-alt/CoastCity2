"""V4 controller lifecycle: neutral re-arm, explicit input ownership, safe polling."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Controller lifecycle anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # Production's older V4 wheel and development's dwell-selection V4 have different tail fields.
    one(b'const wcPad={id:null,prev:[],',b"const wcPad={id:null,signature:'',armed:false,wasActive:null,prev:[],")
    one(b"function wcPadClear(){if(wcPad.owned){input.x=input.y=0;input.fire=false;aim=false;}wcPad.owned=false;wcPad.sprint=false;wcPad.wall=null;wcPad.wheel=false;wcPad.prev=[];wcPad.id=null;}\nwindow.addEventListener('blur',wcPadClear);",
        b"""// Give movement back to the currently held touch joystick, never to stale pad axes.
function wcPadYield(){
 if(wcPad.owned){
  if(keys.size){input.x=Number(keys.has('d')||keys.has('arrowright'))-Number(keys.has('a')||keys.has('arrowleft'));input.y=Number(keys.has('w')||keys.has('arrowup'))-Number(keys.has('s')||keys.has('arrowdown'));}else restoreMovement();
  input.fire=false;aim=false;
 }
 wcPad.owned=false;wcPad.sprint=false;wcPad.wall=null;wcPad.dance=0;wcPad.wheel=false;wcPad.hover=-1;wcPad.held=0;
}
function wcPadInvalidate(){wcPadYield();wcPad.armed=false;wcPad.wasActive=null;wcPad.prev=[];}
function wcPadClear(){wcPadInvalidate();wcPad.id=null;wcPad.signature='';}
// Install after the V4 state is initialized; the initial engine reset stays unchanged.
const wcPadOriginalReset=resetInput;resetInput=function(...args){const result=wcPadOriginalReset.apply(this,args);wcPadInvalidate();return result;};
window.addEventListener('blur',wcPadInvalidate);
document.addEventListener('visibilitychange',()=>{if(document.hidden)wcPadInvalidate();});
window.addEventListener('gamepaddisconnected',e=>{if(e.gamepad?.index===wcPad.id)wcPadClear();});""")
    one(b""" if(document.hidden||!document.hasFocus()){wcPadClear();return;}
 let pads=Array.from(navigator.getGamepads?.()||[]).filter(Boolean),p=pads.find(g=>g.index===wcPad.id)||pads.find(g=>g.mapping==='standard');
 if(!p||p.mapping!=='standard'){wcPadClear();return;}
 let b=p.buttons.map(v=>v.pressed||v.value>.45),edge=i=>b[i]&&!wcPad.prev[i];
 if(wcPad.id!==p.index){wcPad.prev=b.slice();wcPad.id=p.index;}
 let [lx,ly]=wcStick(p.axes[0],p.axes[1]),[rx,ry]=wcStick(p.axes[2],p.axes[3]);
 if(edge(15)){if(scene==='pause')$('start').click();else if(active())$('pause').click();}
 if(edge(12)){if(phoneOpen)closePhone();else if(active())showPhone();}
 if(!active()){if(wcPad.owned){input.x=input.y=0;input.fire=false;aim=false;}wcPad.owned=false;wcPad.sprint=false;wcPad.wall=null;wcPad.prev=b;return;}""",
        b""" if(document.hidden||!document.hasFocus()){wcPadInvalidate();return;}
 let p;try{
  const pads=Array.from(navigator.getGamepads?.()||[]).filter(g=>g&&g.connected!==false&&g.mapping==='standard');
  p=pads.find(g=>g.index===wcPad.id)||pads[0];
 }catch(_){wcPadClear();return;}
 if(!p){wcPadClear();return;}
 const signature=p.index+':'+String(p.id||'')+':'+p.mapping;
 if(wcPad.signature!==signature){wcPadClear();wcPad.id=p.index;wcPad.signature=signature;}
 let b=Array.from(p.buttons||[],v=>!!(v?.pressed||v?.value>.45));
 let [lx,ly]=wcStick(p.axes?.[0],p.axes?.[1]),[rx,ry]=wcStick(p.axes?.[2],p.axes?.[3]);
 const playing=active(),used=Math.hypot(lx,ly,rx,ry)>.01||b.some(Boolean);
 if(wcPad.wasActive!==playing){wcPadYield();wcPad.armed=false;wcPad.wasActive=playing;}
 if(keys.size||touch.size||document.activeElement?.closest?.('input,textarea,select,[contenteditable=true]')){
  wcPadYield();wcPad.armed=false;wcPad.prev=b;return;
 }
 if(!wcPad.armed){wcPad.prev=b;if(!used){wcPad.armed=true;if('fireLock' in wcPad)wcPad.fireLock=false;}return;}
 const edge=i=>b[i]&&!wcPad.prev[i];
 const changed=()=>{
  const now=active();if(wcPad.armed&&now===playing)return false;
  wcPadYield();wcPad.armed=false;wcPad.wasActive=now;wcPad.prev=b;return true;
 };
 if(edge(15)){if(scene==='pause')$('start').click();else if(playing)$('pause').click();if(changed())return;}
 if(edge(12)){if(phoneOpen)closePhone();else if(playing)showPhone();if(changed())return;}
 if(!playing){wcPadYield();wcPad.prev=b;return;}""")
    one(b""" let used=Math.hypot(lx,ly,rx,ry)>.01||b.some(Boolean);
 if(!used&&!wcPad.owned){wcPad.prev=b;return;}
 if(keys.size||touch.size){wcPad.owned=false;wcPad.prev=b;return;}""",
        b""" if(!used&&!wcPad.owned){wcPad.prev=b;return;}
 if(keys.size||touch.size){wcPadYield();wcPad.armed=false;wcPad.prev=b;return;}""")
    one(b" if(edge(3))action();",b" if(edge(3)){action();if(changed())return;}")
    return source
