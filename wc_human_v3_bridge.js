/* Presentation bridge, inserted inside the existing character-rendering closure. */
let wcHumanDanceStyle=0;
try{wcHumanDanceStyle=Math.max(0,Math.min(2,Number(localStorage.getItem('wc-human-dance-style'))||0));}catch(_){}
const wcHumanDanceDurations=[5.333333,7.833333,11.708333];
function wcHumanDanceDuration(id,style=0){return [0,1,3].includes(id)?wcHumanDanceDurations[style]||wcHumanDanceDurations[0]:cc49DanceDuration;}
const wcHumanEntryState=new WeakMap();
let wcHumanNearbyAt=-Infinity,wcHumanNearbySet=new WeakSet(),wcHumanNearbyMode=null;
function wcHumanNearby(p){
 if(!p)return false;
 const geo=window.wcV3GeoPeople||[],isGeo=!roomAt&&geo.includes(p);
 if(!(isGeo||p.civilian||people.includes(p)||guards.includes(p)))return false;
 const now=performance.now(),focus=actor(),limit=roomAt?24:20,mode=roomAt?'room':isGeo?'geo':'classic';
 if(mode!==wcHumanNearbyMode||now-wcHumanNearbyAt>180){
  wcHumanNearbyMode=mode;wcHumanNearbyAt=now;
  const civilians=roomAt?[...people,...(worldRoom()?.customers||[])]:isGeo?geo:people;const candidates=[...civilians,...(roomAt?[]:guards)];const near=candidates.filter(q=>q&&D(q,focus)<(guards.includes(q)?28:limit)).sort((a,b)=>D(a,focus)-D(b,focus)).slice(0,5);
  wcHumanNearbySet=new WeakSet(near);
 }
 return wcHumanNearbySet.has(p);
}

