const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const world=fs.readFileSync('wc_local_world.js','utf8'),land=fs.readFileSync('wc_landscape.js','utf8'),audit=JSON.parse(fs.readFileSync('wc_airport_grass_mask_audit.json','utf8'));
const literal=world.match(/const WC_AIRPORT_SOURCE_GRASS=(\{[^;]+\});\n/)[0],json=JSON.parse(literal.slice(literal.indexOf('=')+1,-2));
assert.equal(crypto.createHash('sha256').update(literal).digest('hex'),audit.mask_data_sha256);
assert.equal(Object.keys(json).length,32);assert.equal(audit.totals.source_grass_triangles,384);
const c=vm.createContext({console,atob,Math,URLSearchParams,assert});
vm.runInContext(`
let newcity=true,land=true,road=999,paved=false,collision=false;
const WC_PARK_BOUNDS=[-40,-88,15,-26],WC_LUNA_BOUNDS=[137,185,173,248],WC_LOCAL_SIDEWALK=2;
function wcLocalNewCityActive(){return newcity;}
function wcParkInside(){return false;}function wcLocalAtAirport(x,z){return Math.abs(x-1173)<780&&Math.abs(z-2415)<1900;}
function wcLocalOnLand(){return land;}function wcLocalReserved(x,z){return wcLocalAtAirport(x,z)||x>400&&x<960&&z>-300&&z<120;}
function wcLocalRoadClearance(){return road;}function wcPointRing(){return collision;}
function wcNewCityCentralParkGrassMask(){return false;}function wcNewLunaGrassAt(){return true;}
${world.slice(world.indexOf('const WC_AIRPORT_SOURCE_GRASS='),world.indexOf('function wcLocalRoadSegments('))}
this.runtime=wcAirportSourceGrassAt;this.ground=wcLocalGrassGround;
this.config=(n,l,r,p,c)=>{newcity=n;land=l;road=r;paved=p;collision=c;}
`,c);
let count=0,samples=0,outside=0,picked;
for(const t of audit.tiles){
 const [tx,tz]=t.tile,data=Buffer.from(json[tx+','+tz],'base64'),mask=Buffer.alloc(65536);
 let end=0;
 for(let i=0;i<data.length;i+=4){const x=data.readUInt16LE(i),n=data.readUInt16LE(i+2);assert(n>0&&x>=end&&x+n<=65536);mask.fill(1,x,x+n);end=x+n;}
 assert.equal(crypto.createHash('sha256').update(mask).digest('hex'),t.mask_sha256);
 const total=mask.reduce((s,v)=>s+v,0);assert.equal(total,t.safe_cells);count+=total;
 const tile={tx,ty:tz,z:14,wcFacilityGrassReady:false,grid:new Map(),wcPavedFrontAt:()=>false};
 const candidates=[];
 for(let i=0;i<65536;i++)if(mask[i]){
  const x=tx*512+(i%256)*2+1,z=tz*512+Math.floor(i/256)*2+1;
  if(Math.abs(x-1173)>=780||Math.abs(z-2415)>=1900)outside++;
  else if(i%257===0||!candidates.length)candidates.push([x,z,i]);
 }
 assert(candidates.length);
 for(const [x,z,i] of candidates){
  tile.wcFacilityGrassReady=false;assert(!c.runtime(tile,x,z),'no grass before source geometry upload');
  tile.wcFacilityGrassReady=true;assert(c.runtime(tile,x,z),'certified source grass cell');
  assert.equal(c.ground(tile,x,z),.10,'exact original source plane height');
  assert(!c.runtime(tile,tx*512-1,z),'tile-boundary guard');
  const j=mask.findIndex(v=>!v);
  assert(j>=0);assert(!c.runtime(tile,tx*512+(j%256)*2+1,tz*512+Math.floor(j/256)*2+1));
  samples++;picked={tile,x,z};
 }
}
assert.equal(count,702403);assert.equal(samples>100,true);
const {tile,x,z}=picked;
c.config(true,false,999,false,false);assert.equal(c.ground(tile,x,z),null,'reject outside real land');
c.config(true,true,0,false,false);assert.equal(c.ground(tile,x,z),null,'reject actual road/sidewalk');
c.config(true,true,999,false,true);
tile.grid.set(Math.floor(x/32)+','+Math.floor(z/32),[{b:[x-1,z-1,x+1,z+1],rings:[[]]}]);
assert.equal(c.ground(tile,x,z),null,'reject existing collider');
tile.grid.clear();tile.wcPavedFrontAt=()=>true;c.config(true,true,999,true,false);assert.equal(c.ground(tile,x,z),null,'reject frontage paving');
tile.wcPavedFrontAt=()=>false;c.config(false,true,999,false,false);assert(!c.runtime(tile,x,z),'Classic isolation');
c.config(true,true,999,false,false);assert(!c.runtime({tx:1,ty:-1,z:14,wcFacilityGrassReady:true},680,-85),'no guessed harbor grass');
assert(world.includes("wcGrassGeo.invalidateTile?.(r.t.tx,r.t.ty)"));
assert(land.includes("radius=(!geo||local)?10:"));assert(land.includes("edge?.060:.39"));
const stream=land.slice(land.indexOf('function wcNewGrassStream('),land.indexOf('const wcGrassClassic='));
const q=vm.createContext({console,assert,Math,URLSearchParams,location:{search:'?world=wurst'}});
vm.runInContext(`
let bound=null,deleted=[],created=[];const gl={deleteBuffer:b=>deleted.push(b)};function draw(){}
class Mesh{upload(){const b={x:this.x,z:this.z};created.push(b);return {b}}}
function wcGrassPatch(b,X,Z){b.x=X;b.z=Z;return 1;}
${stream}
const s=wcNewGrassStream(true),key='14/0/1|14/1/1';
for(let i=0;i<30;i++)s.draw(key,512,520,()=>.10,2);
assert(created.some(m=>m.x<512)&&created.some(m=>m.x>=512));
const n=created.length;s.invalidateTile(1,1);assert(deleted.length>0&&deleted.every(m=>Math.floor(m.x/512)===1&&Math.floor(m.z/512)===1));
s.draw(key,512,520,()=>.10,2);assert(created.length>n&&created.slice(n).every(m=>m.x>=512));
`,q);
console.log('PASS all 32 source masks,',count,'certified cells,',samples,'runtime samples,',outside,'source safe cells outside airport reserve; readiness/road/collision/Classic/harbor guards, exact y=.10 and isolated tile invalidation');
