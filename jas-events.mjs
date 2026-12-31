// JAS: seconds, authoritative game events supplied by caller.
export class JAS {
 constructor(){this.pairs=new Map();this.players=new Map();}
 tick(now,players,events=[],canSee=()=>true){
  players=[...players].sort((a,b)=>String(a.id).localeCompare(String(b.id)));
  const out=[], byId=new Map(players.map(p=>[p.id,p]));
  const emit=(id,clip,duration,partner)=>out.push({id,clip,duration,partner});
  for(const p of players){
   let s=this.players.get(p.id);
   if(!s){s={sprint:false,hot:false,dance:false,next:now+60+Math.random()*120};this.players.set(p.id,s);}
   if(p.sprint){if(!s.sprint)emit(p.id,'sweat',0);s.hot=true;}
   if(!p.sprint&&s.sprint)emit(p.id,'stopSweat',0);
   if(p.grounded!==false&&!p.moving&&!p.sprint&&s.hot){emit(p.id,'breathe',2);out.push({id:p.id,clip:'wipe',duration:2,delay:2});s.hot=false;}
   if(p.dance&&!s.dance)emit(p.id,'laugh',3);
   if(now>=s.next){emit(p.id,p.moving?'stumble':'scratch',1.5);s.next=now+60+Math.random()*120;}
   s.sprint=!!p.sprint;s.dance=!!p.dance;
  }
  for(const id of this.players.keys())if(!byId.has(id))this.players.delete(id);
  const hugging=new Set();
  for(const [key,s] of this.pairs){if(s.hugUntil>now){const [a,b]=JSON.parse(key);if(byId.has(a)&&byId.has(b)){hugging.add(a);hugging.add(b);}}}
  for(let i=0;i<players.length;i++)for(let j=i+1;j<players.length;j++){
   const a=players[i],b=players[j],key=JSON.stringify([a.id,b.id].sort()),dx=b.x-a.x,dz=b.z-a.z,d=Math.hypot(dx,dz);
   const visible=d<12&&a.visible!==false&&b.visible!==false&&canSee(a,b)&&canSee(b,a);
   let s=this.pairs.get(key);
   // Only retain history for pairs that have actually seen each other.
   if(!s&&!visible)continue;
   if(!s){s={seen:-Infinity,visible:false,face:null,talk:false,touch:false,danceA:false,danceB:false};this.pairs.set(key,s);}
   const facing=d>0.001&&(Math.sin(a.yaw)*dx+Math.cos(a.yaw)*dz)/d>.7&&(-Math.sin(b.yaw)*dx-Math.cos(b.yaw)*dz)/d>.7;
   if(visible){if(!s.visible&&now-s.seen>=120){emit(a.id,'wave',8,b.id);emit(b.id,'wave',8,a.id);}s.seen=now;}
   const touch=visible&&facing&&d<.8&&!a.sprint&&!b.sprint;
   if(s.hugUntil>now&&(!touch||a.moving||b.moving||events.some(e=>e.type==='cancelHug'&&(e.id===a.id||e.id===b.id)))){emit(a.id,'cancelHug',0,b.id);emit(b.id,'cancelHug',0,a.id);s.hugUntil=0;}
   if(touch&&!s.touch&&!a.moving&&!b.moving&&!hugging.has(a.id)&&!hugging.has(b.id)&&!events.some(e=>e.type==='cancelHug'&&(e.id===a.id||e.id===b.id))){s.hugUntil=now+2;hugging.add(a.id);hugging.add(b.id);emit(a.id,'hug',2,b.id);emit(b.id,'hug',2,a.id);}
   if(visible&&facing&&d<2&&!a.moving&&!b.moving){if(s.face===null)s.face=now;if(!s.talk&&now-s.face>=10){emit(a.id,'talk',4,b.id);emit(b.id,'talk',4,a.id);s.talk=true;}}else{s.face=null;s.talk=false;}
   if(visible&&a.dance&&!s.danceA)emit(b.id,'cheer',2,a.id);
   if(visible&&b.dance&&!s.danceB)emit(a.id,'cheer',2,b.id);
   Object.assign(s,{visible,touch:touch&&(s.touch||(!a.moving&&!b.moving)),danceA:visible&&!!a.dance,danceB:visible&&!!b.dance});
  }
  for(const [key,s] of this.pairs){const [a,b]=JSON.parse(key);if(!byId.has(a)||!byId.has(b)){if(s.hugUntil>now){if(byId.has(a))emit(a,'cancelHug',0,b);if(byId.has(b))emit(b,'cancelHug',0,a);}s.visible=false;s.face=null;s.talk=false;s.touch=false;s.danceA=false;s.danceB=false;s.hugUntil=0;}if(now-s.seen>600&&!s.visible)this.pairs.delete(key);}
  const highfives=new Set();
  for(const e of events){if(!byId.has(e.id))continue;switch(e.type){
   case 'invite':case 'voice':emit(e.id,'phone',4);break;
   case 'missionComplete':emit(e.id,'clap',3);break;
   case 'hit':emit(e.id,'startle',.6);out.push({id:e.id,clip:e.severe?'cry':'angry',duration:3,delay:.6});break;
   case 'suddenAppearance':emit(e.id,'startle',1);break;
   case 'wake':emit(e.id,'yawn',2);break;
   case 'action':{const a=byId.get(e.id),b=byId.get(e.partner);if(b&&a.id!==b.id&&Math.hypot(a.x-b.x,a.z-b.z)<1.5&&!highfives.has(a.id)&&!highfives.has(b.id)){highfives.add(a.id);highfives.add(b.id);emit(a.id,'highfive',1.5,b.id);emit(b.id,'highfive',1.5,a.id);}break;}
   case 'failedInteraction':emit(e.id,'shrug',2);break;
   case 'blockedRepeatedly':emit(e.id,'annoyed',2);break;
  }}
  return out;
 }
}
