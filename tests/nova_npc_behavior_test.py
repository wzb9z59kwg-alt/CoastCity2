"""Regression tests for #13. Python 3 + Node; no server or network required."""
import ast
import json
import os
import shutil
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nova_npc_behavior import OLD, NEW, apply


class NPCBehaviorTests(unittest.TestCase):
    def test_exact_repository_anchor(self):
        tree = ast.parse((ROOT / "server.py").read_text())
        assignments = [
            ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "_iv_new_step" for t in n.targets)
        ]
        self.assertEqual(assignments, [OLD])
        fixture = b"before\n" + assignments[0] + b"\nafter"
        self.assertEqual(apply(fixture), b"before\n" + NEW + b"\nafter")
        self.assertEqual(apply(apply(fixture)), apply(fixture))

    def test_fail_closed(self):
        for bad in (b"", OLD + OLD, OLD + b"function pedestrianStep(p,dt){}",
                    OLD.replace(b"near?3.5", b"near?4.5"),
                    OLD + NEW, OLD.replace(b"function pedestrianStep", b"function ivBase_pedestrianStep")):
            with self.subTest(bad=bad[:50]):
                self.assertEqual(apply(bad), bad)

    def test_local_server_assembly(self):
        # Exercise the actual HTML / live module build without modifying
        # shared server.py or starting HTTP, accounts or production.
        source = (ROOT / "server.py").read_text()
        anchor = "_IV_REV=hashlib.sha256(HTML+b'\\0'+PEACEFUL_HTML+repr(_IV_SLOTS).encode()).hexdigest()[:20]"
        self.assertEqual(source.count(anchor), 1)
        hook = """from nova_npc_behavior import apply as nova_behavior
from nova_npc_variation import apply as nova_variation
before_nova = HTML
HTML = nova_behavior(nova_variation(HTML))
assert HTML != before_nova and b'novaRestCycle' in HTML
"""
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            for name in ("index.html", "dot.html", "miami_world.js",
                         "hyperrealism_materials.py", "living_metropolis_shops.py",
                         "coast_accounts.py", "nova_npc_behavior.py", "nova_npc_variation.py"):
                shutil.copyfile(ROOT / name, folder / name)
            (folder / "server.py").write_text(source.replace(anchor, hook + anchor, 1))
            env = dict(os.environ, COAST_ACCOUNT_DB=str(folder / "accounts.sqlite3"),
                       CAVENTRA_IDEA_DB=str(folder / "ideas.sqlite3"))
            check = """
import gzip
from pathlib import Path
import subprocess
import server
from nova_npc_variation import NEW as appearance
assert server.HTML.count(b'novaRestCycle') == 2
assert appearance in server.HTML
assert b'novaRestCycle' in server._IV_MAIN_MODULE
assert b'novaRestCycle' not in server.PEACEFUL_HTML
assert b'novaRestCycle' not in server._IV_PEACE_MODULE
assert gzip.decompress(server.HTML_GZIP) == server.HTML
assert any(b'novaRestCycle' in data[0] and appearance in data[0]
           for data in server._IV_ENGINE_ASSETS.values())
for i, (code, _) in enumerate(server._IV_ENGINE_ASSETS.values()):
    f = Path(f'engine-{i}.js')
    f.write_bytes(code)
    subprocess.run(['node', '--check', str(f)], check=True)
Path('live.mjs').write_bytes(server._IV_MAIN_MODULE)
subprocess.run(['node', '--check', 'live.mjs'], check=True)
print('Assembled HTML, gzip, live module and', len(server._IV_ENGINE_ASSETS), 'engine scripts verified.')
"""
            subprocess.run([sys.executable, "-c", check], cwd=folder, env=env,
                           check=True, timeout=60)

    def test_javascript_behavior(self):
        js = r"""
const assert=require('node:assert/strict');
const src=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const run=new Function('const assert=arguments[0];'+
`
let clock=100,roomAt=false,people=[];
const actor=()=>({x:0,z:0}),D=(p,q)=>Math.hypot(p.x-q.x,p.z-q.z);
const personProfile=p=>p.identity;
`+src.old.replace('function pedestrianStep','function oldStep')+src.new+
`
const npc=(id,extra={})=>({x:1,z:2,hp:100,phase:7,s:10,dir:1,a:0,
 identity:{id,restUntil:0,stopAt:0,pace:1.1},...extra});
const clone=p=>JSON.parse(JSON.stringify(p));
const type=p=>p.gesture?.until>clock?p.gesture.type:'look';
let checks=0;
function eq(a,b){assert.deepEqual(a,b);checks++;}
function ok(v){assert.ok(v);checks++;}
const patterns={0:'phone,phone,look,phone',1:'wave,look,wave,phone',
 2:'look,look,look,phone',3:'phone,look,wave,look'};
const profiles=new Set();
for(let id=0;id<160;id++){
 const p=npc(id),old=npc(id),q=npc(999,{x:2,z:2});
 people=[p,q];
 const actions=[];
 const route=[p.x,p.z,p.s,p.dir,p.a,p.identity.pace,p.hp];
 // Each rest cycle has exactly one decision; four cycles reveal the pattern.
 for(let i=0;i<8;i++){
  clock=200+i*50; p.gesture=undefined; old.gesture=undefined;
  eq(pedestrianStep(p,.016),oldStep(old,.016));
  eq(p.identity.restUntil,old.identity.restUntil);
  eq(p.identity.stopAt,old.identity.stopAt);
  eq(p.phase,0);
  eq([p.x,p.z,p.s,p.dir,p.a,p.identity.pace,p.hp],route);
  if(p.gesture){ok(p.gesture.until<=p.identity.restUntil);ok(p.gesture.until>clock);}
  actions.push(type(p));
  const snapshot=clone(p);
  clock+=.1;
  eq(pedestrianStep(p,.016),true);eq(clone(p),snapshot);
  clock=p.identity.stopAt-.1;
  eq(pedestrianStep(p,.016),false);
 }
 eq(actions.slice(0,4),actions.slice(4));
 const expected=patterns[id%4].split(','),offset=Math.floor(id/4)%4;
 eq(actions.slice(0,4),expected.slice(offset).concat(expected.slice(0,offset)));
 profiles.add(id%4);
}
eq(profiles.size,4);
for(const extra of [{stun:1},{dead:true},{motion:{}},{cc91Remote:true},
 {panicUntil:101},{chatUntil:101},{gesture:{type:'wave',until:101}}]){
 clock=100;const p=npc(0,extra);people=[p,npc(3)];
 const prior=p.gesture;pedestrianStep(p,.016);eq(p.gesture,prior);
 eq(p.identity.novaRestCycle,undefined);
}
for(const place of [{x:43,z:0},{x:42,z:0}]){
 clock=100;const p=npc(0,place);people=[p,npc(3)];
 eq(pedestrianStep(p,.016),true);eq(p.gesture,undefined);
}
clock=100;roomAt=true;const indoor=npc(0);people=[indoor,npc(3)];
pedestrianStep(indoor,.016);eq(indoor.gesture,undefined);roomAt=false;
for(const bad of [{dead:true},{stun:1},{motion:{}},{hp:0},
 {panicUntil:101},{chatUntil:101},{x:10},{x:NaN}]){
 clock=100;const p=npc(1);people=[p,npc(3,bad)];
 pedestrianStep(p,.016);eq(p.gesture,undefined);
}
clock=100;const p=npc(1),q=npc(3,{x:2,z:2});people=[p,q];
pedestrianStep(p,.016);eq(p.gesture,{type:'wave',until:101.5,face:{x:2,z:2}});
eq(q.gesture,undefined);eq(q.phase,7);
console.log(JSON.stringify({checks,profiles:profiles.size}));
`);
run(assert);
"""
        subprocess.run(["node", "-e", js],
                       input=json.dumps({"old": OLD.decode(), "new": NEW.decode()}),
                       text=True, check=True)


if __name__ == "__main__":
    unittest.main()
