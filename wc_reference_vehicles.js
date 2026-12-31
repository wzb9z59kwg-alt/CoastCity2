// Original CC0 Mint reference vehicle geometry (actual source positions and diffuse samples).
// For ordinary intact cars only, nearest at high quality. Current gameplay/damaged/special models remain fallback.
const wcRefCarAssets=[{key:'sedan',count:13234},{key:'suv',count:13289}],wcRefCarModels=[null,null],wcRefCarLoads=[null,null],wcRefCarNear=new Set();
function wcRefCarDecode(raw,suv){
 const d=new DataView(raw),count=wcRefCarAssets[suv?1:0].count;
 if(d.byteLength!==count*3*14)throw Error('reference vehicle asset size mismatch');
 const b=new Mesh();
 for(let i=0;i<d.byteLength;i+=14){
  const x=d.getInt16(i,true)*.001,y=d.getInt16(i+2,true)*.001,z=d.getInt16(i+4,true)*.001;
  if(Math.abs(x)>1.15||y<-.01||y>1.86||Math.abs(z)>2.17)throw Error('reference vehicle bounds');
  b.v.push(x,y,z,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,d.getUint16(i+12,true)*.01);
 }
 // Existing real car cabin: retained seats, dash, steering wheel, doors and occupant positions.
 wcCabinDetail(b,suv,suv?1.02:.73,suv?1.84:1.32,-1.3);
 return wcVehicleUpload(b);
}
function wcRefCarLoad(kind){
 if(wcRefCarLoads[kind])return;const a=wcRefCarAssets[kind];
 wcRefCarLoads[kind]=fetch('/assets/wc-reference-'+a.key+'-v1.bin').then(r=>{if(!r.ok)throw Error('reference car HTTP '+r.status);return r.arrayBuffer();}).then(data=>{wcRefCarModels[kind]=wcRefCarDecode(data,!!kind);}).catch(err=>{console.warn('Reference car fallback:',err.message);});
}
function wcRefCarFrame(){wcRefCarNear.clear();}
function wcRefCarModel(c){
 if(!c||quality<2||!Array.isArray(wcOriginalEye)||vehicleEntry?.c===c||roomAt||c.geoOwned||c.cc93Wreck||c.cc97Tires)return null;
 const distance=Math.hypot(c.x-wcOriginalEye[0],c.z-wcOriginalEye[2]),high=quality>=3;
 if(distance>(high?29:19))return null;
 const cap=high&&fps>=30?2:1;
 if(c!==car&&!wcRefCarNear.has(c)&&wcRefCarNear.size>=cap)return null;
 // Player's own vehicle remains priority; never upload more than two cached source models.
 const i=c.kind?1:0;if(!wcRefCarModels[i]){wcRefCarLoad(i);return null;}
 wcRefCarNear.add(c);return wcRefCarModels[i];
}
