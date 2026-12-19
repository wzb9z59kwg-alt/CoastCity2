"""Run from repo root: python tests/nova_jannick_rig_test.py (requires Node)."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nova_jannick_rig import apply, PATCHES

source = (ROOT / "server.py").read_bytes()
start = b"function makeJannick(){"
end = b"let jannick=null;"
lo = source.index(start)
hi = source.index(end, lo)
rig = source[lo:hi]
fixture = rig + end
patched = apply(fixture)
assert patched != fixture, "patch anchors no longer compatible"
assert apply(patched) == patched, "not idempotent"
for old, new in PATCHES:
    assert patched.count(new) == 1
    broken = fixture.replace(old, b"missing-anchor", 1)
    assert apply(broken) == broken, "partial patch"
    duplicate = fixture.replace(old, old + old, 1)
    assert apply(duplicate) == duplicate, "ambiguous patch"

js = r"""
const [oldSrc,newSrc]=JSON.parse(require('fs').readFileSync(0,'utf8'));
const make=s=>new Function(s+'\nreturn makeJannick();')();
const old=make(oldSrc),m=make(newSrc);
let checks=0;
function check(ok,msg){checks++;if(!ok)throw Error(msg);}
check(old.n===m.n,'vertex count');
check(old.ix.length===m.ix.length,'index count');
check(m.ix.every((x,i)=>x===old.ix[i]),'topology');
check(m.colors.every((x,i)=>x===old.colors[i]),'colors');
const changed={};
for(let i=0;i<m.n;i++)if(m.bones[i]!==old.bones[i]){
 const k=old.bones[i]+'>'+m.bones[i];changed[k]=(changed[k]||0)+1;
 check(['3>14','6>15','9>16','12>17'].includes(k),'bone reassignment');
}
check(Object.keys(changed).length===4,'all four joints');
for(const [k,c] of Object.entries(m.clips)){
 check(c.count===old.clips[k].count,'frame count');
 check(c.data.length===m.n*6*c.count,'data size');
 for(let f=0;f<c.count;f++)for(let i=0;i<m.n;i++){
  const j=(f*m.n+i)*6,n=Math.hypot(c.data[j+3],c.data[j+4],c.data[j+5])/32767;
  check(n>.998&&n<1.002,'normal');
  if(k!=='dance'&&(k!=='idle'||[0,8,9,10,11,12,13,16,17].includes(m.bones[i]))&&m.bones[i]===old.bones[i])
   check(c.data.slice(j,j+6).every((v,a)=>v===old.clips[k].data[j+a]),'unaffected vertex');
 }
}
let idleChanged=0;
for(let f=0;f<m.clips.idle.count;f++)for(let i=0;i<m.n;i++){
 const j=(f*m.n+i)*6,c=m.clips.idle.data,p=old.clips.idle.data;
 if(c[j]!==p[j]||c[j+1]!==p[j+1]||c[j+2]!==p[j+2])idleChanged++;
}
check(idleChanged>0,'idle sway changed');
let max=0;
for(let i=0;i<m.n;i++){
 const c=m.clips.dance,a=i*6,b=((c.count-1)*m.n+i)*6;
 max=Math.max(max,Math.hypot(c.data[a]-c.data[b],c.data[a+1]-c.data[b+1],c.data[a+2]-c.data[b+2])/1000);
}
check(max<.3,'dance seam');
console.log(JSON.stringify({checks,vertices:m.n,triangles:m.ix.length/3,changed,maxDanceLoopStep:max}));
"""
subprocess.run(["node", "-e", js], input=json.dumps([rig.decode(), patched[:-len(end)].decode()]), text=True, check=True)
print("Atomic patch, idempotence and model tests passed.")
