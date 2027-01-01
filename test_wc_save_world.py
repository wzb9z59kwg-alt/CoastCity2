"""Regression: generated Classic/Peaceful save code must never run for geo worlds."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
import server

PREFIXES = (
    "function releaseClassicSaveWorld(",
    "let releaseProfileState=null,releaseSaved=",
    "function releaseSafe(",
    "function releaseValid(",
    "async function releaseSave(",
)

HARNESS = r"""
const assert=require('node:assert/strict'),vm=require('node:vm');
const code=SOURCE;
const checkpoint=CHECKPOINT;
const key=KEY;
const fixture={version:1,stamp:1,region:0,cash:121,clock:50,hp:100,
 position:{x:12,z:34,a:0},life:{done:[],found:[],visits:[]},
 extra:{regions:[],seen:[]},phone:{unread:[]},release:{owned:[],claimed:[]},
 campaign:{chapter:0},story:0};
async function run(world, expected, dot=false){
 const classic=JSON.stringify(fixture),other=JSON.stringify({...fixture,cash:999});
 const currentKey=dot?'coast-city-dot-save-v1':key;
 const store=new Map([[key,classic],[key+'-backup',classic],['coast-city-dot-save-v1',other]]);
 const before=new Map(store);let reads=0,writes=0,opens=0;
 const newSave={...fixture,stamp:200,cash:321};
 const sandbox={
  URLSearchParams,location:{search:'?offline=1'+(world?'&world='+world:'')+(dot?'&dot=1':''),pathname:PATHNAME},
  localStorage:{getItem:k=>{reads++;return store.get(k)||null},setItem:(k,v)=>{writes++;store.set(k,v)}},
  scene:'menu',vehicleEntry:null,race:null,outdoor:null,flight:null,cut:null,pending:null,lifeJob:null,
  campaignChapters:[{}],releasePack:()=>newSave,releaseStatusSet:()=>{},releaseMenu:()=>{},
  matchMedia:()=>({matches:false}),navigator:{},indexedDB:{open(){opens++;throw Error('test no IndexedDB')}},
  document:{addEventListener:()=>{},hidden:false},window:{addEventListener:()=>{}},
  setInterval:()=>{},$ :()=>({onclick:()=>{}}),cash:321,clock:50,
 };
 const ctx=vm.createContext(sandbox);
 vm.runInContext(code,ctx);
 assert.equal(!!vm.runInContext('releaseSaved',ctx),expected);
 if(!expected)assert.equal(reads,0,'geo must not read Classic save');
 if(checkpoint)vm.runInContext(checkpoint,ctx);
 vm.runInContext("releaseStarted=true;scene='play'",ctx); // geoStart's real lifecycle flags
 assert.equal(vm.runInContext('releaseSafe()',ctx),expected);
 assert.equal(!!vm.runInContext('releaseValid(releasePack())',ctx),expected);
 assert.equal(await vm.runInContext('releaseSave(false)',ctx),expected);
 if(!expected){assert.deepEqual(store,before);assert.equal(writes,0);assert.equal(opens,0);assert.equal(reads,0)}
 else assert.equal(JSON.parse(store.get(currentKey)).cash,321);
 if(!dot)assert.equal(store.get('coast-city-dot-save-v1'),other);
}
(async()=>{for(const world of ['newcity','wurst','miami'])await run(world,false);
 await run('',true);await run('classic',true);await run('',true,true);
 console.log('Six save/path states passed, with actual generated release functions.');
})().catch(err=>{console.error(err);process.exitCode=1;});
"""

class SaveWorldTest(unittest.TestCase):
    def test_world_lifecycle_does_not_overwrite_classic(self):
        for name, html, key, pathname in (
            ('classic', server.HTML, 'coast-city-save-v1', '/'),
            ('peaceful', server.PEACEFUL_HTML, 'coast-city-peaceful-save-v1', '/peaceful'),
        ):
            with self.subTest(mode=name):
                source=html.decode()
                lines=source.splitlines()
                functions=[]
                for prefix in PREFIXES:
                    matched=[line for line in lines if line.startswith(prefix)]
                    self.assertEqual(len(matched),1,prefix)
                    functions.append(matched[0])
                # Keep the actual menu / geo lifecycle behavior and restore guard.
                self.assertIn("activated=true;free=true;releaseStarted=true;",source)
                self.assertIn("function releaseRestore(d){if(!releaseValid(d))return false;",source)
                for menu_id in ("releaseContinue","releaseSave","releaseTitle"):
                    self.assertIn("'"+menu_id+"'",source[source.index('const onlineButton=document.createElement'):source.index('const stat=t=>')])
                scripts=re.findall(r'<script(?: [^>]*)?>(.*?)</script>',source,re.S)
                checkpoints=[s for s in scripts if "caventra-player-checkpoints" in s]
                if name=='classic': self.assertEqual(len(checkpoints),1)
                else:self.assertEqual(len(checkpoints),0)
                import json
                harness=HARNESS.replace('SOURCE',json.dumps('\n'.join(functions)),1).replace('CHECKPOINT',json.dumps(checkpoints[0] if checkpoints else ''),1).replace('KEY',json.dumps(key),1).replace('PATHNAME',json.dumps(pathname),1)
                with tempfile.NamedTemporaryFile(suffix='.cjs') as f:
                    f.write(harness.encode());f.flush()
                    subprocess.run(['node',f.name],check=True)
if __name__=='__main__':unittest.main()
