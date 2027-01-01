"""Actual emitted cross-domain traffic and near-door interaction regression."""
import json,re,subprocess,unittest
import server
NODE=r'''
const assert=require('node:assert/strict'),vm=require('node:vm');const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
let calls=0;const sb={window:{wcGeoRuntimeActive:()=>true},cars:[{mode:'traffic',x:0,z:0,e:null}],nodes:[],people:[],guards:[],roomAt:null,actor:()=>({x:0,z:0}),D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),refreshTraffic:()=>calls++,wcCoast:()=>{},console};
vm.createContext(sb);vm.runInContext(data.traffic+'; this.run=traffic;',sb);
assert.doesNotThrow(()=>sb.run(1/30));assert.equal(calls,0,'geo never enters the Classic graph');
const old=data.traffic.replace('if(window.wcGeoRuntimeActive?.())return;','');assert.notEqual(old,data.traffic);
vm.runInContext(old+'; this.old=traffic;',sb);
assert.throws(()=>sb.old(1/30),/null.*v|reading.*v/i,'baseline actual Classic e.v dereference with Geo route car');
sb.window.wcGeoRuntimeActive=()=>false;sb.cars=[];vm.runInContext(data.traffic+'; this.run=traffic;',sb);assert.doesNotThrow(()=>sb.run(1/30));assert.equal(calls,2,'Classic still ticks');
const c={x:1,z:0};let ent=0,veh=0;const p={x:0,z:0};const asb={window:{},activated:true,roomAt:null,active:()=>true,geoSeatBusy:false,wcAuthorExitState:null,wcNewCity:true,wcGeoEntry:null,geoRide:null,car:null,player:p,place:{door:{x:.5,z:0},obj:{id:5}},D:sb.D,geoNearby:()=>asb.place,enter:()=>ent++,WCGeoVehicleAccess:{find:()=>c},wcGeoVehicleAccessEnv:()=>({}),geoNearbyDriver:()=>null,wcGeoEntryBegin:()=>{veh++;return true},oldActionGeo:()=>{},console};vm.createContext(asb);vm.runInContext('let action;'+data.action+';this.use=action;',asb);
asb.use();assert.equal(ent,1);assert.equal(veh,0,'close building beats nearby car');asb.place={door:{x:3,z:0},obj:{id:6}};asb.use();assert.equal(veh,1,'car entry preserved at distance');assert.equal(ent,1);
console.log('PASS actual baseline null e.v reproduced, Geo ownership isolated, Classic retained, close doorway wins and farther car entry retained');
'''
class GeoDoorTransition(unittest.TestCase):
 def test_actual_modes(self):
  for html in (server.HTML,server.PEACEFUL_HTML):
   s=html.decode();a=s.index('function traffic(dt){');b=s.index('// Three illuminated signal variants',a)
   traffic=s[a:b];action=next(l for l in s.splitlines() if l.startswith('action=function(){') and 'WCGeoVehicleAccess.find(player' in l)
   self.assertIn('if(!roomAt&&!race&&!window.wcGeoRuntimeActive?.()){traffic(dt);',s)
   self.assertIn('doorFirst=wcNewCity&&doorCandidate&&D(doorCandidate.door,player)<=2',s)
   subprocess.run(['node','-e',NODE],input=json.dumps({'traffic':traffic,'action':action}).encode(),check=True)
if __name__=='__main__':unittest.main()
