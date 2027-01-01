const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib'),path=require('node:path');
const root=process.env.WC_TEST_ASSETS||__dirname;
const source=fs.readFileSync(process.argv[2]||path.join(root,'main_fit.js'),'utf8');
const a=source.indexOf('const wcMoreSourceFits='),b=source.indexOf('const wcMoreSpecial=',a);assert(a>=0&&b>a);
assert(source.includes('uniform vec3 wcWheelFit[4]'));assert(source.includes('p.x<0.?wcWheelFit[0]:wcWheelFit[1]'));assert(source.includes('p.x<0.?wcWheelFit[2]:wcWheelFit[3]'));assert(source.includes('wcWheelFitOn>.5?hub:'));assert(source.includes('w.spin+d/wcMoreSourceWheelRadius(o)'));
let calls=[];const ctx=vm.createContext({Math,Float32Array,console,wcMoreSourceKey:c=>c.key,wcVehicleUpload:b=>({fitted:new Float32Array(b.v),wcGlass:{}}),gl:{uniform1f:(u,v)=>calls.push([u,v]),uniform3fv:(u,v)=>calls.push([u,[...v]])},U:{wcWheelFitOn:'on','wcWheelFit[0]':'axles'}});
vm.runInContext(source.slice(a,b)+'\nthis.fit=wcMoreUploadFitted;this.data=wcMoreSourceFits;this.bindFit=wcMoreBindWheelFit;this.radius=wcMoreSourceWheelRadius;',ctx);
const registry=JSON.parse(fs.readFileSync(path.join(root,'wc_author_car_registry.json'))),manifest=Object.entries(registry).map(([key,v])=>({key,sha256:v.fit.sha256,triangles:v.lods.near.triangles})),mids=Object.entries(registry).map(([key,v])=>({key,triangles:v.lods.mid.triangles}));
let checked=0,contacts=0,roofCount=0,maxRollLift=0,fitMs=0;
for(const m of manifest){
 const F=ctx.data[m.key];assert.equal(F.sha256,m.sha256);assert(F.dimensions[2]>4.299&&F.dimensions[2]<4.301);
 for(const level of ['near','mid']){
  const t=level==='near'?m.triangles:mids.find(q=>q.key===m.key).triangles,raw=zlib.gunzipSync(fs.readFileSync(path.join(root,'wc_newcar_'+m.key+'_uv_'+level+'.bin.gz'))),d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),ext=t*3*15,a=[];
  for(let i=0;i<ext;i+=15)a.push(d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint16(i+9,true)/65535,d.getUint16(i+11,true)/65535,-1,d.getUint16(i+13,true)*.01);
  for(let i=ext;i<raw.length;i+=14)a.push(d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,0);
  const input=new Float32Array(a),ts=performance.now(),model=ctx.fit({v:input},m.key,t*3),v=model.fitted;fitMs+=performance.now()-ts;
  assert.equal(model.wcMoreFit,F);assert(model.wcGlass.wcMoreFit===F);assert(v.every(Number.isFinite));assert.equal(input.length,v.length);
  assert(input.every((x,i)=>x===model.cc99Vertices[i]),'standardized source snapshot retained only for worker damage');
  const box=[Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity],wheels=[[],[],[],[]];
  for(let i=0;i<v.length;i+=10){
   for(const j of [6,7,8])assert.equal(v[i+j],input[i+j],'source UV/color unchanged');
   if(i<t*30){for(let j=0;j<3;j++){box[j]=Math.min(box[j],v[i+j]);box[j+3]=Math.max(box[j+3],v[i+j]);}
    if(input[i+9]>=99){const x=input[i],back=input[i+9]>=199,w=(back?0:2)+(x<0?0:1);wheels[w].push([v[i],v[i+1],v[i+2]]);}
   }else{assert(Math.abs(v[i])<F.dimensions[0]*.5-.02&&v[i+1]<F.dimensions[1]&&Math.abs(v[i+2])<2.1,'actual cabin vertex outside body');}
  }
  for(const i of model.wcMoreRoofMask){assert(i<t*30);assert(v[i+9]===0&&v[i+19]===0&&v[i+29]===0);assert(input[i+9]>4.006&&input[i+9]<4.045);roofCount++;}
  for(let j=0;j<3;j++)assert(Math.abs(box[j+3]-box[j]-F.dimensions[j])<(level==='near'?.002:.070),m.key+' '+level+' fitted silhouette dimension '+j);
  for(let j=0;j<4;j++){const row=F.wheels[j],w=wheels[j];assert(w.length>50);const box=[Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity];for(const p of w)for(let k=0;k<3;k++){box[k]=Math.min(box[k],p[k]);box[k+3]=Math.max(box[k+3],p[k]);}for(let k=0;k<3;k++)assert(Math.abs((box[k]+box[k+3])*.5-(F.wheelBounds?(F.wheelBounds[j][0][k]+F.wheelBounds[j][1][k])*.5:row[k]))<(level==='near'?.0015:.018),m.key+' '+level+' fitted actual wheel '+j+' axis '+k);
   // Original source tyre is almost circular. Check real rolling contact
   // remains near its authored ground plane, using the exact GLSL pivot.
   for(let k=0;k<24;k++){const a=k*Math.PI/12,C=Math.cos(a),S=Math.sin(a),minY=Math.min(...w.map(p=>row[1]+(p[1]-row[1])*C-(p[2]-row[2])*S));maxRollLift=Math.max(maxRollLift,Math.abs(minY-box[1]));assert(Math.abs(minY-box[1])<.045,m.key+' rolling wheel separates from source ground '+minY);contacts++;}
  }
  checked++;
 }
 assert(Math.abs(ctx.radius({key:m.key})-F.wheels.reduce((s,w)=>s+.355*w[4],0)/4)<1e-8);
}
calls=[];ctx.bindFit({});ctx.bindFit({});assert.deepEqual(calls,[['on',0]]);ctx.bindFit({wcMoreFit:ctx.data.fastback});assert.equal(calls.length,3);assert.deepEqual(calls[2][1],[...new Float32Array(ctx.data.fastback.wheels.flatMap(w=>w.slice(0,3)))]);for(let i=0;i<100;i++)ctx.bindFit({wcMoreFit:ctx.data.fastback});assert.equal(calls.length,3);ctx.bindFit({});for(let i=0;i<100;i++)ctx.bindFit({});assert.equal(calls.length,4);
console.log('PASS',checked,'actual UV meshes, model-specific dimensions, cabin fit,',contacts,'rolling contact angles, max original contact change',maxRollLift.toFixed(4)+'m,',roofCount,'protected roof triangles, cached GL pivot updates; CPU fit total',fitMs.toFixed(0)+'ms (not gameplay FPS)');

