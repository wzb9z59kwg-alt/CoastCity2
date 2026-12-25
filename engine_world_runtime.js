/* Wurst City V12 world runtime. No external dependencies. */
(function(root){
"use strict";
class SpatialGrid {
  constructor(rows=[], cell=64) {
    if(!Number.isFinite(cell)||cell<=0) throw new RangeError("cell");
    this.cell=cell; this.cells=new Map(); this.rows=new Map(); this.large=new Set(); this.sequence=0;
    for(const row of rows)this.set(row.key,row);
  }
  bounds(row){
    const {x,z}=row, radius=row.radius??Math.hypot(row.w??0,row.d??0)/2;
    if(![x,z,radius].every(Number.isFinite)||radius<0)throw new TypeError("invalid bounds");
    const a=Math.floor((x-radius)/this.cell),b=Math.floor((x+radius)/this.cell),c=Math.floor((z-radius)/this.cell),d=Math.floor((z+radius)/this.cell);
    return {a,b,c,d,radius};
  }
  set(key,row){
    const box=this.bounds(row);this.delete(key);
    const record={row,box,order:this.sequence++,keys:[]};this.rows.set(key,record);
    const {a,b,c,d}=box;
    if((b-a+1)*(d-c+1)>4096||![a,b,c,d].every(Number.isSafeInteger)){this.large.add(key);return;}
    for(let i=a;i<=b;i++)for(let j=c;j<=d;j++){
      const k=i+","+j;let bucket=this.cells.get(k);if(!bucket)this.cells.set(k,bucket=new Set());bucket.add(key);record.keys.push(k);
    }
  }
  delete(key){
    const old=this.rows.get(key);if(!old)return false;
    for(const k of old.keys){const bucket=this.cells.get(k);bucket.delete(key);if(!bucket.size)this.cells.delete(k);}
    this.large.delete(key);this.rows.delete(key);return true;
  }
  query(x,z,r){
    if(![x,z,r].every(Number.isFinite)||r<0)throw new TypeError("invalid query");
    const {a,b,c,d}=this.bounds({x,z,radius:r});let keys=new Set(this.large);
    if((b-a+1)*(d-c+1)>4096||![a,b,c,d].every(Number.isSafeInteger))keys=new Set(this.rows.keys());
    else for(let i=a;i<=b;i++)for(let j=c;j<=d;j++)for(const key of this.cells.get(i+","+j)||[])keys.add(key);
    return [...keys].map(key=>this.rows.get(key)).filter(({row,box})=>Math.hypot(row.x-x,row.z-z)<=r+box.radius).sort((a,b)=>a.order-b.order).map(v=>v.row);
  }
}

function createAssetPool(load,dispose){
  const records=new Map();
  function evict(key,r){if(r.refs!==0||r.state==="pending")return;records.delete(key);if(r.state==="ready")dispose(r.value);}
  return {
    acquire(key){
      let r=records.get(key);
      if(!r){
        r={refs:0,state:"pending"};records.set(key,r);
        r.promise=Promise.resolve().then(()=>load(key)).then(value=>{r.value=value;r.state="ready";evict(key,r);return value;},error=>{r.state="failed";evict(key,r);throw error;});
      }
      r.refs++;let released=false;
      return {promise:r.promise,release(){if(released)return;released=true;r.refs--;evict(key,r);}};
    },
    stats(){return {assets:records.size,refs:[...records.values()].reduce((s,r)=>s+r.refs,0)};}
  };
}

function visibleSphere(row,camera){
  if(!camera)return true;
  const {x,z,range=Infinity,forwardX=0,forwardZ=0,halfAngle=Math.PI}=camera;
  const radius=row.radius??0,dx=row.x-x,dz=row.z-z,d=Math.hypot(dx,dz),f=Math.hypot(forwardX,forwardZ);
  if(![x,z,radius,halfAngle,forwardX,forwardZ].every(Number.isFinite)||!(range>=0)||radius<0||halfAngle<0||halfAngle>Math.PI)return true;
  if(d-radius>range)return false;
  if(d<=radius||f===0||halfAngle===Math.PI)return true;
  const angle=Math.acos(Math.max(-1,Math.min(1,(dx*forwardX+dz*forwardZ)/(d*f))));
  return angle<=halfAngle+Math.asin(Math.min(1,radius/d));
}

function createLoadBudget(maxPending=2){
  if(!Number.isInteger(maxPending)||maxPending<1)throw new RangeError("maxPending");
  let limit=maxPending,low=0,high=0;
  return {sample(fps){if(!Number.isFinite(fps)||fps<=0)return limit;
    low=fps<24?low+1:0;high=fps>45?high+1:0;
    if(low>=4){limit=Math.max(1,limit-1);low=high=0;}else if(high>=8){limit=Math.min(maxPending,limit+1);low=high=0;}return limit;
  },get limit(){return limit;}};
}

function createWorldStreamer(entries,pool,draw,{radius=180,retain=240,maxPending=2,clock=()=>performance.now(),retryMs=1500}={}){
  if(![radius,retain,retryMs].every(Number.isFinite)||radius<0||retain<radius||retryMs<0)throw new RangeError("stream bounds");
  const rows=entries.map((e,key)=>{if(typeof e.url!=="string"||!e.url)throw new TypeError("asset URL");return {...e,key};});
  const grid=new SpatialGrid(rows.map(e=>({...e,radius:0})),64), active=new Map(),assets=new Map(),failed=new Map(),budget=createLoadBudget(maxPending);
  let pending=0,closed=false;
  function release(url,record){assets.delete(url);record.lease.release();}
  function start(url){
    const lease=pool.acquire(url),record={lease,parts:null};assets.set(url,record);pending++;
    lease.promise.then(parts=>{if(assets.get(url)===record)record.parts=parts;},()=>{if(assets.get(url)===record){release(url,record);failed.set(url,clock()+retryMs);for(const [id,e] of active)if(e.url===url)active.delete(id);}}).finally(()=>pending--);
    return record;
  }
  return {
    update(x,z){
      if(closed)return;
      if(![x,z].every(Number.isFinite))throw new TypeError("position");
      for(const [id,e] of active)if(Math.hypot(e.x-x,e.z-z)>retain)active.delete(id);
      const near=grid.query(x,z,radius).sort((a,b)=>Math.hypot(a.x-x,a.z-z)-Math.hypot(b.x-x,b.z-z)||a.key-b.key);
      const needed=new Set([...active.values(),...near].map(e=>e.url));
      for(const [url,r] of assets)if(!needed.has(url))release(url,r);
      for(const [url,until] of failed)if(until<=clock()||!needed.has(url))failed.delete(url);
      for(const hit of near){const e=rows[hit.key];if(!assets.has(e.url)){if(pending>=budget.limit||failed.has(e.url))continue;start(e.url);}active.set(e.key,e);}
    },
    render(camera){if(closed)return;for(const e of active.values()){const a=assets.get(e.url);if(a&&a.parts&&visibleSphere(e,camera))draw(a.parts,e.x,e.y??0,e.z,e.yaw??0,e.scale??1);}},
    sampleFPS(fps){return budget.sample(fps);},
    stats(){return {active:active.size,assets:assets.size,pending,limit:budget.limit};},
    dispose(){if(closed)return;closed=true;active.clear();failed.clear();for(const [url,r] of assets)release(url,r);}
  };
}
const api={SpatialGrid,createAssetPool,visibleSphere,createLoadBudget,createWorldStreamer};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCWorldRuntime=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
