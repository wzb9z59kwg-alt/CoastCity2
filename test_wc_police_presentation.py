"""Exact generated fictional event dispatch and existing police prop consumer regression."""
import re, subprocess
import server
s=server.HTML.decode();peace=server.PEACEFUL_HTML.decode()
assert 'reportCrime:null,' in s and 'reportCrime:geo?null:wcV2Report,' not in s
assert 'function wcLethalWitness' not in peace and 'wcPoliceVisualGuard(' not in peace
assert 'function ivBase_pursuit(dt)' in s and 'function wcLethalWitness' in s
assert '(own||peer||wcPoliceVisualGuard(p))&&ccLoadoutOn()' in s
start=s.rfind('(function(root){',0,s.index('const NPCState=Object.freeze'));end=s.index('/* Bridge Living NPC V2',start)
code=s[start:end]
a=s.index('function wcLethalWitness');b=s.index('function rememberPlayer',a);code+=s[a:b]
a=s.index('function wcPoliceVisualGuard');b=s.index('function wcGearState',a);code+=s[a:b]
a=s.index('function wcNpcReactionPresentation');b=s.index('function wcNpcReactionDirection',a);code+=s[a:b]
script='''const assert=require('node:assert/strict'),api=module.exports,wcNpcV2=api.createDirector(),wcNpcStates=api.NPCState;
let people=[],guards=[],wanted=0,clock=1,weapon=2,player={x:0,z:0},geo=false,roomAt=null,scene='play',authority=true,visible=true,reports=0;
const window={wcV3GeoActive:()=>geo};const cc91Sim=()=>authority,wcV2World=actors=>({actors,scope:1,visible:()=>visible});
const wcNpcReactionCivilian=p=>people.includes(p)&&!guards.includes(p),wcNpcReactionLive=p=>wcNpcReactionCivilian(p)&&p.hp>0&&!p.dead&&!p.wcRagdoll,wcNpcReactionActive=()=>false;
const wcV2Brain=p=>{const b=wcNpcV2.brain(p,clock);b.resetScope(1,clock);return b;},wcV2Say=(p,line)=>p.line=line,applyIncidentReport=()=>{reports++;wanted++;};
const make=(dead=false)=>({x:1,z:2,hp:dead?0:100,dead,civilian:true});
let p=make(),w=make();people=[w,p];registerIncident(p);assert.equal(reports,0);assert.equal(p.incidentReported,undefined);
p=make(true);people=[p];registerIncident(p);assert.equal(reports,0);assert.equal(p.incidentReported,true);people.push(w);registerIncident(p);assert.equal(reports,0);
p=make(true);people=[p,w];registerIncident(p);assert.equal(reports,1);assert.equal(wanted,1);assert.equal(wcV2Brain(w).state,api.NPCState.CALL_COPS);assert.equal(w.gesture.type,'phone');assert.equal(w.line,'Ich rufe die Polizei!');registerIncident(p);assert.equal(reports,1);
const pose={time:1,other:'wave',speed:5,melee:'old',aim:true,carry:1};wcNpcReactionPresentation(w,pose);assert.equal(pose.other,'phone');assert.equal(pose.speed,0);assert.equal(pose.aim,false);assert.equal(pose.melee,undefined);
clock=w.wcWitnessCallUntil+1;const after={time:3,other:'walk',speed:1};wcNpcReactionPresentation(w,after);assert.equal(after.other,'walk');
p=make(true);people=[p,w];w.dead=true;registerIncident(p);assert.equal(reports,1);w.dead=false;visible=false;p=make(true);people=[p,w];registerIncident(p);assert.equal(reports,1);visible=true;
p=make(true);people=[p,w];geo=true;registerIncident(p);assert.equal(reports,1);geo=false;p=make(true);people=[p,w];registerIncident(p,'vehicle');assert.equal(reports,1);
const guard=make();guards=[guard];assert.equal(wcActorVisualGear(guard),1);assert.equal(guard.weapon,undefined);assert.equal(wcActorVisualGear(player),2);assert.equal(wcActorVisualGear(w),0);wanted=0;assert.equal(wcActorVisualGear(guard),0);wanted=2;guard.dead=true;assert.equal(wcActorVisualGear(guard),0);
console.log('lethal delivered witness/dedup/no-witness/nonlethal/geographic safe gate; phone pose; active guard visual equipment only PASS');
'''
subprocess.run(['node','-'],input=(code+script).encode(),check=True)
# Existing exact generated pursuit event remains intact; no extra attack implementation.
assert 'if(!wanted){guards=guards.filter(g=>g.dead);policeHeli=null;return;}' in s
for data in [server.HTML,server.PEACEFUL_HTML]:
    for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',data,re.S):subprocess.run(['node','--check'],input=js,check=True)
server._release_http()
