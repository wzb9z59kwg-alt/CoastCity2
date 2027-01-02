/* Exercise actual emitted source massing and LOD mesh generator. No fake render/FPS. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8'),rows=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const pick=(name)=>{const a=source.indexOf('function '+name+'(');assert(a>=0,name);let b=source.indexOf('{',a),depth=1;for(b++;b<source.length&&depth;b++){if(source[b]==='{')depth++;else if(source[b]==='}')depth--;}assert.equal(depth,0,name);return source.slice(a,b)};
const families=source.slice(source.indexOf('const WC_ARCH_FAMILIES='),source.indexOf('function wcArchitecturalStyle('));
const funcs=['wcArchitecturalStyle','wcLocalMassing','wcArchShape','wcArchTag','wcArchAlt','wcTowerShape','wcTowerSource','wcTowerSeed','wcTowerVariant','wcTowerLODEmit','wcAssetHash'].map(pick).join('\n');
const context=vm.createContext({rows,assert,console});vm.runInContext(families+funcs+`
let far=0,tall=0,maxDetail=0,maxHeight=0,allSource=0;
for(const r of rows){const [id,x,z,a,w,h,d,owned,added,lotId,zone,assetProfile]=r;
 const f={id,x,z,a,w,h,d,owned,added,lotId,zone,assetProfile,wcEntry:null},parts=wcLocalMassing(f);assert(parts.length===1||parts.length===2);
 assert.equal(parts[0].y,0);assert(Math.abs(parts.at(-1).y+parts.at(-1).h-h)<1e-8);
 const c=Math.cos(a),s=Math.sin(a);let peak=0;
 for(const o of parts){assert(o.w<=w&&o.d<=d&&o.h>0&&o.y>=0);assert(['urban','factory'].includes(wcTowerSource(o)));
  const out=[];wcTowerLODEmit(out,o,true);assert.equal(out.length,10*30,'constant 10 far tris per massing part');far+=out.length/30;
  for(let i=0;i<out.length;i+=10){const dx=out[i]-x,dz=out[i+2]-z,u=c*dx-s*dz,v=s*dx+c*dz;assert(Math.abs(u)<=w/2+1e-6&&Math.abs(v)<=d/2+1e-6&&out[i+1]>=-1e-6&&out[i+1]<=h+1e-6);peak=Math.max(peak,out[i+1]);assert(Number.isFinite(out[i+9]));}
  if(h>=80){const detail=[];wcTowerLODEmit(detail,o,false);assert(detail.length%30===0&&detail.every(Number.isFinite));const [nx,nz,F]=wcTowerShape(o);assert(nx<=6&&nz<=6&&F<=64);assert.equal(detail.length/30,4*(nx+nz)*F+2);maxDetail=Math.max(maxDetail,detail.length/30);allSource+=detail.length/30;}
 }
 assert(Math.abs(peak-h)<1e-6,'actual roof reaches effective height');maxHeight=Math.max(maxHeight,peak);if(h>=80)tall++;
}
assert.equal(tall,103);assert(maxHeight>=134);assert(far<=7314*20);assert(maxDetail<3200);
console.log('PASS actual authored source LOD all',rows.length,'lots, far triangles',far,'tall',tall,'max single massing detail triangles',maxDetail,'tall source detail samples',allSource,'roof height',maxHeight);
`,context);
