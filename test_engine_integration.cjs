"use strict";
const assert=require("node:assert/strict");
const world=require("./engine_world_runtime.js"),physics=require("./engine_physics_runtime.js"),motion=require("./engine_motion_runtime.js"),geometry=require("./engine_geometry_runtime.js");
async function integrationTests(world,physics,motion,geometry,assert){
  let count=0;const check=(v,m)=>{assert(v,m);count++;};
  const nearby=geometry.createNearbyIndex(world.SpatialGrid);
  const items=Array.from({length:4000},(_,i)=>({x:(i%80)*17-600,z:Math.floor(i/80)*18-400,w:2+i%20,d:1+i%10,a:i*.13,id:i}));
  function exactHit(o,x,z,r){const dx=x-o.x,dz=z-o.z,X=Math.cos(o.a)*dx-Math.sin(o.a)*dz,Z=Math.sin(o.a)*dx+Math.cos(o.a)*dz;
    return Math.hypot(X-Math.max(-o.w/2,Math.min(o.w/2,X)),Z-Math.max(-o.d/2,Math.min(o.d/2,Z)))<r;}
  for(let i=0;i<100;i++){
    const x=(i*41%1200)-600,z=(i*71%900)-400,r=1+i%8;
    const a=nearby(items,x,z,r).filter(o=>exactHit(o,x,z,r)).map(o=>o.id);
    const b=items.filter(o=>exactHit(o,x,z,r)).map(o=>o.id);
    check(a.join()===b.join(),"rotated collision matches brute force");
  }
  const rows=[{x:0,z:0,w:2,d:2}];check(nearby(rows,0,0).length===1,"initial index");
  rows[0].x=100;nearby.invalidate(rows);check(!nearby(rows,0,0).length&&nearby(rows,100,0).length===1,"explicit invalidate");
  rows.push({x:0,z:0,w:2,d:2});check(nearby(rows,0,0).length===1,"length invalidation");
  const collision=new physics.CollisionWorld(world.SpatialGrid);
  collision.set("wall",physics.box([2,-1,-10],[2.1,3,10]));
  const motor=motion.createCharacterMotor({cast:(b,d)=>collision.cast(b,d)});
  const clock=motion.createFixedClock();
  for(let i=0;i<120;i++)clock.advance(1/60,dt=>motor.update(dt,{vx:5,vz:1}));
  const state=motor.state();
  check(state.position[0]<1.681&&state.position[2]>1.5,"actual motor and physics world wall slide");
  check(state.grounded,"ground retained");
  const released=[],transaction=geometry.createUploadTransaction(x=>({x}),x=>released.push(x.x));
  let failed=false;try{transaction(upload=>{upload(1);upload(2);throw Error("bad mesh");});}catch{failed=true;}
  check(failed&&released.join()==="2,1","GPU rollback");
  const success=transaction(upload=>[upload(3),upload(4)]);check(success.length===2&&released.length===2,"successful upload retained");
  function response(chunks,declared=null){
    let canceled=false,unlocked=false,i=0;
    return {ok:true,headers:{get:()=>declared},body:{getReader:()=>({read:async()=>i<chunks.length?{done:false,value:Uint8Array.from(chunks[i++])}:{done:true},cancel:async()=>{canceled=true;},releaseLock:()=>{unlocked=true;}})},state:()=>({canceled,unlocked})};
  }
  const good=response([[1,2],[3]]);check(Array.from(new Uint8Array(await geometry.boundedResponse(good,{maxBytes:3}))).join()==="1,2,3"&&good.state().unlocked,"stream download");
  const big=response([[1,2],[3,4]]);failed=false;try{await geometry.boundedResponse(big,{maxBytes:3});}catch{failed=true;}
  check(failed&&big.state().canceled&&big.state().unlocked,"cancel oversized download");
  failed=false;try{await geometry.boundedResponse(response([],10),{maxBytes:3});}catch{failed=true;}check(failed,"header size rejection");
  const fallback={ok:true,arrayBuffer:async()=>Uint8Array.from([1,2]).buffer};check((await geometry.boundedResponse(fallback,{maxBytes:2})).byteLength===2,"fallback response");
  failed=false;try{await geometry.boundedResponse({ok:false,status:404});}catch{failed=true;}check(failed,"HTTP failure");
  return count;
}
integrationTests(world,physics,motion,geometry,(v,m)=>assert.ok(v,m)).then(n=>console.log(n+" integration checks passed")).catch(e=>{console.error(e);process.exitCode=1;});
