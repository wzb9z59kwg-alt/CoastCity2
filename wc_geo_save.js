/* Local single-player New City checkpoints, independent of Classic and account funds. */
const WCGeoSave=(()=>{
 const version=1,world='newcity',roles=[0,1,3],limit=1e12;
 const key=mode=>'wc-geo-save-v1:'+world+':'+mode;
 const validMode=m=>m==='main'||m==='peaceful';
 const finite=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max;
 function position(p){
  if(!p||!finite(p.x,-100000,100000)||!finite(p.z,-100000,100000)||!finite(p.a,-Math.PI,Math.PI))return null;
  return {x:p.x,z:p.z,a:p.a};
 }
 function lead(mode,d){
  if(!validMode(mode)||!d||d.version!==1||!roles.includes(d.active)||!d.wallets||typeof d.wallets!=='object'||Array.isArray(d.wallets))return null;
  const wallets={};
  for(const id of Object.keys(d.wallets)){
   if(!roles.map(String).includes(id))return null;
   const v=d.wallets[id];
   if(!v||!Number.isInteger(v.cash)||!finite(v.cash,-limit,limit)||!Number.isInteger(v.bank)||!finite(v.bank,0,limit)||!Number.isInteger(v.weapon)||!finite(v.weapon,0,5))return null;
   wallets[id]={cash:v.cash,bank:v.bank,weapon:mode==='peaceful'?0:v.weapon};
  }
  if(!wallets[d.active])return null;
  return {version:1,active:d.active,wallets};
 }
 function parse(mode,raw){
  try{
   const d=JSON.parse(raw);
   if(!validMode(mode)||!d||d.version!==version||d.world!==world||d.mode!==mode||!Number.isSafeInteger(d.stamp)||d.stamp<=0)return null;
   const p=position(d.position),l=lead(mode,d.lead);
   return p&&l?{version,world,mode,stamp:d.stamp,position:p,lead:l}:null;
  }catch(_){return null}
 }
 function pack(mode,p,l,stamp=Date.now()){
  const a=Number.isFinite(p?.a)?Math.atan2(Math.sin(p.a),Math.cos(p.a)):NaN;
  const q=position({x:p?.x,z:p?.z,a}),wallet=lead(mode,l);
  return q&&wallet&&Number.isSafeInteger(stamp)&&stamp>0?{version,world,mode,stamp,position:q,lead:wallet}:null;
 }
 function payload(d){return d?JSON.stringify([d.position,d.lead]):''}
 // Nine samples give the player a conservative clearance at tile seams.
 function samples(p){const a=[];for(const dx of [-.35,0,.35])for(const dz of [-.35,0,.35])a.push([p.x+dx,p.z+dz]);return a}
 function locationStatus(p,{within,loaded,clear,dry}){
  if(!p)return 'blocked';
  const points=samples(p);
  if(!points.every(([x,z])=>within(x,z)))return 'blocked';
  if(!points.every(([x,z])=>loaded(x,z)))return 'loading';
  return points.every(([x,z])=>clear(x,z)&&dry(x,z))?'safe':'blocked';
 }
 return {key,parse,pack,payload,samples,locationStatus};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCGeoSave;

function wcInstallGeoSave(mode){
 const key=WCGeoSave.key(mode),names={0:'Niko',1:'Claude',3:'Michael'};
 let raw=null,record=null,storageOK=true,busy=false,enabled=false,confirmNew=false,fallback=false,warned=false,lastPayload='';
 const button=document.createElement('button');button.type='button';button.style.gridColumn='span 2';button.hidden=true;button.disabled=true;
 actions.insertBefore(button,soloButton);
 const read=()=>{try{raw=localStorage.getItem(key);record=WCGeoSave.parse(mode,raw);storageOK=true;}catch(_){storageOK=false;raw=null;record=null;}};
 const refresh=()=>{
  button.hidden=!record;button.disabled=busy||!readyGeo;
  button.textContent=fallback?'AM STARTPUNKT FORTSETZEN':record?'SPIELSTAND LADEN · '+names[record.lead.active]+' · $'+record.lead.wallets[record.lead.active].cash.toLocaleString('de-DE'):'SPIELSTAND LADEN';
  soloButton.disabled=busy||!readyGeo;
 };
 const validators={within,loaded:(x,z)=>!!need(x,z),clear:geoClear,dry:(x,z)=>!wetAt(x,z)};
 const safe=p=>WCGeoSave.locationStatus(p,validators)==='safe';
 function checkpoint(){
  // No online state, interiors, vehicles, flying or unfinished actions enter this checkpoint.
  if(!enabled||busy||!activated||scene!=='play'||net||roomAt||car||geoRide||geoFlight||flightHeight>.04||vehicleEntry||race||outdoor||flight||cut||pending||lifeJob||!player||player.dead||hp<=0||!safe(player))return false;
  const d=WCGeoSave.pack(mode,player,window.wcLeadSnapshot?.());
  if(!d)return false;
  const content=WCGeoSave.payload(d);
  if(content===lastPayload)return true;
  try{
   // Do not let an older tab overwrite a different local exploration session.
   if(localStorage.getItem(key)!==raw){enabled=false;stat('Spielstand in einem anderen Fenster geändert. Speichern angehalten.');notice('Spielstand in anderem Fenster geändert');return false;}
   const next=JSON.stringify(d);localStorage.setItem(key,next);raw=next;record=d;lastPayload=content;storageOK=true;warned=false;refresh();return true;
  }catch(_){storageOK=false;if(!warned){warned=true;notice('Spielstand konnte nicht gespeichert werden.');}return false;}
 }
 async function waitTile(p,footprint){
  const points=footprint?WCGeoSave.samples(p):[[p.x,p.z]],deadline=performance.now()+18000;
  while(performance.now()<deadline){
   if(!points.every(([x,z])=>within(x,z)))return 'blocked';
   if(points.every(([x,z])=>!!need(x,z)))return 'ready';
   for(const [x,z] of points){if(need(x,z))continue;const [tx,ty]=tileXY(x,z,14);enqueue(tx,ty,14);}
   pump();await new Promise(ok=>setTimeout(ok,150));
  }
  return 'timeout';
 }
 async function start(saved,atSpawn){
  if(busy||!readyGeo||activated)return;
  busy=true;refresh();stat(saved?'Spielstand wird geprüft …':'Startbereich wird geladen …');
  try{
   const p=atSpawn||!saved?{x:spawn[0],z:spawn[1]}:saved.position;
   const state=await waitTile(p,!!saved&&!atSpawn);
   if(state==='timeout'){stat('Spielbereich noch nicht geladen. Bitte erneut versuchen.');return;}
   if(state==='blocked'||(saved&&!atSpawn&&!safe(p))){
    if(saved&&!atSpawn){fallback=true;stat('Gespeicherter Ort nicht mehr begehbar. Fortsetzen am sicheren Startpunkt möglich.');}
    else stat('Kein geladener sicherer Startpunkt. Bitte erneut versuchen.');
    return;
   }
   leave();
   if(!geoStart(saved,atSpawn)){stat('Sicherer Start oder Figur noch nicht verfügbar. Bitte erneut versuchen.');return;}
   enabled=true;lastPayload='';confirmNew=false;fallback=false;warned=false;
   if(saved&&atSpawn)notice('Spielstand geladen · sicherer Startpunkt');
   else if(saved)notice('Spielstand der neuen Stadt geladen');
   if(!storageOK)notice('Lokaler Speicher nicht verfügbar.');
  }finally{busy=false;refresh();}
  checkpoint();
 }
 button.onclick=()=>{
  if(busy||!readyGeo)return;
  const before=raw;read();
  if(raw!==before)fallback=false;
  refresh();if(record)void start(record,fallback);
 };
 soloButton.onclick=()=>{
  if(busy||!readyGeo)return;
  const before=raw;read();
  if(raw!==before){confirmNew=false;fallback=false;}
  refresh();
  if(raw!==null&&!confirmNew){confirmNew=true;stat('Noch einmal Freies Spiel drücken, um neu zu beginnen. Alter Stand bleibt bis zum ersten sicheren Speichern erhalten.');return;}
  void start(null,true);
 };
 read();refresh();
 setInterval(()=>{if(!document.hidden)checkpoint();},5000);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)checkpoint();});
 addEventListener('pagehide',checkpoint);
 return {checkpoint,refresh};
}
