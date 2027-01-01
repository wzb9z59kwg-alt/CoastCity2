// Actual emitted grass geometry+stream: atlas readiness, preset rebuild and bounded retry.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):fs.readFileSync(0,'utf8');
const ast=acorn.parse(src,{ecmaVersion:'latest'});
const names=['wcGroundDecay','wcGrassHash','wcGrassBlade','wcSourceGrassPlant','wcGrassPatch','wcNewGrassStream'];
const parts=[];
for(const n of ast.body){
 if(n.type==='FunctionDeclaration'&&names.includes(n.id.name))parts.push(src.slice(n.start,n.end));
 else if(n.type==='VariableDeclaration'&&n.declarations.some(d=>['WC_SOURCE_GRASS','WC_DENSE_GRASS','WC_LAWN_GRASS'].includes(d.id.name)))parts.push(src.slice(n.start,n.end));
}
assert.equal(parts.length,9,'actual grass module definitions');
const mk=(code)=>{const c=vm.createContext({console,Math,URLSearchParams,atob,Uint8Array,Float32Array,location:{search:'?world=newcity'}});vm.runInContext(code,c);return c;};
const after=mk(parts.join('\n'));
const sha=v=>crypto.createHash('sha256').update(Buffer.from(Float64Array.from(v).buffer)).digest('hex');
let samples=0,plants=0,vertices=0,all=crypto.createHash('sha256');
for(const [x,z] of [[0,0],[-4,-4],[128,244],[-152,28],[1160,2400]])for(const step of [.34,.35,.36,.4])for(const mask of [0,1,2]){
 const ground=(X,Z)=>{if(mask===1&&(X>x+2||Z>z+2)||mask===2&&((X-x)**2+(Z-z)**2>9||Math.abs(Z-z-1.6)<.2))return null;return mask===2?.1:0};
 after.ground=ground;after.X=x;after.Z=z;after.step=step;
 const make=c=>vm.runInContext('(()=>{const b={v:[]};let n=wcGrassPatch(b,X,Z,4,step,ground,true);return [n,b.v]})()',c);
 const b=make(after);all.update(sha(b[1]));samples++;plants+=b[0];vertices+=b[1].length/10;
}
// Golden SHA256 from the exact published source mesh geometry in 5a0855a99e5708057688814d43cb0d553ccad460.
assert.equal(all.digest('hex'),'9d3d22901c7530e52ddf6e7edb326643904baa7164e4fae7fb83ee01ecb9b601');
assert.equal(samples,60);assert.equal(plants,3838);assert.equal(vertices,1591938);
const c=mk(parts.join('\n'));
vm.runInContext(`
 let ready=false,bound=null,builds=0,deleted=0,draws=[];
 function wcTreeLeafBind(){return ready;}
 const gl={deleteBuffer(){deleted++;}};
 class Mesh{
  constructor(){this.v=[];}
  tri(a,b,c,col,m){for(const p of [a,b,c])this.v.push(...p,0,1,0,...col,m);}
  upload(){builds++;return {b:{},n:this.v.length/10,material:this.v[9]};}
 }
 function draw(m){draws.push(m);}
 const stream=wcNewGrassStream(true),key='14/0/0',ground=(x,z)=>x>0&&x<8&&z>0&&z<8?0:null;
 function frame(tier){draws=[];const b=builds;stream.draw(key,2,2,ground,tier);return {built:builds-b,materials:draws.map(m=>m.material),verts:draws.reduce((n,m)=>n+m.n,0)};}
 this.streamTest=()=>{let start;for(let i=0;i<60;i++)start=frame(1);
 if(!start.verts||start.materials.some(m=>m!==6.35))throw Error('missing fallback blades');
 ready=true;let one=frame(1);if(one.built>1)throw Error('atlas transition upload budget');
 let low;for(let i=0;i<60;i++)low=frame(1);
 if(!low.verts||low.materials.some(m=>m===6.35))throw Error('source atlas never replaced fallback');
 let high;for(let i=0;i<60;i++)high=frame(2);
 if(high.verts<=low.verts)throw Error('old lower density persisted after quality change '+JSON.stringify([low,high]));
 let stable=frame(2);if(stable.built!==0||stable.verts!==high.verts)throw Error('unnecessary rebuild');
 return {fallbackVertices:start.verts,lowSourceVertices:low.verts,highSourceVertices:high.verts,deleted};
 };`,c);
const stream=c.streamTest();
const leafVar=ast.body.find(n=>n.type==='VariableDeclaration'&&n.declarations.some(d=>d.id.name==='wcTreeLeafReady'));
const leafFn=ast.body.find(n=>n.type==='FunctionDeclaration'&&n.id.name==='wcTreeLeafBind');assert(leafVar&&leafFn);const requestHelpers=ast.body.filter(n=>n.type==='FunctionDeclaration'&&['wcTreeLeafRequest','wcStartupLeafFail'].includes(n.id.name)).map(n=>src.slice(n.start,n.end)).join('\n');
const retry=vm.createContext({console:{warn(){}},Math,Date:{now:()=>time}});let time=0;
vm.runInContext(`
 let requests=[],prog={},gl={CURRENT_PROGRAM:1,getParameter(k){return k===1?prog:0;},getUniformLocation(){return {};},uniform1i(){},uniform1f(){}};
 class Image{constructor(){requests.push(this);}set src(v){this.url=v;}}
 var wcStartupLeafBusy=false;\n ${src.slice(leafVar.start,leafVar.end)}
 ${requestHelpers}\n ${src.slice(leafFn.start,leafFn.end)}
 this.bind=wcTreeLeafBind;this.requests=requests;
`,retry);
assert.equal(retry.bind(),false);assert.equal(retry.requests.length,1);retry.requests[0].onerror();
for(let i=0;i<100;i++)retry.bind();assert.equal(retry.requests.length,1);
time=1500;retry.bind();assert.equal(retry.requests.length,2);retry.requests[1].onerror();
time=4500;retry.bind();assert.equal(retry.requests.length,3);retry.requests[2].onerror();
time=10500;retry.bind();assert.equal(retry.requests.length,4);retry.requests[3].onerror();
time=1000000;retry.bind();assert.equal(retry.requests.length,4);
console.log('PASS actual generated grass:',{samples,plants,vertices,stream,atlasRequests:retry.requests.length});