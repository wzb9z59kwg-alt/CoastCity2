const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');const src=fs.readFileSync(0,'utf8');
const part=(a,b)=>{let x=src.indexOf(a),y=src.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return src.slice(x,y)};
const reg=JSON.parse(fs.readFileSync('wc_author_car_registry.json','utf8')),geo=JSON.parse(fs.readFileSync('wc_sv_plate_geometry.json','utf8'));
const modelSrc=part('const wcSVPlateGeometry=','function wcMoreVehicleDecode(');
const glcalls=[];const q={console,Math,Number,Map,Set,WeakMap,cars:[],prog:{},gl:{getUniformLocation:(p,n)=>n,uniform4f:(...a)=>glcalls.push(a),uniform1f:(...a)=>glcalls.push(a)},wcAuthorHash:(s)=>{let n=2166136261;for(const c of String(s))n=Math.imul(n^c.charCodeAt(0),16777619)>>>0;return n}};
vm.createContext(q);vm.runInContext(modelSrc+'\nthis.plate=wcSVPlateFor;this.tag=wcSVPlateTag;this.bind=wcSVPlateBind;',q);
const seen=new Set(),owners=[];
for(let i=0;i<8000;i++){let c={x:1,z:2,a:0,wcSourceModel:'fastback'};let n=q.plate(c);assert(n>=10000&&n<=99999);assert(!seen.has(n));seen.add(n);c.x+=100;c.mode='player';c.wcSourceModel='supercar';assert.equal(q.plate(c),n);c.mode='park';assert.equal(q.plate(c),n);}
for(let i=0;i<100;i++){let c={x:i,z:1,a:0,vehicleId:'geo-'+i};let n=q.plate(c);assert(!seen.has(n));seen.add(n);assert.equal(q.plate({vehicleId:c.vehicleId,x:i+50,z:9}),n);}
let own={ownedId:'owned123',x:0,z:0};let n=q.plate(own);assert.equal(q.plate({ownedId:'owned123',x:10,z:200}),n);
q.bind({wcSVPlate:62736});q.bind({wcSVPlate:62736});q.bind({wcSVPlate:12345});assert.deepEqual(glcalls,[['wcSVPlateDigits',6,2,7,3],['wcSVPlateLast',6],['wcSVPlateDigits',1,2,3,4],['wcSVPlateLast',5]]);
q.prog={reloaded:true};q.bind({wcSVPlate:12345});assert.equal(glcalls.length,6);q.window={wcV3AvatarCode:()=>4};const other=q.plate({ownedId:'owned123',x:10,z:200});assert.notEqual(other,n);assert.equal(q.plate({ownedId:'owned123',x:9,z:8}),other);
let marked=0,tris=0,models=0,faces=0;
for(const [k,r] of Object.entries(reg)){
 assert(geo[k]);for(const l of ['near','mid','tiny']){
  const rows=geo[k][l],isUV=l!=='tiny',file='wc_newcar_'+k+'_'+(isUV?'uv_':'body_')+l+'.bin.gz',raw=zlib.gunzipSync(fs.readFileSync(file)),count=isUV?r.lods[l].triangles:r.lods[l].fallback_triangles;
  const b={v:new Float32Array(count*30)},size=isUV?15:14;
  for(let i=0;i<count*3;i++){let j=i*size,a=i*10;b.v[a]=raw.readInt16LE(j)*.001;b.v[a+1]=raw.readInt16LE(j+2)*.001;b.v[a+2]=raw.readInt16LE(j+4)*.001;b.v[a+3]=raw.readInt8(j+6)/127;b.v[a+4]=raw.readInt8(j+7)/127;b.v[a+5]=raw.readInt8(j+8)/127;b.v[a+6]=isUV?raw.readUInt16LE(j+9)/65535:raw[j+9]/255;b.v[a+7]=isUV?raw.readUInt16LE(j+11)/65535:raw[j+10]/255;b.v[a+8]=isUV?-1:raw[j+11]/255;b.v[a+9]=raw.readUInt16LE(j+size-2)*.01;}
  const old=b.v.slice(),set=new Set(rows.map(r=>r[0]));q.tag(b,k,l);assert(rows.length===2||rows.length===4);faces+=rows.length/2;models++;
  for(let i=0;i<count*3;i++){let a=i*10;for(let j=0;j<6;j++)assert.equal(old[a+j],b.v[a+j]);if(set.has(Math.floor(i/3))){assert.equal(b.v[a+9],38.125);assert.equal(b.v[a+8],.25);assert(b.v[a+6]>=0&&b.v[a+6]<=1&&b.v[a+7]>=0&&b.v[a+7]<=1);marked++;}else for(let j=6;j<10;j++)assert.equal(old[a+j],b.v[a+j]);}
  tris+=count;
 }
}
console.log(JSON.stringify({genuineFamilies:Object.keys(reg).length,sourceMeshes:models,actualPlateFaces:faces,markedVertices:marked,unchangedGeometryTriangles:tris,uniqueRegistrationCases:8101,sourceDrawCallsAdded:0}));
