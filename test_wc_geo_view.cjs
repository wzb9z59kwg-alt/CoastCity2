const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const world=fs.readFileSync(__dirname+'/wc_local_world.js','utf8'),facade=fs.readFileSync(__dirname+'/wc_facade_runtime.js','utf8');
const range=(s,a,b)=>s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)));
const ctx=vm.createContext({console,Math,quality:3,fps:60});
vm.runInContext(range(facade,'let wcFacadeView=null;','function wcFacadeSource(')+range(world,'function wcLocalFacadeDistance(','function wcLocalMassingDraw(')+'; this.begin=wcFacadeBegin;this.score=wcLocalFacadeScore;this.visible=wcLocalFacadeVisible;this.tile=wcLocalTileDetailScore;this.res=wcGeoRenderSize;',ctx);
const eye=[0,1.8,0],front={x:0,z:30,w:10,d:10,a:0},back={x:0,z:-5,w:2,d:2,a:0},side={x:45,z:2,w:6,d:6,a:.8};
ctx.begin({e:eye,t:[0,1.8,1]});assert(ctx.visible(front,eye));assert(!ctx.visible(back,eye));assert(!ctx.visible(side,eye));assert(ctx.score(front,eye)<ctx.score(back,eye));assert(ctx.tile({bounds:[-10,15,10,35]},eye)<ctx.tile({bounds:[-10,-35,10,-15]},eye));
assert(ctx.visible({x:0,z:-1,w:6,d:8},eye),'camera within large footprint');
ctx.begin({e:eye,t:[0,1.8,-1]});assert(ctx.visible(back,eye));assert(!ctx.visible(front,eye));
ctx.begin();assert(ctx.visible(front,eye)&&ctx.visible(back,eye));
function res(w,h,d,q,s){return Array.from(ctx.res(w,h,d,q,s))}
assert.deepEqual(res(1920,1080,1,3,1),[1920,1080]);
assert.deepEqual(res(1920,1080,1,2,1),[1800,1012]);
assert.deepEqual(res(1920,1080,1,1,1),[1250,703]);
assert.deepEqual(res(1920,1080,1,3,.5),[960,540]);
assert.deepEqual(res(1280,720,2,3,1),[2560,1440]);
for(const [w,h] of [[1920,1080],[390,844],[768,1024],[320,180],[0,0]])for(const d of [1,2,3])for(const q of [1,2,3])for(const s of [.4,.7,1]){
 const [W,H]=res(w,h,d,q,s),cap=q===3?2600:q===2?1800:1250;
 assert(W>=1&&H>=1&&Math.max(W,H)<=cap);
 if(w&&h&&W>10&&H>10)assert(Math.abs(W/H-w/h)<.025);
}
console.log('PASS conservative camera-aware source facade priority; actual geo resolution caps and adaptive scale 135 configurations');