// Actual emitted passenger/driver fitting must follow the fitted source roof,
// seat cushion, floor and lateral width, not the pre-correction envelope.
const ca=source.indexOf('const wcCabinHumanBounds='),cb=source.indexOf('const wcBodyRest=',ca);assert(ca>=0&&cb>ca);
const occ=vm.createContext({console,Math,performance:{now:()=>1},window:{},car:null,quality:3,fps:50,wcOriginalEye:[0,0,0],wcMoreVehicleFit:k=>ctx.data[k],wcMoreSourceKey:c=>c.key,carLightPoint:(c,x,z)=>({x:c.x+x,z:c.z+z})});
vm.runInContext(source.slice(ca,cb)+'\nthis.fit=wcTrafficCabinFit;this.config=wcTrafficCabins;this.bounds={...wcCabinHumanBounds,...wcGeoLeadCabinBounds};',occ);
let cabinFits=0;
for(const [key,q] of Object.entries(occ.config)){const F=ctx.data[key],[sx,sy,ox]=F.body;for(const [name,B] of Object.entries(occ.bounds))for(let i=0;i<F.seatCount;i++){
 const f=occ.fit(key,{name},{i}),p=B[i===0?0:1],rear=i>=2,ceil=q[rear?6:5]*sy,cushion=q[rear?4:3]*sy;
 assert(f.y+p[1]*f.size[1]<=ceil-.0277,key+' head beyond fitted roof');
 assert(f.y+p[0]*f.size[1]>=cushion-.0002,key+' pelvis below fitted cushion');
 assert(f.size[0]*p[2]<=q[8]*sx+.0002,key+' body beyond fitted side');
 assert(Math.abs(f.x-((i===0||i===2?1:-1)*q[0]*sx+ox))<.00001);
 assert(ceil<F.dimensions[1],key+' source roof height');
 cabinFits++;
}}
console.log('PASS',cabinFits,'actual passenger and driver fit poses on model-specific source cabin dimensions');
