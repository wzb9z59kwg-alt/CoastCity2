"""Exercise the exact embedded dialogue director with original Classic/Geo adapters."""
import subprocess
import server
for edition,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
    s=data.decode()
    assert 'laufende Bratwurst' not in s and 'SAW_SAUSAGE' not in s
    assert 'SAW_PLAYER' in s and 'const wcV2Frame=wcV2World(people)' in s and 'const wcV2Frame=wcV2GeoWorld(ped,geoClear,wetAt)' in s
    assert 'const streetLines=' in s and 'function streetCaption()' in s and 'function wcV2GeoCaption(actors)' in s
    start=s.rfind('(function(root){',0,s.index('const NPCState=Object.freeze'));end=s.index('/* Bridge Living NPC V2',start)
    code=s[start:end]
    test='''const assert=require('node:assert/strict'),api=module.exports;
const greetings=new Set(),pairs=new Set();
function fixture(seed,geo,peace){const d=api.createDirector(),p={x:1,z:0,hp:100,wcV2Seed:seed},q={x:2.5,z:0,hp:100,wcV2Seed:seed+7};const said=[];const w={now:0,scope:1,actors:[p,q],player:{x:0,z:0},playerInCar:false,peaceful:peace,social:geo,busy:()=>null,visible:()=>true,injured:()=>false,move:()=>{},say:(o,line)=>said.push({o,line}),reportCrime:()=>{throw Error('ordinary dialogue must never report')}};const b=d.brain(p,0);b.resetScope(1,0);b.nextActivity=0;return {d,p,q,w,b,said};}
for(let seed=0;seed<100;seed++)for(const geo of [false,true])for(const peace of [false,true]){const {d,p,q,w,b,said}=fixture(seed,geo,peace);w.now=seed*24+1;b.nextActivity=0;b.lastNow=w.now;d.step(p,.05,w);if(b.personality.curiosity>.55){assert.equal(b.state,api.NPCState.OBSERVE_EVENT);assert.equal(said.length,1);assert.equal(b.memoryOf('jannick',w.now).tags.has('SAW_PLAYER'),true);greetings.add(said[0].line);}else if(!geo){assert.equal(said.length,0);}assert.ok(said.every(x=>!(/wurst|jannick/i.test(x.line))));
if(geo){b.reset(w.now);b.playerSeen=true;b.socialCooldown=0;b.nextActivity=0;const qbrain=d.brain(q,w.now);qbrain.resetScope(1,w.now);qbrain.reset(w.now);qbrain.socialCooldown=0;qbrain.nextActivity=0;said.length=0;d.step(p,.05,w);if(b.personality.sociability>.62){assert.equal(b.state,api.NPCState.SOCIALIZE);assert.equal(said.length,2);assert.equal(said[0].o,p);assert.equal(said[1].o,q);pairs.add(said.map(x=>x.line).join(' / '));assert.equal(b.socialCooldown,w.now+24);} }}
assert.equal(greetings.size,6);assert.equal(pairs.size,8);console.log('normal/peaceful Classic/Geo 400 first encounters + 200 social frames',greetings.size,'greetings',pairs.size,'pairs');
'''
    subprocess.run(['node','-'],input=(code+test).encode(),check=True)
    print(edition,'rendered runtime + captions + dialogues PASS')
server._release_http()
