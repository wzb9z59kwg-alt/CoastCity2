// Conservative New City main-pass pedestrian cull; replay actual source
// route initialization and camera, collecting draw calls but no GPU FPS.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):fs.readFileSync(0,'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const map=JSON.parse(cp.execFileSync('python',['-B','-c',"import json;from wc_new_city_tiles import world;w=world();print(json.dumps({'meta':w.meta(),'tiles':[w.tile(14,x,z) for x,z in sorted(w.houses)]}))"],{maxBuffer:24*1024*1024}));
assert.equal(map.tiles.reduce((n,t)=>n+t.houses.filter(h=>h[7]).length,0),1260);
const names=new Set(['projection','look','mul','norm','cross','sub','dot','bbox','inRing','inside','wcPointRing','wcRoadDistance','wcAssetHash']);
const pieces=[];function visit(n){if(!n||typeof n!=='object')return;if(n.type==='FunctionDeclaration'&&names.has(n.id.name)&&!pieces.some(r=>r.name===n.id.name))pieces.push({name:n.id.name,s:src.slice(n.start,n.end)});
 else if(n.type==='VariableDeclaration')for(const d of n.declarations){if(names.has(d.id.name)&&!pieces.some(r=>r.name===d.id.name))pieces.push({name:d.id.name,s:'const '+src.slice(d.start,d.end)+';'});}
 for(const v of Object.values(n))if(v&&typeof v==='object')Array.isArray(v)?v.forEach(visit):visit(v);}
visit(ast);
const a=src.indexOf('function wcGeoSidewalkRoute'),b=src.indexOf('physics=function(dt){if(!activated',a);assert(a>=0&&b>a);
const ctx=vm.createContext({console,Math,performance,URLSearchParams,atob,Uint8Array,Float32Array,Float64Array,location:{search:'?world=newcity'},window:{},setTimeout(){},navigator:{},map});
vm.runInContext(pieces.map(p=>p.s).join('\n')+'\n'+fs.readFileSync('wc_local_world.js','utf8')+'\n'+src.slice(a,b)+`
 const PI=Math.PI,scene='play',wcLocalWorld=true,geoLife=new WeakMap(),allTiles=[],colors=[[.2,.3,.4]];
 let geoY=0,draws=[],counts={land:0,wall:0,draw:0},car=null,quality=3;
 wcLocalMetadata=map.meta;
 function D(a,b){return Math.hypot(a.x-b.x,a.z-b.z);}
 function makeCar(x,z,a){return {x,z,a,w:1.9,d:4.3};}
 function wcAuthorReadyCount(){return 0;}function wcAuthorReady(){return false;}
 wcAuthorProgressTraffic=()=>{}; // no vehicle asset loading in pedestrian draw fixture
 function need(x,z){return allTiles.find(t=>x>=t.bounds[0]&&x<t.bounds[2]&&z>=t.bounds[1]&&z<t.bounds[3]);}
 function heightAt(x,z){return wcLocalHeight(need(x,z),x,z);}
 function wetAt(x,z){counts.land++;return !wcLocalOnLand(need(x,z),x,z);}
 function collides(x,z){counts.wall++;const t=need(x,z);return !!t&&(t.grid.get(Math.floor(x/32)+','+Math.floor(z/32))||[]).some(f=>wcPointRing(x,z,f.rings[0]));}
 function geoCarClear(){return false;}
 function human(q,phase,kind){draws.push({id:q.testId,x:q.x,y:geoY,z:q.z,phase,kind,rag:!!q.wcRagdoll});counts.draw++;}
 for(const raw of map.tiles){const t=wcLocalTileDecode(raw);t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));t.wcRoadAt=t.wcRoadMaskAt;t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);t.wcJunctionNodes=wcLocalJunctionIndex(t);allTiles.push(t);}
 let total=0;for(const t of allTiles){const v=lifeFor(t);for(const q of v.people)q.testId=++total;}
 function frame(p,eye,target,fov,aspect,off,enabled){draws=[];counts={land:0,wall:0,draw:0};const matrix=mul(projection(aspect,fov,off),look(eye,target)),clip=enabled?wcGeoActorPlanes(matrix):null;
  for(const t of allTiles)drawGeoLife(t,p,0,clip);if(geoY!==0)throw Error('ground offset leak');
  return {draws:draws.slice(),counts,matrix:Array.from(matrix)};}
 this.frame=frame;this.total=total;this.points=allTiles.flatMap(t=>lifeFor(t).people.map(q=>({x:q.x,z:q.z})));
 this.snapshot=()=>JSON.stringify(allTiles.flatMap(t=>lifeFor(t).people.map(q=>[q.testId,q.x,q.z,q.phase,q.a,q.wcV2Seed])));
 this.ragdoll=()=>{const q=allTiles[0]&&lifeFor(allTiles[0]).people[0];if(q){q.wcRagdoll={};return {x:q.x,z:q.z,id:q.testId};}};
 this.invalid=()=>wcGeoActorVisible(wcGeoActorPlanes(new Float32Array(16).fill(NaN)),0,0,0);
 `,ctx);
