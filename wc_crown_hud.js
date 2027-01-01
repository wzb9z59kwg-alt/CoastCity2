/* Crown HUD: real native controls, live input mode, no separate gameplay state. */
(function(){
 'use strict';
 if(window.ccReady!==true||window.wcCrownHudInstalled||new URLSearchParams(location.search).get('dot')==='1'||/^\/dot\/?$/.test(location.pathname))return;
 const by=id=>document.getElementById(id),body=document.body,hudEl=by('hud'),mini=by('mini'),joyEl=by('joy'),pause=by('pause'),stats=by('stats'),stars=by('stars'),health=by('health');
 if(!hudEl||!mini||!joyEl||!pause||!stats||!stars||!health)return;
 window.wcCrownHudInstalled=true;
 const gearNames=['','PISTOLE','MP','KARABINER','GRANATE','C4'];
 const coarse=matchMedia('(pointer:coarse)').matches&&!matchMedia('(pointer:fine)').matches;
 let mode=coarse?'touch':'keyboard',lastTouch=null,prevPad=null,lastSync=0,lastStars=-1,lastStarSvg=null;
 function data(key,value){value=String(value);if(body.dataset[key]!==value)body.dataset[key]=value;}
 function label(id,text){const b=by(id);if(!b)return;if(b.dataset.crownLabel!==text)b.dataset.crownLabel=text;if(b.getAttribute('aria-label')!==text)b.setAttribute('aria-label',text);}
 function setText(el,t){if(el&&el.textContent!==t)el.textContent=t;}
 function setHidden(el,v){if(el&&el.hidden!==v)el.hidden=v;}
 function isPlay(){return scene==='play'&&!mapOpen&&!phoneOpen&&hudEl.style.display!=='none';}
 function modeSet(next){if(mode===next)return;const was=mode;mode=next;data('crownHud',next);
  // Hiding held touch controls must never leave acceleration, jumping or
  // a captured joystick active after keyboard/mouse takes control.
  if(was==='touch'&&next!=='touch'&&touch.size)resetInput();
 }
 function trackTouch(e){lastTouch={t:performance.now(),x:Number(e.clientX)||0,y:Number(e.clientY)||0};modeSet('touch');}
 function compatMouse(e){
  if(e.sourceCapabilities?.firesTouchEvents)return true;
  return !!lastTouch&&performance.now()-lastTouch.t<750&&Math.hypot((Number(e.clientX)||0)-lastTouch.x,(Number(e.clientY)||0)-lastTouch.y)<14;
 }
 window.wcCrownIgnoreCompatMouse=compatMouse;
 function pointer(e){
  if(!e.isTrusted)return;
  if(e.pointerType==='touch'||e.pointerType==='pen'){trackTouch(e);return;}
  if(e.pointerType==='mouse'&&!compatMouse(e))modeSet('mouse');
 }
 for(const type of ['pointerdown','pointermove'])window.addEventListener(type,pointer,{capture:true,passive:true});
 window.addEventListener('pointerup',e=>{if(e.isTrusted&&(e.pointerType==='touch'||e.pointerType==='pen'))lastTouch={t:performance.now(),x:e.clientX,y:e.clientY};},{capture:true,passive:true});
 // Fallback for older touch engines where PointerEvent is absent.
 if(!('PointerEvent'in window))window.addEventListener('touchstart',e=>{if(e.isTrusted&&e.touches[0])trackTouch(e.touches[0]);},{capture:true,passive:true});
 window.wcCrownKeyInput=e=>{if(e.isTrusted&&!e.repeat&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!e.target?.closest?.('input,textarea,select,[contenteditable=true]'))modeSet('keyboard');};
 window.addEventListener('keydown',window.wcCrownKeyInput,true);
 window.wcCrownPadInput=(p,b,lx,ly,rx,ry)=>{
  const axes=[lx,ly,rx,ry].map(n=>Number.isFinite(n)?n:0),sig=p.index+':'+String(p.id||''),pressed=b.map(Boolean);
  if(prevPad?.sig!==sig)prevPad={sig,axes:[0,0,0,0],pressed:[]};
  const magnitude=Math.max(Math.hypot(...axes.slice(0,2)),Math.hypot(...axes.slice(2,4)));
  const lastMagnitude=Math.max(Math.hypot(...prevPad.axes.slice(0,2)),Math.hypot(...prevPad.axes.slice(2,4)));
  const moved=magnitude>.18&&(lastMagnitude<=.18||Math.hypot(...axes.map((a,i)=>a-prevPad.axes[i]))>.10);
  const pressedEdge=pressed.some((v,i)=>v&&!prevPad.pressed[i]);
  prevPad={sig,axes,pressed};
  if((moved||pressedEdge)&&!document.hidden)modeSet('gamepad');
 };
 window.addEventListener('gamepaddisconnected',()=>{prevPad=null;});
 window.wcCrownTouchSprint=()=>mode==='touch'&&!car&&active()&&Array.from(touch.values()).some(t=>t.el===joyEl)&&Math.hypot(Number(input.x)||0,Number(input.y)||0)>=.94;
 // Existing source canvas opens the actual full map; it is keyboard-accessible too.
 mini.tabIndex=0;mini.setAttribute('role','button');mini.setAttribute('aria-label','Stadtkarte öffnen');
 mini.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();mini.click();}});
 // The old action menu remains available without an extra permanently visible
 // HUD button: long-press Pause (touch) or right-click Pause (mouse).
 const more=by('cc76more');let moreTimer=0,moreFiredAt=0,pauseStart=null;
 function cancelMore(){clearTimeout(moreTimer);moreTimer=0;pauseStart=null;}
 function openMore(e){if(!more||!isPlay())return;if(e)e.preventDefault();moreFiredAt=performance.now();cancelMore();more.click();}
 if(more){
  pause.title='Pause · lange drücken / Rechtsklick: weitere Funktionen';
  pause.setAttribute('aria-label','Pause; lang drücken für weitere Funktionen');
  pause.addEventListener('pointerdown',e=>{if(e.pointerType==='touch'||e.pointerType==='pen'){cancelMore();pauseStart={x:e.clientX,y:e.clientY};moreTimer=setTimeout(()=>openMore(),600);}},true);
  pause.addEventListener('pointermove',e=>{if(pauseStart&&Math.hypot(e.clientX-pauseStart.x,e.clientY-pauseStart.y)>12)cancelMore();},true);
  for(const t of ['pointerup','pointercancel','lostpointercapture'])pause.addEventListener(t,cancelMore,true);
  pause.addEventListener('contextmenu',e=>{e.preventDefault();if(performance.now()-moreFiredAt>800)openMore(e);});
  window.addEventListener('click',e=>{if(pause.contains(e.target)&&moreFiredAt&&performance.now()-moreFiredAt<1000){e.preventDefault();e.stopImmediatePropagation();moreFiredAt=0;}},true);
 }
 if(stars.parentElement===stats&&health.parentElement===stats)stats.insertBefore(stars,health);
 const ammo=document.createElement('div');ammo.id='wcCrownAmmo';ammo.hidden=true;ammo.setAttribute('role','status');stats.append(ammo);
 health.setAttribute('role','meter');health.setAttribute('aria-label','Lebenspunkte');health.setAttribute('aria-valuemin','0');health.setAttribute('aria-valuemax','100');
 function updateStars(){
  const level=Math.max(0,Math.min(6,Math.floor(Number(wanted)||0)));
  if(stars.dataset.level!==String(level)||!stars.firstElementChild)ivWantedHUD(level);
  const svg=stars.querySelector('svg');setHidden(stars,level===0);
  if(level&&stars.style.visibility!=='visible')stars.style.visibility='visible';
  if(svg&&(lastStars!==level||lastStarSvg!==svg)){
   const groups=svg.querySelectorAll('g');groups.forEach((g,i)=>{g.style.display=i<level?'':'none';});
   svg.setAttribute('viewBox','0 0 '+Math.max(30,level*25+5)+' 30');
   svg.setAttribute('preserveAspectRatio','xMinYMid meet');lastStars=level;lastStarSvg=svg;
  }
 }
 function update(){
  const play=isPlay(),driving=!!car,gear=typeof ccLoadoutOn==='function'?ccLoadoutOn():true;
  data('crownHud',mode);data('crownPlay',play);data('crownDriving',driving);data('crownGear',gear);data('crownRace',!!race);
  if(!play){setHidden(ammo,true);setHidden(by('cc76speed'),true);setHidden(by('cc76info'),true);setHidden(by('cc76notice'),true);return;}
  // Geographic mode may bypass the native compact-HUD refresh. Mirror only
  // the existing actual location/goal/context text into the compact readout.
  if(window.wcV3GeoActive?.()){
   const info=by('cc76info'),notice=by('cc76notice');setHidden(info,false);setHidden(notice,false);
   setText(by('cc76where'),(by('realInfo')?.textContent||'').trim());
   const goal=(by('objective')?.textContent||'').trim();setText(by('cc76mission'),goal.includes('FREIES SPIEL')?'':goal);
   const latest=(typeof toastUntil!=='undefined'&&performance.now()<toastUntil?by('toast')?.textContent:'')||by('prompt')?.textContent||'';
   setText(notice,latest.trim().replace(/^Gebäude\s+\d+\s*·/,'Gebäude ·'));
  }
  updateStars();
  const bar=by('bar'),hpValue=Math.max(0,Math.min(100,parseFloat(bar?.style.width)||0));
  if(health.getAttribute('aria-valuenow')!==String(Math.round(hpValue)))health.setAttribute('aria-valuenow',String(Math.round(hpValue)));
  const action=by('act')?.textContent.trim().toUpperCase()||'EIN';
  label('act',action==='EIN'?'EINSTEIGEN':action==='AUS'?'AUSSTEIGEN':action);
  label('aim',weapon>0?'ZIELEN':'BOXEN');label('brake',driving?'BREMSE':'SPRINGEN');label('weapons','WAFFEN');label('phonebtn','HANDY');label('gas','GAS');
  const aimEl=by('aim');if(aimEl){const pressed=String(gear&&!driving&&!!weapon&&!!aim);if(aimEl.getAttribute('aria-pressed')!==pressed)aimEl.setAttribute('aria-pressed',pressed);}
  // Current game has no magazine/ammo counter. Show its actual unlimited
  // ammunition rule instead of fabricating quantities or introducing reloads.
  const equipped=gear&&!driving&&Number.isInteger(weapon)&&weapon>0&&weapon<gearNames.length;
  setHidden(ammo,!equipped);if(equipped){setText(ammo,gearNames[weapon]+' · ∞');ammo.setAttribute('aria-label',gearNames[weapon]+', unbegrenzte Munition');}
  const speed=by('cc76speed');if(speed){setHidden(speed,!driving);setText(speed,driving?Math.round(Math.abs(car.v||0)*3.6)+' km/h · '+Math.round(100-(car.damage||0))+'%':'');}
  syncCrosshair();
 }
 const oldHud=hud;hud=function(...args){const result=oldHud.apply(this,args);update();return result;};
 const oldFrame=gamePolishFrame;gamePolishFrame=function(now,dt){const result=oldFrame.apply(this,arguments);if(now-lastSync>=100||body.dataset.crownPlay!==String(isPlay())){lastSync=now;update();}return result;};
 update();
})();