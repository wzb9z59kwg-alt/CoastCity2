"use strict";
const assert=require("node:assert/strict");
const api=require("./engine_mesh_query.js"),physics=require("./engine_physics_runtime.js");
function bvhTests(api,physics,assert){
 let n=0;const check=(v,m)=>{assert(v,m);n++;};
 const simple=[0,0,0,2,0,0,0,2,0],idx=api.createTriangleIndex(simple);
 let r=idx.cast([.5,.5,2],[0,0,-4]);check(r.hit.time===.5&&r.hit.normal[2]===1,"front face");
 check(idx.cast([.5,.5,-2],[0,0,4]).hit.normal[2]===-1,"back face");
 check(idx.cast([3,3,2],[0,0,-4]).hit===null,"miss");
 check(idx.cast([.5,.5,2],[0,0,-4],{maxTime:.2}).hit===null,"segment limit");
 check(api.createTriangleIndex([]).cast([0,0,0],[1,0,0]).hit===null,"empty");
 check(api.createTriangleIndex([0,0,0,0,0,0,0,0,0]).cast([0,0,1],[0,0,-2]).hit===null,"degenerate");
 let threw=false;try{api.createTriangleIndex([NaN,0,0,0,0,0,0,0,0]);}catch{threw=true;}check(threw,"nonfinite");
 const picker=api.createScenePicker([{name:"far",positions:simple},{name:"near",positions:simple.map((v,i)=>i%3===2?v+1:v)}]);
 check(picker.cast([.5,.5,2],[0,0,-4]).hit.name==="near","nearest scene part");
 const triangles=[];
 for(let z=0;z<80;z++)for(let x=0;x<80;x++)triangles.push(x*3,0,z*3,x*3+2,0,z*3,x*3,0,z*3+2);
 const large=api.createTriangleIndex(triangles);
 let tested=0;
 for(let i=0;i<100;i++){
   const x=(i*17%80)*3+.4,z=(i*29%80)*3+.4,origin=[x,10,z],delta=[0,-20,0],hit=large.cast(origin,delta);
   let brute=null;
   for(let j=0;j<triangles.length;j+=9){const h=physics.rayTriangle(origin,delta,triangles.slice(j,j+3),triangles.slice(j+3,j+6),triangles.slice(j+6,j+9));if(h&&(!brute||h.time<brute.time))brute={...h,triangle:j/9};}
   check(hit.hit?.triangle===brute?.triangle&&hit.hit?.time===brute?.time,"indexed exact ray");
   check(hit.tested<80,"bounded triangle candidates");tested+=hit.tested;
 }
 return {checks:n,triangles:large.count,rays:100,triangleTests:tested};
}
console.log(bvhTests(api,physics,(v,m)=>assert.ok(v,m)));
