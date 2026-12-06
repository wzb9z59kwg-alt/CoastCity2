"""One shared lobby; Python 3.10+, standard library only."""
import base64, gzip, hashlib, json, math, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML=Path(__file__).with_name('index.html').read_bytes()
HTML_GZIP=gzip.compress(HTML,compresslevel=6,mtime=0)
HTML_ETAG='"'+hashlib.sha256(HTML).hexdigest()+'"'
HTML_GZIP_ETAG='"'+hashlib.sha256(HTML_GZIP).hexdigest()+'"'

# The peaceful edition is derived from the same world, without weapon gameplay.
def peaceful_html(source):
    changes = [
        (b'coast-city-save-v1', b'coast-city-peaceful-save-v1'),
        (b'function active(){return ', b'function active(){return !window.ccPeaceMenuOpen&&'),
        (b"function clearCar(c,x,z,a,impact=false){", b"function ccPeaceDepth(a,b){let axes=o=>{let h=o.a||0;return [[Math.cos(h),-Math.sin(h)],[Math.sin(h),Math.cos(h)]]},A=axes(a),B=axes(b),d=[b.x-a.x,b.z-a.z],depth=Infinity;for(let q of [...A,...B]){let n=a.w/2*Math.abs(dot(A[0],q))+a.d/2*Math.abs(dot(A[1],q))+b.w/2*Math.abs(dot(B[0],q))+b.d/2*Math.abs(dot(B[1],q))-Math.abs(dot(d,q));if(n<=0)return 0;depth=Math.min(depth,n);}return depth;} function ccPeaceBlocks(c,test,o){if(!overlaps(test,o))return false;if(c===car){let before=ccPeaceDepth(c,o);if(before>0&&ccPeaceDepth(test,o)<before-.00001)return false;}return true;} function clearCar(c,x,z,a,impact=false){"),
        (b"wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));if(!(x>-360&&x<172&&Math.abs(z)<360)", b"wall=blocks.find(o=>(o.h??1)>.18&&ccPeaceBlocks(c,test,o)),other=cars.find(o=>o!==c&&ccPeaceBlocks(c,test,o));if(!(x>-360&&(x<172||(x<257&&Math.abs(z-airfield.z)<98))&&Math.abs(z)<360)"),
        (b"if(!impact||Math.abs(c.v)<2.5)return false;", b"if(overlaps(c,p)&&ccPeaceDepth(test,p)<ccPeaceDepth(c,p))continue;if(!impact)return false;"),
        (b"if(hits.some(o=>o.fixed||(o.kind==='lamp'&&!o.moving&&Math.abs(c.v)<5)))return false;for(let o of hits){if(Math.abs(c.v)<.7)return false;knockProp(o,c,Math.abs(c.v));", b"hits=hits.filter(o=>!overlaps(c,propShape(o))||ccPeaceDepth(test,propShape(o))>=ccPeaceDepth(c,propShape(o))-.00001);if(hits.some(o=>o.fixed))return false;for(let o of hits){knockProp(o,c,Math.max(1.2,Math.abs(c.v)));"),
        (b".find(p=>boxHit(p.x,p.z,.4,{...car,x,z,a}))", b".find(p=>p.hp>0&&!p.dead&&boxHit(p.x,p.z,.4,{...car,x,z,a}))"),
        (b"if(!p.stun&&speed>3){npcHit(p,25,'vehicle');", b"if(false){npcHit(p,25,'vehicle');"),
        (b'weapon=1', b'weapon=0'),
        (b'weapon=i;closeWheel()', b'weapon=0;closeWheel()'),
        (b'weapon=(weapon+d+4)%4;openWheel()', b'weapon=0;closeWheel()'),
        (b'function shoot(){', b'function shoot(){ccPeaceTakePhoto();return;'),
        (b'function openWheel(){', b'function openWheel(){return;'),
        (b'function playerPunch(){', b'function playerPunch(){return false;'),
        (b'function playerShove(){', b'function playerShove(){return false;'),
        (b'function combatNPC(p,dt){', b'function combatNPC(p,dt){return false;'),
        (b'function pursuit(dt){', b'function pursuit(dt){wanted=0;guards=[];policeHeli=null;return;'),
        (b'function mpReceiveHit(d){', b'function mpReceiveHit(d){return;'),
        (b'weapon:d.weapon', b'weapon:0'),
        (b's.weapon=clamp(Number(d.weapon)||0,0,3)', b's.weapon=0'),
    ]
    for old,new in changes:
        source=source.replace(old,new)
    style=b'<style>#weapons,#wheel,#cross,#punchbtn,#pushbtn{display:none!important}#ccPeaceFinder[hidden],#ccPeaceShutter[hidden]{display:none!important}</style>'
    script=b"""<script>
    document.title='Coast City - Peaceful Edition';
    (function(){
      function peacefulFrame(){
        weapon=0;shot=0;input.fire=false;wanted=0;
        if(wheelOpen)closeWheel();
        if(typeof onlinePeers!=='undefined')for(const peer of onlinePeers.values())peer.weapon=0;
        requestAnimationFrame(peacefulFrame);
      }
      requestAnimationFrame(peacefulFrame);
    })();
    </script>"""
    tour=b"""
const ccPeaceTour={points:[],index:0,region:-1,vehicle:null,done:0};
const ccPeaceTourButton=document.createElement('button');
ccPeaceTourButton.id='ccPeaceTourButton';
ccPeaceTourButton.textContent='ROADTRIP';
ccPeaceTourButton.style.cssText='position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:615;pointer-events:auto;background:#173b39;color:#fff;border:1px solid #78d6b7;border-radius:12px;padding:8px 13px;font:700 12px system-ui;max-width:48vw';
ccPeaceTourButton.hidden=true;
document.body.append(ccPeaceTourButton);
ccPeaceTourButton.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceTourButton.onclick=()=>{
 if(!active()||!car||race||roomAt||ccPeaceJob.kind)return;
 if(ccPeaceTour.points.length){extraGPS(ccPeaceTour.points[ccPeaceTour.index]);notice('ROADTRIP: Folge dem GPS');return;}
 const pts=expPoints(actor(),4,35);
 if(!pts){notice('Hier keine Tour verfuegbar.');return;}
 Object.assign(ccPeaceTour,{points:pts.map(p=>p.road),index:0,region:regionIndex,vehicle:car});
 extraGPS(ccPeaceTour.points[0]);notice('ROADTRIP gestartet: 4 Stationen, $600 Belohnung');
};
function ccPeaceTourTick(){
 const t=ccPeaceTour,show=scene==='play'&&!!car&&!race&&!mapOpen&&!phoneOpen&&!roomAt&&!vehicleEntry&&active();
 ccPeaceTourButton.hidden=!show;
 if(!t.points.length){ccPeaceTourButton.textContent='ROADTRIP';return;}
 if(t.region!==regionIndex){t.points=[];way=null;return;}
 const target=t.points[t.index],distance=Math.round(D(actor(),target));
 ccPeaceTourButton.textContent='TOUR '+(t.index+1)+'/4 | '+distance+' m';
 if(!show||D(car,target)>9||Math.abs(car.v)>3)return;
 t.index++;cash+=150;
 if(t.index===t.points.length){t.done++;t.points=[];way=null;ccPeaceAward(100,'tours');notice('ROADTRIP beendet! $600 verdient');return;}
 extraGPS(t.points[t.index]);notice('Station '+t.index+'/4 erreicht | +$150');
}

let ccPeacePhotoMode=false,ccPeacePhotoAt=-10000,ccPeacePhotoCount=0;
const ccPeaceSubjects=new Set();
const ccPeaceFinder=document.createElement('div'),ccPeaceShutter=document.createElement('button');
ccPeaceFinder.id='ccPeaceFinder';ccPeaceShutter.id='ccPeaceShutter';
ccPeaceFinder.hidden=ccPeaceShutter.hidden=true;
ccPeaceFinder.style.cssText='position:fixed;inset:23% 26%;z-index:610;border:2px solid #ffffffb0;border-radius:12px;pointer-events:none;color:white;text-shadow:0 1px 5px black;text-align:center;display:flex;align-items:flex-end;justify-content:center;padding:8px;font:700 13px system-ui';
ccPeaceShutter.style.cssText='position:fixed;z-index:616;right:calc(var(--right,18px) + var(--u,60px) + 10px);bottom:calc(var(--bottom,18px) + var(--u,60px) + 10px);width:clamp(54px,11dvh,72px);height:clamp(54px,11dvh,72px);border:3px solid white;border-radius:50%;background:#167f70;color:white;font:700 11px system-ui;touch-action:none';
ccPeaceShutter.textContent='FOTO';
document.body.append(ccPeaceFinder,ccPeaceShutter);
const ccPeacePhotoButton=$('aim');
ccPeacePhotoButton.addEventListener('click',e=>{
 e.preventDefault();e.stopImmediatePropagation();
 if(!active()||car)return;
 ccPeacePhotoMode=!ccPeacePhotoMode;aim=ccPeacePhotoMode;input.fire=false;
 if(ccPeacePhotoMode)notice('FOTOMODUS: Motiv anvisieren und FOTO antippen');
},true);
ccPeaceShutter.addEventListener('pointerdown',e=>e.stopPropagation());
ccPeaceShutter.onclick=e=>{e.stopPropagation();ccPeaceTakePhoto();};
function ccPeaceSubject(){
 if(roomAt)return {name:roomAt.name||'Innenraum',key:regionIndex+':room:'+roomAt.type+':'+roomAt.x+':'+roomAt.z};
 const cam=camera(),f=norm(sub(cam.t,cam.e)),items=[];
 for(const o of shops)items.push({o,y:Math.max(1,(o.h||2)*.5),name:o.name||'Stadtmotiv',key:'place:'+o.x+':'+o.z});
 for(const o of cars)if(o!==car)items.push({o,y:1,name:'Auto',key:'car:'+Math.round(o.x/35)+':'+Math.round(o.z/35)+':'+o.kind});
 for(const o of (regionWorld.animals||[]))items.push({o,y:.65,name:o.name||'Tier',key:'animal:'+o.type+':'+Math.round(o.x/45)+':'+Math.round(o.z/45)});
 let best=null,score=0;
 for(const i of items){
   const v=sub([i.o.x,i.y,i.o.z],cam.e),d=Math.hypot(...v);if(d<2||d>65)continue;
   const alignment=dot(f,v)/d;if(alignment<.96)continue;
   if(blocks.some(b=>b!==i.o&&b.h>1&&[.25,.5,.75].some(k=>cam.e[1]+v[1]*k<b.h&&boxHit(cam.e[0]+v[0]*k,cam.e[2]+v[2]*k,.05,b))))continue;
   const value=alignment-.001*d;if(value>score){score=value;best=i;}
 }
 return best?{name:best.name,key:regionIndex+':'+best.key}:null;
}
function ccPeaceTakePhoto(){
 if(!ccPeacePhotoMode||!active()||car||performance.now()-ccPeacePhotoAt<850)return;
 ccPeacePhotoAt=performance.now();
 const subject=ccPeaceSubject(),name=subject?.name||'Freies Stadtfoto';
 if(!lifeCapture(name+' #'+(ccPeacePhotoCount+1))){notice('Foto konnte nicht gespeichert werden');return;}
 ccPeacePhotoCount++;
 ccPeaceFinder.animate([{background:'rgba(255,255,255,.9)'},{background:'transparent'}],{duration:240});
 if(subject&&!ccPeaceSubjects.has(subject.key)){
   ccPeaceSubjects.add(subject.key);cash+=75;ccPeaceAward(35,'photos');
   let bonus=ccPeaceSubjects.size%5===0?250:0;cash+=bonus;
   notice('NEUES MOTIV: '+name+' | +$75'+(bonus?' + $250 Fotobonus':''));
 }else notice('Foto gespeichert - Handy / Galerie');
}
let ccPeaceLastScan=0;
function ccPeacePhotoTick(){
 const show=active()&&!car&&!vehicleEntry;
 if(!show)ccPeacePhotoMode=false;
 aim=show&&ccPeacePhotoMode;
 ccPeacePhotoButton.textContent=ccPeacePhotoMode?'KAMERA AUS':'KAMERA';
 ccPeacePhotoButton.setAttribute('aria-pressed',String(ccPeacePhotoMode));
 ccPeaceFinder.hidden=ccPeaceShutter.hidden=!show||!ccPeacePhotoMode;
 if(show&&ccPeacePhotoMode&&performance.now()-ccPeaceLastScan>180){
   ccPeaceLastScan=performance.now();const s=ccPeaceSubject();ccPeaceFinder.textContent=s?(ccPeaceSubjects.has(s.key)?s.name+' | fotografiert':s.name+' | neues Motiv +$75'):'Motiv suchen | '+ccPeaceSubjects.size+' entdeckt';
   ccPeaceFinder.style.borderColor=s?'#70efad':'#ffffffb0';
 }
}


window.ccPeaceMenuOpen=false;
const ccPeaceProfile={xp:0,photos:0,tours:0,deliveries:0,walks:0,places:[],chapter:0,festival:false};
try{const saved=JSON.parse(localStorage.getItem('cc-peaceful-career-v2')||'null');if(saved){for(const k of ['xp','photos','tours','deliveries','walks'])ccPeaceProfile[k]=Math.max(0,Number(saved[k])||0);ccPeaceProfile.chapter=Math.max(0,Math.min(6,Math.floor(Number(saved.chapter)||0)));ccPeaceProfile.festival=saved.festival===true;ccPeaceProfile.places=Array.isArray(saved.places)?saved.places.filter(v=>typeof v==='string').slice(0,100):[];for(const k of (Array.isArray(saved.subjects)?saved.subjects:[]).slice(0,500))if(typeof k==='string')ccPeaceSubjects.add(k);}}catch(e){}
function ccPeaceSave(){try{localStorage.setItem('cc-peaceful-career-v2',JSON.stringify({...ccPeaceProfile,subjects:[...ccPeaceSubjects].slice(-500)}));}catch(e){}}
function ccPeaceLevel(){return 1+Math.floor(ccPeaceProfile.xp/200);}
function ccPeaceAward(xp,kind){const old=ccPeaceLevel();ccPeaceProfile.xp+=xp;if(kind)ccPeaceProfile[kind]=(ccPeaceProfile[kind]||0)+1;ccPeaceSave();if(ccPeaceLevel()>old)notice('NEUES LEVEL: '+ccPeaceLevel());}
const ccPeaceJob={kind:'',points:[],index:0,region:-1,paid:0};
const ccPeaceHub=document.createElement('button'),ccPeacePanel=document.createElement('section'),ccPeaceTask=document.createElement('div');
ccPeaceHub.id='ccPeaceHub';ccPeacePanel.id='ccPeacePanel';ccPeaceTask.id='ccPeaceTask';
ccPeaceHub.hidden=ccPeacePanel.hidden=ccPeaceTask.hidden=true;
const ccPeaceCSS=document.createElement('style');ccPeaceCSS.textContent='#ccPeaceHub[hidden],#ccPeacePanel[hidden],#ccPeaceTask[hidden],#ccPeaceTourButton[hidden]{display:none!important}#ccPeaceHub{position:fixed;z-index:616;left:50%;bottom:max(10px,env(safe-area-inset-bottom));transform:translateX(-50%);border:1px solid #70d5b6;border-radius:12px;padding:8px 13px;background:#102e35ed;color:#effffb;font:700 12px system-ui;touch-action:manipulation}#ccPeaceTask{position:fixed;z-index:600;top:44px;left:50%;transform:translateX(-50%);max-width:48vw;text-align:center;padding:6px 10px;background:#102e35d9;color:white;border-radius:8px;font:600 11px system-ui;pointer-events:none}#ccPeacePanel{position:fixed;z-index:1500;inset:5% max(8%,12px);max-width:620px;margin:auto;background:#10232df5;color:#f0fff9;border:1px solid #507a78;border-radius:18px;padding:16px;overflow:auto;touch-action:pan-y;overscroll-behavior:contain;font:14px system-ui;box-sizing:border-box}#ccPeacePanel h2{margin:0 0 8px}#ccPeacePanel p{color:#c1d9d4;line-height:1.4;margin:8px 0}#ccPeacePanel button{display:block;width:100%;margin:7px 0;padding:12px;text-align:left;border-radius:9px;border:1px solid #426964;background:#1a3b43;color:white;font:600 14px system-ui}#ccPeacePanel button:disabled{opacity:.42}#ccPeacePanel progress{width:100%;height:12px;accent-color:#68dbac}';
document.head.append(ccPeaceCSS);document.body.append(ccPeaceHub,ccPeacePanel,ccPeaceTask);
for(const el of [ccPeaceHub,ccPeacePanel]){el.addEventListener('pointerdown',e=>e.stopPropagation());el.addEventListener('wheel',e=>e.stopPropagation(),{passive:true});}
function ccPeaceClose(){window.ccPeaceMenuOpen=false;ccPeacePanel.hidden=true;resetInput();}
function ccPeaceOpen(){if(!active())return;resetInput();unlock();ccPeacePhotoMode=false;aim=false;window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeaceBuildHub();}
ccPeaceHub.onclick=ccPeaceOpen;
window.addEventListener('keydown',e=>{if(window.ccPeaceMenuOpen&&e.key==='Escape'){e.stopImmediatePropagation();ccPeaceClose();}},true);
function ccPeaceStartJob(kind){
 if(ccPeaceJob.kind||ccPeaceTour.points.length||roomAt||race||scene!=='play')return;
 if(kind==='delivery'&&!car)return;
 if(kind==='walk'&&car)return;
 const pts=expPoints(actor(),kind==='delivery'?3:4,kind==='delivery'?35:18);
 if(!pts){ccPeaceClose();notice('Keine passenden Ziele in der Umgebung');return;}
 Object.assign(ccPeaceJob,{kind,points:pts.map(p=>kind==='delivery'?p.road:p),index:0,region:regionIndex,paid:0});
 extraGPS(ccPeaceJob.points[0]);ccPeaceClose();notice(kind==='delivery'?'Kurierdienst gestartet':'Entdeckungstour gestartet');
}
function ccPeaceRescue(){
 if(!car||roomAt||race)return false;
 const c=car,old={x:c.x,z:c.z,a:c.a};
 for(const radius of [1.5,2.5,4,6,9,12]){
  for(const off of [Math.PI,0,Math.PI/2,-Math.PI/2,.7,-.7,2.4,-2.4]){
   const x=old.x+Math.sin(old.a+off)*radius,z=old.z+Math.cos(old.a+off)*radius;
   const test={x,z,a:old.a,w:c.w,d:c.d};
   if(x<=-360||x>=172||Math.abs(z)>=360||blocks.some(o=>(o.h??1)>.18&&overlaps(test,o))||cars.some(o=>o!==c&&overlaps(test,o))||propHits(test).length||ccSignals().placed.some(o=>o.brokenAt===null&&overlaps(test,o)))continue;
   c.x=x;c.z=z;c.v=0;c.steer=0;c.cc77Heading=c.a;resetInput();return true;
  }
 }
 return false;
}

function ccPeaceGallery(){
 ccPeacePanel.replaceChildren();
 const back=document.createElement('button');back.textContent='ZURUECK ZU COAST LIFE';back.onclick=ccPeaceBuildHub;ccPeacePanel.append(back);
 const h=document.createElement('h2');h.textContent='DEINE FOTOS';ccPeacePanel.append(h);
 if(!lifeState.photos.length){const p=document.createElement('p');p.textContent='Noch keine Fotos. Benutze die Kamera beim Herumlaufen.';ccPeacePanel.append(p);return;}
 const grid=document.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px';
 for(const item of [...lifeState.photos].reverse()){const card=document.createElement('div'),image=document.createElement('img'),label=document.createElement('p');image.src=item.src;image.alt=item.name;image.style.cssText='display:block;width:100%;border-radius:8px';label.textContent=item.name;card.append(image,label);grid.append(card);}
 ccPeacePanel.append(grid);
}

function ccPeaceBuildHub(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 add('h2','COAST LIFE | LEVEL '+ccPeaceLevel());
 add('p','Dein Stadtleben. Keine Waffen, keine Kampfpunkte.');
 const progress=add('progress','');progress.max=200;progress.value=ccPeaceProfile.xp%200;
 add('p',ccPeaceProfile.xp+' XP | '+ccPeaceProfile.places.length+' Orte entdeckt | '+ccPeaceProfile.photos+' Fotomotive');
 button('ZURUECK ZUM SPIEL',ccPeaceClose);
 button('HAUPTSTORY | '+(ccPeaceProfile.festival?'ABGESCHLOSSEN':(ccPeaceProfile.chapter+1)+'/6'),ccPeaceStoryPage);
 button('KURIERDIENST | 3 Stopps | $450 + XP',()=>ccPeaceStartJob('delivery'),!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('STADTWANDERUNG | 4 Ziele | $320 + XP',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||!!race);
 button('ROADTRIP | 4 Stationen | $600',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!race);
 if(ccPeaceJob.kind||ccPeaceTour.points.length)button('GPS-AUFTRAG ABBRECHEN',()=>{ccPeaceJob.kind='';ccPeaceJob.points=[];ccPeaceTour.points=[];way=null;ccPeaceClose();notice('Auftrag beendet');});
 button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);
 button('PANNENHILFE | Auto aus Hindernis befreien',()=>{ccPeaceClose();notice(ccPeaceRescue()?'Fahrzeug befreit':'Kein freier Platz in der Naehe');},!car||!!race);
 add('p','PASS: '+ccPeaceProfile.deliveries+' Lieferungen | '+ccPeaceProfile.walks+' Wanderungen | '+ccPeaceProfile.tours+' Roadtrips');
 const missing=['residential','downtown','industrial','coast','forest','desert'].filter(k=>!ccPeaceProfile.places.includes(regionIndex+':'+k));
 add('p',missing.length?'Noch zu entdecken: '+missing.map(k=>realDistrictLabel(k)||k).join(', '):'Alle sechs Stadtviertel dieser Region entdeckt!');
}
let ccPeaceDiscoverAt=0;
function ccPeaceLifeTick(now){
 const show=active()&&!race&&!vehicleEntry;
 ccPeaceHub.hidden=!show;ccPeaceHub.textContent='COAST LIFE | LV '+ccPeaceLevel();
 ccPeaceTask.hidden=true;
 if(window.ccPeaceMenuOpen)return;
 if(!show)return;
 if(!roomAt&&now-ccPeaceDiscoverAt>1500){
  ccPeaceDiscoverAt=now;const a=actor(),d=realDistrict(a.x,a.z),key=regionIndex+':'+d;
  if(d&&!ccPeaceProfile.places.includes(key)){ccPeaceProfile.places.push(key);ccPeaceAward(40);notice('NEUER ORT: '+realDistrictLabel(d)+' | +40 XP');}
 }
 const j=ccPeaceJob;if(!j.kind)return;
 if(j.region!==regionIndex){j.kind='';j.points=[];way=null;return;}
 const goal=j.points[j.index],distance=D(actor(),goal);
 ccPeaceTask.hidden=false;ccPeaceTask.textContent=(j.kind==='delivery'?'KURIER':'WANDERUNG')+' '+(j.index+1)+'/'+j.points.length+' | '+Math.round(distance)+' m';
 if(roomAt||j.kind==='delivery'&&(!car||Math.abs(car.v)>3)||j.kind==='walk'&&car||distance>(j.kind==='delivery'?9:5))return;
 const reward=j.kind==='delivery'?150:80;cash+=reward;j.index++;j.paid+=reward;
 if(j.index>=j.points.length){const kind=j.kind;ccPeaceAward(kind==='delivery'?120:90,kind==='delivery'?'deliveries':'walks');j.kind='';j.points=[];way=null;notice('AUFTRAG FERTIG | 
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();ccPeaceLifeTick(now);ccPeaceStoryTick(now);};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class Handler(BaseHTTPRequestHandler):
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu acht Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'7.8.3','htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+j.paid+' verdient');return;}
 extraGPS(j.points[j.index]);notice('Station erreicht | +
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class Handler(BaseHTTPRequestHandler):
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu acht Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'7.8.3','htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+reward);
}


const ccPeaceChapters=[
 {name:'Ankunft an der Kueste',story:'Mia braucht Hilfe: Das grosse Stadtfest am Luna Pier soll wieder stattfinden. Melde dich zuerst im Hafenbuero, um das Projekt zu starten.',goal:'Zum Harbor Office gehen',visit:'harbor',reward:250},
 {name:'Die Vorbereitungen',story:'Die Stadt braucht Material fuer das Fest. Liefere die Pakete aus und baue dir einen Ruf als zuverlaessiger Kurier auf.',goal:'2 Kurierauftraege abschliessen',stat:'deliveries',need:2,job:'delivery',reward:400},
 {name:'Eine Stadt im Rampenlicht',story:'Mia moechte Bilder fuer die Einladung zum Fest. Fotografiere verschiedene Motive in der Stadt.',goal:'5 verschiedene Fotomotive entdecken',stat:'photos',need:5,reward:500},
 {name:'Die Menschen der Stadt',story:'Das Fest soll alle Viertel zusammenbringen. Erkunde die Stadt und lerne ihre Umgebung kennen.',goal:'4 Stadtviertel in Coast City entdecken',stat:'districts',need:4,job:'walk',reward:600},
 {name:'Die letzte Probefahrt',story:'Die Vorbereitungen laufen. Pruefe die Feststrecke und erledige einen Roadtrip sowie eine Stadtwanderung.',goal:'1 Roadtrip und 1 Stadtwanderung abschliessen',stat:'routes',need:2,reward:750},
 {name:'Das grosse Stadtfest',story:'Alle Vorbereitungen sind geschafft. Kehre zum Luna Pier Park zurueck und eroeffne das Stadtfest.',goal:'Zu Fuss zum Luna Pier Park gehen',visit:'park',reward:5000}
];
const ccPeaceStoryBar=document.createElement('div');ccPeaceStoryBar.id='ccPeaceStoryBar';ccPeaceStoryBar.hidden=true;
ccPeaceStoryBar.style.cssText='position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:598;background:#102e35e8;border:1px solid #477f74;border-radius:10px;padding:6px 12px;color:#effffb;font:600 11px system-ui;text-align:center;max-width:48vw;pointer-events:none';
document.body.append(ccPeaceStoryBar);
function ccPeaceStoryProgress(c){if(c.stat==='districts')return ccPeaceProfile.places.filter(k=>k.startsWith('0:')).length;if(c.stat==='routes')return Number(ccPeaceProfile.tours>0)+Number(ccPeaceProfile.walks>0);return ccPeaceProfile[c.stat]||0;}
function ccPeaceStoryLocation(c){return regionIndex===0?shops.find(o=>o.type===c.visit)?.door:null;}
function ccPeaceStoryPage(){
 ccPeacePanel.replaceChildren();
 const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;ccPeacePanel.append(e);return e;};
 const button=(t,fn,disabled=false)=>{const b=add('button',t);b.disabled=disabled;b.onclick=fn;};
 button('ZURUECK ZU COAST LIFE',ccPeaceBuildHub);
 add('h2','COAST CITY | DAS STADTFEST');
 const prog=add('progress','');prog.max=6;prog.value=ccPeaceProfile.chapter;
 add('p',ccPeaceProfile.chapter+' von 6 Kapiteln abgeschlossen');
 if(ccPeaceProfile.festival){
  add('h2','STORY ABGESCHLOSSEN');
  add('p','Du hast das Stadtfest ermoeglicht und bist Ehrenbuerger von Coast City. Dein Abenteuer geht im freien Spiel weiter.');
  button('FREI WEITERSPIELEN',ccPeaceClose);return;
 }
 const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 add('h3','KAPITEL '+(ccPeaceProfile.chapter+1)+' | '+c.name);
 add('p',c.story);add('p','ZIEL: '+c.goal+(c.stat?' | '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:''));
 add('p','Belohnung: 
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class Handler(BaseHTTPRequestHandler):
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu acht Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'7.8.3','htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+c.reward);
 if(c.visit){
  const pos=ccPeaceStoryLocation(c);
  button(pos?'GPS ZUM ZIEL':'ZUERST NACH COAST CITY ZURUECKKEHREN',()=>{if(pos){extraGPS(pos);ccPeaceClose();}},!pos||!!ccPeaceJob.kind||!!ccPeaceTour.points.length);
 }
 if(c.job)button(c.job==='delivery'?'KURIER STARTEN (IM AUTO)':'STADTWANDERUNG STARTEN (ZU FUSS)',()=>ccPeaceStartJob(c.job),!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt||(c.job==='delivery'?!car:!!car));
 if(c.stat==='photos')button('KAMERA BENUTZEN',()=>{ccPeaceClose();notice('Tippe auf KAMERA und fotografiere neue Motive');});
 if(c.stat==='routes'){
  button('ROADTRIP STARTEN (IM AUTO)',()=>{ccPeaceClose();ccPeaceTourButton.click();},!car||!!ccPeaceJob.kind||!!roomAt);
  button('STADTWANDERUNG STARTEN',()=>ccPeaceStartJob('walk'),!!car||!!ccPeaceJob.kind||!!ccPeaceTour.points.length||!!roomAt);
 }
 add('h3','DEIN WEG ZUM FEST');
 for(let i=0;i<ccPeaceChapters.length;i++)add('p',(i<ccPeaceProfile.chapter?'[FERTIG] ':i===ccPeaceProfile.chapter?'[AKTIV] ':'[GESPERRT] ')+(i+1)+'. '+ccPeaceChapters[i].name);
 button('WEITERSPIELEN',ccPeaceClose);
}
function ccPeaceStoryFinish(c){
 if(ccPeaceProfile.festival)return;
 ccPeaceProfile.chapter++;cash+=c.reward;
 if(ccPeaceProfile.chapter>=6){ccPeaceProfile.festival=true;ccPeaceProfile.chapter=6;}
 ccPeaceAward(ccPeaceProfile.festival?500:100);
 ccPeaceSave();
 notice(ccPeaceProfile.festival?'STORY ABGESCHLOSSEN | EHRENBUERGER | +$5000':'KAPITEL ABGESCHLOSSEN | +
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class Handler(BaseHTTPRequestHandler):
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu acht Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'7.8.3','htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
+c.reward);
 if(ccPeaceProfile.festival){
  releaseSave();
  resetInput();unlock();window.ccPeaceMenuOpen=true;ccPeacePanel.hidden=false;ccPeacePanel.replaceChildren();
  const h=document.createElement('h2');h.textContent='STADTFEST EROEFFNET!';
  const t=document.createElement('p');t.textContent='Du hast Coast City zusammengebracht. Das Fest am Luna Pier ist bereit. Alle sechs Kapitel geschafft: $5.000, 500 XP und der Titel Ehrenbuerger. Danke, dass du diese Stadt zu einem besseren Ort gemacht hast.';
  const b=document.createElement('button');b.textContent='FREI WEITERSPIELEN';b.onclick=ccPeaceClose;ccPeacePanel.append(h,t,b);
 }
}
let ccPeaceStoryAt=0;
function ccPeaceStoryTick(now){
 const show=active()&&!race&&!ccPeacePhotoMode&&!ccPeaceJob.kind&&!ccPeaceTour.points.length;
 ccPeaceStoryBar.hidden=!show||ccPeaceProfile.festival;
 if(!show||ccPeaceProfile.festival||now-ccPeaceStoryAt<600)return;
 ccPeaceStoryAt=now;const c=ccPeaceChapters[ccPeaceProfile.chapter];if(!c)return;
 const pos=c.visit?ccPeaceStoryLocation(c):null;
 ccPeaceStoryBar.textContent='STORY '+(ccPeaceProfile.chapter+1)+'/6 | '+c.goal+(c.stat?' '+Math.min(c.need,ccPeaceStoryProgress(c))+'/'+c.need:pos?' | '+Math.round(D(actor(),pos))+' m':'');
 if(c.visit){
  if(pos&&!roomAt&&!way)extraGPS(pos);
  if(pos&&!roomAt&&!car&&D(player,pos)<7){way=null;ccPeaceStoryFinish(c);}
 }else if(ccPeaceStoryProgress(c)>=c.need)ccPeaceStoryFinish(c);
}
const ccPeaceOriginalStart=$('start').onclick;
$('start').onclick=function(){
 if(scene==='pause')return ccPeaceOriginalStart.call(this);
 init(true);notice('HAUPTSTORY: Hilf Mia, das Stadtfest am Luna Pier zu ermoeglichen');
 if(active()){ccPeaceOpen();ccPeaceStoryPage();}
};
if(scene==='menu')$('start').textContent='HAUPTSTORY STARTEN';

const ccPeaceBaseFrame=gamePolishFrame;
gamePolishFrame=function(now,dt){ccPeaceBaseFrame(now,dt);ccPeaceTourTick();ccPeacePhotoTick();};
"""
    source=source.replace(b'requestAnimationFrame(frame);\n</script>',tour+b'\nrequestAnimationFrame(frame);\n</script>',1)
    return source.replace(b'</body>',style+script+b'</body>',1)

PEACEFUL_HTML=peaceful_html(HTML)
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class Handler(BaseHTTPRequestHandler):
    def game_html(self, peaceful=False):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=((PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)) if peaceful else ((HTML_GZIP,HTML_GZIP_ETAG) if zipped else (HTML,HTML_ETAG))
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu acht Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu acht Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html()
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'7.8.3','htmlBytes':len(HTML),'gzipBytes':len(HTML_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
