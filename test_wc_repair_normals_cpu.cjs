// Actual source house triangles; exact Float32 normal repair and counts.
// node test_wc_repair_normals_cpu.cjs [generated engine JS]
const assert=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib'),crypto=require('node:crypto'),vm=require('node:vm');
const src=fs.readFileSync('wc_house_access.js','utf8');const pick=s=>{const a=s.indexOf('function wcRepairNormals('),b=s.indexOf('\n}',a);assert(a>=0&&b>a);return s.slice(a,b+2);};
const old=`function wcRepairNormals(v){
 let repaired=0;
 for(let i=0;i<v.length;i+=30){
  const ax=v[i+10]-v[i],ay=v[i+11]-v[i+1],az=v[i+12]-v[i+2],bx=v[i+20]-v[i],by=v[i+21]-v[i+1],bz=v[i+22]-v[i+2],nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,L=Math.hypot(nx,ny,nz);
  for(let j=i;j<i+30;j+=10)if(Math.hypot(v[j+3],v[j+4],v[j+5])<.01){v[j+3]=L>1e-8?nx/L:0;v[j+4]=L>1e-8?ny/L:1;v[j+5]=L>1e-8?nz/L:0;repaired++;}
 }
 return repaired;
}`;
const next=pick(src);if(process.argv[2])assert.equal(pick(fs.readFileSync(process.argv[2],'utf8')),next,'actual engine function differs');
function runner(body){let calls=0;const m=Object.create(Math);m.hypot=(...a)=>{calls++;return Math.hypot(...a);};const c=vm.createContext({Math:m});vm.runInContext(body+'\nthis.repair=wcRepairNormals;',c);return {run:v=>c.repair(v),count:()=>calls};}
const A=runner(old),B=runner(next),bytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));const dv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),L=dv.getUint32(0,true),meta=JSON.parse(bytes.subarray(4,4+L)),start=4+L;
const hash=crypto.createHash('sha256');let houses=0,vertices=0,triangles=0,repaired=0;
function match(v){const a=v.slice(),b=v.slice(),r0=A.run(a),r1=B.run(b);assert.equal(r0,r1);assert.equal(Buffer.compare(Buffer.from(a.buffer,a.byteOffset,a.byteLength),Buffer.from(b.buffer,b.byteOffset,b.byteLength)),0);return {a,b,r:r0};}
for(const o of meta){if(o.kind!=='house')continue;houses++;vertices+=o.count;triangles+=o.count/3;const v=new Float32Array(o.count*10);
 for(let i=0;i<o.count;i++){const p=start+o.offset+i*13,q=i*10;for(let k=0;k<3;k++){v[q+k]=dv.getUint16(p+k*2,true)*o.span[k]/65535-(k===1?0:o.span[k]*.5);v[q+3+k]=dv.getInt8(p+6+k)/127;v[q+6+k]=dv.getUint8(p+9+k)/255;assert.equal(v[q+3+k],0,'actual source normal not zero');}v[q+9]=dv.getUint8(p+12);}
 const r=match(v);repaired+=r.r;hash.update(Buffer.from(r.a.buffer));
 // Already-repaired meshes remain bit-identical on repeated repair and
 // provide real valid-normal cases (nonzero vectors).
 const r2=match(r.a);assert.equal(r2.r,0);
}
assert.equal(houses,27);assert.equal(vertices,363906);assert.equal(triangles,121302);assert.equal(repaired,vertices);
const warm={old:A.count(),next:B.count()};assert.equal(warm.old,triangles*8);assert.equal(warm.next,triangles*4); // total incl valid warm pass
// Isolated cold count on real house triangles computed separately.
const coldA=runner(old),coldB=runner(next);for(const o of meta){if(o.kind!=='house')continue;const v=new Float32Array(o.count*10);for(let i=0;i<o.count;i++)for(let k=0;k<3;k++)v[i*10+k]=dv.getUint16(start+o.offset+i*13+k*2,true)*o.span[k]/65535-(k===1?0:o.span[k]*.5);coldA.run(v.slice());coldB.run(v.slice());}
assert.equal(coldA.count(),triangles*4);assert.equal(coldB.count(),triangles);
// Mixed valid/zero/tiny/threshold normals, signed zero, nonfinite values,
// exact degenerate and nearly degenerate source coordinates.
let synthetic=0;const vectors=[[0,0,0],[-0,0,-0],[.001,.002,.003],[.01,0,0],[.009999,0,0],[.010001,0,0],[0,1,0],[.3,.4,.8],[NaN,0,0],[Infinity,0,0]];
for(const n0 of vectors)for(const n1 of vectors)for(const n2 of vectors)for(const xyz of [[[0,0,0],[1,0,0],[0,0,1]],[[0,0,0],[0,0,0],[0,0,0]],[[0,0,0],[1e-5,0,0],[0,0,1e-5]],[[0,0,-0],[-0,0,-1],[0,1,0]]]){const v=new Float32Array(30);for(let i=0;i<3;i++){v.set(xyz[i],i*10);v.set([n0,n1,n2][i],i*10+3);v.set([.03,.82,.39,4.12],i*10+6);}match(v);synthetic++;}
console.log('PASS bit-exact real source normal repairs',JSON.stringify({houses,vertices,triangles,repaired,synthetic,sha:hash.digest('hex'),cold:{old:coldA.count(),next:coldB.count()},warm}));
