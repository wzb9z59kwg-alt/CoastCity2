'use strict';
// Run the production JS with a minimal instrumented WebGL state machine.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=['photorealism_phase2.js','photorealism_phase3.js','photorealism_architecture.js','photorealism_vegetation.js'].map(n=>fs.readFileSync(require('node:path').join(__dirname,n),'utf8')).join('\n');
let id=0,now=1000,framebuffer=null,program=null,active=0,draws=[],boundTextures=new Map(),attachments=new Map(),deleted=[],complete=true,depthSupported=true,hdrSupported=false,hdrRejected=false;const formats=new Map(),uniforms=new Map();
const gl={};
for(const name of ['VERTEX_SHADER','FRAGMENT_SHADER','COMPILE_STATUS','LINK_STATUS','MAX_TEXTURE_IMAGE_UNITS','ARRAY_BUFFER','STATIC_DRAW','TEXTURE_2D','DEPTH_COMPONENT','RGBA','DEPTH_COMPONENT24','UNSIGNED_INT','UNSIGNED_BYTE','RGBA16F','HALF_FLOAT','TEXTURE_WRAP_S','TEXTURE_WRAP_T','CLAMP_TO_EDGE','TEXTURE_MIN_FILTER','TEXTURE_MAG_FILTER','NEAREST','LINEAR','FRAMEBUFFER','COLOR_ATTACHMENT0','DEPTH_ATTACHMENT','FRAMEBUFFER_COMPLETE','DEPTH_TEST','BLEND','FLOAT','TRIANGLES'])gl[name]=++id;
gl.TEXTURE0=100;gl.NO_ERROR=0;
for(const name of ['Shader','Program','Texture','Framebuffer','Buffer']){gl['create'+name]=()=>({type:name,id:++id});gl['delete'+name]=o=>deleted.push(o);}
Object.assign(gl,{
 isContextLost:()=>false,getParameter:()=>hdrSupported?16:8,getExtension:name=>name==='EXT_color_buffer_float'?(hdrSupported?{}:null):(depthSupported?{}:null),
 getShaderParameter:()=>true,getProgramParameter:()=>true,getAttribLocation:()=>0,getUniformLocation:(_,n)=>n,
 activeTexture:i=>active=i,bindTexture:(_,t)=>boundTextures.set(active,t),
 bindFramebuffer:(_,f)=>framebuffer=f,framebufferTexture2D:(_,a,_2,t)=>{if(a===gl.COLOR_ATTACHMENT0)attachments.set(framebuffer,t);},
 checkFramebufferStatus:()=>complete&&!(hdrRejected&&formats.get(attachments.get(framebuffer))===gl.RGBA16F)?gl.FRAMEBUFFER_COMPLETE:0,
 useProgram:p=>program=p,drawArrays:()=>{const t=attachments.get(framebuffer);if(t)assert.ok(![...boundTextures.values()].includes(t),'feedback loop');draws.push({framebuffer,program});},
 getError:()=>0
});
for(const k of ['shaderSource','compileShader','attachShader','linkProgram','bindBuffer','bufferData','texImage2D','texParameteri','viewport','disable','enable','depthMask','disableVertexAttribArray','enableVertexAttribArray','vertexAttribPointer','uniform1i','uniform1f','uniform2f','uniform4f','uniform3fv','uniformMatrix4fv'])gl[k]=()=>{};
gl.texImage2D=(_target,_level,internal)=>formats.set(boundTextures.get(active),internal);gl.uniform1f=(n,v)=>uniforms.set(n,v);
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),sub=(a,b)=>a.map((v,i)=>v-b[i]),norm=a=>{let l=Math.hypot(...a);return a.map(v=>v/l);},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const projection=(as,fov,off)=>{let k=1/Math.tan(fov*Math.PI/360),n=.06,f=650;return [k/as,0,0,0,0,k,0,0,0,off,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0];};
const look=(e,t)=>{let f=norm(sub(t,e)),r=norm(cross(f,[0,1,0])),u=cross(r,f);return [r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-dot(r,e),-dot(u,e),dot(f,e),1];};
const mul=(a,b)=>Array.from({length:16},(_,i)=>[0,1,2,3].reduce((v,k)=>v+a[k*4+i%4]*b[(i>>2)*4+k],0));
const c={e:[0,2,0],t:[0,2,-1],fov:60,off:0};
const context=vm.createContext({gl,console:{warn(){}},URLSearchParams,location:{search:''},performance:{now:()=>now},fps:60,quality:2,scene:'play',regionIndex:0,roomAt:null,preciseFragments:{precision:23},cc44Backend:{modern:false},cc44ShaderSource:s=>s,projection,look,mul,dot,sub,norm,cross,currentClimate:()=>({wet:.8}),realDay:()=>({sun:[0,.8,-.6],horizon:[.55,.65,.8],level:.9}),worldClock:()=>12,rainMode:0,A:{p:0,n:1,c:2,m:3},prog:{main:true},bound:null,c,w:640,h:480,framebuffer:()=>framebuffer,geometry:[],inside:false});
const run=code=>vm.runInContext(code,context);
run(source);
run('render=function(){const f=wcP2Begin(c,w,h,inside);geometry.push({f,fb:framebuffer()});};wcP2Install();render();');
let first=context.geometry.at(-1);
assert.ok(first.f&&first.fb===first.f.st.sceneFB);
assert.equal(framebuffer,null);assert.equal(program,context.prog);assert.equal(draws.length,3);assert.equal(first.f.st.exposureValid,true);
assert.equal(first.f.weight,0);assert.equal(first.f.st.valid,true);
now+=16;run('render()');
let second=context.geometry.at(-1);assert.ok(second.f.weight>0);assert.notEqual(first.f.p[8],second.f.p[8]);assert.equal(draws.length,6);
assert.notEqual(draws[0].framebuffer,draws[3].framebuffer);assert.notEqual(draws[1].framebuffer,draws[4].framebuffer);
now+=16;context.c={e:[15,2,0],t:[15,2,-1],fov:60,off:0};run('render()');assert.equal(context.geometry.at(-1).f.weight,0);
now+=16;context.w=800;run('render()');assert.equal(context.geometry.at(-1).f.weight,0);assert.equal(deleted.filter(o=>o.type==='Texture').length,6);
context.inside=true;run('render()');assert.equal(context.geometry.at(-1).f,null);assert.equal(run('wcP2Begin.state.valid'),false);
context.inside=false;context.fps=25;run('render()');assert.equal(context.geometry.at(-1).f,null);
context.fps=50;now+=100;run('render()');assert.equal(context.geometry.at(-1).f,null);
now+=2600;run('render()');assert.ok(context.geometry.at(-1).f);
context.w=900;complete=false;run('render()');assert.equal(context.geometry.at(-1).f,null);assert.equal(framebuffer,null);assert.equal(run('wcP2Begin.state.failed'),true);
run('wcP2Begin.state=null');complete=true;depthSupported=false;run('render()');assert.equal(context.geometry.at(-1).f,null);assert.equal(run('wcP2Begin.state.failed'),true);
run('wcP2Begin.state=null');context.location.search='?phase2=off';depthSupported=true;run('render()');assert.equal(context.geometry.at(-1).f,null);
run('wcP2Begin.state=null');context.location.search='?phase3=off';context.w=640;const before=draws.length;run('render()');assert.equal(draws.length-before,2);assert.equal(run('wcP2Begin.state.p3Off'),true);
// Arbitrary-edge facade geometry and budget test; no dependency on map data.
const faces=[];context.mesh={quad:(...args)=>faces.push(args)};
run('wcP3Wall(mesh,[10,20],[18,26],0,18,[.75,.72,.68],{left:6000},true,true)');
assert.ok(faces.length>100);assert.ok(faces.length*6<=6000);
for(const face of faces)for(const p of face.slice(0,4))assert.ok(p.every(Number.isFinite));
assert.ok(faces.some(face=>face[5]>=4.1&&face[5]<4.4),'window glazing');
assert.ok(faces.some(face=>face.slice(0,4).some(p=>(p[0]-10)*.6-(p[2]-20)*.8>1)),'projecting balcony');
assert.equal(run('wcP3GeoBalconyClear([],{h:18},[0,0],[10,0])'),true);
assert.equal(run('wcP3GeoBalconyClear([{h:18,base:0,b:[0,-2,10,-.3]}],{h:18},[0,0],[10,0])'),false);
// FP16 capability path, explicit opt-out, and incomplete-float fallback.
hdrSupported=true;context.cc44Backend.modern=true;context.location.search='';
run('wcP2Begin.state=null;render()');
let hdr=context.geometry.at(-1).f;
assert.ok(hdr&&hdr.st.hdr);assert.equal(formats.get(hdr.st.color),gl.RGBA16F);
assert.equal(uniforms.get('hdrMode'),1);assert.equal(uniforms.get('wcP4HDR'),0);
assert.ok(hdr.st.exposureValid);assert.equal(framebuffer,null);
hdrRejected=true;run('wcP2Begin.state=null;render()');
let ldr=context.geometry.at(-1).f;assert.ok(ldr&&!ldr.st.hdr&&ldr.st.hdrRejected);
assert.equal(formats.get(ldr.st.color),gl.RGBA);
hdrRejected=false;context.location.search='?hdr=off';run('wcP2Begin.state=null;render()');
assert.equal(context.geometry.at(-1).f.st.hdr,false);
// Tree mesh topology and repeatability; a tiny triangle/ell recorder emulates Mesh.
function treeMesh(){const m={v:[],tri(a,b,c,col,mat=0){for(const p of [a,b,c])this.v.push(...p,0,1,0,...col,mat);},quad(a,b,c,d,col,mat){this.tri(a,b,c,col,mat);this.tri(a,c,d,col,mat);},ell(x,y,z,rx,ry,rz,col){this.tri([x,y+ry,z],[x+rx,y,z],[x,y,z+rz],col);}};return m;}
context.treeA=treeMesh();context.treeB=treeMesh();
run('wcP4Tree(treeA,0,0,0,4.2);wcP4Tree(treeB,0,0,0,4.2)');
assert.deepEqual(context.treeA.v,context.treeB.v);assert.ok(context.treeA.v.length>1000&&context.treeA.v.every(Number.isFinite));
assert.ok(context.treeA.v.filter((v,i)=>i%10===9&&v===35.35).length>50);
console.log('Phase 2/3/4 mock: capture, present, feedback safety, temporal reuse, cuts, resize, indoor, FPS hysteresis, unsupported depth, incomplete FBO, opt-out PASS');
