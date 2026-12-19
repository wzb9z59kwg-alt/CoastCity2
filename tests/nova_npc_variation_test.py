"""Regression test for NPC appearance patch. Run with Python 3 and Node."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from nova_npc_variation import apply, OLD, NEW

source = (root / "server.py").read_bytes()
start = b"function wcOriginalNPC(p,phase,kind,tilt){"
end = b"human=function(p,phase=0,kind=0,tilt=0){"
lo = source.index(start)
hi = source.index(end, lo)
fixture = source[lo:hi] + end
patched = apply(fixture)
assert patched != fixture
assert apply(patched) == patched
for bad in (fixture.replace(OLD, b"missing"), fixture.replace(OLD, OLD + OLD)):
    assert apply(bad) == bad
assert patched.count(NEW) == 1

js = r"""
const src=JSON.parse(require('fs').readFileSync(0,'utf8'));
const run=new Function(srcPrefix()+src+srcSuffix());
function srcPrefix(){return `
const wcNPCStyle=new WeakMap();let wcNPCSerial=0,roomAt=false;
const white=[1,1,1],unit=[1,1,1],calls=[];
let draw=(...args)=>calls.push(args);const baseline=draw;let fail=false;
function oldHuman(p,phase,kind,tilt){
 draw("body",1,2,3,4,white,unit,tilt,[phase,0,0,0]);
 if(fail)throw Error("mock");
 draw("accessory",1,2,3,4,white,unit);return 17;
}
`;}
function srcSuffix(){return `
let checks=0;function check(v){checks++;if(!v)throw Error("assert "+checks);}
const styles=new Set();
for(let i=0;i<1000;i++){
 const p={};calls.length=0;check(wcOriginalNPC(p,.3,0,0)===17);
 const first=JSON.stringify(calls[0]);styles.add(first);
 check(calls[0][5].every(v=>v>=.72&&v<=1));
 check(calls[0][6][0]>=.88&&calls[0][6][0]<=1.12);
 check(calls[0][6][1]>=.92&&calls[0][6][1]<=1.08);
 check(calls[1][5]===white&&calls[1][6]===unit);
 check(draw===baseline);calls.length=0;wcOriginalNPC(p,.3,0,0);
 check(JSON.stringify(calls[0])===first);
}
roomAt=true;calls.length=0;wcOriginalNPC({},0,3,0);check(calls[0][5]===white);
roomAt=false;fail=true;
try{wcOriginalNPC({},0,0,0)}catch(e){check(e.message==="mock")}
check(draw===baseline);return {checks,styles:styles.size};
`;}
console.log(run());
"""
subprocess.run(["node", "-e", js], input=json.dumps(patched[:-len(end)].decode()), text=True, check=True)
