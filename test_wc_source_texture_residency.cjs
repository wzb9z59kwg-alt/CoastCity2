// Native source texture residency: exact draw binding state on a traced sequence,
// with original foliage, car and rigged human draw-binding code. No device FPS claim.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const src=n=>fs.readFileSync(path.join(__dirname,n),'utf8');
const state=src('wc_gl_state.js'),original=src('wc_original_assets.js'),car=src('wc_texcar.js'),human=src('wc_human_v3_runtime.js');
const humanLine=human.match(/if\(v\.tex\?\.ready\)\{if\(typeof wcBindSourceTexture[^\n]+/);
assert(humanLine,'source human actual bind anchor missing');
function build(opt){
 const gl={CURRENT_PROGRAM:1,ACTIVE_TEXTURE:2,DEPTH_WRITEMASK:3,BLEND_SRC_RGB:4,BLEND_DST_RGB:5,BLEND_SRC_ALPHA:6,BLEND_DST_ALPHA:7,CULL_FACE_MODE:8,UNPACK_FLIP_Y_WEBGL:9,UNPACK_PREMULTIPLY_ALPHA_WEBGL:10,MAX_COMBINED_TEXTURE_IMAGE_UNITS:11,BLEND:12,CULL_FACE:13,TEXTURE0:100,ZERO:0,ONE:20,SRC_ALPHA:21,ONE_MINUS_SRC_ALPHA:22,BACK:24,FRONT:25,FRONT_AND_BACK:26,LINK_STATUS:27,TEXTURE_2D:28,TEXTURE_CUBE_MAP:29,TEXTURE_3D:30,TEXTURE_2D_ARRAY:31};
 const v=new Map([[1,null],[2,100],[3,true],[4,20],[5,0],[6,20],[7,0],[8,24],[9,false],[10,false],[11,8]]),flags=new Map([[12,false],[13,false]]),bindings=new Map(),targets=new Map(),uniforms=new Map();
 let serial=0,loss=null,counts={active:0,bind:0,uniform:0},errors=0;
 Object.assign(gl,{canvas:{addEventListener(_,fn){loss=fn}},getParameter(p){return v.get(p)},isEnabled(p){return !!flags.get(p)},useProgram(p){if(!p||p.linked)v.set(1,p)},activeTexture(p){counts.active++;if(Number.isInteger(p)&&p>=100&&p<108)v.set(2,p);else errors++;},depthMask(p){v.set(3,!!p)},blendFunc(a,b){this.blendFuncSeparate(a,b,a,b)},blendFuncSeparate(a,b,c,d){[a,b,c,d].forEach((x,i)=>v.set(i+4,x))},cullFace(p){v.set(8,p)},pixelStorei(p,x){v.set(p,!!x)},enable(p){flags.set(p,true)},disable(p){flags.set(p,false)},getProgramParameter(p){return p.linked},linkProgram(p){p.linked=true},deleteProgram(p){p.linked=false},createTexture(){const tex={id:++serial};targets.set(tex,null);return tex;},bindTexture(target,t){counts.bind++;if(![28,29,30,31].includes(target)||t&&(!targets.has(t)||(targets.get(t)!==null&&targets.get(t)!==target))){errors++;return;}if(t&&targets.get(t)===null)targets.set(t,target);bindings.set(v.get(2)+'/'+target,t);},deleteTexture(t){targets.delete(t);for(const [k,b] of bindings)if(b===t)bindings.delete(k);},getUniformLocation(p,n){return p.id+'/'+n;},uniform1i(k,x){counts.uniform++;uniforms.set(k,x);},uniform1f(k,x){counts.uniform++;uniforms.set(k,x);}});
 const box=vm.createContext({console,gl,Image:function(){},wcMoreTick:0,performance});
 vm.runInContext(state+'\nif(!wcInstallGLStateCache(gl))throw Error("install failed");'+(opt?'':'\nwcBindSourceTexture=undefined;')+'\n'+original+'\n'+car+'\nvar prog={id:0};gl.linkProgram(prog);gl.getProgramParameter(prog,gl.LINK_STATUS);gl.useProgram(prog);var leaf=gl.createTexture(),human=gl.createTexture(),vehicles=Array.from({length:6},()=>gl.createTexture()),post=gl.createTexture();wcTreeLeafAsked=true;wcTreeLeafReady=true;wcTreeLeafTexture=leaf;function drawHumanTexture(v){'+humanLine[0]+'}',box);
 const inv=s=>vm.runInContext(s,box);
 const snap=()=>[v.get(2),bindings.get('106/28')?.id||0,bindings.get('107/28')?.id||0,[...uniforms].sort((a,b)=>a[0].localeCompare(b[0])),errors];
 return {inv,snap,counts,loss:()=>loss(),bindings};
}
const old=build(false),next=build(true);let calls=0;
function step(code){const a=old.inv(code),b=next.inv(code);if(typeof a==='boolean'||typeof a==='number')assert.equal(b,a);assert.deepEqual(next.snap(),old.snap(),code);calls++;}
for(let frame=0;frame<60;frame++){
 // Same source foliage alpha atlas across consecutive spatial chunk draws.
 for(let tile=0;tile<120;tile++)step('wcTreeLeafBind()');
 // Body, window and repeated source model; atlas naturally changes between families.
 for(let i=0;i<48;i++){const model=i%6;for(let part=0;part<3;part++)step('wcTexCarBind({wcSourceTexture:{texture:vehicles['+model+']}})');}
 // Consecutive rigged character parts sharing reference source atlas.
 for(let a=0;a<24;a++)for(let part=0;part<2;part++)step('drawHumanTexture({tex:{ready:true,texture:human}})');
 // Post-FX explicitly overwrites/unbinds both units. No stale cache permitted.
 step('gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,post);gl.activeTexture(gl.TEXTURE0+7);gl.bindTexture(gl.TEXTURE_2D,post);gl.bindTexture(gl.TEXTURE_2D,null);gl.activeTexture(gl.TEXTURE0)');
 step('wcTreeLeafBind()');step('drawHumanTexture({tex:{ready:true,texture:human}})');
}
assert(next.counts.active<old.counts.active*.30,JSON.stringify([old.counts,next.counts]));assert(next.counts.bind<old.counts.bind*.30);assert.equal(next.counts.uniform,old.counts.uniform);
console.log('PASS',calls,'source draw-state comparisons; native GL setter counts:',old.counts,next.counts);
// Unknown active texture, wrong texture target, untracked texture, deletion,
// program change and context loss must preserve native state/restore behavior.
step('gl.activeTexture(gl.TEXTURE0+9);gl.bindTexture(gl.TEXTURE_2D,post);wcTreeLeafBind()');
step('gl.activeTexture(gl.TEXTURE0+7);gl.bindTexture(gl.TEXTURE_2D,{id:333});wcTreeLeafBind()');
step('gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_CUBE_MAP,leaf);drawHumanTexture({tex:{ready:true,texture:human}})');
step('gl.deleteTexture(human);human=gl.createTexture();drawHumanTexture({tex:{ready:true,texture:human}})');
step('gl.activeTexture(gl.TEXTURE0+3);wcTreeLeafBind()');
step('var extraProgram={id:1};gl.linkProgram(extraProgram);gl.getProgramParameter(extraProgram,gl.LINK_STATUS);gl.useProgram(extraProgram);wcTreeLeafBind()');
old.loss();next.loss();const before=next.counts.bind;
step('wcTreeLeafBind()');step('wcTreeLeafBind()');assert.equal(next.counts.bind-before,2);
console.log('PASS native fallback, unrelated units, overwrite/delete, wrong target, context loss and active-unit restoration');
