"""Main-only wanted report and existing police prop presentation; no damage or hit logic changes."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Police presentation anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # The existing lethal registerIncident remains the sole NPC star producer.
    # Witness panic remains available, but nonlethal events no longer dispatch.
    one(b'reportCrime:geo?null:wcV2Report,',b'reportCrime:null,')
    # Use the existing abstract nearby event/witness roster. A delivered lethal
    # incident is recorded once even when nobody witnesses it. No hit/shot code.
    one(b"function registerIncident(p,kind='impact'){if(!p.dead||p.incidentReported)return;p.incidentReported=true;if(kind==='vehicle')return;applyIncidentReport();}",b"""function wcLethalWitness(p){
 // The geographic engine does not yet deliver the existing pedestrian hit
 // event to its isolated source population. Do not mix in legacy actors.
 if(roomAt||window.wcV3GeoActive?.()||!cc91Sim())return null;
 const world=wcV2World(people),event=wcNpcV2.eventBus.emit('LETHAL_NPC',p,18,'jannick',{},clock,world.scope);
 if(!event)return null;
 for(const actor of world.actors){
  if(actor===p||actor.dead||!(actor.hp>0)||actor.stun||actor.wcRagdoll||actor.cc91Remote||!wcNpcReactionCivilian(actor))continue;
  if(!wcNpcV2.eventBus.inRange(actor,clock,world.scope).some(e=>e.id===event.id)||!world.visible(actor,p))continue;
  return actor;
 }
 return null;
}
function registerIncident(p,kind='impact'){
 if(!p.dead||p.incidentReported)return;p.incidentReported=true;if(kind==='vehicle')return;
 const witness=wcLethalWitness(p);if(!witness)return;
 const until=clock+2.4;witness.wcWitnessCallUntil=until;witness.gesture={type:'phone',until,wcV2:true};
 wcV2Brain(witness).enter(wcNpcStates.CALL_COPS,clock,2.4,p);wcV2Say(witness,'Ich rufe die Polizei!');
 applyIncidentReport();
}""")
    one(b'function wcNpcReactionPresentation(p,state){\n if(!wcNpcReactionActive(p)',b"""function wcNpcReactionPresentation(p,state){
 if(wcNpcReactionLive(p)&&p.wcWitnessCallUntil>clock&&!p.stun&&!p.car&&!state.seated){for(const k of ['melee','meleePhase','dance','danceStyle','aimPhase','drawing','recoil'])delete state[k];state.other='phone';state.otherLoop=true;state.otherPhase=state.time;state.speed=0;state.aim=false;state.carry=0;return;}
 if(!wcNpcReactionActive(p)""")
    one(b'function wcNpcReactionClassicStep(p,dt){\n if(!wcNpcReactionActive(p)',b"""function wcNpcReactionClassicStep(p,dt){
 if(wcNpcReactionLive(p)&&p.wcWitnessCallUntil>clock&&!p.stun){p.wcNpcReactionSpeed=0;p.phase=0;return true;}
 if(!wcNpcReactionActive(p)""")
    # Guard visual identity follows the existing wanted-only actor roster and
    # its original equipment identity, not a new game weapon or attack state.
    one(b'function wcGearState(p,now){const id=Number(p===player?weapon:p.weapon)||0;',b'''function wcPoliceVisualGuard(p){return !!(wanted>0&&p&&p!==player&&p.hp>0&&!p.dead&&guards.includes(p));}
function wcActorVisualGear(p){return Number(p===player?weapon:wcPoliceVisualGuard(p)?1:p?.weapon)||0;}
function wcGearState(p,now){const id=wcActorVisualGear(p);''')
    one(b'return p.car||p.cc49DanceSince!=null?0:Number(p.weapon)||0;',b'return p.car||p.cc49DanceSince!=null?0:wcActorVisualGear(p);')
    one(b'const equipped=p===player?weapon:p?.weapon;',b'const equipped=wcActorVisualGear(p);')
    one(b'if((own||peer)&&ccLoadoutOn()){\n      const equip=',b'if((own||peer||wcPoliceVisualGuard(p))&&ccLoadoutOn()){\n      const equip=')
    one(b'if(held>0&&held<4&&(imported||!((own&&aim)||(peer&&p.ivAiming))))showEquipment(imported?model:null,p,x,y,z,a,own?gestureAmount:p.ivAiming?1:0,own?performance.now()-recoilAt:Infinity,oldDraw,size);',b'''if(held>0&&held<4&&(imported||!((own&&aim)||(peer&&p.ivAiming))))showEquipment(imported?model:null,p,x,y,z,a,own?gestureAmount:wcPoliceVisualGuard(p)?Number(character?.[1]>.5):p.ivAiming?1:0,own?performance.now()-recoilAt:Infinity,oldDraw,size);''')
    one(b'if((own||peer)&&ccLoadoutOn()&&(carriedEquipment.includes(mesh)||wcRefGearMeshIs(mesh))){',b'if((own||peer||wcPoliceVisualGuard(p))&&ccLoadoutOn()&&(carriedEquipment.includes(mesh)||wcRefGearMeshIs(mesh))){')
    return source
