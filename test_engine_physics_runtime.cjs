"use strict";
const assert=require("node:assert/strict");
const {SpatialGrid}=require("./engine_world_runtime.js");
const {box,overlap,sweepAABB,rayTriangle,contactVelocity,CollisionWorld}=require("./engine_physics_runtime.js");
function tests(Grid,check){
  let n=0;const eq=(ok,msg)=>{check(ok,msg);n++;},near=(a,b)=>Math.abs(a-b)<1e-7;
  const a=box([0,0,0],[1,1,1]),wall=box([5,-2,-2],[5.01,2,2]);
  let h=sweepAABB(a,[100,0,0],wall);eq(near(h.time,.04)&&h.normal[0]===-1,"thin wall at high speed");
  eq(sweepAABB(a,[-10,0,0],wall)===null,"moving away");
  eq(sweepAABB(a,[100,0,0],box([5,2,0],[6,3,1]))===null,"vertical separation");
  eq(sweepAABB(a,[0,0,0],wall)===null,"stationary");
  h=sweepAABB(a,[0,0,0],box([.8,0,0],[2,1,1]));eq(h.overlap&&near(h.depth,.2)&&h.normal[0]===-1,"penetration");
  eq(sweepAABB(a,[-1,0,0],box([1,0,0],[2,1,1]))===null,"touch retreat");
  eq(sweepAABB(a,[1,0,0],box([1,0,0],[2,1,1])).time===0,"touch approach");
  h=sweepAABB(a,[0,0,0],box([5,0,0],[6,1,1]),[-10,0,0]);eq(near(h.time,.4),"moving target");
  const tri=[[0,0,0],[2,0,0],[0,2,0]];
  h=rayTriangle([.5,.5,2],[0,0,-4],...tri);eq(near(h.time,.5)&&near(h.point[2],0),"triangle face");
  eq(rayTriangle([2,2,2],[0,0,-4],...tri)===null,"triangle outside");
  eq(rayTriangle([.5,.5,2],[1,0,0],...tri)===null,"parallel triangle");
  eq(rayTriangle([0,0,2],[0,0,-4],[0,0,0],[1,0,0],[2,0,0])===null,"degenerate triangle");
  eq(contactVelocity([10,-10,0],[0,1,0],"rubber")[1]>contactVelocity([10,-10,0],[0,1,0],"concrete")[1],"restitution");
  eq(contactVelocity([10,-10,0],[0,1,0],"ice")[0]>contactVelocity([10,-10,0],[0,1,0],"asphalt")[0],"friction");
  eq(contactVelocity([1,2,3],[0,1,0]).join()==="1,2,3","separating contact");
  eq(near(contactVelocity([0,0,0],[1,0,0],"metal",[2,0,0])[0],2.8),"moving surface");
  const w=new CollisionWorld(Grid);w.set("wall",wall);eq(w.cast(a,[100,0,0]).id==="wall","indexed sweep");eq(w.cast(a,[100,0,0],{ignore:"wall"})===null,"ignore self");
  w.set("wall",box([200,0,0],[201,1,1]));eq(w.cast(a,[100,0,0])===null,"index update");w.remove("wall");eq(w.bodies.size===0,"index remove");
  w.set("moving",box([5,0,0],[6,1,1]),{velocity:[-10,0,0]});eq(near(w.cast(a,[0,0,0],{dt:1}).time,.4),"dynamic broad phase");w.remove("moving");
  w.set("wall",wall);const moved=w.move(a,[100,0,0],1);eq(moved.contacts.length===1&&moved.bounds.max[0]<5&&moved.velocity[0]<0,"resolved impact");
  const stress=new CollisionWorld(Grid);for(let i=0;i<10000;i++){const x=(i%100)*20,z=Math.floor(i/100)*20;stress.set(i,box([x,0,z],[x+2,3,z+2]));}
  for(let i=0;i<100;i++){const x=(i*17%100)*20,z=(i*29%100)*20,q=box([x-.5,0,z-.5],[x+3,4,z+3]);const actual=stress.query(q).map(b=>b.id).sort((a,b)=>a-b),expected=[...stress.bodies.values()].filter(b=>overlap(b.bounds,q)).map(b=>b.id).sort((a,b)=>a-b);eq(actual.join()===expected.join(),"grid equals brute force");eq(stress.lastCandidates<30,"bounded local candidates");}
  return {checks:n,bodies:stress.bodies.size,queries:100};
}
console.log(tests(SpatialGrid,(ok,msg)=>assert.ok(ok,msg)));