// Full-resolution and distant mesh share the same identity, rig and texture source.
function wcNPCModel(p,near=false){
 const id=WCHumanV3.npcId(p);
 return (near&&WCHumanV3.model(id,gl,prog,A,U))||WCHumanV3.lodModel(id,gl,prog,A,U);
}
// Warm only nearby, real actors/drivers before the draw walk. A cold-budget
// refusal never touches a resident identity or alters the virtual NPC roster.
window.wcHumanColdFrame=function(blocked=false){
 WCHumanV3.beginFrame(blocked);
 if(scene!=='play'||WCHumanV3.coldRemaining()<=0)return;
 const focus=actor(),geo=roomAt?[]:(window.wcV3GeoPeople||[]),local=roomAt?[...people,...(worldRoom()?.customers||[])]:geo.length?geo:people;
 const candidates=[...new Set([...local,...guards,...(roomAt?[]:cars.filter(c=>c!==car&&c.mode==='traffic'))])].filter(p=>p&&p!==player&&D(p,focus)<24).sort((a,b)=>D(a,focus)-D(b,focus)).slice(0,8);
 for(const p of candidates){if(WCHumanV3.coldRemaining()<=0)break;WCHumanV3.lodModel(WCHumanV3.npcId(p),gl,prog,A,U);}
};
window.wcV3DrawDriver=function(c,x,y,z,a,scale){
 const own=c===car,p=own?player:c;
 const m=own?modelAt(selection):wcNPCModel(c);
 if(!m)return;
 try{WCHumanV3.render(m,p,{time:performance.now()/1000,seated:true,driving:true},[x,y,z,a,[scale,scale,scale],0,0]);}
 finally{bound=null;}
};
window.wcV3DrawRagdoll=function(p){
 const m=p===player?modelAt(selection):wcNPCModel(p);
 if(!m)return;
 const h=p.wcRagdoll.nodes[0],head=p.wcRagdoll.nodes[2];
 const a=Math.atan2(head.x-h.x,head.z-h.z);
 try{WCHumanV3.render(m,p,{time:performance.now()/1000,dead:true,fall:1},[h.x,Math.max(0,h.y-.14),h.z,a,[1,1,1],0,0]);}
 finally{bound=null;}
};
function wcHumanRenderPose(m,x,y,z,a,size,tilt,character,joints,roll,face,own,p){
 const now=performance.now(),local=p===player,mode=character?.[3]??0,t=now/1000;
 let st=wcHumanEntryState.get(p);
 if(!st){st={car:local?!!car:!!p.car,exit:-Infinity};wcHumanEntryState.set(p,st);}
 const inCar=local?!!car:!!p.car;
 if(st.car&&!inCar)st.exit=now;
 st.car=inCar;
 const speed=local?player.walkSpeed||0:Number.isFinite(p.wcV3GeoSpeed)?p.wcV3GeoSpeed:Number.isFinite(p.ivMoveSpeed)?p.ivMoveSpeed:Math.max(0,Math.abs(mode)*3.8);
 const state={time:t+((p.slot||0)*.173),speed,fall:face?.[0]||1,dead:mode< -2.5||!!p.dead||local&&mpDead,aim:false};
 if(mode<-.5&&mode>=-2.5||inCar){state.seated=true;state.driving=inCar&&(local?!onlineSession||!car||!car.passenger:p.seat==='driver');}
 if(local&&vehicleEntry){
  const e=vehicleEntry;
  if(e.pPose!=='walk'){state.seated=false;state.carPose=['carDoor','carPull','carStep','carSeat','carClose'].includes(e.pPose)?e.pPose:'carEntry';state.action=clamp(e.pAction||0,0,1);}
  else state.speed=2.3;
 }
 if(!inCar&&!vehicleEntry&&now-st.exit<1050&&speed<.22)state.exit=clamp((now-st.exit)/1050,0,1);
 if(local&&!inCar&&!vehicleEntry&&cc94Swim(player))state.swim=true;
 if(local&&!inCar&&(jump>0||jv>0))state.jump=clamp((4.5-jv)/9,0,1);
 else if(local&&player.landingUntil>clock)state.land=1-clamp((player.landingUntil-clock)/wcHumanLandingDuration,0,1);
 const dance=local?cc49DancePhase():p.cc49DanceSince!=null?Math.max(0,(now-p.cc49DanceSince)/1000)+.001:0;
 // Dancing is explicit stationary presentation, never a stale input timer
 // over ordinary movement, vehicle transitions, jumping or swimming.
 const danceAllowed=!state.seated&&!state.carPose&&!state.dead&&state.exit==null&&state.jump==null&&state.land==null&&!state.swim&&!(state.speed>.22)&&(!local||!vehicleEntry&&!aim&&Math.hypot(Number(input.x)||0,Number(input.y)||0)<=.12);
 if(local&&!danceAllowed)wcPad.dance=0;
 if(danceAllowed&&(dance||local&&wcPad.dance>clock)){state.dance=dance?dance-.001:t;state.danceStyle=local?wcHumanDanceStyle:p.wcHumanDanceStyle||0;}
 if(p.melee&&p.melee.until>clock){state.melee=p.melee.kind;state.meleePhase=clamp((clock-p.melee.start)/(p.melee.until-p.melee.start),0,1);}
 else if(p.punchUntil>clock){state.melee='punch';state.meleePhase=1-clamp((p.punchUntil-clock)/.38,0,1);}
 else if(p.pushUntil>clock){state.other='push';state.otherPhase=1-clamp((p.pushUntil-clock)/.42,0,1);}
 else if(local&&wcPad.wall){state.other='climb';state.otherLoop=true;state.otherPhase=t;}
 else if(local&&animalGesture?.until>clock){state.other='pet';state.otherPhase=1-clamp((animalGesture.until-clock)/animalGesture.duration,0,1);}
 else if(p.chatUntil>clock){state.other='chat';if(p.chatMate&&Number.isFinite(p.chatStart)&&(p.chatRole===0||p.chatRole===1)){const elapsed=Math.max(0,clock-p.chatStart),turn=Math.min(3,Math.floor(elapsed/3));state.chatSpeaking=turn%2===p.chatRole;state.otherLoop=false;state.otherPhase=clamp((elapsed-turn*3)/3,0,1);}else{state.otherLoop=true;state.otherPhase=t;}}
 else if(p.gesture?.until>clock){if(p.gesture.type==='wave'){state.other='wave';state.otherLoop=false;state.otherPhase=clamp(1-(p.gesture.until-clock)/1.8,0,1);}else{state.other='phone';state.otherLoop=true;state.otherPhase=t;}}
 else if(local&&phoneOpen){state.other='phone';state.otherLoop=true;state.otherPhase=t;}
 else if(p.meal){state.other='sip';state.otherLoop=true;state.otherPhase=t;}
 else if(mode>1.5&&!local&&!state.carPose){state.other='action';state.otherLoop=true;state.otherPhase=t;}
 if(!local&&!state.other&&!state.seated&&state.speed<.22&&p.identity&&(Math.floor(t/6+(p.identity.seed||0))%3===0)){state.other='look';state.otherLoop=true;state.otherPhase=t;}
 const eq=wcGearState(p,now);
 state.aim=local?!!(aim&&weapon):guards.includes(p)?!!(character?.[1]>.5):!!p.ivAiming;
 state.aimPhase=local?gestureAmount:1;
 state.carry=ccLoadoutOn()&&eq.id>=1&&eq.id<=3&&!state.seated&&!state.carPose&&!state.dead?eq.id:0;
 // Match the explicit New City movement mode, not its deliberately high world speed.
 // Ordinary unarmed movement keeps captured foot contact while reducing exaggerated body lean; L1 sprint retains the run.
 state.aim=ccLoadoutOn()&&eq.id>0&&state.aim;
 state.normalWalk=local&&window.wcGeoClimbUnavailable?.()===true&&!wcPad.sprint&&!state.carry&&!state.aim;
 // A peer moving at the ordinary speed uses the same source visual gait.
 // Local sprint input must not affect another actor's appearance.
 if(!local&&Number.isInteger(p.slot)&&window.wcGeoClimbUnavailable?.()===true&&speed<=6.2&&!state.carry&&!state.aim)state.normalWalk=true;
 // Gun selection appears directly in the relaxed carry pose. No back-draw animation.
 if(local&&state.aim&&now-recoilAt<580&&now>=recoilAt&&!state.carPose&&!state.seated)state.recoil=(now-recoilAt)/580;
 // Existing path coordinates already account for vehicle step translation.
 state.gait=(character?.[0]||0)/(Math.PI*2)*(speed>5.3?22/24:35/24);
 try{WCHumanV3.render(m,p,state,[x,y,z,a,size,tilt,roll]);}
 finally{bound=null;}
}
