// New City far furniture source batches share the existing one-upload turn.
const wcFurniturePending=new Map();let wcFurniturePendingCount=0;
function wcFurnitureBatchDemand(cell,key,items,d){
 if(cell.gpu.has(key))return wcFurnitureBatch(cell,key,items);
 if(!wcOriginalColdActive)return wcFurnitureBatch(cell,key,items);
 let pending=wcFurniturePending.get(cell);if(!pending&&wcFurniturePendingCount<180){pending=new Map();wcFurniturePending.set(cell,pending);}
 if(pending){
  const old=pending.get(key);
  if(old){old.serial=wcOriginalColdSerial;old.distance=d;}
  else if(wcFurniturePendingCount<180){pending.set(key,{items,distance:d,serial:wcOriginalColdSerial});wcFurniturePendingCount++;}
 }
 return null;
}
function wcFurniturePump(){
 let chosen=null;
 for(const [cell,pending] of wcFurniturePending){
  for(const [key,r] of pending){
   if(cell.gpu.has(key)||wcOriginalColdSerial-r.serial>12){pending.delete(key);continue;}
   if(!chosen||r.distance<chosen.r.distance)chosen={cell,pending,key,r};
  }
  if(!pending.size)wcFurniturePending.delete(cell);
 }
 wcFurniturePendingCount=0;for(const p of wcFurniturePending.values())wcFurniturePendingCount+=p.size;
 if(!chosen)return false;
 const {cell,pending,key,r}=chosen;pending.delete(key);wcFurniturePendingCount--;if(!pending.size)wcFurniturePending.delete(cell);
 try{wcFurnitureBatch(cell,key,r.items);}catch(e){console.warn('Furniture batch upload deferred',e);}
 return true;
}
async function wcFacilityUploadProgressive(out,valid){
 if(!valid())return null;
 const b=gl.createBuffer();if(!b)return null;
 try{
  gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,out.byteLength,gl.STATIC_DRAW);bound=null;
  const elements=262140;// Multiple of the 30-float triangle stride.
  for(let offset=0;offset<out.length;offset+=elements){
   if(!valid()){gl.deleteBuffer(b);return null;}
   gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferSubData(gl.ARRAY_BUFFER,offset*4,out.subarray(offset,Math.min(out.length,offset+elements)));bound=null;
   if(offset+elements<out.length)await new Promise(resolve=>setTimeout(resolve,0));
  }
  if(!valid()){gl.deleteBuffer(b);return null;}
  return {b,n:out.length/10,bytes:out.byteLength};
 }catch(e){gl.deleteBuffer(b);throw e;}
}
