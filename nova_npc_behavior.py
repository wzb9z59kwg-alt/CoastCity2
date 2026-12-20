"""Optional NPC ambient personalities for #13, without route/network changes.

CORE: apply to the main HTML after the IV ambient pedestrian patch and
before _IV_REV / _iv_pack_live, so the shell and live module agree.
"""
OLD = b"""function pedestrianStep(p,dt){
 let id=personProfile(p),near=!roomAt&&D(p,actor())<42;
 if(id.restUntil>clock){p.phase=0;return true;}
 if(clock>id.stopAt){
  id.restUntil=clock+(near?3.5:1.7)+(id.id%5)*.5;
  id.stopAt=id.restUntil+(near?8:18)+id.id%19;
  if(near&&!p.stun&&!p.dead&&!p.motion&&!(p.gesture?.until>clock)&&!(p.chatUntil>clock)&&!(p.panicUntil>clock)){
   const turn=Math.floor(clock/10+id.id)%4;
   if(turn===0||turn===1)p.gesture={type:'phone',until:id.restUntil};
   else if(turn===2){const q=people.find(q=>q!==p&&!q.dead&&!q.stun&&D(q,p)<3);if(q)p.gesture={type:'wave',until:clock+1.5,face:{x:q.x,z:q.z}};}
  }
  p.phase=0;return true;
 }
 return false;
}"""

NEW = b"""function pedestrianStep(p,dt){
 let id=personProfile(p),near=!roomAt&&D(p,actor())<42;
 if(id.restUntil>clock){p.phase=0;return true;}
 if(clock>id.stopAt){
  id.restUntil=clock+(near?3.5:1.7)+(id.id%5)*.5;
  id.stopAt=id.restUntil+(near?8:18)+id.id%19;
  if(near&&!p.cc91Remote&&!p.stun&&!p.dead&&!p.motion&&!(p.gesture?.until>clock)&&!(p.chatUntil>clock)&&!(p.panicUntil>clock)){
   // Four stable personalities: phone enthusiast, social, observer, mixed.
   // Change activities only at existing scheduled rests, never while walking.
   const profile=id.id%4,cycle=id.novaRestCycle??(Math.floor(id.id/4)%4);
   const activity=['pplp','wlwp','lllp','plwl'][profile][cycle];
   id.novaRestCycle=(cycle+1)%4;
   if(activity==='p'){
    const duration=(id.restUntil-clock)*(profile===0?.85:.60);
    p.gesture={type:'phone',until:clock+duration};
   }else if(activity==='w'){
    const q=people.find(q=>q!==p&&!q.dead&&!q.stun&&!q.motion&&q.hp>0&&!(q.panicUntil>clock)&&!(q.chatUntil>clock)&&Number.isFinite(q.x)&&Number.isFinite(q.z)&&D(q,p)<3);
    if(q)p.gesture={type:'wave',until:Math.min(id.restUntil,clock+1.5),face:{x:q.x,z:q.z}};
   }
   // No explicit gesture means the original idle/look animation is retained.
  }
  p.phase=0;return true;
 }
 return false;
}"""


def apply(html: bytes) -> bytes:
    """Replace exactly one known pre-live-pack function, otherwise fail closed."""
    anchor = b"function pedestrianStep(p,dt){"
    if html.count(anchor) != 1 or html.count(OLD) != 1 or NEW in html:
        return html
    return html.replace(OLD, NEW, 1)
