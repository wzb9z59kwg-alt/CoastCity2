"""Role economy and presentation regression checks; no changes to account currency."""
from pathlib import Path
import re,subprocess,unittest
import server
ROOT=Path(__file__).parent
class LeadProfilesTests(unittest.TestCase):
 def test_wallet_and_game_hooks(self):
  code=r'''
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const p=require('./wc_lead_profiles.js'),w=p.create();
assert.deepEqual(w.activate(3),{cash:1000000,bank:0,weapon:1});
w.capture({cash:800000,bank:100000,weapon:2});
assert.deepEqual(w.activate(0),{cash:10000,bank:0,weapon:3});
w.capture({cash:2500,bank:1500,weapon:1});
assert.deepEqual(w.activate(1),{cash:0,bank:0,weapon:0});w.capture({cash:-200,bank:0,weapon:0});
assert.deepEqual(w.activate(3),{cash:800000,bank:100000,weapon:2});
const data=JSON.parse(JSON.stringify(w.snapshot())),w2=p.create();
assert.deepEqual(w2.restore(data,null,0),{cash:2500,bank:1500,weapon:1});
assert.equal(w2.activate(1).cash,-200);
assert.deepEqual(w2.restore(null,{cash:250,bank:50},3),{cash:1000000,bank:50,weapon:1});
assert.equal(w2.activate(0).cash,10000);
const migrated=w2.snapshot();w2.capture({cash:500,bank:0,weapon:3});const migrated2=w2.snapshot();
assert.equal(w2.restore(migrated2,null,0).cash,500);
let queued=[];
const h={console,window:{},module:undefined,extra:{bank:0},cash:0,weapon:0,aim:false,input:{fire:false},selection:3,releaseStarted:true,scene:'pause',releaseBusy:false,ccLoadoutOn:()=>true,hud:()=>{},releaseSafe:()=>true,releaseSave:()=>Promise.resolve(true),queueMicrotask:f=>queued.push(f)};
vm.createContext(h);vm.runInContext(fs.readFileSync('wc_lead_profiles.js','utf8')+'\n'+fs.readFileSync('wc_lead_bridge.js','utf8')+'\nwindow.switchLead=wcLeadSwitch;',h);
h.window.wcLeadBegin(true);assert.equal(h.cash,1000000);h.cash=930000;h.extra.bank=20000;
h.window.switchLead(0);h.selection=0;assert.equal(h.cash,10000);assert.equal(h.weapon,3);h.cash=5000;
h.window.switchLead(3);h.selection=3;assert.equal(h.cash,930000);assert.equal(h.extra.bank,20000);
const saved=h.window.wcLeadSnapshot();h.cash=0;h.selection=0;h.window.wcLeadRestore({leadProfiles:saved});assert.equal(h.cash,5000);
h.cash=1700;h.window.wcLeadEnterWorld();assert.equal(h.cash,1700);
h.selection=1;h.window.switchLead(1);assert.equal(h.cash,0);assert.equal(h.weapon,0);
console.log('Role initialization, separate cash and bank, legacy migration, save/reload and world entry passed.');
'''
  subprocess.run(['node','-e',code],cwd=ROOT,check=True)
 def test_actual_game_integration(self):
  for src in [server.HTML,server.PEACEFUL_HTML]:
   text=src.decode()
   self.assertIn('window.wcLeadRestore?.(d)',text)
   self.assertIn('window.wcLeadBegin?.(true);releaseDaily()',text)
   self.assertIn('const leadProfiles=window.wcLeadSnapshot?.()||null',text)
   self.assertIn('version:1,leadProfiles,stamp:Date.now()',text)
   self.assertIn('wcLeadSwitch(value);selection=value',text)
   self.assertIn('$1.000.000',text);self.assertIn('$10.000',text)
   self.assertIn('uniform vec2 wcHumanExpression',text)
   self.assertIn('wcHumanExpression.x*.018*mouth',text)
   self.assertIn("o.meta.id==='claude'&&parts.length===0?[-1,1.5601]",text)
if __name__=='__main__':unittest.main()
