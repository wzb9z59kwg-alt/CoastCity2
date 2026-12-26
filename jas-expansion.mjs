// JAS 1.1 extension. Event names represent authoritative gameplay events.
const extraClips = {
 sneeze:['Niesen',1.8,'sneeze','sneeze','shock'], cough:['Husten',2.4,'cough','cough','tired'], bellyScratch:['Bauch kratzen',2.8,'itch','scratch','normal'], crossedArms:['Arme verschränken',3,'waiting','cloth','bored'], stretch:['Sich strecken',3,'rested','breath','tired'], bench:['Auf eine Bank setzen',3.6,'benchInteract','cloth','normal'], mirror:['Stolz in den Spiegel schauen',3.5,'mirrorInteract','voice12','proud'], blowNose:['Nase putzen',2.5,'runnyNose','nose','tired'], watch:['Auf die Uhr schauen',2.2,'checkTime','cloth','normal'], hiccup:['Schluckauf',2.8,'hiccup','hiccup','confused'], handshake:['Händeschütteln',2.2,'handshakeAccepted','cloth','happy'], fistbump:['Faustcheck',1.5,'fistbumpAccepted','clap','happy'], shoulderPat:['Auf die Schulter klopfen',2,'patAccepted','clap','happy'], point:['Mit dem Finger auf etwas zeigen',2.4,'pointAt','voice8','normal'], rps:['Stein, Schere, Papier',3.4,'rpsAccepted','clap','happy'], selfie:['Gemeinsam Selfies machen',3,'selfieAccepted','camera','happy'], nervous:['Nervös zittern',3,'nervous','breath','fear'], joyHop:['Vor Freude hüpfen',2.7,'reward','cheer','happy'], disgust:['Sich ekeln',2.5,'disgust','voice9','ouch'], flee:['Vor Angst wegrennen',3,'dangerFlee','sprintStep','fear'], wetSlip:['Auf nassem Boden ausrutschen',2.5,'wetSlip','slip','shock'], windBalance:['Bei Wind Gleichgewicht halten',3,'gust','wind','effort'], cold:['Bei Kälte frieren',3,'cold','breath','tired'], rainCover:['Bei Regen den Kopf schützen',3,'rain','rain','normal'], lampBump:['Gegen eine Laterne laufen',2.4,'lampCollision','hit','ouch'], climb:['Über Hindernisse klettern',3,'climb','cloth','effort'], wallLean:['An einer Wand anlehnen',3.5,'wallInteract','cloth','normal'], carry:['Schwere Gegenstände tragen',3,'carryHeavy','breath','effort'], brake:['Beim Bremsen nach vorne kippen',2.4,'hardBrake','slip','shock'], selfKetchup:['Sich mit Ketchup einsprühen',2.7,'ketchupInteract','sauce','happy'], ownSlip:['Auf dem eigenen Wurstkörper ausrutschen',2.8,'ownSlip','slip','shock'], sizzle:['Bei Hitze brutzeln',3,'heat','sizzle','effort'], dustArms:['Baguette-Arme abklopfen',2.8,'dusty','clap','normal'], sausageRoll:['Wie ein Würstchen rollen',3.5,'rollDownSlope','cloth','happy'], grillFear:['Vor einem Grill erschrecken',2.8,'grillNearby','shock','fear'], mustardSneeze:['Beim Niesen Senf versprühen',2.2,'mustardSneeze','sneeze','shock'], fullBelly:['Bauch halten nach zu viel Essen',3.5,'overeaten','voice10','tired']
};
const socialClips=new Set(['handshake','fistbump','shoulderPat','rps','selfie']);
const extraCooldown={sneeze:90,cough:60,itch:90,waiting:30,rested:60,runnyNose:90,hiccup:45,nervous:30,gust:12,cold:30,rain:30,heat:30,grillNearby:45,dusty:20};
class JASExpansion{
 constructor(){this.last=new Map();}
 event(id,type,now,context={}){
  const clip=Object.keys(extraClips).find(k=>extraClips[k][2]===type);if(!clip||id==null||!Number.isFinite(now))return [];
  const social=socialClips.has(clip);
  if(social&&(!context.accepted||context.partner==null||context.partner===id||!Number.isFinite(context.distance)||context.distance<0||context.distance>1.8))return [];
  if(context.busy&&!['wetSlip','lampBump','brake','ownSlip'].includes(clip))return [];
  // Reserve the cooldown for both participants atomically: a mirrored event or
  // another invitation involving either participant must not restart this clip.
  const keys=[JSON.stringify([id,type])];if(social)keys.push(JSON.stringify([context.partner,type]));
  const cooldown=extraCooldown[type]??2;
  if(keys.some(key=>now-(this.last.get(key)??-Infinity)<cooldown))return [];
  for(const key of keys)this.last.set(key,now);
  if(this.last.size>2048)for(const [k,v] of this.last)if(now-v>180)this.last.delete(k);
  const [label,duration,,sound,mood]=extraClips[clip];const e={id,clip,duration,seconds:duration,sound,mood,partner:context.partner};
  return socialClips.has(clip)?[e,{...e,id:context.partner,partner:id}]:[e];
 }
}
function extraPose(p,q,H){
 const {target,limb,sample,sin,cos,PI,TAU,pulse}=H, n=p.name,a=q*TAU,w=sin(a),f=pulse(q,0,.2,.77,1), beat=Math.pow(Math.max(0,sin(a*3)),3)*f;
 const hand=(s,x,y,z,k=f)=>target(p,s,[x,y,z],k), both=(x,y,z,k=f)=>{hand(1,x,y,z,k);hand(-1,-x,y,z,k)}, bend=(x,k=f)=>{for(const j of [8,11]){limb(p,j,-x,0,0,k);limb(p,j+1,x,0,0,k)}};
 const gait=(clip,phase)=>{const r=sample(clip,phase);p.angles=r.angles;p.bob=r.bob;p.speed=clip==='run'?7.8:2;};
 switch(n){
 case 'sneeze':case 'mustardSneeze':hand(1,.08,1.42,.26);p.tilt=.28*pulse(q,.34,.45,.5,.75)-.16*pulse(q,.1,.3,.34,.45);p.squash=.09*beat;break;
 case 'cough':hand(1,.075,1.36,.27);p.tilt=.16*beat;p.squash=.06*beat;break;
 case 'bellyScratch':hand(1,.085+.045*sin(4*a),1.03+.035*cos(4*a),.23);break;
 case 'crossedArms':hand(1,-.15,1.22,.25);hand(-1,.15,1.16,.27);p.lean=.05*f;break;
 case 'stretch':both(.32,1.73,.02);p.tilt=-.13*f;p.jump=.035*f;break;
 case 'bench':bend(86);p.offset=-.31*f;both(.14,.99,.31);break;
 case 'mirror':hand(1,.21,1.55,.15);p.lookX=-20*w;p.turn=.43*w*f;p.tilt=-.065*f;break;
 case 'blowNose':both(.065,1.43,.25);p.tilt=.09*beat;break;
 case 'watch':hand(-1,-.06,1.30,.32);hand(1,-.02,1.30,.29);p.lookY=-28*f;break;
 case 'hiccup':hand(1,.12,1.12,.24);p.jump=.045*beat;p.tilt=-.12*beat;break;
 case 'handshake':hand(1,.14,1.17+.045*sin(4*a),.48);p.tilt=.07*f;break;
 case 'fistbump':hand(1,.15,1.33,.5,pulse(q,.05,.4,.52,.9));break;
 case 'shoulderPat':hand(1,.23,1.42+.05*sin(3*a),.43);break;
 case 'point':hand(1,.31,1.37,.46);p.lookX=25*f;break;
 case 'rps':hand(1,.12,1.24+.12*sin(3*a)*pulse(q,0,.15,.55,.72),.34);hand(-1,-.04,1.08,.29);break;
 case 'selfie':hand(1,.32,1.63,.40);hand(-1,-.34,1.5,.15);p.lookX=22*f;p.lean=-.11*f;break;
 case 'nervous':both(.12,1.13,.25);p.lean=.025*sin(16*a)*f;bend(15);break;
 case 'joyHop':both(.35,1.62,.12);p.jump=.24*Math.abs(sin(2*a))*f;bend(26,Math.abs(sin(2*a))*f);break;
 case 'disgust':hand(1,.08,1.48,.24);hand(-1,-.43,1.2,.26);p.tilt=-.22*f;p.lookX=28*f;break;
 case 'flee':gait('run',q*4);p.lookX=40*w;break;
 case 'wetSlip':case 'ownSlip':both(.48,1.46,.06);p.tip=-1.38*pulse(q,.08,.42,.67,1);p.slide=.22*f*w;p.offset=-.35*f;bend(38);break;
 case 'windBalance':both(.48,1.33,.06);p.lean=.25*w*f;bend(12);break;
 case 'cold':hand(1,-.11,1.18,.24);hand(-1,.11,1.21,.26);p.lean=.018*sin(19*a)*f;p.squash=.045*f;break;
 case 'rainCover':both(.16,1.68,.17);p.tilt=.13*f;break;
 case 'lampBump':p.tilt=-.32*pulse(q,.08,.24,.3,.6);hand(1,.15,1.58,.15,pulse(q,.3,.5,.8,1));break;
 case 'climb':both(.25,1.55,.38);bend(65);p.jump=.42*f;p.tilt=.17*f;break;
 case 'wallLean':p.tilt=-.15*f;hand(1,.21,1.03,.15);limb(p,8,-30,0,5,f);limb(p,9,38,0,0,f);break;
 case 'carry':gait('walk',q*2);both(.22,1.08,.38,1);p.tilt=.13*f;break;
 case 'brake':bend(85,1);p.offset=-.33;both(.19,1.16,.4,1);p.tilt=.45*pulse(q,.05,.25,.35,.8);break;
 case 'selfKetchup':hand(1,.22,1.37,.29);p.lookY=-12*f;break;
 case 'sizzle':both(.38,1.24,.15);p.jump=.055*beat;p.lean=.08*w*f;break;
 case 'dustArms':hand(1,-.17,1.25+.08*sin(4*a),.17);hand(-1,.17,1.16+.08*cos(4*a),.22);break;
 case 'sausageRoll':p.lean=TAU*q;p.offset=-.6*Math.abs(sin(a*.5));p.slide=.30*w;both(.13,1.12,.21);bend(30);break;
 case 'grillFear':both(.42,1.6,.15);p.tilt=-.22*f;p.jump=.12*pulse(q,.06,.22,.35,.55);p.lookX=40*w;break;
 case 'fullBelly':both(.09,1.01,.26);p.tilt=.14*f;p.lookY=-25*f;break;
 }
 return p;
}
export {extraClips,JASExpansion,extraPose};
