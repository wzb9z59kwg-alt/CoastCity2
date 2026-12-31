const assert=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib'),vm=require('node:vm');
const bytes=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz'));
const buf=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
let drawCalls=[],uploaded=0,last;
const ctx={console,TextDecoder,Map,Math,Float32Array,Uint8Array,DataView,fetch:async()=>({ok:true,arrayBuffer:async()=>buf}),quality:3,white:[1,1,1],bound:null,wcHouseVertices:(_a,v)=>v,wcDrawOriginalEntrance:()=>{},gl:{ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer:()=>({}),bindBuffer:()=>{},bufferData:(_,v)=>{uploaded++;last=v;assert(v.every(Number.isFinite));}},draw:(...args)=>drawCalls.push(args)};
vm.createContext(ctx);vm.runInContext(fs.readFileSync('wc_original_assets.js','utf8')+';wcTreeLeafBind=()=>true;',ctx);
(async()=>{assert.equal(await ctx.wcOriginalLoad(),true);assert.equal(ctx.wcOriginalPack.meta.length,45);
for(const lamp of ctx.wcOriginalPack.meta.filter(m=>/^lamp(?:_|$)/.test(m.kind))){
 const v=ctx.wcOriginalVertices(lamp),tags=Array.from(v).filter((_,i)=>i%10===9);
 assert(tags.some(x=>Math.abs(x-5.26)<.001),lamp.name+' bulb tag');
 assert(tags.filter(x=>Math.abs(x-5.26)<.001).length>=30,lamp.name+' complete original diffuser and bulb surfaces');
 assert(!tags.some(x=>Math.abs(x-4.12)<.001||Math.abs(x-4.08)<.001||Math.abs(x-5)<.001),lamp.name+' old bulb or architectural glass');
}
ctx.Mesh=class{constructor(){this.v=[];}box(...args){this.v.push(args.at(-1));}upload(){return this.v;}};
const lampFallback=ctx.wcOriginalFallbackMesh('lamp');assert(lampFallback.includes(5.26)&&!lampFallback.includes(4.12),'fallback lamp is never architectural glass');
const t=ctx.wcOriginalPack.meta[0];ctx.wcOriginalMesh(t);assert(last.some((v,i)=>i%10===0&&v<-.5));assert(last.some((v,i)=>i%10===0&&v>.5));assert(last.some((v,i)=>i%10===9&&Math.abs(v-35.18)<.01));
const b={};ctx.wcRegisterTree(b,1,0,2,3);ctx.wcDrawOriginal(b.wcOriginal,0,0,0);assert.equal(drawCalls.length,1);assert.equal(uploaded,1);
ctx.wcRegisterHouse(b,20,0,22,10,9,10);ctx.wcDrawOriginal(b.wcOriginal,0,0,0);assert.equal(drawCalls.length,3);assert.equal(uploaded,2);
const hydrant=ctx.wcOriginalPack.meta.find(m=>m.name==='fire_hydrant_hydrant');assert(hydrant);const hv=ctx.wcOriginalVertices(hydrant);
let red=0,blue=0;for(let i=0;i<hv.length;i+=10){assert(Math.abs(hv[i+9]-33.76)<.002,'source painted metal shader');red+=hv[i+6];blue+=hv[i+8];}assert(red>blue*1.35,'original hydrant diffuse color retained');
assert(ctx.wcOriginalRect({rings:[[[0,0],[0,10],[10,10],[10,0]]],b:[0,0,10,10],base:0}));assert(!ctx.wcOriginalRect({rings:[[[0,0],[2,10],[10,10],[10,0]]],b:[0,0,10,10],base:0}));console.log('PASS: 45 models, quantization, shared GPU buffer, tree + house draw, rectangular footprint guard');
})().catch(e=>{console.error(e);process.exit(1)});
assert.equal(ctx.wcHouseStreetAngle(0,0,[{points:[[5,-5],[5,5]]}]),Math.PI/2);
assert.equal(ctx.wcHouseStreetAngle(0,0,[{points:[[-5,-5],[5,-5]]}]),Math.PI);
// Existing procedural road representation uses {pts:[{x,z}]}.
assert.equal(ctx.wcHouseStreetAngle(0,0,[{pts:[{x:-9,z:-20},{x:-9,z:20}],w:6}],8,12),-Math.PI/2);
assert.equal(ctx.wcHouseStreetAngle(0,0,[{points:[[9,-20],[9,20]],w:6}],8,12),Math.PI/2);
assert.equal(ctx.wcHouseStreetAngle(0,0,[{points:[[-20,9],[20,9]],w:6}],8,12),0);
const rect=(a,x=0,z=0,w=12,d=8)=>{
 const r=[[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]].map(([X,Z])=>[x+Math.cos(a)*X+Math.sin(a)*Z,z-Math.sin(a)*X+Math.cos(a)*Z]);
 return {rings:[r],base:0,b:[Math.min(...r.map(p=>p[0])),Math.min(...r.map(p=>p[1])),Math.max(...r.map(p=>p[0])),Math.max(...r.map(p=>p[1]))]};
};
for(const a of [0,Math.PI/2,Math.PI,-Math.PI/2,.47,-.82]){
 const r=rect(a),nx=Math.sin(a),nz=Math.cos(a),tx=Math.cos(a),tz=-Math.sin(a);
 const road={points:[[nx*11-tx*30,nz*11-tz*30],[nx*11+tx*30,nz*11+tz*30]],w:5};
 const lot=ctx.wcHouseLot(r,ctx.wcRoadSegments([road]),[r]);assert(lot);assert(Math.abs(Math.cos(lot.a-a)-1)<1e-8);
 assert(Math.abs(lot.w-12)<1e-8&&Math.abs(lot.d-8)<1e-8);
 // Shader convention ry(v,a): the model's local +Z normal is precisely the selected outward facade.
 assert(Math.abs(Math.sin(lot.a)-nx)<1e-8&&Math.abs(Math.cos(lot.a)-nz)<1e-8);
 const fake={};const p=ctx.wcRegisterHouse(fake,lot.x,0,lot.z,lot.w,10,lot.d,lot.a,true);assert(p.local);assert.strictEqual(p,fake.wcOriginal[0]);
}
const r=rect(0),block=rect(0,0,8,12,8),roads=ctx.wcRoadSegments([{points:[[-20,12],[20,12]],w:4},{points:[[10,-20],[10,20]],w:4}]);
assert(Math.abs(ctx.wcHouseLot(r,roads,[r,block]).a-Math.PI/2)<1e-8);
assert.equal(ctx.wcHouseLot({rings:[[[0,0],[12,0],[11,8],[0,8]]],base:0,b:[0,0,12,8]},roads),null);
console.log('PASS: cardinal and diagonal front orientation, rotated footprint dimensions, blocked frontage, non-rectangular guard');
