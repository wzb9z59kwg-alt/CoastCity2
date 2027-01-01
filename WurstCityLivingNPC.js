/* Wurst City Living NPC V2. Original actors, routes and authority stay with the game. */
(function(root){
"use strict";
const NPCState=Object.freeze(Object.fromEntries(["IDLE","WANDER","SOCIALIZE","INTERACT_PROP","OBSERVE_EVENT","HELP_VICTIM","CALL_COPS","CONFRONT","FLEE","AGGRO","INJURED","DEAD"].map(v=>[v,v])));
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const finitePos=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.z);
const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const archetypes=[
 ["Vorsichtig",.18,.32,.5,.13,.8],["Neugierig",.48,.9,.72,.28,.45],
 ["Temperamentvoll",.82,.3,.38,.84,.21],["Hilfsbereit",.65,.55,.72,.2,.96],
 ["Entspannt",.50,.65,.82,.16,.58]
];
function personality(seed){
 const id=Math.abs(Math.trunc(Number(seed)||0)),a=archetypes[id%archetypes.length];
 const jitter=n=>(((Math.imul(id+n,2654435761)>>>0)%997)/997-.5)*.12;
 return Object.freeze({name:a[0],bravery:clamp(a[1]+jitter(11),.05,1),curiosity:clamp(a[2]+jitter(23),.05,1),sociability:clamp(a[3]+jitter(37),.05,1),irritability:clamp(a[4]+jitter(47),.05,1),empathy:clamp(a[5]+jitter(59),.05,1)});
}
class CityEventBus{
 constructor({limit=64,ttl=5}={}){this.limit=limit;this.ttl=ttl;this.events=[];this.serial=0;this.scope=null;this.now=-Infinity;}
 sync(now,scope){
  if(!Number.isFinite(now))return false;
  if(scope!==this.scope||now<this.now-.01){this.events=[];this.scope=scope;}
  this.now=now;this.events=this.events.filter(e=>now>=e.at&&now-e.at<=this.ttl);return true;
 }
 emit(type,position,radius,actorId,payload,now,scope){
  if(!finitePos(position)||!Number.isFinite(radius)||radius<0||!this.sync(now,scope))return null;
  const event={id:++this.serial,type,position:{x:position.x,z:position.z},radius:Math.min(radius,80),actorId:actorId||null,payload:payload||{},at:now,scope};
  this.events.push(event);if(this.events.length>this.limit)this.events.shift();return event;
 }
 inRange(pos,now,scope){if(!finitePos(pos)||!this.sync(now,scope))return [];return this.events.filter(e=>dist(e.position,pos)<=e.radius);}
}
class LivingHumanNPC{
 constructor(id,seed,now){this.id=id;this.personality=personality(seed);this.memory=new Map();this.seen=new Map();this.state=NPCState.WANDER;this.until=0;this.nextSense=now;this.nextActivity=now+1+(seed%7)*.35;this.socialCooldown=0;this.target=null;this.event=null;this.assistedAt=null;this.playerSeen=false;this.scope=null;this.lastNow=now;}
 remember(id,delta,tag,now){
  if(!id||!Number.isFinite(now))return;
  const previous=this.memoryOf(id,now);
  const tags=new Set(previous?.tags||[]);if(tag)tags.add(tag);
  this.memory.delete(id);this.memory.set(id,{grudge:clamp((previous?.grudge||0)+(delta||0),0,100),tags,at:now});
  while(this.memory.size>12)this.memory.delete(this.memory.keys().next().value);
 }
 memoryOf(id,now){const m=this.memory.get(id);if(!m)return null;const age=now-m.at;if(age<0||age>120){this.memory.delete(id);return null;}return {grudge:Math.max(0,m.grudge-age*.6),tags:m.tags,at:m.at};}
 enter(state,now,duration,target=null,event=null){this.state=state;this.until=now+Math.max(0,duration);this.target=target;this.event=event;this.assistedAt=null;}
 reset(now){this.enter(NPCState.WANDER,now,0);this.nextActivity=now+1.5;}
 resetScope(scope,now){if(this.scope!==scope||now<this.lastNow-.01){this.scope=scope;this.memory.clear();this.seen.clear();this.playerSeen=false;this.socialCooldown=0;this.nextSense=now;this.reset(now);}this.lastNow=now;}
 perceive(events,now,visible,p){
  let best=null,priority=-1;
  for(const [id,t] of this.seen)if(now-t>6)this.seen.delete(id);
  for(const e of events){
   if(this.seen.has(e.id))continue;
   if(e.type==="BUMP"&&e.payload.victimId!==this.id)continue;
   if(e.type!=="GUNSHOT"&&visible&&!visible(p,e.position))continue;
   this.seen.set(e.id,now);while(this.seen.size>64)this.seen.delete(this.seen.keys().next().value);
   const severity={GUNSHOT:80,FIGHT:30,CRASH:10,BUMP:20}[e.type]||0;
   if(e.actorId&&!(e.payload.victimId===this.id&&(e.type==="BUMP"||e.type==="FIGHT")))this.remember(e.actorId,severity,e.type,now);
   const rank={GUNSHOT:4,FIGHT:3,CRASH:2,BUMP:1}[e.type]||0;
   if(rank>priority){priority=rank;best=e;}
  }
  return best;
 }
}
function createDirector(){
 const eventBus=new CityEventBus(),brains=new WeakMap();let serial=0,lastReport=-Infinity,reportScope=null;
 function brain(p,now=0){let b=brains.get(p);if(!b){const seed=p.wcV2Seed??p.identity?.id??Math.abs(Math.trunc(p.x*17+p.z*31+(p.kind||0)*53));b=new LivingHumanNPC("npc:"+(++serial),seed,now);brains.set(p,b);}return b;}
 const everydayGreetings=Object.freeze(["Hallo!","Guten Tag!","Hey, alles klar?","Na, wie geht's?","Schönen Tag noch!","Hi, mach's gut!"]);
 const everydayPairs=Object.freeze([
  ["Gehst du noch zum Hafen?","Ja, später vielleicht."],
  ["Warst du heute schon im Zentrum?","Nein, ich bleibe erstmal hier."],
  ["Kommst du gerade von der Arbeit?","Ja, ich bin auf dem Heimweg."],
  ["Na, wie läuft dein Tag?","Ganz gut, danke!"],
  ["Lust auf einen Kaffee?","Klingt gut, gerne."],
  ["Hast du morgen Zeit?","Meld dich einfach bei mir."],
  ["Hey, lange nicht gesehen!","Stimmt, schön dich zu sehen!"],
  ["Ich muss gleich weiter.","Alles klar, bis später!"]
 ]);
 // Stable person variation; conversations can vary on the next encounter.
 function dialoguePick(b,rows,now){const id=Number(b.id.split(':').pop())||0;return rows[((id+Math.floor(now/24))%rows.length+rows.length)%rows.length];}
 function say(p,line,w){if(w.say)w.say(p,line);}
 const includes=(w,p)=>w.actorSet?w.actorSet.has(p):w.actors.includes(p);
 function valid(p,w){return finitePos(p)&&!p.dead&&p.hp>0&&!p.cc91Remote&&includes(w,p);}
 function face(p,q){if(finitePos(q))p.a=Math.atan2(q.x-p.x,q.z-p.z);}
 function injured(p,w){return valid(p,w)&&w.injured(p);}
 function helpTarget(p,w){let target=null,d=8;for(const q of w.actors){if(q===p||!injured(q,w))continue;const n=dist(q,p);if(n<d&&(!w.visible||w.visible(p,q))){d=n;target=q;}}return target;}
 function move(p,dx,dz,w){if(!Number.isFinite(dx)||!Number.isFinite(dz))return 0;const ox=p.x,oz=p.z;w.move(p,dx,dz);const m=Math.hypot(p.x-ox,p.z-oz);if(m>.001)p.a=Math.atan2(p.x-ox,p.z-oz);return m;}
 function report(b,w){
  if(reportScope!==w.scope||w.now<lastReport){lastReport=-Infinity;reportScope=w.scope;}
  const e=b.event;if(!e||!w.reportCrime||e.actorId!=="jannick"||w.now-lastReport<12||w.peaceful)return;
  if(w.reportCrime(e)!==false)lastReport=w.now;
 }
 function step(p,dt,w){
  if(!p||p.cc91Remote||!finitePos(p)||!Number.isFinite(w.now)||!Number.isFinite(dt)||dt<=0||!includes(w,p))return false;
  dt=Math.min(.1,dt);const now=w.now,b=brain(p,now),traits=b.personality;b.resetScope(w.scope,now);
  if(p.dead||p.hp<=0){b.enter(NPCState.DEAD,now,0);return false;}
  const busy=w.busy?.(p);
  const near=finitePos(w.player)&&dist(p,w.player)<=42;
  let event=null;
  if(near&&now>=b.nextSense){b.nextSense=now+.25+(traits.curiosity<.5?.15:0);event=b.perceive(eventBus.inRange(p,now,w.scope),now,w.visible,p);}
  if(busy){b.enter(busy,now,0);return false;}
  if(!near){if(b.state!==NPCState.WANDER)b.reset(now);return false;}
  if(b.until<=now&&b.state!==NPCState.WANDER){if(b.state===NPCState.CALL_COPS)report(b,w);b.reset(now);}
  if(event&&event.type==="GUNSHOT"&&!w.peaceful){
   if(traits.bravery>.65&&traits.empathy>.5&&dist(p,event.position)>10&&w.reportCrime){
    b.enter(NPCState.CALL_COPS,now,2.4,event.position,event);say(p,"Ich verständige Hilfe!",w);
   }else{b.enter(NPCState.FLEE,now,4.0,event.position,event);say(p,"Weg von hier!",w);}
  }else if(event&&event.type==="BUMP"&&b.state===NPCState.WANDER){
   b.enter(NPCState.CONFRONT,now,traits.irritability>.65?2:1,w.player,event);say(p,"Hey, pass bitte auf!",w);
  }else if(event&&event.type==="FIGHT"&&b.state===NPCState.WANDER&&traits.empathy>.75&&event.actorId==="jannick"&&w.reportCrime&&!w.peaceful&&dist(p,event.position)>3){
   b.enter(NPCState.CALL_COPS,now,2.4,event.position,event);say(p,"Ich verständige Hilfe!",w);
  }else if(event&&(event.type==="CRASH"||event.type==="FIGHT")&&b.state===NPCState.WANDER&&traits.curiosity>.6){
   b.enter(NPCState.OBSERVE_EVENT,now,2.5,event.position,event);say(p,"Was ist da passiert?",w);
  }
  if(b.state===NPCState.WANDER&&now>=b.nextActivity){
   b.nextActivity=now+1.5+traits.sociability;
   if(traits.empathy>.7){const q=helpTarget(p,w);if(q){b.enter(NPCState.HELP_VICTIM,now,6,q);say(p,"Alles in Ordnung? Ich helfe!",w);}}
   if(b.state===NPCState.WANDER&&!b.playerSeen&&!w.playerInCar&&dist(p,w.player)<7.5&&(!w.visible||w.visible(p,w.player))){
    b.playerSeen=true;b.remember("jannick",0,"SAW_PLAYER",now);
    if(traits.curiosity>.55){b.enter(NPCState.OBSERVE_EVENT,now,2.7,w.player);say(p,dialoguePick(b,everydayGreetings,now),w);}
   }
   if(b.state===NPCState.WANDER&&w.social&&traits.sociability>.62&&now>=b.socialCooldown){
    const q=w.actors.find(q=>q!==p&&valid(q,w)&&!w.busy?.(q)&&dist(q,p)>.85&&dist(q,p)<2.5);
    if(q){const other=brain(q,now);other.resetScope(w.scope,now);if(other.state===NPCState.WANDER&&now>=other.socialCooldown){
      b.enter(NPCState.SOCIALIZE,now,3.8,q);other.enter(NPCState.SOCIALIZE,now,3.8,p);b.socialCooldown=other.socialCooldown=now+24;p.gesture={type:"wave",until:now+1.1,wcV2:true};q.gesture={type:"wave",until:now+1.1,wcV2:true};const lines=dialoguePick(b,everydayPairs,now);say(p,lines[0],w);say(q,lines[1],w);
    }}
   }
   if(b.state===NPCState.WANDER&&w.prop&&traits.curiosity>.65){const prop=w.prop(p);if(finitePos(prop)&&dist(p,prop)<3){b.enter(NPCState.INTERACT_PROP,now,2.2,prop);}}
  }
  if(b.state===NPCState.HELP_VICTIM){
   const q=b.target;if(!valid(q,w)){b.reset(now);return false;}
   if(!injured(q,w)){if(b.assistedAt!=null)say(q,"Danke für die Hilfe!",w);b.reset(now);return false;}
   const d=dist(p,q);if(d>1.3){const n=Math.min(d-1.1,dt*2);move(p,(q.x-p.x)/d*n,(q.z-p.z)/d*n,w);return true;}
   face(p,q);if(b.assistedAt==null)b.assistedAt=now;
   if(now-b.assistedAt>=.8){if(w.assist?.(q))say(q,"Danke für die Hilfe!",w);else say(p,"Bleib kurz ruhig, alles wird gut.",w);b.reset(now);}
   return true;
  }
  if(b.state===NPCState.FLEE){
   const q=b.target;if(!finitePos(q)){b.reset(now);return false;}
   const a=Math.atan2(p.x-q.x,p.z-q.z),d=dt*3.4;for(const k of [0,.5,-.5,1.1,-1.1,1.8,-1.8])if(move(p,Math.sin(a+k)*d,Math.cos(a+k)*d,w)>.001)break;return true;
  }
  if(b.state===NPCState.CALL_COPS){
   face(p,b.target);if(p.gesture?.type!=="phone"||p.gesture.until<=now)p.gesture={type:"phone",until:b.until,wcV2:true};
   return true;
  }
  if(b.state===NPCState.SOCIALIZE){if(!valid(b.target,w)||dist(p,b.target)>3||w.busy?.(b.target)){b.reset(now);return false;}face(p,b.target);return true;}
  if([NPCState.CONFRONT,NPCState.INTERACT_PROP,NPCState.OBSERVE_EVENT,NPCState.IDLE].includes(b.state)){face(p,b.target);return true;}
  return false;
 }
 return {eventBus,brain,step};
}
// Two-way route traversal, rejoining after an interruption without teleportation.
function routeStep(p,dt,speed,clear){
 if(!finitePos(p)||!Number.isFinite(p.L)||p.L<=0||!Number.isFinite(dt)||dt<=0)return 0;
 const a=p.a0,b=p.b0;if(!Array.isArray(a)||!Array.isArray(b))return 0;
 const t=clamp(((p.x-a[0])*(b[0]-a[0])+(p.z-a[1])*(b[1]-a[1]))/(p.L*p.L),0,1);
 let phase=((Number(p.offset)||0)%(2*p.L)+2*p.L)%(2*p.L),dir=phase<p.L?1:-1;
 if(Math.abs((phase<p.L?phase:2*p.L-phase)-t*p.L)>1)phase=dir>0?t*p.L:2*p.L-t*p.L;
 const advance=Math.max(0,Math.min(.1,dt))*speed, next=(phase+advance)%(2*p.L),k=(next<p.L?next:2*p.L-next)/p.L;
 const x=a[0]+(b[0]-a[0])*k,z=a[1]+(b[1]-a[1])*k,d=Math.hypot(x-p.x,z-p.z),f=d>advance&&d>0?advance/d:1;
 const nx=p.x+(x-p.x)*f,nz=p.z+(z-p.z)*f;if(!clear(nx,nz)){p.offset=(2*p.L-phase)%(2*p.L);return 0;}
 const moved=Math.hypot(nx-p.x,nz-p.z);if(moved>.001)p.a=Math.atan2(nx-p.x,nz-p.z);p.x=nx;p.z=nz;p.offset=next;return moved;
}
const api={NPCState,CityEventBus,LivingHumanNPC,personality,createDirector,routeStep};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCLivingNPC=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
