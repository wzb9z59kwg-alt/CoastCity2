/* Peaceful edition: isolated offline profile, no cross-edition credentials or network actions. */
(function(){
 'use strict';
 const prefix='wurst-peaceful-v1:',legacy=new Set(['coast-city-peaceful-save-v1','cc-peaceful-career-v2','wc-geo-peaceful-save-v1']);
 Object.defineProperty(window,'wcFamilyEdition',{value:true,writable:false,configurable:false});
 const url=new URL(location.href),app=url.searchParams.get('app')==='1';url.search='';url.searchParams.set('offline','1');if(app)url.searchParams.set('app','1');url.hash='';history.replaceState(null,'',url.pathname+url.search);
 function familyKey(k){k=String(k);return legacy.has(k)?k:prefix+k;}
 function storage(name){
  const real=window[name],keys=()=>Array.from({length:real.length},(_,i)=>real.key(i)).filter(k=>k&&(legacy.has(k)||k.startsWith(prefix))).map(k=>legacy.has(k)?k:k.slice(prefix.length));
  const api={getItem:k=>real.getItem(familyKey(k)),setItem:(k,v)=>real.setItem(familyKey(k),String(v)),removeItem:k=>real.removeItem(familyKey(k)),key:i=>keys()[Number(i)]??null,clear:()=>{for(const k of keys())real.removeItem(familyKey(k));}};
  Object.defineProperty(api,'length',{get:()=>keys().length,configurable:true});
  const isolated=new Proxy(api,{get:(t,k)=>Reflect.has(t,k)?Reflect.get(t,k):typeof k==='string'?(real.getItem(familyKey(k))??undefined):undefined,set:(t,k,v)=>{if(typeof k!=='string'||Reflect.has(t,k))return false;real.setItem(familyKey(k),String(v));return true;},deleteProperty:(t,k)=>{if(typeof k==='string'&&!Reflect.has(t,k))real.removeItem(familyKey(k));return true;},has:(t,k)=>Reflect.has(t,k)||typeof k==='string'&&keys().includes(k),ownKeys:()=>keys(),getOwnPropertyDescriptor:(t,k)=>Reflect.getOwnPropertyDescriptor(t,k)||typeof k==='string'&&keys().includes(k)?{configurable:true,enumerable:true,writable:true,value:real.getItem(familyKey(k))}:undefined});
  Object.defineProperty(window,name,{value:isolated,configurable:false,writable:false});
 }
 for(const name of ['localStorage','sessionStorage'])try{storage(name);}catch(_){Object.defineProperty(window,name,{value:undefined,configurable:false});}
 try{const idb=window.indexedDB,open=idb.open.bind(idb),remove=idb.deleteDatabase.bind(idb),all=idb.databases?.bind(idb);idb.open=(name,...args)=>open(prefix+String(name),...args);idb.deleteDatabase=(name,...args)=>remove(prefix+String(name),...args);if(all)idb.databases=async()=> (await all()).filter(v=>v.name?.startsWith(prefix)).map(v=>({...v,name:v.name.slice(prefix.length)}));}catch(_){}
 try{const c=window.caches,open=c.open.bind(c),remove=c.delete.bind(c),has=c.has.bind(c),keys=c.keys.bind(c);c.open=k=>open(prefix+String(k));c.delete=k=>remove(prefix+String(k));c.has=k=>has(prefix+String(k));c.keys=async()=> (await keys()).filter(k=>k.startsWith(prefix)).map(k=>k.slice(prefix.length));c.match=async(req,opts={})=>{if(opts.cacheName)return (await open(prefix+String(opts.cacheName))).match(req,opts);for(const k of await c.keys()){const r=await (await c.open(k)).match(req,opts);if(r)return r;}};}catch(_){}
 // Only same-origin immutable resources needed by the offline game. No account,
 // lobby, room, chat, telemetry, external services or mutation requests.
 const original=window.fetch.bind(window),allowed=/^\/(?:assets\/|iv-live\/|iv-module\/|iv-accelerator\/|health$|api\/iv\/release$|api\/iv\/assets(?:\/|$))/;
 window.fetch=(input,init={})=>{const target=new URL(typeof input==='string'||input instanceof URL?String(input):input.url,location.origin),method=String(init.method||input?.method||'GET').toUpperCase();if(target.origin!==location.origin||!['GET','HEAD'].includes(method)||!allowed.test(target.pathname))return Promise.reject(new TypeError('Nur lokale Spielressourcen verfügbar.'));return original(input,init);};
 try{navigator.sendBeacon=()=>false;}catch(_){}
 const blocked=function(){throw new DOMException('In diesem Modus nicht verfügbar.','NotAllowedError');};
 for(const name of ['WebSocket','RTCPeerConnection','webkitRTCPeerConnection','EventSource','XMLHttpRequest'])if(name in window)try{Object.defineProperty(window,name,{value:blocked,writable:false,configurable:false});}catch(_){}
 // Do not open external windows from any legacy handler.
 window.open=()=>null;
})();
// WC_FAMILY_RUNTIME
/* Late gameplay guards, after all game adapters and before the first live frame. */
(function(){
 'use strict';
 const no=()=>false,none=()=>{};
 // Underlying game functions are disabled, not only their visual buttons.
 shoot=no;openWheel=no;playerPunch=no;playerShove=no;shove=no;combatNPC=no;npcHit=no;meleeTick=none;applyIncidentReport=none;registerIncident=none;pursuit=()=>{wanted=0;guards=[];policeHeli=null;};
 onlineConnect=no;onlineGoPlay=no;onlineTick=none;mpSend=no;mpJoinWorld=no;mpReceiveHit=none;mpDown=none;ccChatShow=none;ccChatReceive=none;ccChatRefresh=none;ccChatSetup=none;dotSetup=none;
 cc93Tick=none;cc93Blast=none;cc93Grenade=no;cc93DrawFX=none;cc94BlastImpact=none;wcCrashImpact=no;wcCrashWreck=none;damageCar=none;ivBaseAction=no;ivBaseHint=none;ivMilitaryStart=no;startCut=no;
 // All speech and radio recordings are unreviewed in the shared edition.
 // Peaceful keeps familiar synthesized benign effects, but no speech or songs.
 voiceRequest=none;radioStep=no;ccIVMusicUpdate=none;try{ccVStop();audio.pause();ccIVMusic.pause();voiceAudio.pause();}catch(_){}
 const safeRoom=new Set(['home','garage','market','harbor','cafe','bakery','diner','bowling','arcade','gym','cinema','park','race','bank','shop','explore','airport']);
 const oldPhone=phNavigate;phNavigate=function(id){if(['messages','chat','story'].includes(id))return false;return oldPhone.apply(this,arguments);};
 for(let i=phApps.length-1;i>=0;i--)if(['messages','story'].includes(phApps[i][0]))phApps.splice(i,1);
 const unsafeVenue=/\b(?:stripclub|strip[- ]club|casino|nightclub|nachtclub|bordell|erotik|adult|sex[- ]shop|waffen(?:laden)?|gun[- ]shop|milit(?:ä|ae)r|military|bunker|drogen(?:laden)?|drug[- ]shop|polizei|police|liquor|alkohol|pub|bar)\b/i;
 const oldEnter=enter;enter=function(s){if(!s||s.ivBase||!safeRoom.has(s.type)||unsafeVenue.test([s.name,s.label,s.landmark].filter(Boolean).join(' '))){notice('Dieser Ort ist derzeit geschlossen.');return false;}return oldEnter.apply(this,arguments);};
 const oldRestore=releaseRestore;releaseRestore=function(d){if(!d)return false;const owned=d.release?.owned;const safe={...d,free:true,story:0,wanted:0,cool:0,hp:500,weapon:0,pending:null,release:owned?{...d.release,owned:owned.map(v=>({...v,damage:0,panelDamage:[0,0,0,0],flat:0,burn:false}))}:d.release};const res=oldRestore.call(this,safe);sanitize();return res;};
 const oldPack=releasePack;releasePack=function(){const d=oldPack.apply(this,arguments);return {...d,free:true,story:0,wanted:0,cool:0,hp:500,weapon:0,pending:null};};
 function sanitize(){weapon=0;shot=0;wanted=0;cool=0;aim=false;guards=[];policeHeli=null;hp=500;damageFlash=0;mpDead=false;pending=null;input.fire=false;if(player){player.melee=null;player.wcRagdoll=null;player.recoilUntil=0;player.pushUntil=0;}free=true;if(wheelOpen)closeWheel();const goal=$('cc76mission');if(goal){const msg=ccPeaceJob.kind?ccPeaceTask.textContent:ccPeaceTour.points.length?ccPeaceTourButton.textContent:'FREIES SPIEL';if(goal.textContent!==msg)goal.textContent=msg;}}
 // Do not set hp via a delayed visual-only callback: every frame begins with
 // the safe state, after controller input still no combat function is callable.
 const oldFrame=gamePolishFrame;gamePolishFrame=function(){sanitize();const r=oldFrame.apply(this,arguments);sanitize();return r;};
 Object.defineProperty(window,'wcFamilySanitize',{value:sanitize,configurable:false,writable:false});sanitize();
 const guide=$('releaseGuideBody');if(guide){guide.replaceChildren();const h=document.createElement('h2');h.textContent='WURST CITY – SPIELANLEITUNG';guide.append(h);const p=document.createElement('p');p.textContent='Erkunde die Stadt, besuche Geschäfte und Parks, fahre mit dem Auto, entdecke Orte und erledige freundliche Aufgaben. Dein Spielstand bleibt auf diesem Gerät.';guide.append(p);const list=document.createElement('ul');for(const t of ['Tastatur: WASD bewegen, Maus umsehen, E einsteigen oder interagieren, Leertaste springen.','Touch: Joystick bewegen, ganz auslenken zum schnellen Laufen, unten rechts springen, einsteigen und Handy öffnen.','Die Karte rechts oben zeigt deinen Standort; darunter öffnet Pause das Menü.','Golfe, spiele Darts, besuche Parks und kümmere dich um Haustiere.']){const li=document.createElement('li');li.textContent=t;list.append(li);}guide.append(list);}
})();
// WC_FAMILY_DOM
(function(){
 'use strict';
 document.title='WURST CITY – Peaceful';document.body.dataset.familyEdition='true';
 const ids=new Set(['onlineMenu','onlinePanel','onlineBadge','onlineCreate','onlineJoin','onlinePlay','onlineInvite','onlineCopy','onlineLink','onlineCode','onlineLeave','ccChatToggle','ccChatPanel','dotControls','cc5online','wcCrownClassicAdmin','wcCrownGeoAdmin','wcCrownGeoOnline','wcCrownAccount','wcCrownClassic','weapons','aim','wheel','cross','punchbtn','pushbtn','stars','wcCrownAmmo','cc5admin','cc6gear','cc7gear','storyStart','storyRetry','storyQuiet','storyFast','storySignal','sndvoice','voiceagain','ccPeaceShutter','ccPeaceFinder','ccPeacePhotoButton','ccChatClose','ccChatForm','ccChatText','alexPanel','accountPanel']);
 const bad=/\b(?:online|multiplayer|waffen|waffenrad|bewaffnet|unbewaffnet|ausrüstung|zielen|schie(?:ß|ss)en|pistole|karabiner|granate|c4|boxen|schlagen|angreifen|kampfjet|milit(?:ä|ae)r|polizei|fahndung|verbrechen|bankraub|raub|pay-coast|admin(?:istration)?|kont[oó]|chat|privatdetektiv|melde(?:n|formular)|ideen? einsenden|neue stadt|classic-welt|miami)\b/i;
 function disable(e){if(!e||e.dataset.familyBlocked)return;e.dataset.familyBlocked='true';e.hidden=true;e.inert=true;if('disabled'in e)e.disabled=true;e.setAttribute('aria-hidden','true');}
 function blocked(e){return ids.has(e.id)||((e.tagName==='BUTTON'||e.tagName==='A'||e.getAttribute('role')==='button')&&bad.test((e.textContent||'').trim()));}
 function scan(n){if(n.nodeType!==1)return;if(blocked(n))disable(n);for(const e of n.querySelectorAll('button,a,[role=button],'+[...ids].map(x=>'#'+x).join(',')))if(blocked(e))disable(e);}
 const observer=new MutationObserver(records=>{for(const r of records){if(r.type==='childList')for(const n of r.addedNodes)scan(n);else if(r.target?.parentNode?.nodeType===1&&blocked(r.target.parentNode))disable(r.target.parentNode);}});observer.observe(document.body,{subtree:true,childList:true,characterData:true});scan(document.body);
 // IDs are still retained because existing native engine references expect them.
 // Pointer, keyboard-generated and scripted clicks cannot invoke hidden actions.
 window.addEventListener('click',e=>{const node=e.target?.closest?.('button,a,[role=button]');if(!node)return;if(blocked(node)||node.dataset.familyBlocked==='true'||(node.tagName==='A'&&node.getAttribute('href')!=='/assets/wc-newcar-credits.txt')){e.preventDefault();e.stopImmediatePropagation();}},true);
 const hold=()=>{document.title='WURST CITY – Peaceful';for(const id of ids){const n=document.getElementById(id);if(n)disable(n);}};hold();
 const s=document.createElement('style');s.textContent='[data-family-blocked=true],body[data-family-edition] #hud #aim,body[data-family-edition] #hud #weapons,body[data-family-edition] #hud #stars,body[data-family-edition] #hud #cross,body[data-family-edition] #hud #wcCrownAmmo{display:none!important;pointer-events:none!important;visibility:hidden!important}body[data-family-edition] #wcCrownTitle h1{font-size:clamp(35px,8vw,95px)}';document.head.append(s);
})();
