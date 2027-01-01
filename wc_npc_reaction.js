// Existing fictional civilian events only: social gestures cannot override a
// startled/injured/escaping pedestrian. No change to impact or weapon logic.
function wcNpcReactionCivilian(p){return !!p&&!p.slot&&!p.cc91Remote&&!guards.includes(p)&&(p.civilian||people.includes(p));}
function wcNpcReactionLive(p){return wcNpcReactionCivilian(p)&&p.hp>0&&!p.dead&&!p.wcRagdoll;}
function wcNpcReactionNotice(p,source,kind){
 if(!wcNpcReactionLive(p)||!['shot','aim'].includes(kind))return;
 const fresh=!(p.wcNpcReactionUntil>clock);p.wcNpcReactionUntil=Math.max(p.wcNpcReactionUntil||0,p.ccPanicUntil||clock+1);
 if(fresh){p.wcNpcStartleUntil=clock+.18;p.wcNpcEscapeDir=0;p.wcNpcReactionSpeed=0;}
 p.gesture=null;p.chatUntil=0;
}
function wcNpcReactionHit(p){
 if(!wcNpcReactionCivilian(p))return;
 p.wcNpcDeliveredHit=true;p.wcNpcReactionUntil=Math.max(p.wcNpcReactionUntil||0,clock+11);p.wcNpcStartleUntil=clock+.18;p.wcNpcReactionSpeed=0;p.gesture=null;p.chatUntil=0;
 if(!wcNpcReactionLive(p))return;
 // Existing panic event supersedes the older social confrontation on a hit.
 ccPanic(p,player,'shot',.18);p.fightUntil=0;p.alertUntil=0;p.retaliateAt=0;p.returning=false;p.ccStartRun=Math.max(p.ccStartRun||0,clock+.18);
}
function wcNpcReactionActive(p){return wcNpcReactionCivilian(p)&&(p.wcNpcReactionUntil>clock||p.wcNpcDeliveredHit&&p.dead);}
function wcNpcReactionPresentation(p,state){
 if(!wcNpcReactionActive(p)||p.car||state.seated)return;
 // Do not display the old wave, push, phone or generic action pose during
 // the existing threat reaction: use the original relaxed idle/run/lie clips.
 for(const k of ['other','otherPhase','otherLoop','melee','meleePhase','dance','danceStyle','aimPhase','drawing','recoil'])delete state[k];state.aim=false;state.carry=0;state.normalWalk=false;
 if(p.dead||p.hp<=0||p.motion&&!p.motion.ivStandingHit&&p.stun>0){state.mode='lie';state.fall=Math.max(.001,Math.min(1,(p.motion?.age??1)/.48)*(p.dead||p.hp<=0?1:Math.min(1,p.stun/.8)));state.speed=0;return;}
 if(p.stun>0||p.wcNpcStartleUntil>clock){state.speed=0;return;}
 state.speed=Math.max(0,Number(p.wcNpcReactionSpeed)||0);state.gait=(p.identity?.phase??p.phase??0)/TAU*(state.speed>5.3?22/24:35/24);
}
function wcNpcReactionDirection(p,left,right){const q=p.ccPanicSource;if(!q)return p.dir||1;return D(right,q)>=D(left,q)?1:-1;}
function wcNpcReactionClassicStep(p,dt){
 if(!wcNpcReactionActive(p)||!wcNpcReactionLive(p))return false;
 p.wcNpcReactionSpeed=0;if(p.stun>0||clock<(p.ccStartRun||0)||clock<p.wcNpcStartleUntil)return true;
 const e=p.e;if(!e||!Number.isFinite(p.s)||!(e.L>0))return true;
 const left=cc48PedSample(e,p.s,-6.7),right=cc48PedSample(e,p.s,6.7),lane=D(left,p)<D(right,p)?-6.7:6.7;
 if(!p.wcNpcEscapeDir){const l=cc48PedSample(e,Math.max(0,p.s-2),lane),r=cc48PedSample(e,Math.min(e.L,p.s+2),lane);p.wcNpcEscapeDir=wcNpcReactionDirection(p,l,r);}
 const start={x:p.x,z:p.z},n=Math.max(1,Math.ceil(Math.min(.1,dt)*5.8/.075)),step=Math.min(.1,dt)*5.8/n;
 for(let i=0;i<n;i++){
  const current=cc48PedSample(e,p.s,lane),d=D(current,p),at=d>Math.max(.15,step*2)?p.s:Math.max(0,Math.min(e.L,p.s+p.wcNpcEscapeDir*step*1.16)),target=cc48PedSample(e,at,lane),dist=D(p,target);
  if(dist<1e-6)break;const k=Math.min(1,step/dist),x=p.x+(target.x-p.x)*k,z=p.z+(target.z-p.z)*k;
  if(!cc48Safe(x,z)||urbanPedWait(p,{x,z}))break;
  const a=angle(p,{x,z});p.x=x;p.z=z;p.a=turn(p.a,a,dt*8/n);p.s+=(at-p.s)*k;p.dir=p.wcNpcEscapeDir;
 }
 const distance=D(p,start);p.wcNpcReactionSpeed=distance/Math.max(.001,dt);p.phase=(p.phase||0)+distance*TAU/1.65;return true;
}
