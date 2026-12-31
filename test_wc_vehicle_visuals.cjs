const fs=require('fs'),assert=require('assert'),vm=require('vm');
const source=fs.readFileSync(process.argv[2]||'/tmp/wc_vehicle_fix/assembled_vehicle.js','utf8');
const range=(start,end)=>source.slice(source.indexOf(start),source.indexOf(end,source.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;');
const uploader=range('function wcVehicleUpload(b){','function wcVehicleDrawGlass');
const actualModels=range('const wcLuxuryCache=new Map();',"if(!releaseCatalog.some(c=>c.id==='coast-luxury'))");
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const cc12CarMeshes=new Map();const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v}};const wcSurfaceTriangles=()=>null;
${actualMesh}\n${uploader}\n${actualModels}\nthis.models=[wcLuxuryModel(),cc12SportModel('coast-lambo'),cc12SportModel('coast-bolide')];this.cached=[wcLuxuryModel(),cc12SportModel('coast-lambo'),cc12SportModel('coast-bolide')];`;
const context={};vm.runInNewContext(code,context);
const ids=['royal','lambo','bolide'];
for(let i=0;i<3;i++){const m=context.models[i],v=m.cc99Vertices,glass=m.wcGlass.b.v;assert(m===context.cached[i]);assert(m.wcVehicle);assert(glass.length>0&&m.b.v.length>0);assert(v.every(Number.isFinite));const mats=new Set();for(let j=9;j<glass.length;j+=10)mats.add(Math.round(glass[j]*100));assert(mats.size===4);for(let j=9;j<m.b.v.length;j+=10)assert(!(m.b.v[j]>4.006&&m.b.v[j]<4.045));assert(v.length===m.b.v.length+glass.length);assert(v.length/30<7000);console.log(ids[i],v.length/30,'triangles,',glass.length/30,'glass triangles, material tags',Array.from(mats));}
