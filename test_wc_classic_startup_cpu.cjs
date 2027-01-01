'use strict';
/* Original-vs-patched Classic startup exactness. Run against emitted main HTML:
 * node --expose-internals test_wc_classic_startup_cpu.cjs old.html new.html
 */
const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const read=p=>{const b=fs.readFileSync(p,'utf8');return b.includes('<script')?[...b.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map(m=>m[1]).find(s=>s.includes('function makeRegion(')):b};
const old=read(process.argv[2]),now=read(process.argv[3]),ast=s=>acorn.parse(s,{ecmaVersion:'latest',allowHashBang:true}),oa=ast(old),na=ast(now);
const extract=(s,a,name)=>{const n=a.body.find(n=>(n.type==='FunctionDeclaration'||n.type==='ClassDeclaration')&&n.id?.name===name);assert(n,name);return s.slice(n.start,n.end)};
const sourceFns=(s,a,names)=>names.map(n=>extract(s,a,n)).join('\n');
const oldPure=vm.createContext({Math,console}),newPure=vm.createContext({Math,console});let seed=12345678;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),number=()=>rand()*80-40;
const shared="const sub=(a,b)=>a.map((v,i)=>v-b[i]);const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], norm=v=>{let l=Math.hypot(...v)||1;return v.map(x=>x/l)};const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));";
for(const [ctx,s,a] of [[oldPure,old,oa],[newPure,now,na]])vm.runInContext(shared+'\n'+sourceFns(s,a,['Mesh','ccSignalRoadDistance','ccSignalFind','wcRoadPoint','wcRoadSegments','wcFacadeRoadScore','wcHouseStreetAngle'])+'\nthis.Mesh=Mesh;',ctx);
vm.runInContext("var wcStartupHouseRoadCache;"+sourceFns(now,na,['wcStartupPointIndex','wcSignalRoadIndex','wcStartupHouseRoadSegments']),newPure);
for(let i=0;i<2000;i++){const a=[number(),number(),number()],b=i%8===0?a.slice():[number(),number(),number()],c=[number(),number(),number()],col=[rand(),rand(),rand()],m=rand(),ns=i%3===0?[[number(),number(),number()],[number(),number(),number()],[number(),number(),number()]]:null;
 const A=new oldPure.Mesh(),B=new newPure.Mesh();A.tri(a,b,c,col,m,ns);B.tri(a,b,c,col,m,ns);assert.deepEqual(Array.from(A.v),Array.from(B.v))}
