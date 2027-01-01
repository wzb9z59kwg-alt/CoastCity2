// Extract real generated landmark mesh triangles and registered original CC0
// prop lower-body bounds. This is a geometry fixture, never a game screenshot.
const fs=require('fs'),vm=require('vm'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const actual=process.argv[3]?fs.readFileSync(process.argv[3],'utf8'):null,src=actual||fs.readFileSync('wc_local_world.js','utf8'),asset=fs.readFileSync('wc_original_assets.js','utf8'),base=actual||fs.readFileSync('index.html','utf8');
const a=base.indexOf('class Mesh{'),b=base.indexOf('\nlet bound=null;',a);assert(a>=0&&b>a);const mesh=base.slice(a,b);
const helpers=asset.slice(asset.indexOf('function wcAssetHash('),asset.indexOf('function wcOriginalLoad('))+asset.slice(asset.indexOf('function wcRegisterStreetFurniture('),asset.indexOf('// The inspected original GLBs'));
const code=src.slice(src.indexOf('const WC_PARK_BOUNDS='),src.indexOf('function wcNewCityTransferPlazas',src.indexOf('const WC_LUNA_BOUNDS=')));
const context=vm.createContext({console,Math});vm.runInContext(`const PI=Math.PI,TAU=PI*2,sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};function wcLocalNewCityActive(){return true;}function wcLocalGridInsert(t,f){t.grid.push(f);}${mesh}\n${helpers}\n${code}\nconst tile=(tx,tz)=>({z:14,tx,ty:tz,bounds:[tx*512,tz*512,(tx+1)*512,(tz+1)*512],wcTrees:[],wcLamps:[],grid:[]});const rows=[];for(const tx of [-1,0]){const t=tile(tx,-1),b=new Mesh();wcNewCityCentralPark(t,b);rows.push({kind:'park',t,b});}const t=tile(0,0),b=new Mesh();wcNewLunaAddTile(t,b);rows.push({kind:'luna',t,b});this.result={rows,loop:WC_PARK_LOOP,parkPaths:WC_PARK_PATHS,parkCenter:WC_PARK_C,lunaGreen:WC_LUNA_GREEN};`,context);
const raw=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz')),n=raw.readUInt32LE(0),start=4+n,meta=JSON.parse(raw.subarray(4,start));
function lowerBounds(reg){
 // All near/mid/far/tiny actual source LODs, transform exactly as world
 // source renderer, conservative XZ AABB of every triangle intersecting
 // pedestrian body heights (not overhead crown or lamp diffuser).
 const prefix=reg.kind==='tree'?'tree_':reg.kind==='lamp'?'street_lamp_01_':'modular_street_seating_bench';const variants=meta.filter(m=>m.name.startsWith(prefix)),out=[];assert(variants.length>=3,reg.kind);
 for(const m of variants){const sx=reg.kind==='tree'?reg.h/m.span[1]:reg.sx||1,sy=reg.kind==='tree'?sx:reg.sy||1,sz=reg.kind==='tree'?sx:reg.sz||1,c=Math.cos(reg.a||0),s=Math.sin(reg.a||0);let lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];
  for(let i=0;i<m.count;i+=3){const p=[];for(let j=0;j<3;j++){const k=start+m.offset+13*(i+j),x=(raw.readUInt16LE(k)*m.span[0]/65535-m.span[0]*.5)*sx,y=raw.readUInt16LE(k+2)*m.span[1]/65535*sy+reg.y,z=(raw.readUInt16LE(k+4)*m.span[2]/65535-m.span[2]*.5)*sz;p.push([reg.x+x*c+z*s,y,reg.z-x*s+z*c]);}if(Math.max(...p.map(v=>v[1]))<.07||Math.min(...p.map(v=>v[1]))>2.20)continue;for(const q of p){lo[0]=Math.min(lo[0],q[0]);lo[1]=Math.min(lo[1],q[2]);hi[0]=Math.max(hi[0],q[0]);hi[1]=Math.max(hi[1],q[2]);}}
  if(Number.isFinite(lo[0]))out.push([lo[0],lo[1],hi[0],hi[1],m.name]);
 }
 return out;
}
const rows=context.result.rows.map(({kind,t,b})=>{const tris=[];for(let i=0;i<b.v.length;i+=30){const p=[0,10,20].map(j=>b.v.slice(i+j,i+j+3));tris.push({p,m:b.v[i+9]});}const props=(b.wcOriginal||[]).flatMap(lowerBounds);return {kind,tile:[t.tx,t.ty],tris,props,colliders:t.grid.map(f=>f.rings[0]),audit:t.wcCentralPark||t.wcLuna};});
fs.writeFileSync(process.argv[2]||'landmark_mesh_fixture.json',JSON.stringify({rows,loop:context.result.loop,parkPaths:context.result.parkPaths,parkCenter:context.result.parkCenter,lunaGreen:context.result.lunaGreen}));console.log('PASS source landmark meshes',rows.map(r=>[r.kind,r.tile,r.tris.length,r.props.length,r.colliders.length]));
