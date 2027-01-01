const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const install=vm.runInThisContext(fs.readFileSync(require('node:path').join(__dirname,'wc_gl_state.js'),'utf8')+'\nwcInstallGLStateCache');
function fake(){
 const g={CURRENT_PROGRAM:1,ACTIVE_TEXTURE:2,DEPTH_WRITEMASK:3,BLEND_SRC_RGB:4,BLEND_DST_RGB:5,BLEND_SRC_ALPHA:6,BLEND_DST_ALPHA:7,CULL_FACE_MODE:8,UNPACK_FLIP_Y_WEBGL:9,UNPACK_PREMULTIPLY_ALPHA_WEBGL:10,MAX_COMBINED_TEXTURE_IMAGE_UNITS:11,BLEND:12,CULL_FACE:13,TEXTURE0:100,ZERO:0,ONE:20,SRC_ALPHA:21,ONE_MINUS_SRC_ALPHA:22,DST_COLOR:23,BACK:24,FRONT:25,FRONT_AND_BACK:26,LINK_STATUS:27};
 const v=new Map([[1,null],[2,100],[3,true],[4,20],[5,0],[6,20],[7,0],[8,24],[9,false],[10,false],[11,8]]),flags=new Map([[12,false],[13,false]]);let loss=null,reads=0,checks=0;
 Object.assign(g,{canvas:{addEventListener(_,fn){loss=fn}},getParameter(p){reads++;return v.get(p)},isEnabled(p){checks++;return !!flags.get(p)},useProgram(p){if(!p||p.linked)v.set(1,p)},activeTexture(p){if(p>=100&&p<108)v.set(2,p)},depthMask(p){v.set(3,!!p)},blendFunc(a,b){this.blendFuncSeparate(a,b,a,b)},blendFuncSeparate(a,b,c,d){[a,b,c,d].forEach((x,i)=>v.set(i+4,x))},cullFace(p){if([24,25,26].includes(p))v.set(8,p)},pixelStorei(p,x){if([9,10].includes(p)&&[0,1,false,true].includes(x))v.set(p,!!x)},enable(p){flags.set(p,true)},disable(p){flags.set(p,false)},getProgramParameter(p,q){return p.linked},linkProgram(p){p.linked=true},deleteProgram(p){p.linked=false}});
 return {g,v,flags,counters:()=>[reads,checks],loss:()=>loss()};
}
const f=fake(),{g,v,flags}=f;assert(install(g));let p={linked:false};g.linkProgram(p);assert(g.getProgramParameter(p,g.LINK_STATUS));
const q0=f.counters();for(let i=0;i<100;i++){g.useProgram(i%2?p:null);g.activeTexture(100+i%8);g.depthMask(i%2);g.blendFuncSeparate(21,i%2?20:22,20,0);g.cullFace(i%2?24:25);g.pixelStorei(9,!!(i%2));g.pixelStorei(10,!i%2);(i%2?g.enable:g.disable).call(g,12);(i%2?g.disable:g.enable).call(g,13);for(let n=1;n<=10;n++)assert.equal(g.getParameter(n),v.get(n));for(let n of [12,13])assert.equal(g.isEnabled(n),flags.get(n));}
assert.deepEqual(f.counters(),q0);
g.useProgram({linked:false});assert.equal(g.getParameter(1),v.get(1));g.blendFunc(23,0);for(let n=4;n<=7;n++)assert.equal(g.getParameter(n),v.get(n));
const q1=f.counters();f.loss();g.getParameter(1);g.isEnabled(12);assert.deepEqual(f.counters(),[q1[0]+1,q1[1]+1]);
const bad=fake().g;Object.defineProperty(bad,'depthMask',{value:bad.depthMask,writable:false,configurable:false});const orig=bad.getParameter;assert.equal(install(bad),false);assert.equal(bad.getParameter,orig);
console.log('PASS 1000 state queries /200 enable queries avoided; exact draw state, unknown fallback, context loss, partial-install rollback');