let roads=[];for(let i=0;i<1600;i++){const x=number()*10,z=number()*10;roads.push({w:4+rand()*12,pts:[{x,z},{x:x+number(),z:z+number()},{x:x+number(),z:z+number()}]})}roads.push({w:11,pts:[{x:-4000,z:-4000},{x:4000,z:4000}]},{w:11,pts:[{x:0,z:0},{x:0,z:0}]});
const idx=newPure.wcSignalRoadIndex(roads);let yes=0;for(let i=0;i<6000;i++){let x=i%8===0?0:number()*10,z=i%8===0?5.98+rand()*1.44:number()*10;const a=oldPure.ccSignalRoadDistance(x,z,roads),b=newPure.ccSignalRoadDistance(x,z,roads,idx),ok=d=>d>=.48&&d<=1.92;assert.equal(ok(a),ok(b));if(ok(a)){assert.equal(a,b);yes++}}
let points=Array.from({length:5000},()=>({x:number()*5,z:number()*5})),grid=newPure.wcStartupPointIndex(points);for(let i=0;i<3000;i++){let q={x:number()*5,z:number()*5},r=rand()*15;assert.equal(grid.near(q,r),points.some(p=>Math.hypot(p.x-q.x,p.z-q.z)<r));if(i%10===0){points.push(q);grid.add(q)}}
let os=oldPure.wcRoadSegments(roads),ns=newPure.wcRoadSegments(roads);for(let i=0;i<250;i++){let x=number()*10,z=number()*10,a=rand()*Math.PI*2,nx=Math.sin(a),nz=Math.cos(a);assert.equal(oldPure.wcFacadeRoadScore(x,z,nx,nz,os),newPure.wcFacadeRoadScore(x,z,nx,nz,ns));assert.equal(oldPure.wcHouseStreetAngle(x,z,roads,10,12),newPure.wcHouseStreetAngle(x,z,roads,10,12))}
console.log('PASS 2000 bit-exact triangles, 6000 signal decisions ('+yes+' exact in-band), '+idx.tested+' indexed distance checks vs '+(idx.segments*idx.queries)+' brute checks, 3000 point queries, 250 exact facade scores/angles.');
function world(src,a,optimized){
 const ctx=vm.createContext({console,Math,atob,performance,window:{},setTimeout(){},navigator:{},location:{search:'',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){}}});
 let hash=crypto.createHash('sha256');ctx.record=(op,row)=>hash.update(op+JSON.stringify(row));ctx.recordV=v=>hash.update(Buffer.from(new Float32Array(v).buffer));
 const functions=a.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end)).join('\n');vm.runInContext(functions,ctx);
 vm.runInContext(`var wcStartupHouseRoadCache,wcStartupEntranceCache;class Mesh{constructor(){this.v=[]}touch(){if(!this.v.length)this.v.push(...Array(30).fill(0))}tri(...a){record('tri',a);this.touch()}quad(...a){record('quad',a);this.touch()}box(...a){record('box',a);this.touch()}floor(...a){record('floor',a);this.touch()}disk(...a){record('disk',a);this.touch()}ell(...a){record('ell',a);this.touch()}upload(){recordV(this.v);return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal}}} const white=[1,1,1],unit=[1,1,1];`,ctx);
 const declarations=new Map();for(const n of a.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)declarations.set(d.id.name,src.slice(d.init.start,d.init.end));
 function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+[...stack,name]);if(!declarations.has(name))throw Error('no declaration '+name);let init=declarations.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',ctx);return}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name])}}}
 for(let n of ['PI','TAU','clamp','mix','rnd','D','dot','sub','cross','norm','angle','turn','approach','wcMeasuredWalls','wcAlreadyGlazed','WC_FACADE_SOURCE','wcFacadeDecoded'])try{load(n)}catch(e){}
 let w,t=performance.now();for(let i=0;i<80;i++){try{hash=crypto.createHash('sha256');w=vm.runInContext('makeRegion(0)',ctx,{timeout:240000});break}catch(e){const m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1])}}assert(w);
 // Capture deterministic actual road, world, doorway, source placement and
 // game-content state without circular links/graphics handles.
 const pos=o=>[o.id??null,o.kind??null,o.type??null,o.style??null,o.x,o.z,o.a??null,o.w??null,o.d??null,o.h??null,o.door?{x:o.door.x,z:o.door.z,a:o.door.a}:null,o.wcEntry??null];
 const data={nodes:w.nodes.map(o=>[o.i,o.x,o.z,o.links.map(e=>e.id)]),roads:w.roads.map(o=>[o.w,o.pts.map(p=>[p.x,p.z])]),blocks:w.blocks.map(pos),shops:w.shops.map(pos),extra:w.extraBuildings.map(pos),props:w.streetProps.map(pos),finds:w.lifeContent.finds,jobs:w.lifeContent.jobs,audit:w.wcHouseAudit,placements:w.chunks.flatMap(c=>(c.m.wcOriginal||[]).map(pos)),home:pos(w.home),geom:hash.digest('hex')};const summary=crypto.createHash('sha256').update(JSON.stringify(data)).digest('hex');
 // Compare an actual deterministic selection of Classic junctions across
 // the whole road list; all exact original source blocks/props are used.
 ctx.regionWorld=w;ctx.nodes=w.nodes;ctx.edges=w.edges;ctx.roads=w.roads;ctx.blocks=w.blocks;ctx.sample=w.sample;ctx.boxHit=w.boxHit;const junctions=w.nodes.filter(n=>n.links.length>=3);ctx.nodes=junctions.filter((_,i)=>i%Math.max(1,Math.floor(junctions.length/90))===0).slice(0,90);
 const signals=vm.runInContext('ccSignals().placed.map(p=>[p.edge.id,p.x,p.z,p.a])',ctx,{timeout:240000});
 console.log(optimized?'patched':'original','world+sampled signals',Math.round(performance.now()-t),'ms','nodes',w.nodes.length,'roads',w.roads.length,'junction sample',ctx.nodes.length,'signals',signals.length,summary);
 return {summary,signals:JSON.parse(JSON.stringify(signals))};
}
if(process.env.WC_FULL_WORLD==='1'){const a=world(old,oa,false),b=world(now,na,true);assert.deepEqual(a,b);console.log('PASS actual Classic region metadata, source placement, deterministic geometry-call digest and sampled exact signal identities/positions.')}
