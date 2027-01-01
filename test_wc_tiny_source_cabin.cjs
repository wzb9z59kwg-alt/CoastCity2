const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict'),crypto=require('node:crypto');
// Actual installed tiny source decoder + the original Mint CC0 near-pack
// interior components. CPU data/mesh checks, not a GPU or passenger test.
const root=process.env.WC_TEST_ASSETS||__dirname,src=process.env.WC_TEST_SOURCE||__dirname;
const manifest=JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'),'utf8'));
const modelManifest=Object.fromEntries(manifest.vehicles.map(r=>[r.key,r]));
const seat=manifest.interiors.find(r=>r.source==='car-front-seat.glb').triangles,dash=manifest.interiors.find(r=>r.source==='car-interior-dashboard.glb').triangles;
const keys=['black','classic','luxury','sport','hyper','van','sedan','suv'];
const floatRow=(d,i)=>[d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,d.getUint16(i+12,true)*.01];
const close=(a,b,n)=>assert(Math.abs(a-b)<1e-6,n+': '+a+' vs '+b);
function test(s,name){
 const oldCabins=s.match(/const wcTrafficCabins=\{[^;]+\};/);
 const a=s.indexOf('// CC0 Mint source meshes:'),b=s.indexOf('function modelForCar(o){let levels=damageLevels(o);',a);
 if(a>=0&&b>a)s=s.slice(a,b);
 let boxes=[],uploads=0;
 class Mesh{
  constructor(){this.v=[];}
  box(...args){boxes.push(args);for(let i=0;i<36*10;i++)this.v.push(0);} // count existing thin underfloor only
  ell(){}
 }
 const fixture={Mesh,Math,Float32Array,Uint8Array,DataView,console,wcCabinDetail(){},wcVehicleUpload:b=>{uploads++;return {cc99Vertices:new Float32Array(b.v)};}};
 const ctx=vm.createContext(fixture);
 vm.runInContext((oldCabins?oldCabins[0]+'\n':'')+s+'\nthis.decode=wcMoreVehicleDecode;this.bank=typeof wcMoreTinyCabinBank===\'undefined\'?null:wcMoreTinyCabinBank;this.deform=wcMoreDeform;',ctx);
 let totalSeats=0,totalTris=0,maxExtra=0;
 for(const key of keys){
  const packed=zlib.gunzipSync(fs.readFileSync(path.join(root,'wc_morecar_'+key+'_tiny.bin.gz'))),data=packed.buffer.slice(packed.byteOffset,packed.byteOffset+packed.length),d=new DataView(data);
  boxes=[];uploads=0;const m=ctx.decode(data,key,'tiny'),ext=m.wcMoreExteriorVertices*10;
  assert.equal(uploads,1,key+' one original car mesh upload');
  assert.equal(boxes.length,1,key+' only existing underfloor compatibility box, no fake seats');
  assert.equal(m.wcMoreExteriorVertices,packed.length/14,key+' original source exterior count');
  for(let i=0,j=0;i<packed.length;i+=14,j+=10)for(let k=0;k<10;k++)close(m.cc99Vertices[j+k],Math.fround(floatRow(d,i)[k]),key+' source exterior unchanged');
  const row=ctx.bank[key],seats=['sport','hyper'].includes(key)?2:4;assert(row.parts.length===seats+1);
  const orig=fs.readFileSync(path.join(root,'wc_texcar_'+key+'_near.bin.gz')),origHash=crypto.createHash('sha256').update(orig).digest('hex');
  assert.equal(row.sha256,origHash);assert.equal(origHash,modelManifest[key].mesh_sha256);
  const cabin=zlib.gunzipSync(orig).subarray(modelManifest[key].triangles*45),bank=Buffer.from(row.data,'base64'),bd=new DataView(bank.buffer,bank.byteOffset,bank.length);
  assert.equal(cabin.length,(seats*seat+dash)*42);assert.equal(bank.length,row.parts.reduce((n,x)=>n+x,0)*42);
  assert.equal(m.cc99Vertices.length,ext+360+bank.length/14*10,'exact compact cabin in same original car mesh');
  const cabinTri=bank.length/42;assert(cabinTri<=150);maxExtra=Math.max(maxExtra,cabinTri+12-(12+seats*24));totalTris+=cabinTri;
  close(boxes[0][1]+boxes[0][4]/2,row.floor*.001,'underfloor top just below source seat base');
  let off=0,originalOff=0;
  for(let p=0;p<seats+1;p++){
   const count=p<seats?seat:dash,part=cabin.subarray(originalOff,originalOff+count*42),set=new Set();
   const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity],qlo=[Infinity,Infinity,Infinity],qhi=[-Infinity,-Infinity,-Infinity];
   const pd=new DataView(part.buffer,part.byteOffset,part.length);
   for(let i=0;i<part.length;i+=14){set.add(part.subarray(i,i+14).toString('hex'));for(let j=0;j<3;j++){const v=pd.getInt16(i+2*j,true);lo[j]=Math.min(lo[j],v);hi[j]=Math.max(hi[j],v);}}
   assert(row.parts[p]>=12,key+' each source seat/dashboard survives');
   for(let i=off;i<off+row.parts[p]*42;i+=14){
    assert(set.has(bank.subarray(i,i+14).toString('hex')),key+' compact component vertex is exact original source sample');
    for(let j=0;j<3;j++){const v=bd.getInt16(i+2*j,true);qlo[j]=Math.min(qlo[j],v);qhi[j]=Math.max(qhi[j],v);}
    for(let j=0;j<10;j++)close(m.cc99Vertices[ext+360+i/14*10+j],Math.fround(floatRow(bd,i)[j]),key+' source cabin sample reaches actual decoder');
   }
   for(let j=0;j<3;j++){assert(Math.abs(lo[j]-qlo[j])<=22&&Math.abs(hi[j]-qhi[j])<=22,key+' compact source seat envelope');}
   if(p<seats){totalSeats++;assert(qhi[1]-qlo[1]>=500&&qhi[2]-qlo[2]>=400,key+' cushion/backrest profile survives');assert(qlo[1]>=row.floor-22);}
   off+=row.parts[p]*42;originalOff+=count*42;
  }
  // Body crush deforms only original exterior, not the occupant support or
  // neutral source cabin materials. Actual source geometry remains intact.
  const v=m.cc99Vertices,damaged=ctx.deform(v,ext,key,{levels:[4,3,2,1],flat:15,burn:false},false);
  for(let i=ext;i<v.length;i++)assert(damaged[i]===v[i],key+' compact cabin unaffected by exterior crash');
 }
 assert.equal(totalSeats,28);assert(maxExtra<=14,'hard low-LOD added triangle budget versus fitted proxy cabin');
 console.log(name,'PASS 8 original compact exterior meshes, '+totalSeats+' genuine source seats and 8 dashboards, '+totalTris+' total compact original interior triangles, max '+maxExtra+' additional tris per tiny car; unchanged exterior/neutral source samples, no proxy seats, one mesh upload, crash compatibility');
}
const args=process.argv.slice(2);if(args.length)for(const p of args)test(fs.readFileSync(p,'utf8'),path.basename(p));else test(fs.readFileSync(path.join(src,'wc_more_vehicles.js'),'utf8'),'source');
