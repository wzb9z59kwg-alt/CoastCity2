const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
function check(fail=false){
 const deletes=[],calls=[],gl={MAX_TEXTURE_SIZE:1,TEXTURE0:100,TEXTURE_2D:10,RGBA:11,UNSIGNED_BYTE:12,NO_ERROR:0,TEXTURE_WRAP_S:13,TEXTURE_WRAP_T:14,CLAMP_TO_EDGE:15,TEXTURE_MIN_FILTER:16,TEXTURE_MAG_FILTER:17,LINEAR_MIPMAP_LINEAR:18,LINEAR:19,getParameter:()=>2048,createTexture:()=>({fresh:true}),activeTexture:x=>calls.push(x),bindTexture(){},texImage2D(){},texParameteri(){},generateMipmap(){},getError:()=>fail?1:0,deleteTexture:t=>deletes.push(t)};
 const c=vm.createContext({gl,console:{warn(){}},window:{}});vm.runInContext(fs.readFileSync('wc_photo_runtime.js','utf8'),c);const old=[{old:true},{old:true}],s={tex:old,photoState:'decoded',photoImages:[{width:2048,height:2048},{width:2048,height:2048}]};c.wcPhotoUpload(s);assert.equal(s.photoImages,null);
 if(fail){assert.equal(s.photoState,'fallback');assert.equal(s.tex,old);assert.equal(deletes.length,1);assert(deletes[0].fresh);}
 else{assert.equal(s.photoState,'photo');assert.equal(s.tex.length,2);assert(s.tex.every(t=>t.fresh));assert.deepEqual(deletes,old);}
 assert.equal(calls.at(-1),100);
}
check();check(true);console.log('Photo upload and rollback retain sampler slots and legacy textures');
function checkExtended(fail=false){
 const deletes=[],calls=[],gl={MAX_TEXTURE_SIZE:1,TEXTURE0:100,TEXTURE_2D:10,RGBA:11,UNSIGNED_BYTE:12,NO_ERROR:0,TEXTURE_WRAP_S:13,TEXTURE_WRAP_T:14,CLAMP_TO_EDGE:15,TEXTURE_MIN_FILTER:16,TEXTURE_MAG_FILTER:17,LINEAR_MIPMAP_LINEAR:18,LINEAR:19,getParameter:()=>4096,createTexture:()=>({fresh:true}),activeTexture:x=>calls.push(x),bindTexture(){},texImage2D(){},texParameteri(){},generateMipmap(){},getError:()=>fail?1:0,deleteTexture:t=>deletes.push(t)};
 const c=vm.createContext({gl,console:{warn(){}},window:{}});vm.runInContext(fs.readFileSync('wc_photo_runtime.js','utf8'),c);const old=[{old:true},{old:true}],s={tex:old,photoState:'decoded',photoVersion:'v2',photoImages:[{width:2048,height:4096},{width:2048,height:4096}]};c.wcPhotoUpload(s);assert.equal(s.photoImages,null);
 if(fail){assert.equal(s.photoState,null);assert.equal(s.noPhotoV2,true);assert.equal(s.tex,old);}
 else {assert.equal(s.photoLevel,3);assert.equal(s.photoState,'photo');assert.deepEqual(deletes,old);}
 assert.equal(calls.at(-1),100);
}
checkExtended();checkExtended(true);console.log('Full source UV atlas and safe v1 rollback passed');
function checkFull(fail=false){
 const deletes=[],gl={MAX_TEXTURE_SIZE:1,TEXTURE0:100,TEXTURE_2D:10,RGBA:11,UNSIGNED_BYTE:12,NO_ERROR:0,TEXTURE_WRAP_S:13,TEXTURE_WRAP_T:14,CLAMP_TO_EDGE:15,TEXTURE_MIN_FILTER:16,TEXTURE_MAG_FILTER:17,LINEAR_MIPMAP_LINEAR:18,LINEAR:19,getParameter:()=>4096,createTexture:()=>({fresh:true}),activeTexture(){},bindTexture(){},texImage2D(){},texParameteri(){},generateMipmap(){},getError:()=>fail?1:0,deleteTexture:t=>deletes.push(t)};
 const c=vm.createContext({gl,console:{warn(){}},window:{}});vm.runInContext(fs.readFileSync('wc_photo_runtime.js','utf8'),c);const old=[{old:true},{old:true}],s={tex:old,photoState:'decoded',photoVersion:'v3',photoImages:[{width:4096,height:4096},{width:4096,height:4096}]};c.wcPhotoUpload(s);assert.equal(s.photoImages,null);
 if(fail){assert.equal(s.noPhotoV3,true);assert.equal(s.photoState,null);assert.equal(s.tex,old);}
 else {assert.equal(s.photoLevel,4);assert.equal(s.photoState,'photo');assert.deepEqual(deletes,old);}
}
checkFull();checkFull(true);console.log('Complete 4K source trim atlas and v2-safe rollback passed');
