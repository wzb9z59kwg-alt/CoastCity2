const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const s=fs.readFileSync(0,'utf8');
const x=s.indexOf('function wcResolutionFloor('),ends=['function wcLocalMassingDraw(','function smoothstepReal('].map(k=>s.indexOf(k,x)).filter(i=>i>x),y=Math.min(...ends);
assert(x>=0&&y>x);const c=vm.createContext({});vm.runInContext(s.slice(x,y),c);
const res=(...v)=>Array.from(c.wcGeoRenderSize(...v));
assert.deepEqual(res(1920,1080,1,2,.4),[1206,678]);
assert.deepEqual(res(1920,1080,1,3,.4),[1632,918]);
assert.deepEqual(res(1920,1080,1,0,.4),[500,281]);
assert.deepEqual(res(1920,1080,1,1,.4),[500,281]);
let n=0;for(const [w,h] of [[1920,1080],[390,844],[768,1024],[320,180],[0,0],[3840,2160],[1440,2560]])for(const d of [1,1.5,2,3])for(const q of [0,1,2,3])for(const scale of [.1,.4,.7,1,NaN]){const [W,H]=res(w,h,d,q,scale),cap=q===3?2600:q===2?1800:1250;assert(W>=1&&H>=1&&Math.max(W,H)<=cap);if(w&&h&&W>10&&H>10)assert(Math.abs(W/H-w/h)<.055);assert.deepEqual([W,H],res(w,h,d,q,Math.max(c.wcResolutionFloor(q),Number.isFinite(scale)?scale:1)));n++;}
assert(s.includes('const [w,h]=wcGeoRenderSize(cv.clientWidth,cv.clientHeight,window.devicePixelRatio||1,quality,scale);'));
assert(s.includes('const [w,h]=wcGeoRenderSize(cv.clientWidth,cv.clientHeight,devicePixelRatio||1,quality,scale);'));
const from=s.indexOf('const floor=wcResolutionFloor(quality);'),to=s.indexOf('}frames=ft=0}',from);
assert(from>=0&&to>from);
const code=s.slice(from,to);
c.advance=new Function('wcResolutionFloor','quality','fps','now','q','scale','clamp',code+';return scale;');
const qFrom=s.indexOf('function cc43Quality('),qTo=s.indexOf('function cc43GrassVisible(',qFrom);vm.runInContext(s.slice(qFrom,qTo),c);
let samples=0;for(let mode=0;mode<4;mode++){
 delete c.cc43Quality.state;
 let scale=1,now=0;const floor=c.wcResolutionFloor(mode),step=(fps,dt=1001)=>{now+=dt;c.cc43Quality(fps,mode);scale=c.advance(c.wcResolutionFloor,mode,fps,now,c.cc43Quality.state,scale,(x,a,b)=>Math.max(a,Math.min(b,x)));samples++;};
 for(let i=0;i<30;i++)step(9);
 assert.equal(scale,floor);
 const q=c.cc43Quality.state,stamp=q.scaleAt;for(let i=0;i<8;i++)step(8);assert.equal(q.scaleAt,stamp);
 for(let i=0;i<60;i++)step(60);assert(scale>floor);assert(scale<=1);
 scale=.2;step(15);assert.equal(scale,floor);
}
console.log('PASS actual generated resolution: configurations',n,'adaptive steps',samples,'High/Ultra 1206x678 / 1632x918 minimum at 1080p DPR1');