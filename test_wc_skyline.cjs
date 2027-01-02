/* Exercise actual emitted source massing and LOD mesh generator. No fake render/FPS. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8'),rows=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const pick=(name)=>{const a=source.indexOf('function '+name+'(');assert(a>=0,name);let b=source.indexOf('{',a),depth=1;for(b++;b<source.length&&depth;b++){if(source[b]==='{')depth++;else if(source[b]==='}')depth--;}assert.equal(depth,0,name);return source.slice(a,b)};
const families=source.slice(source.indexOf('const WC_ARCH_FAMILIES='),source.indexOf('function wcArchitecturalStyle('));
const funcs=['wcArchitecturalStyle','wcLocalMassing','wcArchShape','wcArchTag','wcArchAlt','wcTowerShape','wcTowerSource','wcTowerSeed','wcTowerVariant','wcTowerLODEmit','wcAssetHash'].map(pick).join('\n');
const context=vm.createContext({rows,assert,console});vm.runInContext(families+funcs+`
let far=0,tall=0,maxDetail=0,maxHeight=0,allSource=0,roofCount=0,offsetTowers=0,steppedTowers=0;const roofs=new Set(),towerShapes=new Set();
for(const r of rows){const [id,x,z,a,w,h,d,owned,added,lotId,zone,assetProfile]=r;
 const f={id,x,z,a,w,h,d,owned,added,lotId,zone,assetProfile,wcEntry:null},parts=wcLocalMassing(f);assert(parts.length>=1&&parts.length<=4);
 if(h>=80){if(parts.length>=3)steppedTowers++;if(parts.some(p=>Math.hypot(p.x-x,p.z-z)>.1))offsetTowers++;towerShapes.add(parts.map(p=>[Math.round(p.w/w*100),Math.round(p.d/d*100),Math.round(p.h/h*100)].join(',')).join('|'));}
 assert.equal(parts[0].y,0);assert(Math.abs(parts.at(-1).y+parts.at(-1).h-h)<1e-8);
 const c=Math.cos(a),s=Math.sin(a);let peak=0;
 for(const o of parts){assert(o.w<=w&&o.d<=d&&o.h>0&&o.y>=0);assert(['urban','factory'].includes(wcTowerSource(o)));
  const out=[];wcTowerLODEmit(out,o,true);assert([6,10,18].includes(out.length/30),'bounded far triangles per massing part');far+=out.length/30;if(o.roofType){roofCount++;roofs.add(o.roofType);const near=[];wcTowerLODEmit(near,o,false);assert.deepEqual(near,out,'exact same roof mesh near/far');assert(out.some((v,i)=>i%10===4&&v>0.15&&v<.999),'sloped surface normals');}
  for(let i=0;i<out.length;i+=10){const dx=out[i]-x,dz=out[i+2]-z,u=c*dx-s*dz,v=s*dx+c*dz;assert(Math.abs(u)<=w/2+1e-6&&Math.abs(v)<=d/2+1e-6&&out[i+1]>=-1e-6&&out[i+1]<=h+1e-6);peak=Math.max(peak,out[i+1]);assert(Number.isFinite(out[i+9]));}
  if(h>=80&&!o.roofType){const detail=[];wcTowerLODEmit(detail,o,false);assert(detail.length%30===0&&detail.every(Number.isFinite));const [nx,nz,F]=wcTowerShape(o);assert(nx<=6&&nz<=6&&F<=64);assert.equal(detail.length/30,4*(nx+nz)*F+2);maxDetail=Math.max(maxDetail,detail.length/30);allSource+=detail.length/30;}
 }
 assert(Math.abs(peak-h)<1e-6,'actual roof reaches effective height');maxHeight=Math.max(maxHeight,peak);if(h>=80)tall++;
}
assert.equal(tall,103);assert(maxHeight>=134);assert(far<=7314*22);assert(roofCount>800&&roofs.size===3);assert(steppedTowers===103&&offsetTowers>80&&towerShapes.size>80);assert(maxDetail<3200);
console.log('PASS actual authored source LOD all',rows.length,'lots, far triangles',far,'tall',tall,'max single massing detail triangles',maxDetail,'tall source detail samples',allSource,'roof height',maxHeight,'sloped roofs',roofCount,[...roofs],'stepped towers',steppedTowers,'offset tower forms',offsetTowers,'distinct tower silhouettes',towerShapes.size);
`,context);
