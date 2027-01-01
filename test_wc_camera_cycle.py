"""Exercise the exact emitted camera key handler and geographic camera adapter."""
import re, subprocess
import server
for name, data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
    s=data.decode()
    assert s.count('window.wcCameraMode=()=>mode;')==1
    assert s.count("if(edge(1))$('cc7cam')?.click();")==1
    handler=re.search(r"window.addEventListener\('keydown',e=>\{if\(e.target\?\.closest\?\.\('input,textarea,select,\[contenteditable=true\]'\).*?setMode\(mode\+1\).*?\},true\);",s).group(0)
    setter=re.search(r'function setMode\(m\)\{[^\n]+\}',s).group(0)
    start=s.index('const wcGeoWallCam=');end=s.index('const originalDraw=draw;',start)
    module_start=s.index('const WCCameraWalls=');module_end=s.index('const wcClassicWallCam=',module_start)
    geo=s[module_start:module_end]+'\n'+s[start:end]
    script='''const assert=require('node:assert/strict');let listeners=[],mode=0,ride=null,extra={cam:0},held=false,scene='play',ccChatOpen=false,playing=true,activeFlag=true,clock=1,regionIndex=0,activated=true,roomAt=null,car=null,wcLocalWorld=true,geoRide=null,player={x:2,z:5},jump=0,yaw=.4,pitch=.3,gameLookYaw=0,gameLookPitch=.3,flightHeight=0,geoStuntHeight=0;
const window={addEventListener:(type,f)=>listeners.push(f),wcCameraMode:()=>mode,wcCameraFirstPerson:v=>{first=v}};let first=false,label={};const document={activeElement:{isContentEditable:false}},cameraNames=['Mittel','Weit','Nah','Ego','Kino'],$7=()=>label,isPlay=()=>playing,playable=()=>playing,active=()=>activeFlag,changePace=()=>{},openGuide=()=>{};const camera=undefined;
'''.replace('const camera=undefined;','let camera=()=>({e:[0,1,0],t:[0,0,0],fov:57,off:0});')+setter+'\n'+handler+'''
function press(key,{repeat=false,typing=false,ctrl=false}={}){let n=0,stopped=0;listeners[0]({key,repeat,ctrlKey:ctrl,target:{closest:()=>typing},preventDefault:()=>n++,stopImmediatePropagation:()=>stopped++});return [n,stopped];}
for(const key of ['v','V','v','v','v']){let old=mode;press(key);assert.equal(mode,(old+1)%5);}
press('v',{repeat:true});assert.equal(mode,0);press('v',{typing:true});assert.equal(mode,0);ccChatOpen=true;press('v');assert.equal(mode,0);ccChatOpen=false;activeFlag=false;press('V');assert.equal(mode,0);activeFlag=true;playing=false;press('v');assert.equal(mode,0);playing=true;press('v',{ctrl:true});assert.equal(mode,0);
const cc81ChaseHeading=c=>c.a,heightAt=()=>0,geoRideDriver=()=>null,geoSwim=()=>false,within=()=>true,need=()=>true,carLightPoint=(p,x,z)=>({x:p.x+x,z:p.z+z}),wcGeoStaticPlayerCandidates=()=>[],wcGeoStaticPlayerSeparation=()=>10;
'''+geo+'''
let eyes=[];for(let i=0;i<5;i++){setMode(i);const c=camera();eyes.push(c.e);assert.ok(c.e.every(Number.isFinite));assert.equal(first,i===3);}assert.equal(new Set(eyes.map(JSON.stringify)).size,5);const far=Math.hypot(eyes[1][0]-2,eyes[1][2]-5),mid=Math.hypot(eyes[0][0]-2,eyes[0][2]-5),near=Math.hypot(eyes[2][0]-2,eyes[2][2]-5);assert.ok(far>mid&&mid>near);console.log('actual emitted key handler, 5 unique geographic views, first-person, guards, native B linkage PASS',eyes);
'''
    subprocess.run(['node','-'],input=script.encode(),check=True)
    for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
    print(name,'syntax PASS')
server._release_http()
