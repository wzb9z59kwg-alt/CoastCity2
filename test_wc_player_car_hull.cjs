const assert=require('node:assert/strict'),vm=require('vm'),fs=require('fs'),zlib=require('zlib');
const path=require('node:path');
const root=process.env.WC_TEST_ASSETS||__dirname;
let s=fs.readFileSync(process.argv[2]||path.join(root,'miami_world.js'),'utf8');
if(s.includes('function wcGeoPlayerHull'))s=s.slice(s.indexOf('const wcGeoCarHullMM='),s.indexOf('const oldPhysics=physics',s.indexOf('const wcGeoCarHullMM=')));
const source=s;
const grid=new Map(),tile={grid};let loaded=true;
const car={x:0,z:0,a:0,w:2.1,d:4.3,key:'sedan'},cars=[car];
const context={car,cars,Math,within:()=>true,need:()=>loaded?tile:null,wcLocalNewCityActive:()=>true,wcMoreSourceKey:c=>c.key||'sedan',D:()=>0,boxHit:()=>false,geoClear:()=>true};
vm.runInNewContext(source+'\nthis.A={wcGeoPlayerHull,wcGeoPlayerCarContacts,wcGeoPlayerCarClear,wcGeoPlayerCarLoaded,wcGeoPlayerVehicleContact,geoCarClear,wcGeoOverlapArea,wcGeoHullBox};',context);
const A=context.A;
function box(x,z,w,d){return [[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]];}
function install(rings,base=0){grid.clear();const f={base,rings,b:A.wcGeoHullBox(rings[0])};for(let i=Math.floor(f.b[0]/32);i<=Math.floor(f.b[2]/32);i++)for(let j=Math.floor(f.b[1]/32);j<=Math.floor(f.b[3]/32);j++)grid.set(i+','+j,[f]);return f;}
const fitSource=fs.readFileSync(path.join(root,'wc_more_vehicles.js'),'utf8'),fits=JSON.parse(fitSource.match(/const wcMoreSourceFits=(\{.*?\});/)[1]);
const manifest=JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'))).vehicles;
for(const model of manifest){
 car.key=model.key;const hull=A.wcGeoPlayerHull(car,0,0,0),raw=zlib.gunzipSync(fs.readFileSync(path.join(root,'wc_texcar_'+model.key+'_near.bin.gz')));
 for(let i=0;i<model.triangles*3*15;i+=15){const p=[raw.readInt16LE(i)*.001,raw.readInt16LE(i+4)*.001],f=fits[model.key],tag=raw.readUint16LE(i+13)*.01;if(tag>=99){const x=p[0],back=tag>=199,w=f.wheels[(back?0:2)+(x<0?0:1)];p[0]=(x-(x<0?-.92:.92))*w[3]+w[0];p[1]=(p[1]-(back?-1.34:1.34))*w[5]+w[2];}else p[0]=p[0]*f.body[0]+f.body[2];for(let j=0;j<hull.length;j++){const a=hull[j],b=hull[(j+1)%hull.length];assert((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=-.0016*Math.hypot(b[0]-a[0],b[1]-a[1]),model.key+' hull omits fitted source vertex');}}
 install([box(.7,1,.1,.1)]);assert(!A.geoCarClear(car,0,0,0),model.key+' thin object missed');
 install([box(1.3,1,.1,.1)]);assert(A.geoCarClear(car,0,0,0),model.key+' phantom outside hit');
 install([box(.7,1,.1,.1)],3);assert(A.geoCarClear(car,0,0,0),model.key+' high bridge excluded');
 install([box(0,0,10,10),box(0,0,8,8)]);assert(A.geoCarClear(car,0,0,0),model.key+' courtyard remains open');
 grid.clear();cars.length=1;const other={x:0,z:4.1,a:0,w:2.1,d:4.3,key:model.key};cars.push(other);assert(A.wcGeoPlayerVehicleContact(car,0,.1,0)===other,model.key+' nose contact missed');assert(A.wcGeoPlayerVehicleContact(car,0,-.3,0)===null,model.key+' retreat blocked');
}
car.key='sedan';grid.clear();install([box(1.09,0,.3,2)]);assert(!A.wcGeoPlayerCarClear(car,.1,0,0));assert(A.wcGeoPlayerCarClear(car,-.1,0,0));assert(!A.geoCarClear(car,0,0,0));
loaded=false;assert(!A.wcGeoPlayerCarLoaded(car,0,0,0));loaded=true;
console.log('PASS all eight source exact hulls cover every near exterior vertex; source thin/outer/height/courtyard collision, nose overlap and retreat, unloaded tiles');