/* New City local pause: preserve the current exploration, camera and vehicle.
   A separate explicit title exit abandons the current in-memory session. */
const wcGeoPauseState={paused:false,confirmExit:false,controls:[],menuDisplay:'',hudDisplay:'',radioPlaying:false};
let wcGeoResumeButton=null,wcGeoTitleButton=null;
function wcGeoPauseButtons(show){
 for(const b of [wcGeoResumeButton,wcGeoTitleButton])if(b){b.hidden=!show;b.style.display=show?'':'none';}
 if(wcGeoTitleButton)wcGeoTitleButton.textContent='HAUPTMENÜ';
}
function wcGeoPauseHideChoices(){
 wcGeoPauseState.controls=[soloButton,wcGeoSaveController?.button].filter(Boolean).map(el=>({el,display:el.style.display,disabled:el.disabled}));
 for(const row of wcGeoPauseState.controls){row.el.style.display='none';row.el.disabled=true;}
}
function wcGeoPauseRestoreChoices(){
 for(const row of wcGeoPauseState.controls){row.el.style.display=row.display;row.el.disabled=row.disabled;}
 wcGeoPauseState.controls=[];wcGeoSaveController?.refresh();
}
function wcGeoPause(){
 if(!wcNewCity||!activated||scene!=='play'||net||geoRide||wcGeoPauseState.paused)return false;
 wcGeoSaveController?.checkpoint();
 wcGeoPauseState.paused=true;wcGeoPauseState.confirmExit=false;
 wcGeoPauseState.menuDisplay=menu.style.display;wcGeoPauseState.hudDisplay=$g('hud').style.display;
 if(mapOpen)closeMap();if(phoneOpen)closePhone();
 resetInput();closeWheel();unlock();
 wcGeoPauseState.radioPlaying=!!(car&&station&&!audio.paused);
 if(wcGeoPauseState.radioPlaying)audio.pause();
 scene='pause';wcGeoPauseHideChoices();wcGeoPauseButtons(true);
 menu.style.display='flex';$g('hud').style.display='none';
 stat('PAUSE · Aktuelle Fahrt und Kameraposition bleiben erhalten.');
 return true;
}
function wcGeoResume(){
 if(!wcGeoPauseState.paused||!activated||scene!=='pause')return false;
 wcGeoPauseState.paused=false;wcGeoPauseState.confirmExit=false;
 wcGeoPauseRestoreChoices();wcGeoPauseButtons(false);
 scene='play';menu.style.display=wcGeoPauseState.menuDisplay;$g('hud').style.display=wcGeoPauseState.hudDisplay;
 resetInput();
 if(wcGeoPauseState.radioPlaying&&car&&station)Promise.resolve(audio.play()).catch(()=>{});
 wcGeoPauseState.radioPlaying=false;
 return true;
}
function wcGeoQuitToTitle(){
 if(!wcGeoPauseState.paused||!activated)return false;
 if(!wcGeoPauseState.confirmExit){
  wcGeoPauseState.confirmExit=true;wcGeoTitleButton.textContent='FAHRT BEENDEN · BESTÄTIGEN';
  stat('Noch einmal drücken, um die aktuelle Sitzung zu beenden. Letzter sicherer Spielstand bleibt erhalten.');
  return false;
 }
 wcGeoPauseState.paused=false;wcGeoPauseState.confirmExit=false;wcGeoPauseState.radioPlaying=false;
 wcGeoPauseRestoreChoices();wcGeoPauseButtons(false);scene='play';
 if(car){car.v=0;car.mode='park';car=null;}
 wcGeoReturnToMenu();releaseStarted=false;wcGeoNavClear();
 stat('Hauptmenü · Sitzung beendet.');
 return true;
}
function wcGeoPauseControlsSetup(){
 if(!wcNewCity)return;
 window.wcGeoLocalPaused=()=>wcGeoPauseState.paused;
 wcGeoResumeButton=document.createElement('button');wcGeoResumeButton.type='button';wcGeoResumeButton.textContent='WEITERSPIELEN';wcGeoResumeButton.style.gridColumn='span 2';wcGeoResumeButton.onclick=wcGeoResume;
 wcGeoTitleButton=document.createElement('button');wcGeoTitleButton.type='button';wcGeoTitleButton.style.gridColumn='span 2';wcGeoTitleButton.onclick=wcGeoQuitToTitle;
 actions.insertBefore(wcGeoResumeButton,soloButton);actions.insertBefore(wcGeoTitleButton,soloButton);wcGeoPauseButtons(false);
 // V4's existing pause/resume action clicks the normal start button.
 $g('start').addEventListener('click',e=>{if(!wcGeoPauseState.paused)return;e.stopImmediatePropagation();wcGeoResume();},true);
}
wcGeoPauseControlsSetup();
