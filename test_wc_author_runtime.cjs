const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),zlib=require('node:zlib');
const source=fs.readFileSync(process.argv[2],'utf8'),reg=JSON.parse(fs.readFileSync('wc_author_car_registry.json'));
const part=(start,end)=>{let a=source.indexOf(start),b=source.indexOf(end,a+start.length);assert(a>=0&&b>a);return source.slice(a,b);};
const plate=source.includes('const wcSVPlateGeometry=')?part('const wcSVPlateGeometry=','function wcMoreVehicleDecode('):'';
const constants=n=>{let a=source.indexOf('const '+n+'='),b=source.indexOf(';',a);assert(a>=0&&b>a);return source.slice(a,b+1);};
const ctx=vm.createContext({window:{},performance:{now:()=>1000},console,Math,Float32Array,DataView,ArrayBuffer,Map,WeakMap,Set,Mesh:class{constructor(){this.v=[]}},wcMoreVehicleFit:k=>reg[k].fit,wcMoreUploadFitted:(mesh,k,vert)=>({v:mesh.v,k,vert,wcGlass:{}}),wcMoreTinyCabin:()=>assert.fail('fabricated cabin'),wcCabinDetail:()=>assert.fail('fabricated cabin')});
vm.runInContext(['wcMoreData','wcTexCarCounts','wcTexCarMidCounts'].map(constants).join('\n')+plate+part('function wcMoreCopySourceTexture','function wcTexCarBind')+part('function wcTexCarDecode','function wcTexCarQueueMid')+part('function wcMoreVehicleDecode','// Purely visual directional deformation')+'\nthis.uv=wcTexCarDecode;this.solid=wcMoreVehicleDecode;',ctx);
const raw=(k,s)=>{let b=zlib.gunzipSync(fs.readFileSync('wc_newcar_'+k+'_'+s+'.bin.gz'));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);};
const cache=new Map();
for(const [k,r] of Object.entries(reg)) for(const l of ['near','mid','tiny']){
 const tex={texture:{}},m=l==='tiny'?ctx.solid(raw(k,'body_tiny'),k,l):ctx.uv({data:raw(k,'uv_'+l),ref:tex},k,l);
 assert(m.v.every(Number.isFinite));assert.equal(m.k,k);assert.equal(m.wcMoreLevel,l);
 assert.equal(m.v.length/30,r.lods[l].fallback_triangles);
 if(l!=='tiny')assert.equal(m.wcSourceTexture,tex);
 cache.set(k+'-'+l,{model:m});
}
console.log('PASS actual runtime decoders',cache.size,'authored meshes; all real cabin extents accepted');
const s=vm.createContext({window:{},performance:{now:()=>1000},console,Math,Map,WeakMap,Set,wcMoreCache:cache,wcMoreSourceFits:Object.fromEntries(Object.entries(reg).map(([k,v])=>[k,v.fit])),wcMoreData:Object.fromEntries(Object.keys(reg).map(k=>[k,[]])),wcMorePriorityKeys:new Set,car:null,wcOriginalEye:[0,0,0],roomAt:null,wcMorePlanTraffic:()=>{},wcMoreGet:(k,l)=>cache.get(k+'-'+l)?.model,wcMoreDamageModel:(c,m)=>m,quality:1,fps:1});
vm.runInContext(part('const wcAuthorKeys=','function wcMoreEvict')+plate+part('function wcMoreVehicleModel(c){','function modelForCar(o){return wcMoreVehicleModel(o);}')+'\nthis.key=wcMoreSourceKey;this.ready=wcAuthorReady;this.model=wcMoreVehicleModel;',s);
for(const [k,r] of Object.entries(reg)){
 const c={x:5,z:0,kind:0,wcSourceModel:k};if(r.trafficClass==='police'&&source.includes('wcAuthorSpecialAllowed=false')){assert(!s.ready(c));continue;}assert(s.ready(c));assert.equal(c.w,r.fit.dimensions[0]);assert.equal(c.d,r.fit.dimensions[2]);
 const near=s.model(c);for(const q of [1,2,3])for(const f of [1,5,20,60]){s.quality=q;s.fps=f;assert.equal(s.model(c),near);}
 c.mode='player';s.car=c;assert.equal(s.model(c),near);c.mode='park';s.car=null;assert.equal(s.model(c),near);assert.equal(s.key(c),k);
 c.x=50;assert.equal(s.model(c).wcMoreLevel,'mid');c.x=80;assert.equal(s.model(c).wcMoreLevel,'tiny');c.x=5;assert.equal(s.model(c),near);
}
console.log('PASS all '+Object.keys(reg).length+' immutable car source identity, dimensions, near geometry and source atlas across simulated ownership, distance and independent quality/FPS states');
