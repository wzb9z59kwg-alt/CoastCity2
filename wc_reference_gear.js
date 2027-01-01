// Poly Haven CC0 simplified baked game prop visuals. These never alter game damage or interactions.
const wcRefGearAssets={pistol:{count:2528},long:{count:1953},throw:{count:1502}},wcRefGearModels={},wcRefGearLoads={};
function wcRefGearDecode(raw,key){
 const d=new DataView(raw),count=wcRefGearAssets[key].count;
 if(d.byteLength!==count*3*12)throw Error('reference gear asset size');
 const b=new Mesh();
 for(let i=0;i<d.byteLength;i+=12){
  const x=d.getInt16(i,true)*.001,y=d.getInt16(i+2,true)*.001,z=d.getInt16(i+4,true)*.001;
  if(Math.abs(x)>1||Math.abs(y)>1.3||Math.abs(z)>.8)throw Error('game prop bounds');
  b.v.push(x,y,z,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,key==='throw'?0:16.25);
 }
 const model=b.upload();if(key==='throw')return model;
 model.wcSourceGear=true;
 for(let i=9;i<b.v.length;i+=10)b.v[i]=0;model.wcCarryMesh=b.upload();
 return model;
}
function wcRefGearLoad(key){
 if(wcRefGearLoads[key])return;
 wcRefGearLoads[key]=fetch('/assets/wc-refprop-'+key+'-v1.bin').then(r=>{if(!r.ok)throw Error('reference gear HTTP '+r.status);return r.arrayBuffer();}).then(data=>{wcRefGearModels[key]=wcRefGearDecode(data,key);}).catch(err=>console.warn('Reference gear fallback:',err.message));
}
function wcRefGearFor(id,p){
 const old=carriedEquipment[id],key=id===1?'pistol':id===3?'long':null;
 if(!key||!old||!p)return old;
 if(p!==player&&(quality<2||Math.hypot(p.x-wcOriginalEye[0],p.z-wcOriginalEye[2])>(quality>=3?35:20)))return old;
 if(!wcRefGearModels[key]){wcRefGearLoad(key);return old;}
 return wcRefGearModels[key];
}
// The ordinary prop pass must always bind a plain-material visual, even while optional
// reference data is loading or if its upload was incomplete.
function wcRefGearDisplay(id,p){
 const mesh=wcRefGearFor(id,p)?.wcCarryMesh,old=carriedEquipment[id]?.wcCarryMesh;
 const valid=m=>m&&m.b&&Number.isFinite(m.n)&&m.n>0;
 return valid(mesh)?mesh:valid(old)?old:null;
}
function wcRefGearMeshIs(mesh){return !!mesh?.wcSourceGear;}
// Per-object decorative rest orientation about the existing animated attachment.
// The operational animation, aiming, interaction and item state are untouched.
const wcRefGearRestVisual=[[0,0],[.045,-.065],[-.045,.035],[.015,.075],[.08,-.10],[-.06,.12]];
function wcRefGearRestAngles(id,angles,mix){const v=wcRefGearRestVisual[id]||wcRefGearRestVisual[0],q=Math.max(0,Math.min(1,mix||0));return [angles[0]+v[0]*q,angles[1]+v[1]*q];}
// Same already licensed decorative prop in its held and world display passes.
// This only chooses a visual mesh; item state and gameplay stay untouched.
function wcRefHeldExtra(i,old){
 if(i!==4)return old;
 if(!wcRefGearModels.throw){wcRefGearLoad('throw');return old;}
 const m=wcRefGearModels.throw;return m&&m.b&&Number.isFinite(m.n)&&m.n>0?m:old;
}
function wcRefThrownGear(old){
 if(quality<2)return old;
 if(!wcRefGearModels.throw){wcRefGearLoad('throw');return old;}
 return wcRefGearModels.throw;
}

// Art-only held prop readability. Scale around the existing animated attachment,
// never actor body size, inventory logic, interaction bounds or simulation.
const wcRefHeldVisualScale=[1,1.52,1.30,1.22,1.24,1.30];
function wcRefGearVisualSize(id,size){const q=wcRefHeldVisualScale[id]||1;return size.map(x=>x*q);}

