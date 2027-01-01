// Fictional San Velora registration. No per-car canvas, texture, or added mesh.
// Source plate triangle indices and UV coordinates are certified against the
// authored near/mid/tiny source geometry, including rear-only sports cars.
const wcSVPlateOwners=new Map(),wcSVPlateUsed=new Set(),wcSVPlateObjects=new WeakMap();
function wcSVPlateFor(c){
 let number=wcSVPlateObjects.get(c);
 const profile=typeof window!=='undefined'?window.wcV3AvatarCode?.()||0:0,persistent=c.vehicleId?'geo:'+c.vehicleId:c.ownedId?'owned:'+profile+':'+c.ownedId:c.mpId?'mp:'+c.mpId:null;
 if(number){if(persistent&&!wcSVPlateOwners.has(persistent))wcSVPlateOwners.set(persistent,number);return number;}
 if(persistent&&wcSVPlateOwners.has(persistent)){number=wcSVPlateOwners.get(persistent);wcSVPlateObjects.set(c,number);return number;}
 const stored=Number(c.wcSVPlate),key=persistent||[c.wcSourceModel||'',Math.round(c.x*100),Math.round(c.z*100),Math.round((c.a||0)*1000)].join('|');
 if(wcSVPlateUsed.size>=90000){
  // At most 90,000 simultaneous unique numbers. Rebuild only after the
  // entire range is used. Retain all live objects and persistent identities.
  wcSVPlateUsed.clear();for(const n of wcSVPlateOwners.values())wcSVPlateUsed.add(n);
  for(const o of cars){const n=wcSVPlateObjects.get(o);if(n)wcSVPlateUsed.add(n);}
 }
 number=Number.isInteger(stored)&&stored>=10000&&stored<=99999&&!wcSVPlateUsed.has(stored)?stored:10000+(wcAuthorHash(key)%90000);
 for(let i=0;i<90000&&wcSVPlateUsed.has(number);i++)number=10000+(number-9999)%90000;
 wcSVPlateUsed.add(number);wcSVPlateObjects.set(c,number);c.wcSVPlate=number;
 if(persistent)wcSVPlateOwners.set(persistent,number);return number;
}
function wcSVPlateTag(b,key,level){
 const rows=wcSVPlateGeometry[key]?.[level];if(!rows)return;
 for(const [tri,...uv] of rows){
  const at=tri*30;if(at<0||at+30>b.v.length)throw Error('Source plate triangle range');
  for(let i=0;i<3;i++){const a=at+i*10;b.v[a+6]=uv[i*2];b.v[a+7]=uv[i*2+1];b.v[a+8]=.25;b.v[a+9]=38.125;}
 }
}
let wcSVPlateUniforms=null,wcSVPlateProgram=null,wcSVPlateLast=-1;
function wcSVPlateBind(m){
 if(!m.wcSVPlate)return;
 if(!wcSVPlateUniforms||wcSVPlateProgram!==prog){wcSVPlateProgram=prog;wcSVPlateLast=-1;wcSVPlateUniforms=[gl.getUniformLocation(prog,'wcSVPlateDigits'),gl.getUniformLocation(prog,'wcSVPlateLast')];}
 const n=m.wcSVPlate;if(wcSVPlateLast===n)return;wcSVPlateLast=n;
 gl.uniform4f(wcSVPlateUniforms[0],Math.floor(n/10000)%10,Math.floor(n/1000)%10,Math.floor(n/100)%10,Math.floor(n/10)%10);
 gl.uniform1f(wcSVPlateUniforms[1],n%10);
}