assert(ctx.total>=300,'actual source ordinary population fixture incomplete: '+ctx.total);
const snapshot=ctx.snapshot();let sum={before:{land:0,wall:0,draw:0},after:{land:0,wall:0,draw:0}},frames=0;
const sorted=ctx.points.slice().sort((a,b)=>a.x-b.x||a.z-b.z);
const focus=[map.meta.spawn,...Array.from({length:10},(_,i)=>sorted[Math.floor((sorted.length-1)*i/9)])].map(p=>Array.isArray(p)?{x:p[0],z:p[1]}:p);
function inAABBRejected(matrix,row){
 // Independent exact clip-space 8-corner test of each removed conservative
 // rig box. One clip plane must separate the entire box, not just its root.
 const clips=[];
 for(const x of [row.x-3,row.x+3])for(const y of [row.y-2.8,row.y+4.4])for(const z of [row.z-3,row.z+3]){
  clips.push([0,1,2,3].map(i=>matrix[i]*x+matrix[i+4]*y+matrix[i+8]*z+matrix[i+12]));}
 return [0,1,2].some(axis=>[-1,1].some(sign=>clips.every(c=>c[3]+sign*c[axis]<-1e-5)));
}
for(const p of focus)for(let i=0;i<16;i++){
 const a=i/16*Math.PI*2,eye=[p.x-Math.sin(a)*4,2.1,p.z-Math.cos(a)*4],target=[p.x+Math.sin(a)*9,1.3,p.z+Math.cos(a)*9];
 for(const [fov,aspect,off] of [[62,1.78,0],[74,.75,.03],[82,1.33,-.04]]){
  const before=ctx.frame(p,eye,target,fov,aspect,off,false),after=ctx.frame(p,eye,target,fov,aspect,off,true),keep=new Set(Array.from(after.draws,r=>r.id));
  assert.deepEqual(JSON.parse(JSON.stringify(after.draws)),JSON.parse(JSON.stringify(before.draws.filter(r=>keep.has(r.id)))));
  for(const r of before.draws)if(!keep.has(r.id)){assert(!r.rag);assert(inAABBRejected(before.matrix,r),'cull omitted visible rig '+r.id);}
  for(const k of Object.keys(sum.before)){sum.before[k]+=before.counts[k];sum.after[k]+=after.counts[k];}frames++;
 }
}
assert.equal(ctx.snapshot(),snapshot,'culling modified simulation/population');assert(ctx.invalid());const r=ctx.ragdoll();if(r){const p={x:r.x,z:r.z},eye=[r.x,2,r.z+5],target=[r.x,2,r.z+15];const before=ctx.frame(p,eye,target,60,1.3,0,false),after=ctx.frame(p,eye,target,60,1.3,0,true);if(before.draws.some(q=>q.id===r.id))assert(after.draws.some(q=>q.id===r.id),'ragdoll culled');}
assert(sum.after.draw<sum.before.draw*.65,JSON.stringify(sum));
console.log('PASS actual authored source NPC fixture',ctx.total,'virtual actors,',frames,'camera/viewport combinations; accepted draw poses/order identical, all removed AABBs outside, population unchanged; native draw-dispatch and terrain-probe counts',JSON.stringify(sum));
