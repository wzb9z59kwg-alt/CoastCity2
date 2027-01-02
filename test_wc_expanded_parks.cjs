/* Exercise actual emitted park builder with certified source positions. Mesh
   uploads/source registration intercepted only to audit geometry and ownership. */
const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('node:assert/strict'),zlib=require('node:zlib');
const source=fs.readFileSync('wc_local_world.js','utf8'),ast=acorn.parse(source,{ecmaVersion:'latest'}),data=JSON.parse(zlib.gunzipSync(fs.readFileSync('wc_main_island_expansion.json.gz')));
const names=['wcExpandedParkIndex','wcExpandedParkAt','wcExpandedParkPathAt','wcExpandedParkBuild','wcParkPointDist','wcParkClip','wcParkOwn','wcParkCollider','wcParkBench','wcLocalTreeTrunk'];
const decl=new Map();for(const n of ast.body){if(n.type==='FunctionDeclaration')decl.set(n.id.name,source.slice(n.start,n.end));if(n.type==='VariableDeclaration')for(const q of n.declarations)if(q.id.type==='Identifier')decl.set(q.id.name,source.slice(n.start,n.end));}
let props={tree:0,bench:0,lamp:0},triangles=0,colliders=0,current=null;
const sandbox={Math,wcLocalMetadata:{expansion:{parks:data.parks}},wcLocalNewCityActive:()=>true,wcAssetHash:()=>.42,wcLocalGridInsert:(t,f)=>{t.colliders.push(f);colliders++;},
 wcRegisterTree:(m,x,y,z,id,h)=>{assert(x>=current.bounds[0]&&x<current.bounds[2]&&z>=current.bounds[1]&&z<current.bounds[3]);props.tree++;},
 wcRegisterStreetFurniture:(m,kind,x,y,z)=>{assert(x>=current.bounds[0]&&x<current.bounds[2]&&z>=current.bounds[1]&&z<current.bounds[3]);props[kind]++;}};
const ctx=vm.createContext(sandbox);vm.runInContext("let wcExpandedParkMeta=null,wcExpandedParkSegments=[],wcExpandedParkGrid=new Map();\n"+decl.get('WC_TREE_TRUNK_SPAN')+'\n'+decl.get('WC_TREE_TRUNK_HULL')+'\n'+names.map(x=>decl.get(x)).join('\n'),ctx);
for(let x=-4;x<2;x++)for(let z=-3;z<4;z++){
 const t={bounds:[x*512,z*512,(x+1)*512,(z+1)*512],wcTrees:[],wcLamps:[],colliders:[]};current=t;ctx.t=t;
 ctx.m={tri:(a,b,c,color,mat)=>{assert.equal(mat,33.5);for(const q of [a,b,c])assert(q[0]>=t.bounds[0]-1e-6&&q[0]<=t.bounds[2]+1e-6&&q[2]>=t.bounds[1]-1e-6&&q[2]<=t.bounds[3]+1e-6);assert(Math.abs((b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0]))>1e-8);triangles++;}};
 vm.runInContext('for(const _ of wcExpandedParkBuild(t,m)){}',ctx);
}
for(const p of data.parks){for(const path of p.paths){ctx.q=path.pts[0];assert(vm.runInContext('wcExpandedParkPathAt(q[0],q[1])',ctx));}ctx.q=p.center;assert(vm.runInContext('wcExpandedParkAt(q[0],q[1])&&!wcExpandedParkPathAt(q[0],q[1])',ctx));}
assert.deepEqual(props,{tree:140,bench:36,lamp:36});assert(triangles>=390&&colliders>=212);console.log('PASS actual park source tile builder',props,triangles,'clipped path triangles',colliders,'collider rows, source path mask clear grass');
