"""Exercise exact generated terminal-event consumer on authoritative Classic/Geo rosters."""
import re, subprocess
import server
s=server.HTML.decode();peace=server.PEACEFUL_HTML.decode()
assert 'window.wcGeoNpcWitnessContext=function(victim)' in s and 'wcGeoNpcWitnessContext' not in peace
assert s.count('wcGeoPedestrians=[];window.wcV3GeoPeople=[];')==2
assert s.count('registerIncident(')==2 # original producer + consumer only
start=s.rfind('(function(root){',0,s.index('const NPCState=Object.freeze'));end=s.index('/* Bridge Living NPC V2',start)
code=s[start:end]
a=s.index('function wcLethalWitness');b=s.index('function rememberPlayer',a);code+=s[a:b]
a=s.index('let wcGeoPedestrians=[];');b=s.index('function wcTrafficOverlap',a);geoHook=s[a:b]
a=s.index('function wcNpcReactionPresentation');b=s.index('function wcNpcReactionDirection',a);code+=s[a:b]
a=s.index('function wcGeoNpcEscape');b=s.index('function wcGeoTick',a);code+=s[a:b]
script='''const assert=require('node:assert/strict'),api=module.exports,wcNpcV2=api.createDirector(),wcNpcStates=api.NPCState;
let people=[],guards=[],wanted=0,clock=1,weapon=2,player={x:0,z:0},activated=true,roomAt=null,scene='play',authority=true,reports=0;
const window={wcV3GeoActive:()=>activated&&!roomAt};const cc91Sim=()=>authority,wcV2World=actors=>({actors,scope:1,visible:()=>true});const wcV2GeoWorld=(actors,clear,wet)=>({actors,scope:1,visible:()=>true}),geoClear=()=>true,wetAt=()=>false;
const wcNpcReactionCivilian=p=>p.civilian&&!p.cc91Remote,wcNpcReactionLive=p=>wcNpcReactionCivilian(p)&&p.hp>0&&!p.dead&&!p.wcRagdoll,wcNpcReactionActive=()=>false;
const wcV2Brain=p=>{const b=wcNpcV2.brain(p,clock);b.resetScope(1,clock);return b;},wcV2Say=(p,line)=>p.line=line,applyIncidentReport=()=>{reports++;wanted++;};
const make=(dead=false)=>({x:1,z:2,hp:dead?0:100,dead,civilian:true});
let victim=make(true),w=make();people=[victim,w];wcGeoPedestrians=[];registerIncident(victim);assert.equal(reports,0);assert.equal(victim.incidentReported,undefined);
// Exact identity match required even at identical virtual coordinates.
const fake=make(true);wcGeoPedestrians=[victim,w];registerIncident(fake);assert.equal(reports,0);assert.equal(fake.incidentReported,undefined);
// Legitimate externally delivered terminal state, currently no actual geo combat producer.
registerIncident(victim);assert.equal(reports,1);assert.equal(victim.incidentReported,true);assert.equal(wcV2Brain(w).state,api.NPCState.CALL_COPS);assert.equal(w.gesture.type,'phone');assert.equal(w.line,'Ich rufe die Polizei!');registerIncident(victim);assert.equal(reports,1);
const pose={time:1,other:'wave',speed:5,aim:true,carry:1};wcNpcReactionPresentation(w,pose);assert.equal(pose.other,'phone');assert.equal(pose.speed,0);assert.equal(wcGeoNpcEscape(w,.05,{}),true);assert.equal(w.wcV3GeoSpeed,0);clock=w.wcWitnessCallUntil+1;assert.equal(wcGeoNpcEscape(w,.05,{}),false);
victim=make(true);wcGeoPedestrians=[victim];registerIncident(victim);assert.equal(reports,1);assert.equal(victim.incidentReported,true);
victim=make(true);wcGeoPedestrians=[victim,w];authority=false;registerIncident(victim);assert.equal(reports,1);assert.equal(victim.incidentReported,undefined);authority=true;
roomAt={};registerIncident(victim);assert.equal(reports,1);roomAt=null;scene='menu';registerIncident(victim);assert.equal(reports,1);scene='play';victim.cc91Remote=true;registerIncident(victim);assert.equal(reports,1);victim.cc91Remote=false;
// Switching to Classic must never use the previous geographic roster.
activated=false;registerIncident(victim);assert.equal(reports,1);assert.equal(victim.incidentReported,undefined);people=[victim,w];registerIncident(victim);assert.equal(reports,2);registerIncident(victim);assert.equal(reports,2);
console.log('Generic delivered lifecycle fixture: Geo/Classic exact actor membership, witness pose/route pause, no duplicate, stale/remote/missing/indoor/menu gates PASS');
'''
# No live input, hit/aim/weapon or real-world mechanics tests: only synthetic
# already-delivered actor lifecycle state reaching existing abstract consumer.
script=script.replace('let victim=make(true),w=make();',geoHook+'\nlet victim=make(true),w=make();')
subprocess.run(['node','-'],input=(code+script).encode(),check=True)
for data in [server.HTML,server.PEACEFUL_HTML]:
    for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
server._release_http()
