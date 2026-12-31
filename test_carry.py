"""Presentation-only regression checks against real generated game scripts and motion pack."""
import gzip,json,re,struct,subprocess,unittest,tempfile
from pathlib import Path
import server
ROOT=Path(__file__).parent
class CarryTests(unittest.TestCase):
 def test_pose_states(self):
  js=r"""
const assert=require('assert'), fs=require('fs'), zlib=require('zlib'),vm=require('vm');
let code=fs.readFileSync('wc_human_v3_runtime.js','utf8');
code=code.replace('return {choose,decode,model,npcId,render,carryAngles,carryRotate};',
'return {choose,decode,carryAngles,carryRotate,sample,loadForTest(o){motion=new Map(o.meta.clips.map(c=>[c.name,{...c,mat:new Float32Array(o.buffer,o.base+c.offset,c.frames*18*16),hands:new Float32Array(o.buffer,o.base+c.hand,c.frames*3)}]));}};');
const box={module:{exports:{}},TextDecoder,console,Uint8Array,Float32Array,DataView};vm.runInNewContext(code,box);
const a=box.module.exports;
for(const [state,name] of [[{carry:true,speed:0},'carryIdle'],[{carry:true,speed:3},'carryWalk'],[{carry:true,speed:7},'carryRun'],[{carry:true,aim:true},'aim'],[{carry:true,aim:true,recoil:.2},'shoot'],[{carry:true,seated:true},'seat'],[{carry:true,dead:true},'lie'],[{carry:true,dance:2},'dance'],[{carry:false,speed:3},'walk']])assert.equal(a.choose(state)[0],name);
const b=zlib.gunzipSync(fs.readFileSync('human-v3/motion.whv.gz'));a.loadForTest(a.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)));
for(const [base,carry] of [['idle','carryIdle'],['walk','carryWalk'],['run','carryRun']]){
 let previous=null;
 for(let f=0;f<=24;f++){
  const m=new Float32Array(288),h=new Float32Array(3),orig=new Float32Array(288),origH=new Float32Array(3);
  a.sample(carry,f/24,true,m,h);a.sample(base,f/24,true,orig,origH);
  assert(m.every(Number.isFinite)&&h.every(Number.isFinite));
  for(const j of [0,1,2,3,4,5,9,10,11,15,16,17])for(let k=0;k<16;k++)assert.equal(m[j*16+k],orig[j*16+k]);
  assert([6,7,8,12,13,14].every(j=>m.slice(j*16,j*16+16).some((v,k)=>Math.abs(v-orig[j*16+k])>.01)));
  if(previous)assert(Math.hypot(...h.map((v,i)=>v-previous[i]))<.18);
  previous=h;
 }
}
console.log('Nine state priorities and 75 actual packed-motion samples; gait preserved.');
"""
  subprocess.run(['node','-e',js],cwd=ROOT,check=True)
 def test_jannick_actual_vertex_animation(self):
  source=server.HTML.decode()
  bake=source[source.index('function makeJannick(){'):source.index('function studioArmAngles')]
  clip=source[source.index('function ivClipFrame('):source.index('function ivLocomotion(')]
  draw=source[source.index('function drawModel('):source.index('let gestureAmount=')]
  runtime=str(ROOT/'wc_human_v3_runtime.js')
  start="const assert=require('assert'),WCHumanV3=require("+json.dumps(runtime)+");\n"
  stubs=r'''
const gl=new Proxy({}, {get:()=>()=>{}}),A={},U={},unit=[1,1,1],white=unit;let bound=null;
const clamp=(v,l,h)=>Math.max(l,Math.min(h,v)),mix=(a,b,t)=>a+(b-a)*t;
function gpu(m){return m.gpu||(m.gpu={verts:new Float32Array(m.n*10)});}
'''
  checks=r'''
const m=makeJannick();
function frame(clip,phase,amount,carry){
 drawModel(m,clip,phase,0,0,0,0,0,amount,1,'stand',unit,0,0,null,[0,0],carry);
 return m.gpu.verts.slice();
}
function palm(v,b){let sum=[0,0,0],n=0;for(let j=0;j<m.n;j++)if(m.bones[j]===b){n++;for(let k=0;k<3;k++)sum[k]+=v[j*10+k];}return sum.map(v=>v/n);}
for(const c of ['idle','walk','run']){
 const unarmed=frame(c,.25,0,0),carry=frame(c,.25,0,3),aim=frame(c,.25,1,3);
 assert(carry.every(Number.isFinite));
 for(let j=0;j<m.n;j++)if([8,9,10,11,12,13,16,17].includes(m.bones[j]))for(let k=0;k<6;k++)assert(Math.abs(unarmed[j*10+k]-carry[j*10+k])<1e-6);
 const R=palm(carry,4),L=palm(carry,7),dir=WCHumanV3.carryRotate([0,0,1],WCHumanV3.carryAngles(false));
 const err=Math.hypot(...L.map((v,k)=>v-R[k]-.21*dir[k]-(k===1?.035:0)));
 assert(err<.035, 'second palm '+err);
 assert(palm(aim,4)[1]-R[1]>.10);
}
console.log('Actual Jannick mesh: carry, aim, both palms and gait checked.');
'''
  with tempfile.NamedTemporaryFile(suffix='.cjs') as f:
   f.write((start+stubs+bake+clip+draw+checks).encode());f.flush();subprocess.run(['node',f.name],cwd=ROOT,check=True)
 def test_generated_scripts(self):
  for src in [server.HTML,server.PEACEFUL_HTML]:
   text=src.decode()
   self.assertIn('Inventory is not displayed on the back.',text)
   self.assertNotIn('ccBackDraw(p,x,y,z,a,size,bend,roll,held,oldDraw',text)
   self.assertNotIn('ccBackDraw(player,x,y,z,a,size,tilt,roll,0,draw',text)
   self.assertIn('drawing=false,carry=ccLoadoutOn()',text)
   self.assertIn("state.carry=ccLoadoutOn()",text)
   self.assertIn('m.frame=ck',text)
   self.assertIn('a+angles[1],white,unit,angles[0]',text)
   self.assertIn('original.wcCarryMesh=b.upload()',text)
   self.assertIn('drawFn(carriedEquipment[equipped].wcCarryMesh',text)
   self.assertIn('input.fire=false;return;',text)
   for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',src,re.S):
    if b'WCHumanV3' not in js:continue
    with tempfile.NamedTemporaryFile(suffix='.mjs') as f:f.write(js);f.flush();subprocess.run(['node','--check',f.name],check=True)
if __name__=='__main__':unittest.main()
