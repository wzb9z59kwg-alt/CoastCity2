const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert'),path=require('path');
const s=fs.readFileSync(process.argv[2]||__dirname+'/main_tex_midq.js','utf8');
const range=(start,end)=>s.slice(s.indexOf(start),s.indexOf(end,s.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;'), cabin=range('function wcCabinDetail','let wcCrashGlassProgram');
const fit=range('const wcMoreSourceFits=', 'const wcMoreSpecial=');
const tex=range('// Original Mint CC0 near car mesh','function wcTexCarQueueMid(');
const damage=range('function wcMoreDeform(','let wcMoreDamageWorker=');
const context={console,DataView,Float32Array,Math,fetch:()=>new Promise(()=>{})};
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v},deleteBuffer(){}};const wcSurfaceTriangles=()=>null;let bound=null;
${actualMesh}\n${cabin}\n${fit}\n${tex}\n${damage}
this.decode=wcTexCarDecode;this.damage=wcMoreBuildDamage;this.sourcefit=wcMoreVehicleFit;`;
vm.runInNewContext(code,context);
const keys=['sedan','suv','black','classic','luxury','sport','hyper','van'];
for(const key of keys){
 const b=zlib.gunzipSync(fs.readFileSync(path.join(__dirname,'wc_texcar_'+key+'_mid.bin.gz')));
 const raw=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),ref={key,texture:{},frame:0};
 const model=context.decode({data:raw,ref},key,'mid');
 assert(model.wcVehicle&&model.wcGlass&&model.wcSourceTexture===ref&&model.wcGlass.wcSourceTexture===ref);
 assert(model.cc99Vertices.every(Number.isFinite));
 const count=model.wcMoreExteriorVertices;for(let i=0;i<count*10;i+=10){const v=model.cc99Vertices;assert(v[i+6]>=0&&v[i+6]<=1&&v[i+7]>=0&&v[i+7]<=1&&v[i+8]===-1);}
 const glass=new Set();for(let j=9;j<model.wcGlass.b.v.length;j+=10)glass.add(Math.round(model.wcGlass.b.v[j]*100));assert.equal(glass.size,4);
 assert.equal(model.b.v.length/30,model.cc99Vertices.length/30,'opaque source pane frames duplicated; raw once');
 const wheels={},rubber={};
 for(let j=0;j<count*10;j+=10){const v=model.cc99Vertices,tag=v[j+9];if(tag<100)continue;
  const k=(v[j]>0?'R':'L')+(tag<200?'F':'B'),w=wheels[k]||[Infinity,-Infinity,Infinity,-Infinity];w[0]=Math.min(w[0],v[j+1]);w[1]=Math.max(w[1],v[j+1]);w[2]=Math.min(w[2],v[j+2]);w[3]=Math.max(w[3],v[j+2]);wheels[k]=w;
  if((tag-(tag>=200?200:100))>35)rubber[k]=(rubber[k]||0)+1;
 }
 assert.equal(Object.keys(wheels).length,4);assert.equal(Object.keys(rubber).length,4);for(const [k,[y,Y,z,Z]] of Object.entries(wheels)){if(key==='luxury'){const f=context.sourcefit(key),front=k.endsWith('F'),i=(front?2:0)+(k.startsWith('R')?1:0),r=f.wheels[i],bounds=f.wheelBounds[i],dy=((bounds[0][1]+bounds[1][1])/2-r[1])/r[4]+.355,dz=((bounds[0][2]+bounds[1][2])/2-r[2])/r[5]+(front?1.34:-1.34);assert(Math.abs((y+Y)/2-dy)<.001);assert(Math.abs((z+Z)/2-dz)<.001);}else{assert(Math.abs((y+Y)/2-.355)<.003);assert(Math.abs((z+Z)/2-(k.endsWith('F')?1.34:-1.34))<.003);}}
 assert(model.cc99Vertices.slice(count*10).every(Number.isFinite));const cabin=(model.cc99Vertices.length-count*10)/30;assert.equal(cabin,JSON.parse(fs.readFileSync(path.join(__dirname,"wc_texcar_mid_manifest.json"))).find(m=>m.key===key).cabin_triangles);if(key==='luxury'){const source=JSON.parse(fs.readFileSync(path.join(__dirname,'wc_vinish_luxury_provenance.json'))).lods.mid;assert.equal(cabin,source.cabin_triangles);const v=model.cc99Vertices;let texturedInterior=0;for(let i=0;i<count*10;i+=30){if([i,i+10,i+20].every(j=>Math.abs(v[j])<.63&&v[j+1]>.32&&v[j+1]<1.04&&v[j+2]>-1.3&&v[j+2]<.72&&Math.abs(v[j+9])<.01))texturedInterior++;}assert(texturedInterior>=300,'original source cabin geometry in UV pass; not empty proxy');}else{assert(cabin>=(["hyper","sport"].includes(key)?350:500)&&cabin<1500);}
 function save(m,suffix){
   if(process.env.WC_TEXCAR_FIXTURE_DIR){fs.mkdirSync(process.env.WC_TEXCAR_FIXTURE_DIR,{recursive:true});for(const [which,v] of [['opaque',m.b.v],['glass',m.wcGlass.b.v]])fs.writeFileSync(path.join(process.env.WC_TEXCAR_FIXTURE_DIR,key+'_'+suffix+'_'+which+'.f32'),Buffer.from(v.buffer,v.byteOffset,v.byteLength));}
 }
 save(model,'intact');
 const damaged=context.damage(model,{levels:[4,0,2,1],flat:1,burn:false});assert(damaged.wcSourceTexture===ref&&damaged.wcGlass.wcSourceTexture===ref);
 let moved=0,flat=0;for(let i=0;i<count*10;i+=10){const v=damaged.cc99Vertices,o=model.cc99Vertices;assert(v[i+6]===o[i+6]&&v[i+7]===o[i+7],'UV changed at '+key+' vertex '+i/10);assert(v[i+8]<-.50);moved+=Math.abs(v[i]-o[i])+Math.abs(v[i+1]-o[i+1])+Math.abs(v[i+2]-o[i+2]);if(o[i+9]>=99){assert.equal(v[i+1],o[i+1],'wheel contact height preserved');assert.equal(v[i+2],o[i+2],'wheel spin envelope preserved');if(o[i+9]>235&&o[i]<0)flat+=Math.abs(v[i]-o[i]);else assert.equal(v[i],o[i],'unselected tire/rim stays rigid');}}assert(moved>1&&flat>1);
 save(damaged,'damage');
 const burned=context.damage(model,{levels:[6,6,6,6],flat:15,burn:true});for(let i=0;i<count*10;i+=10){assert(burned.cc99Vertices[i+6]===model.cc99Vertices[i+6]&&burned.cc99Vertices[i+7]===model.cc99Vertices[i+7]);assert(burned.cc99Vertices[i+8]<-.50);}
 console.log(key,'source tris',count/3,'real cabin tris',cabin,'masked pane tris',model.wcGlass.b.v.length/30,'UV/integrity/wheel/tyre/damage/burn PASS');
}
