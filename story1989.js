/* Wurst City 1989: isolated campaign using the existing WebGL renderer. */
(function(){
'use strict';
const KEY='wc1989.campaign.v2';
const chapters=['DER EINSTIEG','DER MILLIONEN-COUP','DER VERRAT DER STRASSE','KRIEG DER BANDEN'];
const L=(speaker,take,text)=>({speaker,take,text});
const J=(n,t)=>L('Jannick',n,t), M=(n,t)=>L('Moretti',n,t), Dg=(n,t)=>L('Drago',n,t);
const storyScenes=[
{title:'1. Juli 1988 · Industrieviertel',site:'pub',music:'jukebox',lines:[
J(1,'Sommer 1988. Die Fabrik hat dichtgemacht, meine Mutter lag im Krankenhaus und ich hatte mir bei den falschen Leuten Geld geliehen. Zinsen, die kein normaler Mensch zahlen kann. Entweder ich treibe bis Freitag zehntausend Mark auf – oder sie brechen mir beide Beine.'),
M(1,'Du siehst aus, als hättest du schon bessere Tage gesehen, Kleiner. Man erzählt sich, du schuldest den Kredithaien am Hafen eine Menge Kohle.'),
J(2,'Geht dich einen Scheiß an, wer du auch bist. Verpiss dich.'),
M(2,'Immer mit der Ruhe. Ich bin Don Moretti. Und ich suche gerade einen Fahrer, der keine Fragen stellt und nicht wie eine Pussy fährt, sobald hinter ihm Blaulicht angeht. Mach einen Job für mich, und deine Schulden sind Geschichte.'),
J(3,'Wann geht’s los?')]},
{title:'1 Jahr später – 3. Juli 1989',site:'cafe',music:'montage',lines:[L('',0,'Ein Jahr später – 3. Juli 1989')]},
{title:'3. Juli 1989 · Vormittag',site:'office',music:'cafe_jazz',lines:[
M(3,'Hör zu, du kleiner Pisser. Die Fluchtfahrt heute Morgen lief zwar sauber, aber bild dir bloß nichts darauf ein. Nur weil wir jetzt seit einem Jahr zusammen durch die Scheiße gehen, wirst du nicht weich.'),
J(4,'Ich brauch trotzdem noch die ganz große Kohle, Don. Ich will komplett raus aus dem Drecksviertel und meiner Mutter ein verdammtes Haus kaufen. Wenn Sie noch mehr Drecksarbeit haben, rücken Sie damit raus.'),
M(4,'Heute Nachmittag, vier Uhr. Dieser Panzer fährt mit fünf Millionen in bar zur Zentralbank. Krall ihn dir. Und bring die Scheißkiste direkt hierher zu mir in den Hinterhof.'),
J(5,'Haben Sie wieder zehn Kästen Bier getrunken, wie letzte Woche?! Das ist ein verdammtes Selbstmordkommando! Ganz allein gegen eine schwer bewaffnete Eskorte?!'),
M(5,'Halts Maul, ich vertrag mehr als du jemals saufen wirst, du kleiner Wichser! Deshalb kriegst du ja auch eine Million. Bar auf die Hand. Danach bist du ausgesorgt.'),
J(6,'Verdammte Scheiße... Aber ich mach’s. Um vier steht der Wagen bei Ihnen im Hof.')]},
{title:'3. Juli 1989 · Abend',site:'office',music:'handover',lines:[
J(7,'Fünf Millionen, Don. Steht unten im Hof. Und die ganzen Bullen-Bastarde haben meine Spur komplett verloren.'),
M(6,'Du bist ein verrückter Hund, Jannick, aber auf dich ist immer Verlass. Da drin ist deine verdammte Million. Auf uns, Junge.'),
J(8,'Endlich! Jetzt können mich alle mal—'),
L('',0,'')]},
{title:'3. Juli 1989 · Nacht',site:'office',music:'moretti_death',lines:[
J(9,'Don! Halten Sie durch, verdammt! Wer waren diese Wichser?!'),
M(7,'Das... das war eine neue Gang... sie wollen die Stadt übernehmen... Jannick... lass nicht zu, dass diese Bastarde mein Imperium zerstören...'),
L('',0,'Polizei! Waffe fallen lassen!')]},
{title:'11. Juli 1989',site:'cemetery',music:'grave',lines:[
L('Polizist',1,'Du bist frei, du Lauch! Deine blutigen Klamotten behalten wir als Beweismittel – viel Spaß beim Heimweg!'),
J(10,'Ich hab’s nicht rechtzeitig geschafft, Don... Und diese Bastarde haben mir nicht mal eine Hose gelassen... Aber ich schwöre dir: Ich zieh mir was an, finde diese Wichser und mache sie alle fertig.'),
L('',0,'')]},
{title:'Neon-Palace · Juli 1989',site:'club',music:'neon_palace',lines:[
Dg(1,'Na sieh mal einer an... Der kleine Laufbursche vom alten Moretti hat also überlebt. Und er hat sich sogar wieder eine Hose angezogen!'),
J(11,'Halt deine verdammte Fresse, du Missgeburt! Das ist mein Koffer – und du hast meinen besten Freund abgeknallt!'),
Dg(2,'Dein Koffer? Kleiner Lauch, ich bin Drago. Und meine Eisenwölfe haben diesen dreckigen Laden hier gerade übernommen. Der alte Sack Moretti ist tot – und wenn du dich nicht sofort verpisst, liegst du gleich direkt neben ihm unter der Erde!')]},
{title:'Stahlwerk · August 1989',site:'steel',music:'for_don',lines:[J(12,'Für dich, Don. Die Stadt gehört wieder uns.')]}
];
storyScenes.push({title:'WURST CITY · Juli 1989',site:'city',music:'city_theme',lines:[L('',0,'')]});
const missions=[
{title:'Die Aufnahmeprüfung',site:'docks',kind:'race',goal:'Gewinne das Rennen und erreiche Dons Versteck.',music:'race',route:[[0,15],[0,38],[18,38],[18,63],[0,63],[0,88]],rivals:2},
{title:'Die Fluchtfahrt',site:'jeweler',kind:'drive',goal:'Bringe Dons Leute zurück zum Café.',music:'escape',route:[[0,17],[0,40],[-18,40],[-18,65],[0,65],[0,88]],rivals:1},
{title:'Der Panzer-Raub',site:'city',kind:'mixed',goal:'Erreiche das markierte Fahrzeug, überstehe die Begegnung und bringe es zum Café.',music:'armored',route:[[0,18],[0,36],[18,36],[18,62],[0,62],[0,88]],enemies:4},
{title:'Verteidigung des Büros',site:'office',kind:'fight',goal:'Überlebe den Hinterhalt der Eisenwölfe.',music:'ambush',enemies:5},
{title:'Rache im Neon-Palace',site:'club',kind:'mixed',goal:'Überlebe den Clubkampf und verfolge Drago.',music:'neon_chase',route:[[0,18],[-18,18],[-18,42],[0,42],[0,66],[0,88]],enemies:5},
{title:'Verbrannte Erde',site:'industry',kind:'drive',goal:'Erreiche die drei markierten Industrieareale.',music:'burning_city',route:[[0,18],[18,18],[18,42],[-18,42],[-18,68],[0,68],[0,88]],rivals:2},
{title:'Der Maulwurf',site:'canal',kind:'boat',goal:'Verfolge das Boot durch den Kanal und erreiche das Ziel.',music:'harbor_chase',route:[[0,17],[0,38],[12,56],[12,76],[0,90]],rivals:1},
{title:'Showdown im Stahlwerk',site:'steel',kind:'fight',goal:'Besiege die Eisenwölfe und Drago.',music:'boss',enemies:8}
];
// Each entry is either a skippable cutscene, a non-skippable mission or an open-world boundary.
const flow=[['c',0],['m',0],['c',1],['m',1],['c',2],['m',2],['c',3],['m',3],['c',4],['c',5],['c',8],['c',6],['m',4],['m',5],['m',6],['m',7],['c',7],['end',0]];
const clampS=(x,a,b)=>Math.max(a,Math.min(b,x)),dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const point=(x,z)=>({x,z}), normAngle=a=>Math.atan2(Math.sin(a),Math.cos(a));
let saved={next:0,unlocked:false,finished:false};
try{const current=localStorage.getItem(KEY),v=JSON.parse(current||localStorage.getItem('wc1989.campaign.v1')||'null');if(v&&Number.isInteger(v.next)&&v.next>=0&&v.next<flow.length){const finished=v.finished===true&&v.next===17;saved={next:v.next,unlocked:finished||!!(current&&v.unlocked===true),finished};}}catch(_){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(saved));}catch(_){status.textContent='Speicher nicht verfügbar – Fortschritt gilt nur für diese Sitzung.';}}
const make=(tag,parent,props={})=>{const e=document.createElement(tag);Object.assign(e,props);parent.appendChild(e);return e;};
const style=make('style',document.head,{textContent:'#wc89{position:fixed;inset:0;z-index:90;pointer-events:none;color:#fff;font:600 16px system-ui;display:none}#wc89 button{pointer-events:auto;touch-action:none;background:#171e26e8;border:1px solid #e6d3ad;border-radius:8px}#wc89Top{position:absolute;top:3%;left:4%;right:4%;display:flex;justify-content:space-between;align-items:flex-start;gap:12px}#wc89Title{background:#121720c7;padding:12px;max-width:70%;color:#ffe0a2}#wc89Dialog{position:absolute;bottom:10%;left:10%;right:10%;text-align:center;background:#000b;padding:12px;font-size:clamp(15px,2.4vw,25px)}#wc89Status{position:absolute;top:18%;left:4%;background:#0009;padding:8px;max-width:85%}#wc89Controls{position:absolute;bottom:5%;left:4%;right:4%;display:flex;justify-content:space-between;align-items:end}#wc89Controls div{display:grid;grid-template-columns:repeat(2,minmax(60px,10vw));gap:7px}#wc89Controls button{min-height:54px;font-size:14px}#wc89Center{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none}#wc89Center span{font-size:28px;color:#ffefb9}#wc89Band{position:absolute;top:45.833%;height:8.333%;width:100%;background:#8888;display:none}#wc89Retry{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);display:none}#wc89Exit{position:absolute;right:4%;top:24%;display:none}#wc89ContinueStory{position:absolute;left:50%;bottom:4%;transform:translateX(-50%);z-index:25;display:none;background:#e6bc79;color:#171e26}'});
const panel=make('div',document.body,{id:'wc89'}),top=make('div',panel,{id:'wc89Top'}),title=make('div',top,{id:'wc89Title'}),skip=make('button',top,{textContent:'ÜBERSPRINGEN'}),status=make('div',panel,{id:'wc89Status'}),dialog=make('div',panel,{id:'wc89Dialog'}),band=make('div',panel,{id:'wc89Band'}),center=make('div',panel,{id:'wc89Center'}),cross=make('span',center,{textContent:'+'}),controls=make('div',panel,{id:'wc89Controls'}),left=make('div',controls),right=make('div',controls),retry=make('button',panel,{id:'wc89Retry',textContent:'MISSION NEU STARTEN'}),leave=make('button',panel,{id:'wc89Exit',textContent:'ZUM HAUPTMENÜ'}),continueBtn=make('button',document.body,{id:'wc89ContinueStory',textContent:'HAUPTSTORY FORTSETZEN'});
const held=new Set();
for(const [parent,key,label] of [[left,'left','◀'],[left,'right','▶'],[left,'up','▲'],[left,'down','▼'],[right,'aim','ZIELEN'],[right,'fire','AKTION']]){
 const b=make('button',parent,{textContent:label});b.dataset.key=key;
 b.onpointerdown=e=>{e.preventDefault();e.stopPropagation();held.add(key);try{b.setPointerCapture(e.pointerId)}catch(_){}};
 for(const ev of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(ev,()=>held.delete(key));
}
const keys={a:'left',arrowleft:'left',d:'right',arrowright:'right',w:'up',arrowup:'up',s:'down',arrowdown:'down',shift:'aim',' ':'fire',f:'fire'};
for(const ev of ['keydown','keyup'])window.addEventListener(ev,e=>{if(!run)return;let k=keys[e.key.toLowerCase()];if(k){e.preventDefault();e.stopImmediatePropagation();if(ev==='keydown')held.add(k);else held.delete(k);}},true);
window.addEventListener('blur',()=>held.clear());
const C={wood:[.29,.17,.10],wood2:[.51,.31,.16],wall:[.56,.49,.39],brick:[.45,.19,.12],concrete:[.34,.35,.37],metal:[.22,.25,.28],glass:[.15,.32,.4],cream:[.81,.75,.60],red:[.52,.08,.07],black:[.055,.06,.07],gold:[.82,.57,.17],grass:[.21,.32,.17],water:[.08,.24,.31],road:[.12,.13,.15],light:[.96,.68,.34]};
const cache=new Map();
function locationModel(site){
 if(cache.has(site))return cache.get(site);
 const b=new Mesh(),obs=[],box=(x,y,z,w,h,d,c,m=0,solid=false)=>{b.box(x,y,z,w,h,d,c,m);if(solid)obs.push({x,z,w,d});};
 const floor=(x,z,w,d,c,y=0)=>box(x,y-.15,z,w,.15,d,c);
 const table=(x,z,w=1.5,d=.8)=>{box(x,.78,z,w,.12,d,C.wood2,0,true);for(const dx of [-1,1])for(const dz of [-1,1])box(x+dx*(w/2-.13),0,z+dz*(d/2-.13),.1,.78,.1,C.wood);};
 const chair=(x,z)=>{box(x,.43,z,.50,.12,.48,C.red,0,true);box(x,.49,z+.20,.5,.5,.08,C.wood);for(const dx of [-1,1])for(const dz of [-1,1])box(x+dx*.19,0,z+dz*.18,.06,.44,.06,C.wood);};
 const bottle=(x,y,z)=>{box(x,y,z,.095,.25,.095,[.19,.25,.09]);box(x,y+.25,z,.044,.10,.044,C.gold);box(x,y+.08,z,.10,.09,.10,C.cream);};
 const room=(w,d,h=3.6)=>{floor(0,0,w,d,C.wood);box(-w/2,0,0,.2,h,d,C.wall);box(w/2,0,0,.2,h,d,C.wall);box(0,0,d/2,w,h,.2,C.brick);box(-w/2+2,0,-d/2,4,h,.2,C.wall);box(w/2-2,0,-d/2,4,h,.2,C.wall);for(let z=-d/2+1;z<d/2;z+=1)box(0,.01,z,w,.008,.018,C.wood2);for(let x=-w/2+.5;x<w/2;x+=1.2)box(x,3.25,d/2-.16,.48,.12,.18,C.light,2);};
 const window=(x,y,z)=>{box(x,y,z,1.9,1.35,.10,C.wood);box(x,y+.10,z-.065,1.68,1.14,.04,C.glass);box(x,y,z-.09,.06,1.3,.04,C.cream);box(x,y+.64,z-.09,1.8,.06,.04,C.cream);};
 const building=(x,z,w,d,h,col)=>{box(x,0,z,w,h,d,col,0,true);box(x,h,z,w+.3,.23,d+.3,C.concrete);for(let yy=1.4;yy<h-.65;yy+=2.6)for(let xx=-w/2+.8;xx<w/2-.5;xx+=1.45){box(x+xx,yy,z-d/2-.04,.82,1.1,.08,C.wood);box(x+xx,yy+.08,z-d/2-.10,.65,.92,.035,C.glass,0);box(x+xx,yy+.54,z-d/2-.13,.68,.035,.025,C.cream);}box(x,.02,z-d/2-.10,1.3,2.3,.17,C.black);};
 if(['pub','cafe','office','club','steel','depot'].includes(site)){
  const large=site==='steel'||site==='depot',club=site==='club',w=large?25:club?19:15,d=large?30:club?23:14;room(w,d,large?7:3.6);
  if(site==='pub'||site==='cafe'){
   box(-4,0,3.6,5,1.15,.95,C.wood,0,true);box(-4,1.15,3.6,5.25,.12,1.15,C.wood2);for(let i=0;i<5;i++){chair(-6+i,2.5);bottle(-6+i,1.27,3.5);}
   for(let y=.6;y<2.8;y+=.55){box(-4,y,6.6,5,.08,.55,C.wood);for(let i=0;i<12;i++)bottle(-6.25+i*.39,y+.08,6.45);}
   for(let x of [1.5,4.7])for(let z of [-2,2]){table(x,z);chair(x,z-1);chair(x,z+1);}
   box(5,0,5.6,1.3,1.8,.7,C.red,0,true);box(5,.9,5.15,1.1,.72,.10,C.light,2);box(5,.25,5.14,.85,.53,.10,C.black);
   for(let x of [-3,0,3])window(x,1.45,6.85);
  }else if(site==='office'){
   table(0,2.2,3,1.4);chair(0,3.6);chair(0,.6);for(let i=0;i<5;i++)bottle(-1+i*.36,.9,2.3);
   box(1,.91,2.2,.62,.13,.42,C.black);box(-1,.91,2.2,.28,.08,.22,C.cream);
   box(-5,0,4.6,2.4,1.5,.75,C.wood,0,true);for(let y of [.4,.85,1.3])box(-5,y,4.18,2.2,.04,.05,C.gold);
   box(5,.6,4.9,1.4,.95,.8,C.black,0,true);box(5,.75,4.44,1.16,.65,.06,C.glass);window(3.2,1.5,6.85);window(-3.2,1.5,6.85);
   for(let i=0;i<9;i++)box(5.8,i*.18,-6+i*.31,1.5,.18,.33,C.wood);
  }else if(club){
   for(let x=-7;x<=7;x+=1)for(let z=-5;z<4;z++)box(x,.01,z,.97,.03,.97,(x+z)%2?C.black:C.red);
   box(0,.1,8,7,.55,3,C.metal,0,true);for(let x=-7;x<=7;x+=2)box(x,2.9,10.8,1.1,.13,.20,[.7,.12,.7],2);
   for(let x of [-7,7]){box(x,0,3,1.35,.62,5,C.red,0,true);box(x+(x>0?.55:-.55),.62,3,.25,.55,5,C.red);table(x+(x>0?-1.5:1.5),3);}
   table(0,5.7,2.8,1.2);box(0,.91,5.7,.55,.18,.42,C.black);
  }else if(site==='depot'){
   for(let x of [-10,10]){box(x,0,0,2.2,2.1,10,C.metal,0,true);box(x,2.1,0,2.4,.15,10.2,C.gold);}
   for(let x of [-7,7])for(let z of [-8,8])box(x,0,z,1.5,1.3,1.8,C.wood,0,true);
   for(let x of [-5,5])box(x,4.6,0,.5,.18,22,C.light,2);
   box(0,.02,11,8,.04,4,C.concrete);
  }else{
   for(let x of [-10,10])for(let z=-11;z<14;z+=5){box(x,0,z,.5,6.8,.6,C.metal,0,true);box(0,5.8,z,21,.35,.6,C.metal);}
   for(let x of [-7,7])for(let z of [-7,0,7]){box(x,0,z,2.6,2.4,2.9,C.metal,0,true);box(x,2.4,z,1.5,.12,2,C.gold);box(x,1,z-1.48,1.8,.8,.08,C.red);}
   for(let x of [-3,3])box(x,5.2,0,.35,.4,26,C.metal);
  }
 }else if(['pubfront','cafefront','clubfront','steelfront'].includes(site)){
  floor(0,4,50,45,C.concrete);floor(0,-8,50,8,C.road,.018);floor(0,-2.8,50,2.5,C.cream,.035);
  const h=site==='cafefront'?7.5:site==='steelfront'?8:4.7,w=site==='steelfront'?26:site==='clubfront'?19:15;
  building(0,7,w,14,h,site==='clubfront'?C.red:site==='steelfront'?C.metal:C.brick);
  box(0,2.6,-.19,Math.min(w-1,8),.75,.28,site==='clubfront'?[.65,.12,.58]:C.gold,2);
  for(let x of [-w*.38,w*.38]){box(x,0,-.25,2.3,2.2,.10,C.glass);box(x,2.2,-.25,2.45,.13,.25,C.wood);}
  for(let x of [-15,15])building(x,7,7,11,6,C.wall);
  for(let x of [-10,10]){box(x,0,-3,.12,4,.12,C.metal);box(x,3.8,-3,.8,.14,.3,C.light,2);}
 }else if(site==='cemetery'){
  floor(0,0,40,40,C.grass);box(0,.02,0,2,.03,38,C.concrete);for(let x of [-7,-3,3,7])for(let z=-15;z<16;z+=4){box(x,.03,z,1.1,.12,2.1,C.concrete);box(x,.15,z+.9,1,1.1,.19,C.concrete);box(x,.35,z+.78,.8,.18,.025,C.black);}
  box(3,.05,1,1.6,.18,2.6,C.cream);box(3,.2,2.1,1.3,1.3,.24,C.concrete);for(let i=0;i<7;i++){box(2.6+i*.11,.23,.65,.03,.23,.03,C.grass);b.ell(2.6+i*.11,.48,.65,.10,.09,.10,C.cream);}
  for(let x of [-16,16])for(let z of [-12,0,12]){box(x,0,z,.45,3,.45,C.wood);b.ell(x,3.7,z,1.9,2.1,1.9,C.grass,12,8);}
 }else{
  floor(0,45,82,120,site==='canal'?C.water:C.concrete);
  if(site==='canal'){for(let x of [-29,29]){floor(x,45,22,120,C.concrete);for(let z=0;z<105;z+=16)building(x,z,11,12,5+(z%3),C.brick);}}
  else{
   for(let x of [-18,0,18]){floor(x,45,7,110,C.road,.018);for(let z=-5;z<98;z+=4)box(x,.022,z,.09,.012,1.7,C.cream);}
   for(let z of [18,36,40,42,62,65,68,88]){floor(0,z,46,6,C.road,.019);}
   for(let x of [-33,33])for(let z=2;z<100;z+=12)building(x,z,10,10,site==='industry'?5+(z%4):7+(z%5)*2,site==='jeweler'?C.cream:C.brick);
   for(let x of [-25,25])for(let z=0;z<105;z+=12){box(x,0,z,.12,4,.12,C.metal);box(x,3.75,z,1.2,.12,.15,C.metal);box(x-.45,3.62,z,.34,.12,.22,C.light,2);}
   if(site==='docks'||site==='industry')for(let x of [-10,10])for(let z of [7,52,80]){box(x,0,z,4,2.6,7,C.red,0,true);for(let k=-3;k<=3;k++)box(x+2.03,0,z+k,.08,2.6,.08,C.metal);}
   if(site==='jeweler'){box(-33,0,2,6,2.7,.30,C.glass);box(-33,3,2,6,.45,.36,C.gold);}
   if(site==='city'){for(let x of [-26,26])for(let z of [8,28,48,78,98])building(x,z,5,8,10+(z%7)*2,C.wall);}
   for(let x of [-23,23])for(let z of [9,29,49,69,89]){box(x,0,z,.3,.85,.3,C.metal);box(x,.85,z,.38,.07,.38,C.black);}
  }
 }
 const result={mesh:b.upload(),obs};cache.set(site,result);return result;
}
const charModel=(color)=>{let b=new Mesh();b.ell(0,1.15,0,.37,.73,.34,[.68,.36,.19],20,12);b.ell(0,1.12,0,.38,.42,.35,color,16,10);for(let s of [-1,1]){b.ell(s*.15,1.54,.29,.085,.11,.06,C.cream,12,8);b.ell(s*.15,1.54,.343,.035,.05,.024,C.black,10,6);b.ell(s*.43,1.04,0,.095,.35,.095,C.wood2,12,8);b.ell(s*.16,.37,0,.11,.35,.11,C.wood2,12,8);b.box(s*.16,0,.055,.23,.14,.42,C.black);}b.box(0,1.32,.332,.19,.035,.025,C.black);return b.upload();};
let models=null;
function modelSet(){if(models)return models;let carB=new Mesh();carB.box(0,.32,0,1.85,.62,4.2,[.58,.13,.10]);carB.box(0,.94,-.20,1.5,.63,2.05,C.metal);carB.box(0,1.04,.83,1.32,.39,.07,C.glass);carB.box(0,1.04,-1.23,1.32,.39,.07,C.glass);for(let s of [-1,1]){for(let z of [-1.34,1.34])carB.ell(s*.93,.37,z,.18,.37,.37,C.black,16,10);carB.box(s*.65,.58,2.11,.40,.22,.07,C.cream,2);carB.box(s*.65,.58,-2.11,.40,.22,.07,C.red,2);}let truck=new Mesh();truck.box(0,.4,0,2.4,2.25,5.8,C.metal);truck.box(0,1.68,2.93,2.0,.62,.05,C.glass);for(let s of [-1,1])for(let z of [-1.9,1.9])truck.ell(s*1.16,.49,z,.24,.49,.49,C.black,16,10);let boat=new Mesh();boat.box(0,.05,0,1.95,.58,4.9,C.cream);boat.box(0,.63,-.5,1.4,.30,1.9,C.red);let ring=new Mesh();for(let i=0;i<32;i++){let a=i*Math.PI/16;ring.box(Math.cos(a)*2,.05,Math.sin(a)*2,.24,.13,.24,C.gold,2);}models={j:charModel([.23,.20,.16]),don:characterModel({...civilianOutfits[5],shirt:[.07,.08,.12],pants:[.08,.09,.11],hair:[.08,.07,.06],wear:'coat',haircut:'gray',build:1.04},true),drago:characterModel({...civilianOutfits[0],shirt:[.09,.10,.11],pants:[.16,.19,.25],hair:[.12,.07,.04],wear:'jacket',haircut:'long',build:1.27},true),enemy:characterModel({...civilianOutfits[6],shirt:[.32,.12,.14],pants:[.12,.13,.16],wear:'jacket',build:1.06},true),car:carB.upload(),truck:truck.upload(),boat:boat.upload(),ring:ring.upload()};return models;}
let run=null,voice=null,music=null,lastTime=0;
function stopAudio(){for(const a of [voice,music])if(a){a.pause();a.src='';}voice=music=null;}
function track(name){if(music){music.pause();music.src='';}music=new Audio('assets/story1989/music/'+name+'.mp3');music.loop=true;music.volume=.24;music.play().catch(()=>{});}
function lineStart(){const s=run.scene,l=s.lines[run.line];if(voice){voice.pause();voice.src='';}voice=null;dialog.textContent=l.text?(l.speaker?l.speaker+' — ':'')+l.text:'';if(music)music.volume=l.take?.10:.24;run.lineTime=0;run.duration=run.id===1?12:run.id===8?11:run.id===3&&run.line===3?7:l.text?Math.max(3,l.text.length/14+1):4;if(l.take){const a=new Audio('assets/story1989/voice/'+l.speaker+'_'+String(l.take).padStart(2,'0')+'.mp3');voice=a;a.volume=.95;a.onloadedmetadata=()=>{if(voice===a&&run?.type==='cut'&&Number.isFinite(a.duration))run.duration=Math.max(2,a.duration+.4);};a.play().catch(()=>{});}}
function persistNext(n){saved.next=n;if(n===17){saved.unlocked=true;saved.finished=true;}save();}
function setPanel(cut){panel.style.display='block';controls.style.display=cut?'none':'flex';dialog.style.display=cut?'block':'none';skip.style.display=cut?'block':'none';cross.style.display='none';retry.style.display='none';leave.style.display='block';band.style.display='none';held.clear();}
function begin(index){const entry=flow[index];if(!entry)return;stopAudio();if(entry[0]==='end'){persistNext(17);return returnWorld();}const cut=entry[0]==='c';scene='wc1989';$('menu').style.display='none';$('hud').style.display='none';$('cinema').style.display='none';continueBtn.style.display='none';resetInput();unlock();setPanel(cut);if(cut){const s=storyScenes[entry[1]];run={type:'cut',index,id:entry[1],scene:s,line:0,lineTime:0,t:0};title.textContent=s.title;status.textContent='';track(s.music);lineStart();}else{const m=missions[entry[1]],fight=m.kind==='fight'||entry[1]===4,stage=fight?'fight':'drive';run={type:'mission',index,id:entry[1],mission:m,stage,site:m.site,p:point(0,fight?-5:0),angle:0,speed:0,t:0,hp:100,gate:0,foes:[],shot:0,elapsed:0,failed:false};if(fight)spawnFoes();title.textContent='MISSION '+(entry[1]+1)+' · '+m.title;status.textContent=m.goal;track(m.music);}}
function spawnFoes(){let n=run.mission.enemies||4;run.foes=Array.from({length:n},(_,i)=>({x:((i%3)-1)*2.8,z:3+Math.floor(i/3)*2.2,hp:run.id===7&&i===n-1?5:2,a:Math.PI}));}
function advance(){if(!run)return;let n=run.index+1;persistNext(n);begin(n);}
function returnWorld(){run=null;stopAudio();panel.style.display='none';held.clear();scene='menu';$('menu').style.display='flex';$('start').textContent=saved.finished?'STORY WIEDERHOLEN':'STORY FORTSETZEN';syncMenu();if(saved.unlocked){try{releaseStarted=true;releaseFreeButton();finishSleep();exit();releaseDaily();}catch(e){console.warn('Story world transition:',e);}}}
skip.onclick=()=>{if(run?.type==='cut')advance();};
retry.onclick=()=>{if(run?.type==='mission'&&run.failed)begin(run.index);};
leave.onclick=()=>{if(!run)return;stopAudio();run=null;held.clear();panel.style.display='none';scene='menu';$('menu').style.display='flex';syncMenu();};
function syncMenu(){const locked=!saved.unlocked;for(const id of ['free','onlineMenu','releaseContinue']){const e=$(id);if(!e)continue;e.disabled=locked;e.setAttribute('aria-disabled',String(locked));}if(scene==='menu')$('start').textContent=saved.finished?'STORY WIEDERHOLEN':saved.next?'STORY FORTSETZEN':'STORY SPIELEN';continueBtn.style.display=!run&&saved.unlocked&&!saved.finished&&scene==='play'?'block':'none';}
continueBtn.onclick=()=>{if(saved.unlocked&&!saved.finished&&!run)begin(saved.next);};
$('start').addEventListener('click',e=>{if(scene==='pause')return;e.preventDefault();e.stopImmediatePropagation();if(saved.finished){if(!confirm('Kampagne erneut starten?'))return;saved.next=0;saved.finished=false;/* Preserve completed unlock on replay in this session. */save();}begin(saved.next);},true);
for(const id of ['free','onlineMenu','releaseContinue','onlineCreate','onlineJoin','onlinePlay']){const e=$(id);if(e)e.addEventListener('click',ev=>{if(!saved.unlocked){ev.preventDefault();ev.stopImmediatePropagation();}},true);}
const priorOnline=onlineConnect;onlineConnect=function(...args){if(!saved.unlocked)return;return priorOnline.apply(this,args);};
const priorMenu=releaseMenu;releaseMenu=function(){priorMenu();syncMenu();};
function rivalAt(r,i){const path=[[0,0],...r.mission.route];let remaining=Math.max(0,r.elapsed*(i?2.45:2.65)-i*1.1);for(let n=1;n<path.length;n++){const a=path[n-1],b=path[n],d=Math.hypot(b[0]-a[0],b[1]-a[1]);if(remaining<=d||n===path.length-1){const f=clampS(remaining/Math.max(.01,d),0,1);return {x:a[0]+(b[0]-a[0])*f,z:a[1]+(b[1]-a[1])*f,a:Math.atan2(b[0]-a[0],b[1]-a[1]),done:n===path.length-1&&f===1};}remaining-=d;}}
function raceDeadline(r){let len=0,p=[0,0];for(const q of r.mission.route){len+=Math.hypot(q[0]-p[0],q[1]-p[1]);p=q;}return len/2.65;}
function missionTick(dt){const r=run;if(r.failed)return;r.elapsed+=dt;r.t+=dt;r.shot=Math.max(0,r.shot-dt);const move=(held.has('up')?1:0)-(held.has('down')?1:0),turn=(held.has('right')?1:0)-(held.has('left')?1:0);r.angle+=turn*dt*(r.stage==='fight'?2.8:1.8);cross.style.display=r.stage==='fight'&&held.has('aim')?'block':'none';if(r.stage==='drive'){
 const route=r.mission.route;r.speed=clampS(r.speed+move*dt*9-r.speed*dt*.65,-5,18);const nx=clampS(r.p.x+Math.sin(r.angle)*r.speed*dt,-25,25),nz=clampS(r.p.z+Math.cos(r.angle)*r.speed*dt,-8,100);if(locationModel(r.site).obs.some(o=>Math.abs(nx-o.x)<o.w/2+.75&&Math.abs(nz-o.z)<o.d/2+.75)){r.speed*=-.18;}else{r.p.x=nx;r.p.z=nz;}let g=route[r.gate];if(g&&dist(r.p,point(...g))<3.8){r.gate++;if(r.id===2&&r.gate===2&&!r.fought){r.stage='fight';r.site='depot';r.p=point(0,-5);r.angle=0;r.speed=0;spawnFoes();return;}}if(r.gate===route.length){if(r.id===0&&r.elapsed>raceDeadline(r)){r.failed=true;retry.style.display='block';status.textContent='Rennen verloren';return;}advance();return;}let goal=route[r.gate],dir=normAngle(Math.atan2(goal[0]-r.p.x,goal[1]-r.p.z)-r.angle);status.textContent=r.mission.goal+' · '+r.gate+'/'+route.length+' · '+Math.round(Math.abs(r.speed)*3.6)+' km/h · '+(Math.abs(dir)<.2?'↑':dir>0?'→':'←')+' '+Math.round(dist(r.p,point(...goal)))+' m';if(r.id===0)status.textContent+=' · '+Math.max(0,Math.ceil(raceDeadline(r)-r.elapsed))+' s';if(r.id===0&&r.elapsed>raceDeadline(r)){r.failed=true;retry.style.display='block';return;}
 }else{
 const site=locationModel(r.site),limit=['steel','depot'].includes(r.site)?12:r.site==='club'?9:7;let nx=r.p.x+Math.sin(r.angle)*move*dt*4.3,nz=r.p.z+Math.cos(r.angle)*move*dt*4.3;if(Math.abs(nx)<limit&&Math.abs(nz)<limit+1&&!site.obs.some(o=>Math.abs(nx-o.x)<o.w/2+.25&&Math.abs(nz-o.z)<o.d/2+.25)){r.p.x=nx;r.p.z=nz;}
 if(held.has('fire')&&held.has('aim')&&!r.shot){r.shot=.24;let target=r.foes.filter(o=>o.hp>0&&dist(r.p,o)<18&&Math.abs(normAngle(Math.atan2(o.x-r.p.x,o.z-r.p.z)-r.angle))<.25).sort((a,b)=>dist(r.p,a)-dist(r.p,b))[0];if(target)target.hp--;try{soundEvent('shot');}catch(_){}}
 for(const o of r.foes){if(o.hp<=0)continue;const d=dist(o,r.p);o.a=Math.atan2(r.p.x-o.x,r.p.z-o.z);if(d>4){o.x+=Math.sin(o.a)*dt*.42;o.z+=Math.cos(o.a)*dt*.42;}if(d<9)r.hp-=dt*.85;}
 if(r.hp<=0){r.failed=true;retry.style.display='block';status.textContent='Mission fehlgeschlagen';return;}if(r.foes.every(o=>o.hp<=0)){if(r.mission.kind==='mixed'){r.fought=true;r.stage='drive';r.site=r.id===4?'city':r.mission.site;r.p=point(...(r.id===2?r.mission.route[1]:[0,0]));r.angle=0;r.speed=0;return;}advance();return;}status.textContent=r.mission.goal+' · Gesundheit '+Math.ceil(r.hp)+'% · Gegner '+r.foes.filter(o=>o.hp>0).length;
 }}
function update(dt){if(!run)return;if(run.type==='mission'){missionTick(dt);return;}run.t+=dt;run.lineTime+=dt;if(run.id===3&&run.line===3)band.style.display=run.lineTime>=4.5?'block':'none';if(run.lineTime>=run.duration){run.line++;if(run.line>=run.scene.lines.length)advance();else lineStart();}}
const mixS=(a,b,t)=>a+(b-a)*t, smoothS=t=>t*t*(3-2*t);
function cameraFor(r){if(r.type==='mission'){const p=r.p,d=r.stage==='drive'?7.5:4.3;return {e:[p.x-Math.sin(r.angle)*d,r.stage==='drive'?3.6:2.4,p.z-Math.cos(r.angle)*d],t:[p.x+Math.sin(r.angle)*2,1.25,p.z+Math.cos(r.angle)*2],fov:64,off:0};}const t=smoothS(clampS(r.lineTime/r.duration,0,1));let a,b,target;
 if(r.id===8){a=[-13,48,-15];b=[0,2.7,12];target=[0,1.3,18];}
 else if(r.id===0){if(r.line===0&&r.lineTime<3){a=[-11,4,-13];b=[-3,2.1,-5];target=[0,2,0];}else if(r.line===0){a=[-1,2.3,-5.5];b=[-3.5,1.7,1.2];target=[-4,1.35,2.6];}else{const side=r.line%2?1:-1;a=[-4+side*2.7,1.9,-.2];b=[-4+side*1.8,1.65,1.1];target=[r.scene.lines[r.line].speaker==='Moretti'?-3.3:-4.8,1.5,2.5];}}
 else if(r.id===1){if(r.lineTime>=8){a=[-5,4,-6];b=[5,2.2,-3];target=[0,1.3,10];}else{a=[-5,2.3,-4];b=[5,2.4,-3];target=[0,1.3,2];}}
 else if(r.id===5){a=r.line===2?[1,4,-3]:[-3,2.2,-4];b=r.line===2?[0,34,32]:[1,2.1,-.8];target=[3,1.2,1];}
 else if(r.id===6){a=[-5,2.5,-5];b=[1,1.9,1.8];target=[0,1.4,5.7];}
 else if(r.id===7){a=[-6,2.4,-4];b=[0,8,-12];target=[0,1.6,3];}
 else if(r.id===3&&r.line===3){if(r.lineTime<4.5){a=[3,6,-5];b=[0,5,-3];target=[0,1.2,-5];}else{a=[0,2.2,-2];b=[0,2.4,-5];target=[0,1.3,2.2];}}
 else{const side=r.line%2?1:-1;a=[side*3.4,2.4,-1.7];b=[side*2.7,1.8,.3];target=[0,1.25,r.id===4?3.6:2.1];}
 return {e:a.map((v,i)=>mixS(v,b[i],t)),t:target,fov:55,off:0};}
function sceneSite(r){if(r.type!=='cut')return r.site;if(r.id===0&&r.line===0&&r.lineTime<3)return 'pubfront';if(r.id===1&&r.lineTime>=8)return 'city';if(r.id===3&&r.line===3&&r.lineTime<4.5)return 'cafefront';return r.scene.site;}
function storyRender(){if(!run)return;const r=run,m=modelSet(),site=sceneSite(r),c=cameraFor(r);let w=Math.max(1,Math.floor(cv.clientWidth*.85)),h=Math.max(1,Math.floor(cv.clientHeight*.85));if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;bound=null;}const inside=['pub','cafe','office','club','steel','depot'].includes(site),sky=inside?[.20,.17,.16]:[.30,.35,.40];gl.viewport(0,0,w,h);gl.clearColor(...sky,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.uniformMatrix4fv(U.vp,false,mul(projection(w/h,c.fov,0),look(c.e,c.t)));gl.uniform3fv(U.eye,c.e);gl.uniform3fv(U.sky,sky);gl.uniform1f(U.fogFar,160);gl.uniform1f(U.light,inside?.80:.72);draw(locationModel(site).mesh);
 if(r.type==='cut'){if(site==='pubfront')return;if(site==='cafefront'){draw(m.car,-5,0,-7,Math.PI/2);const u=clampS(r.lineTime/4.5,0,1);draw(m.enemy,-5+u*5,0,-7+u*6,0);return;}if(r.id===8){draw(m.j,0,0,18,0);return;}if(r.id===1&&site==='city'){draw(m.car,0,0,5+Math.max(0,r.lineTime-8)*3,0);return;}if(r.id===0){draw(m.j,-4.8,0,2.5,0);draw(m.don,-3.3,0,2.5,0);}else if(r.id===5){draw(m.j,1.8,0,0,.7);}else if(r.id===6){draw(m.j,0,0,2,0);draw(m.drago,0,0,6.7,Math.PI,white,[1.25,1.25,1.25]);}else if(r.id===7){draw(m.j,0,0,3,Math.PI);}else{draw(m.j,0,0,.6,0);draw(m.don,0,0,3.6,Math.PI,white,unit,r.id===4?1.45:0);}}
 else if(r.stage==='drive'){const vehicle=r.mission.kind==='boat'?m.boat:r.id===2&&r.fought?m.truck:m.car;draw(vehicle,r.p.x,0,r.p.z,r.angle);let g=r.mission.route[r.gate];if(g)draw(m.ring,g[0],0,g[1]);for(let i=0;i<(r.mission.rivals||0);i++){const q=rivalAt(r,i);draw(r.mission.kind==='boat'?m.boat:m.car,q.x+(i?1.6:-1.6),0,q.z,q.a,i?[.42,.65,.8]:[.7,.72,.76]);}}
 else{if(r.site==='depot')draw(m.truck,0,0,11,Math.PI);draw(m.j,r.p.x,0,r.p.z,r.angle,white,unit,0,[r.t*12,0,0,held.has('up')?1:0]);for(const o of r.foes)draw(r.id===7&&o===r.foes[r.foes.length-1]?m.drago:m.enemy,o.x,0,o.z,o.a,white,unit,o.hp<=0?1.45:0);}
}
const oldRender=render;render=function(){if(run)storyRender();else oldRender();};
const oldTick=gamePolishFrame;gamePolishFrame=function(now,dt){if(run){update(dt);return;}oldTick(now,dt);syncMenu();};
syncMenu();
window.wc1989={getProgress:()=>({...saved}),missions:missions.map(m=>m.title)};
})();
