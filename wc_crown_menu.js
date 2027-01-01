/* Crown City: SV. The new title delegates to live native game controls. No duplicate game state. */
(function(){
 'use strict';
 if(window.ccReady!==true||new URLSearchParams(location.search).get('dot')==='1'||/^\/dot\/?$/.test(location.pathname))return;
 const nativeMenu=document.getElementById('menu');if(!nativeMenu||document.getElementById('wcCrownTitle'))return;
 const by=id=>document.getElementById(id),nativeCards=[...nativeMenu.querySelectorAll('#wcMainCharacters button[data-wc-main]')];
 if(nativeCards.length!==3)return;
 const assets='/assets/crown-menu-v1/',heroes=[{id:3,name:'Michael',file:'michael.webp'},{id:0,name:'Niko',file:'niko.webp'},{id:1,name:'Claude',file:'claude.webp'}];
 const geoLocal=['newcity','wurst'].includes(new URLSearchParams(location.search).get('world'));
 const el=(tag,cls,parent,text)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(text)a.textContent=text;if(parent)parent.append(a);return a;};
 const root=el('section','',nativeMenu);root.id='wcCrownTitle';root.hidden=true;root.setAttribute('aria-label','Hauptmenü Crown City: SV');
 const lead=el('div','',root);lead.id='wcCrownLead';const leadPic=el('img','',lead);leadPic.decoding='async';leadPic.alt='';
 const title=el('h1','cc-titleword',root,'CROWN CITY: SV');
 const cards=el('div','',root);cards.id='wcCrownCards';cards.setAttribute('aria-label','Hauptfigur auswählen');
 const nav=el('nav','',root);nav.id='wcCrownNav';nav.setAttribute('aria-label','Spieloptionen');
 const status=el('div','',root);status.id='wcCrownStatus';status.setAttribute('role','status');
 const panel=el('section','cc-panel',root);panel.hidden=true;panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Einstellungen');const sheet=el('article','',panel);
 let selected=3,current=null,mode='',lastStatus='',manual='';
 function button(p,cls,label,fn){const b=el('button',cls,p,label);b.type='button';b.addEventListener('click',fn);return b;}
 function highlight(b){for(const x of nav.children)x.classList.toggle('current',x===b);current=b;}
 function selectedNative(){return Number(nativeCards.find(n=>n.getAttribute('aria-pressed')==='true')?.dataset.wcMain??3);}
 function syncHero(){let v=selectedNative();if(!heroes.some(h=>h.id===v))v=3;const row=heroes.find(h=>h.id===v);if(selected!==v||!leadPic.getAttribute('src')){selected=v;leadPic.src=assets+row.file;leadPic.alt=row.name+' – echtes Spielmodell';}
   for(const b of cards.children)b.setAttribute('aria-pressed',String(Number(b.dataset.id)===v));}
 for(const h of heroes){const b=button(cards,'cc-card','',()=>{const source=nativeCards.find(x=>Number(x.dataset.wcMain)===h.id);if(source&&!source.disabled)source.click();syncHero();});b.dataset.id=h.id;b.setAttribute('aria-label',h.name);b.setAttribute('aria-pressed','false');const p=el('span','cc-card-picture',b);p.setAttribute('aria-hidden','true');el('span','cc-card-label',b,h.name.toUpperCase());}
 const onlineSource=()=>by('wcCrownGeoOnline')||by('onlineMenu'),freeSource=()=>by('wcCrownGeoFree')||by('free'),loadSource=()=>by('wcCrownGeoLoad')||by('releaseContinue');
 function invoke(source){if(source&&!source.disabled){manual='';source.click();sync();return true;}return false;}
 function closePanel(){panel.hidden=true;mode='';sheet.replaceChildren();if(current)current.focus({preventScroll:true});}
 function openPanel(name,kind){mode=kind;sheet.replaceChildren();panel.setAttribute('aria-label',name);el('h2','',sheet,name);panel.hidden=false;}
 function settings(){
  openPanel('EINSTELLUNGEN','settings');
  for(const id of ['quality','weather','soundmenu']){const source=by(id);if(source)button(sheet,'cc-panelbtn',source.textContent,()=>{source.click();closePanel();if(id!=='soundmenu')settings();});}
  const sens=by('sens');if(sens){const label=el('label','',sheet);el('span','',label,'Maus');const slider=el('input','',label);slider.type='range';slider.min=sens.min;slider.max=sens.max;slider.step=sens.step||'1';slider.value=sens.value;slider.setAttribute('aria-label','Mausempfindlichkeit');const out=el('span','',label,slider.value+'%');slider.addEventListener('input',()=>{sens.value=slider.value;sens.dispatchEvent(new Event('input',{bubbles:true}));out.textContent=slider.value+'%';});slider.addEventListener('change',()=>sens.dispatchEvent(new Event('change',{bubbles:true}))); }
  const geoName=by('wcCrownGeoName');if(geoName){const label=el('label','',sheet);el('span','',label,'Spitzname');const name=el('input','',label);name.type='text';name.maxLength=geoName.maxLength||20;name.value=geoName.value;name.setAttribute('aria-label','Spitzname');name.addEventListener('input',()=>{geoName.value=name.value;geoName.dispatchEvent(new Event('input',{bubbles:true}));});}
  const account=by('wcCrownAccount');if(account)button(sheet,'cc-panelbtn','Konto / Pay-Coast',()=>{closePanel();invoke(account);});
  const classic=by('wcCrownClassic');if(classic)button(sheet,'cc-panelbtn','Zur Classic-Welt',()=>invoke(classic));
  else {const newer=[...nativeMenu.querySelectorAll('button')].find(x=>!root.contains(x)&&/NEUE STADT.*ORIGINALMODELLE/i.test(x.textContent));if(newer)button(sheet,'cc-panelbtn','Neue Stadt · Originalmodelle',()=>invoke(newer));}
  button(sheet,'cc-panelbtn','ZURÜCK',closePanel);
 }
 function online(){const source=onlineSource();if(!source)return;
  if(geoLocal&&source.disabled){const classic=by('wcCrownClassic');openPanel('ONLINE SPIELEN','online');el('p','',sheet,'Diese Karte unterstützt aktuell nur Freies Spiel. Die bestehende Classic-Welt enthält den Online-Modus.');if(classic)button(sheet,'cc-panelbtn','ZUR CLASSIC-WELT',()=>invoke(classic));button(sheet,'cc-panelbtn','ZURÜCK',closePanel);return;}
  if(by('wcCrownGeoName')&&!by('wcCrownGeoName').value.trim()){openPanel('ONLINE SPIELEN','online');const n=el('input','',sheet);n.type='text';n.maxLength=20;n.placeholder='Spitzname';n.setAttribute('aria-label','Spitzname');button(sheet,'cc-panelbtn','WEITER',()=>{if(!n.value.trim()){n.focus();return;}by('wcCrownGeoName').value=n.value.trim();closePanel();invoke(source);});button(sheet,'cc-panelbtn','ZURÜCK',closePanel);n.focus();return;}
  invoke(source);
 }
 function exit(){openPanel('SPIEL VERLASSEN','exit');el('p','',sheet,'Möchtest du Crown City: SV verlassen? Dein vorhandener Spielstand bleibt erhalten.');button(sheet,'cc-panelbtn','SPIEL VERLASSEN',()=>{sheet.replaceChildren();el('h2','',sheet,'SPIEL BEENDET');el('p','',sheet,'Du kannst dieses Browserfenster jetzt schließen.');button(sheet,'cc-panelbtn','ZUM HAUPTMENÜ',closePanel);if(new URLSearchParams(location.search).get('app')==='1'||/Electron/i.test(navigator.userAgent)){by('nativeexit')?.click();window.close();}});button(sheet,'cc-panelbtn','ABBRECHEN',closePanel);}
 const onlineB=button(nav,'cc-navbtn','ONLINE SPIELEN',()=>{highlight(onlineB);online();});
 const freeB=button(nav,'cc-navbtn','FREIES SPIEL',()=>{highlight(freeB);invoke(freeSource());});
 const loadB=button(nav,'cc-navbtn','SPIELSTAND LADEN',()=>{highlight(loadB);invoke(loadSource());});
 const settingsB=button(nav,'cc-navbtn','EINSTELLUNGEN',()=>{highlight(settingsB);settings();});
 const guideB=button(nav,'cc-navbtn','SPIELANLEITUNG',()=>{highlight(guideB);invoke(by('releaseGuide'));});
 const exitB=button(nav,'cc-navbtn','SPIEL VERLASSEN',()=>{highlight(exitB);exit();});
 highlight(onlineB);
 function sync(){let on=false;try{on=scene==='menu'&&nativeMenu.style.display!=='none'&&window.ccReady===true;}catch(_){}
  if(on){if(nativeMenu.dataset.crownMenu!=='title'){nativeMenu.dataset.crownMenu='title';nativeMenu.scrollTop=0;}root.hidden=false;syncHero();
   const a=onlineSource(),b=freeSource(),c=loadSource();onlineB.disabled=!a||(!geoLocal&&a.disabled);freeB.disabled=!b||b.disabled;loadB.disabled=!c||c.disabled||c.hidden;loadB.title=loadB.disabled?'Kein verfügbarer Spielstand':c.textContent;
   const sourceText=(by('wcCrownGeoStatus')?.textContent||by('releaseStatus')?.textContent||'').trim();if(sourceText!==lastStatus){lastStatus=sourceText;manual='';}const info=manual||sourceText;status.textContent=info;
  }else{if(nativeMenu.dataset.crownMenu)delete nativeMenu.dataset.crownMenu;root.hidden=true;if(!panel.hidden)closePanel();}
 }
 window.wcCrownTitleActive=()=>scene==='menu'&&!root.hidden&&nativeMenu.dataset.crownMenu==='title';
 const observer=new MutationObserver(sync);observer.observe(nativeMenu,{attributes:true,attributeFilter:['style']});
 for(const node of [...nativeCards,onlineSource(),freeSource(),loadSource(),by('wcCrownGeoStatus'),by('releaseStatus')].filter(Boolean))observer.observe(node,{attributes:true,childList:true,subtree:true,characterData:true,attributeFilter:['aria-pressed','disabled','hidden','style']});
 document.addEventListener('keydown',e=>{if(!root.hidden&&!panel.hidden&&e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();closePanel();}},true);
 sync();
})();