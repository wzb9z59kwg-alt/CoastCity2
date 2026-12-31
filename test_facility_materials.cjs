const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const cp=require('child_process');
function actualFixture(file){return cp.execFileSync('python',['-c',`import sys
import wc_new_city_tiles as d
w=d.world()
name=sys.argv[1]
if name=='airport_terminal.bin':
 data=d.route('/api/wc-new-city/airport/2/4')[1]
elif name=='airport_runway.bin':
 data=b''.join(d.route(f'/api/wc-new-city/airport/{x}/{z}')[1] for x,z in [(1,1),(3,2),(3,3)])
elif name=='harbor.bin':
 data=b''.join(d.route(f'/api/wc-new-city/landmark/harbor/{x}/{z}')[1] for x,z in w.harbor['tiles'])
else:raise ValueError(name)
sys.stdout.buffer.write(data)`,file],{cwd:__dirname,maxBuffer:40*1024*1024});}
const src=fs.readFileSync(process.argv[2]||path.join(__dirname,'wc_local_world.js'),'utf8');
const i=src.indexOf('const wcFacilityRGB='),j=src.indexOf('function wcFacilityMeshFast(',i);
const c=vm.createContext({});vm.runInContext(src.slice(i,j)+'\nthis.decode=wcFacilityVertices;this.classify=wcFacilityMaterial;',c);
const classify=c.classify;
function tag(...p){return +classify(...p).toFixed(2);}
assert.equal(tag('airport',102,125,77,1,100,0,.1,.05,0,0),6.12);
assert.equal(tag('airport',43,51,54,1,100,0,.1,.05,0,0),32.2);
assert.equal(tag('airport',248,248,241,1,100,.1,.1,.1,0,0),0);
assert.equal(tag('airport',252,210,43,1,100,.1,.1,.1,0,0),0);
assert.equal(tag('airport',212,52,52,1,100,.1,.1,.1,0,0),0);
assert.equal(tag('airport',89,136,144,0,8,2,5,3.5,50,-100),4.37);
assert.equal(tag('airport',89,136,144,.2,.3,1.3,1.6,1.45,50,-100),0);
assert.equal(tag('harbor',10,64,87,1,100,-.90,-.90,-.90,0,0),7.15);
assert.equal(tag('harbor',10,64,87,1,100,-2.4,-2.4,-2.4,0,0),0);
assert.equal(tag('harbor',214,87,15,0,2,4,6,5,0,0),33.75);
assert.equal(tag('park',102,125,77,1,100,0,.1,.05,0,0),0);
let aggregate={};
for(const [kind,file,ax,az] of [['airport','airport_terminal.bin',1173,2415],['airport','airport_runway.bin',1173,2415],['harbor','harbor.bin',680,-85.33]]){
 const q=actualFixture(file),ab=q.buffer.slice(q.byteOffset,q.byteOffset+q.byteLength),d=new DataView(ab),start=performance.now();
 const out=c.decode(ab,ax,az,kind),n=d.byteLength/21,counts={},areas={};
 assert.equal(out.length,n*30);
 for(let i=0;i<n;i++){
  const k=i*30,j=i*21,mat=+out[k+9].toFixed(2);
  assert(![4.01,4.02,4.03,4.04].includes(mat));
  assert.equal(out[k+9],out[k+19]);assert.equal(out[k+9],out[k+29]);
  counts[mat]=(counts[mat]||0)+1; aggregate[mat]=(aggregate[mat]||0)+1;
  for(let v=0;v<3;v++){
   assert.equal(out[k+v*10],Math.fround(d.getInt16(j+v*6,true)/10+ax));
   assert.equal(out[k+v*10+1],Math.fround(d.getInt16(j+v*6+2,true)/100));
   assert.equal(out[k+v*10+2],Math.fround(d.getInt16(j+v*6+4,true)/10+az));
   for(let C=0;C<3;C++)assert.equal(out[k+v*10+6+C],Math.fround(d.getUint8(j+18+C)/255));
  }
  const u=[out[k+10]-out[k],out[k+11]-out[k+1],out[k+12]-out[k+2]],v=[out[k+20]-out[k],out[k+21]-out[k+1],out[k+22]-out[k+2]],area=Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])/2;
  areas[mat]=(areas[mat]||0)+area;
 }
 console.log(file,n,'triangles',Math.round(performance.now()-start)+'ms incl full checks',counts,'area',Object.fromEntries(Object.entries(areas).map(([k,v])=>[k,Math.round(v)])));
}
for(const mat of [0,32.2,33.57,33.75,4.37,6.12,7.15])assert(aggregate[mat]>0,'missing material '+mat);
console.log('PASS all source XYZ/RGB preserved, original opaque tags, valid classifications on actual largest terminal, runway and complete harbor');
