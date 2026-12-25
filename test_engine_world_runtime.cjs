"use strict";
const assert=require("node:assert/strict");
const {SpatialGrid,createAssetPool,visibleSphere,createLoadBudget,createWorldStreamer}=require("./engine_world_runtime.js");
async function runTests(assert){
  let count=0;const check=(x,msg)=>{assert(x,msg);count++;};
  const grid=new SpatialGrid([{key:1,x:-32,z:0,w:8,d:6},{key:2,x:1000,z:1000},{key:3,x:31,z:0,radius:8}]);
  check(grid.query(-35,0,1).map(x=>x.key).join()==="1","negative coordinates");check(grid.query(24,0,0)[0].key===3,"bounds crossing");grid.set(1,{key:1,x:500,z:500});check(!grid.query(-35,0,1).length,"move invalidation");grid.delete(3);check(!grid.query(24,0,1).length,"delete");
  grid.set(9,{key:9,x:0,z:0,radius:1e6});check(grid.query(99999,0,1).some(x=>x.key===9),"oversized bounds");
  const disposed=[],pool=createAssetPool(async k=>({k}),v=>disposed.push(v.k));const a=pool.acquire("a"),b=pool.acquire("a");check(await a.promise===await b.promise,"deduplicated");a.release();check(disposed.length===0,"shared lease");b.release();b.release();check(disposed.join()==="a","dispose once");
  let resolve;const late=createAssetPool(()=>new Promise(r=>resolve=r),v=>disposed.push(v));const l=late.acquire("late");await Promise.resolve();l.release();resolve("late");await l.promise;check(disposed.includes("late")&&late.stats().assets===0,"pending release");
  check(!visibleSphere({x:100,z:0},{x:0,z:0,range:50}),"range");check(visibleSphere({x:100,z:0,radius:60},{x:0,z:0,range:50}),"edge");check(!visibleSphere({x:-10,z:0},{x:0,z:0,forwardX:1,halfAngle:0.5}),"behind");check(visibleSphere({x:5,z:0},{x:0,z:0,forwardX:1,halfAngle:0.5}),"front");
  const budget=createLoadBudget(2);for(let i=0;i<4;i++)budget.sample(15);check(budget.limit===1,"reduce load");for(let i=0;i<8;i++)budget.sample(60);check(budget.limit===2,"restore load");
  const jobs=[],draws=[],release=[];let now=0;
  const p=createAssetPool(k=>new Promise((resolve,reject)=>jobs.push({k,resolve,reject})),v=>release.push(v));
  const streamer=createWorldStreamer([{url:"a",x:1,z:0},{url:"a",x:2,z:0},{url:"b",x:3,z:0},{url:"c",x:100,z:0}],p,(parts,x)=>draws.push(x),{radius:10,retain:15,maxPending:1,clock:()=>now,retryMs:50});
  const tick=async()=>{for(let i=0;i<12;i++)await Promise.resolve();};
  streamer.update(0,0);await tick();check(jobs.length===1&&jobs[0].k==="a","nearest and bounded");jobs[0].resolve("A");await tick();streamer.render();check(draws.join()==="1,2","shared models render");streamer.update(0,0);await tick();check(jobs[1].k==="b","next priority");jobs[1].reject(Error("network"));await tick();streamer.update(0,0);await tick();check(jobs.length===2,"retry delay");now=51;streamer.update(0,0);await tick();check(jobs.length===3&&jobs[2].k==="b","retry");streamer.update(100,0);jobs[2].resolve("B");await tick();check(release.includes("A")&&release.includes("B"),"release distant and late");streamer.update(100,0);await tick();check(jobs[3].k==="c","new sector");jobs[3].resolve("C");await tick();streamer.dispose();check(p.stats().assets===0&&release.includes("C"),"dispose");
  return count;
}
runTests((ok,msg)=>assert.ok(ok,msg)).then(count=>console.log(count+" checks passed")).catch(error=>{console.error(error);process.exitCode=1;});
