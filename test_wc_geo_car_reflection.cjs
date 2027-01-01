'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
for(const filename of process.argv.slice(2)){
 const src=fs.readFileSync(filename,'utf8'),start=src.indexOf('// New City car reflection:'),end=src.indexOf('render=function(){if(!activated||roomAt)',start);assert(start>=0&&end>start);
 let t=0,faces=0,created=0,calls=[],uniforms={},fbo='outside',rbo='outside-depth',rect=[22,17,800,600];
 const constants=['FRAMEBUFFER_BINDING','RENDERBUFFER_BINDING','VIEWPORT','MAX_TEXTURE_IMAGE_UNITS','MAX_CUBE_MAP_TEXTURE_SIZE','TEXTURE0','TEXTURE_CUBE_MAP','TEXTURE_CUBE_MAP_POSITIVE_X','RGBA','UNSIGNED_BYTE','TEXTURE_WRAP_S','TEXTURE_WRAP_T','CLAMP_TO_EDGE','TEXTURE_MIN_FILTER','TEXTURE_MAG_FILTER','LINEAR','RENDERBUFFER','DEPTH_COMPONENT16','FRAMEBUFFER','DEPTH_ATTACHMENT','COLOR_ATTACHMENT0','BLEND','DEPTH_TEST','COLOR_BUFFER_BIT','DEPTH_BUFFER_BIT','FRAMEBUFFER_COMPLETE'];
 const gl=Object.fromEntries(constants.map((k,i)=>[k,i+100]));Object.assign(gl,{
 getUniformLocation:(_,n)=>n,getParameter(k){if(k===gl.FRAMEBUFFER_BINDING)return fbo;if(k===gl.RENDERBUFFER_BINDING)return rbo;if(k===gl.VIEWPORT)return rect.slice();return k===gl.MAX_CUBE_MAP_TEXTURE_SIZE?4096:32;},
 uniform1i:(n,v)=>uniforms[n]=v,uniform1f:(n,v)=>uniforms[n]=v,uniform3fv:(n,v)=>uniforms[n]=v,uniformMatrix4fv(){},
 activeTexture(){},bindTexture(){},createTexture:()=>({id:++created}),texImage2D(){},texParameteri(){},createFramebuffer:()=>({id:++created}),createRenderbuffer:()=>({id:++created}),
 bindRenderbuffer(_,v){rbo=v;},renderbufferStorage(){},bindFramebuffer(_,v){fbo=v;},framebufferRenderbuffer(){},framebufferTexture2D(){faces++;},checkFramebufferStatus(){return gl.FRAMEBUFFER_COMPLETE;},viewport(...v){rect=v;},disable(){},enable(){},depthMask(){},clearColor(){},clear(){},deleteTexture(){},deleteFramebuffer(){},deleteRenderbuffer(){},
 });
 const mesh={b:'actual-resident-mesh',n:24000,wcLocalFar:true,wcFarLots:Array.from({length:30},(_,i)=>({f:{x:i,z:0},first:i*800,count:800}))};const tile={bounds:[-20,-20,80,40],meshes:[mesh,{n:10000,b:'not-far'}]};
 let rows=new Map([['t',tile]]);
 const c={gl,prog:{},console,U:{},performance:{now:()=>t},scene:'play',readyGeo:true,busy:new Set(),requests:[],wcTileFlights:new Map(),roomAt:null,mapOpen:false,phoneOpen:false,car:{x:0,z:0},cars:[],tiles:rows,quality:2,fps:60,heightAt:()=>0,ivProbeFaces:Array.from({length:6},()=>[[1,0,0],[0,1,0]]),ivProbeView:()=>({r:[0,0,1],u:[0,1,0],m:[]}),currentClimate:()=>({wet:0}),worldClock:()=>1,mul:()=>[],projection:()=>[],cc45Range(){},skyMesh:{b:'sky'},draw:(m)=>calls.push(m)};
 vm.createContext(c);vm.runInContext(src.slice(start,end)+';globalThis.reflect={wcGeoCarProbe,wcGeoCarProbeSuspend,wcGeoCarReflectLots,wcGeoCarReflectState};',c);
 const r=c.reflect,l={horizon:[.2,.3,.4],sun:[0,1,0],zenith:[.2,.4,.6],level:1};const tick=(now)=>{t=now;r.wcGeoCarProbe({e:[0,1,0]},c.car,l);assert.deepEqual(rect,[22,17,800,600]);assert.equal(fbo,'outside');assert.equal(rbo,'outside-depth');};
 const selected=r.wcGeoCarReflectLots(rows.values(),0,0);assert.equal(selected.length,12);assert(selected.every(x=>x.m===mesh));assert(selected.reduce((n,x)=>n+x.r.count,0)<=12000);
 // startup/low-FPS/streaming states never allocate or render.
 tick(0);tick(2999);assert.equal(faces,0);assert.equal(created,0);
 c.busy.add('tile');tick(3000);assert.equal(faces,0);c.busy.clear();tick(3001);tick(6000);assert.equal(faces,0);tick(6001);assert.equal(faces,1);assert.equal(uniforms.ivProbeOn,0);
 tick(6050);assert.equal(faces,1);for(let i=1;i<=5;i++)tick(6001+i*250);assert.equal(faces,6);assert.equal(uniforms.ivProbeOn,2);assert.equal(created,4);
 assert.equal(calls.filter(m=>m.b==='sky').length,6);assert.equal(calls.length,6*13);
 c.fps=30;tick(7502);assert.equal(uniforms.ivProbeOn,0);assert.equal(faces,6);
 c.fps=60;c.quality=1;tick(9000);assert.equal(faces,6);
 c.quality=2;c.wcTileFlights.set('inflight',{});tick(12000);assert.equal(faces,6);
 c.wcTileFlights.clear();tick(12001);tick(15000);assert.equal(faces,6);tick(15001);assert.equal(faces,7);assert.equal(created,4);
 r.wcGeoCarProbeSuspend();assert.equal(uniforms.ivProbeOn,0);assert(!r.wcGeoCarReflectState.valid);
 console.log('PASS',filename,'bounded actual generated probe: 12 resident lot draws/face, 6 sequential faces, shared textures, 3s stable threshold, stream/low-FPS off, state restored');
}
