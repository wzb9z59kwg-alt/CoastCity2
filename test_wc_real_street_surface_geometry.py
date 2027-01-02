"""Compare actual emitted road-building coordinates and material-only edits."""
import re,tempfile,subprocess,json
from pathlib import Path
import server
from wc_new_city_tiles import world
from wc_real_street_surface import EDITS
ROOT=Path(__file__).parent
js=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let hits={top:0,face:0,quads:0,roads:0}
function run(source,r,newcity){
 const ctx=vm.createContext({r,newcity});vm.runInContext(source+`
 const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15,wcLocalNewCityActive=()=>newcity,wcLocalPavingRecord=()=>{};
 globalThis.quads=[];const b={quad(...args){quads.push(args)}};wcLocalRoadMesh(b,r,null);`,ctx);return JSON.parse(JSON.stringify(ctx.quads));
}
for(const v of data.roads){
 const r={points:[v[0].slice(0,2),v[1].slice(0,2)],heights:[v[0][2],v[1][2]],w:v[2],bridge:!!v[3]};
 for(const [a,b] of data.sources){
  for(const geo of [false,true]){
   const x=run(a,r,geo),z=run(b,r,geo);assert.equal(x.length,z.length);
   for(let i=0;i<x.length;i++){
    const u=x[i],v=z[i];assert.deepEqual(u.slice(0,-1),v.slice(0,-1));
    if(u.at(-1)!==v.at(-1)){
     assert(geo);if(u.at(-1)===33.55){assert.equal(v.at(-1),9.5625);hits.top++}
     else {assert.equal(u.at(-1),33.5);assert.equal(v.at(-1),9.71875);hits.face++}
    }
    hits.quads++;
   }
  }
 }
 hits.roads++;
}
assert(hits.top>0&&hits.face>0);console.log('Real source geometry unchanged:',JSON.stringify(hits));
'''
def chunk(data):
 text=data.decode()
 hashpart=text[text.index('function wcAssetHash('):text.index('function wcOriginalLoad(')]
 start=text.index('function wcLocalRoadMesh(');end=text.index('function wcLocalJunctionIndex(',start)
 return hashpart+text[start:end]
def pair(doc):
 new=chunk(doc);old=new
 for a,b in EDITS[-3:]:assert old.count(b.decode())==1;old=old.replace(b.decode(),a.decode(),1)
 return [old,new]
w=world();roads=[];seen=set()
for k in [(x,z) for x in [-2,-1,0] for z in [-1,0,1]]:
 for r in w.tile(14,*k)['roads']:
  key=json.dumps(r)
  if key not in seen:seen.add(key);roads.append(r)
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'probe.cjs').write_text(js);(p/'data.json').write_text(json.dumps({'roads':roads,'sources':[pair(server.HTML),pair(server.PEACEFUL_HTML)]}))
 subprocess.run(['node',str(p/'probe.cjs'),str(p/'data.json')],check=True)
