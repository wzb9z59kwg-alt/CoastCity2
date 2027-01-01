const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
class Mesh{
 constructor(){this.v=[]}
 tri(...p){this.v.push(...p.slice(0,3).flatMap(q=>[...q,0,1,0,1,1,1,0]))}
 quad(a,b,c,d){this.tri(a,b,c);this.tri(a,c,d)}
 box(x,y,z,w,h,d){this.quad([x-w/2,y,z-d/2],[x+w/2,y,z-d/2],[x+w/2,y+h,z+d/2],[x-w/2,y+h,z+d/2])}
 disk(x,z,y,r){this.tri([x,y,z],[x+r,y,z],[x,y,z+r])}
 upload(){return {vertices:this.v,n:this.v.length/10}}
}
const cx=vm.createContext({Mesh,Math,console,wcAssetHash:()=>.63,wcRoadPoint:p=>Array.isArray(p)?p:[p.x,p.z]});
vm.runInContext(fs.readFileSync('wc_city_continuity.js','utf8'),cx);
const bounds=(x,z)=>[x*500,z*500,(x+1)*500,(z+1)*500];
const plan=cx.wcStreamPlan(0,0,480,250,130,0,bounds);
assert.equal(plan[0].k,'14/0/0');assert(plan.some(v=>v.tx===1&&v.ty===0));assert(plan.some(v=>v.tx===-1&&v.ty===0));assert(plan.find(v=>v.tx===1&&v.ty===0).priority<plan.find(v=>v.tx===-1&&v.ty===0).priority);
assert.equal(cx.wcLoadedViewDistance(480,250,0,0,(x,z)=>x!==1||z!==0,bounds),28);
assert.equal(cx.wcLoadedViewDistance(480,250,0,0,()=>true,bounds),900);
console.log('PASS streaming priority, tile visibility and seamless distance fallback');
const rows=[{x:26,z:30,w:12,d:10,h:8,a:.7},{x:26,z:30,w:12,d:10,h:8,a:.7},{x:120,z:30,w:11,d:8,h:16},{x:0,z:30,w:2,d:2,h:1}];
const result=cx.wcHorizonBuild(rows);assert.equal(result.length,2);assert.equal(result.reduce((n,t)=>n+t.count,0),2);
assert(result.every(o=>o.m.vertices.every(Number.isFinite)));
assert(result[0].m.vertices.filter((_,i)=>i%10===1).includes(8));
console.log('PASS distant silhouettes preserve actual lot positions, heights and duplicates excluded');
const roads=[{pts:[[0,0],[0,60],[15,100]],w:7},{pts:[[0,200],[0,260]],w:8,bridge:true}];
const detail=cx.wcStreetDetails(roads,{available:(x,z,onRoad)=>z<150,surface:(x,z,onRoad)=>onRoad?.04:.02});
assert(detail.count>=4);assert(detail.chunks.every(c=>c.wcStreetMicro&&c.m.vertices.every(Number.isFinite)));
assert(detail.chunks.every(c=>c.z<150));assert(detail.chunks.some(c=>c.m.vertices.some((v,i)=>i%10===1&&v>.04)));
console.log('PASS street details generated on connected road, not bridges or blocked surfaces');
