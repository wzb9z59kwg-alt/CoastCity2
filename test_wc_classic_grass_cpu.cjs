const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),assert=require('assert/strict');
const after=fs.readFileSync('wc_landscape.js','utf8');let before=after;
const pairs=[["const profile=[[1,0,0],[-1,0,0],[.75,.45,.2025],[-.75,.45,.2025],[.4,.8,.64],[-.4,.8,.64],[0,1,1]];","const profile=wcGrassBlade.profile||(wcGrassBlade.profile=[[1,0,0],[-1,0,0],[.75,.45,.2025],[-.75,.45,.2025],[.4,.8,.64],[-.4,.8,.64],[0,1,1]]);"],["faces=[[0,1,2],[1,3,2],[2,3,4],[3,5,4],[4,5,6]],n=[[0,1,0],[0,1,0],[0,1,0]];","faces=wcGrassBlade.faces||(wcGrassBlade.faces=[[0,1,2],[1,3,2],[2,3,4],[3,5,4],[4,5,6]]),n=wcGrassBlade.normals||(wcGrassBlade.normals=[[0,1,0],[0,1,0],[0,1,0]]);"],["baseZ=Math.round(Z/pitch);let blades=0;","baseZ=Math.round(Z/pitch),newcity=typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='newcity';let blades=0;"],["  const newcity=typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='newcity';\n",""]];
for(const [a,b] of pairs.slice().reverse()){if(b===''){// The removed per-blade world check must be restored in the original branch.
 before=before.replace("  const col=newcity?",a+"  const col=newcity?");
 }else{assert.equal(before.split(b).length,2,b);before=before.replace(b,a);}}
const norm="function norm(v){const l=Math.hypot(...v)||1;return v.map(x=>x/l)};function sub(a,b){return a.map((v,k)=>v-b[k])};function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}";
const mesh="class Mesh{constructor(){this.v=[]}tri(a,b,c,col,m=0,ns=null){let n=norm(cross(sub(b,a),sub(c,a)));[a,b,c].forEach((p,i)=>this.v.push(...p,...(ns?ns[i]:n),...col,m))}}";
function run(raw,optim){
 const c=vm.createContext({console,Math,URLSearchParams,atob,performance,location:{search:''}});
 vm.runInContext(norm+(optim?mesh.replace("let n=norm(cross(sub(b,a),sub(c,a)));","let n=ns?null:norm(cross(sub(b,a),sub(c,a)));"):mesh)+raw,c);
 let sums=[],ms=0;
 for(let rep=0;rep<4;rep++)for(let mode of ['', '?world=newcity'])for(let step of [.085,.15,.36])for(let x of [-4,0,128]){c.location.search=mode;c.step=step;c.X=x;let t=performance.now();let [n,vertices]=vm.runInContext("(()=>{const b=new Mesh(),ground=(x,z)=>Math.abs(x-X)<3&&z<3.6?0:null;return [wcGrassPatch(b,X,0,4,step,ground,false),b.v]})()",c);ms+=performance.now()-t;sums.push([n,crypto.createHash('sha256').update(Buffer.from(Float64Array.from(vertices).buffer)).digest('hex')]);}
 return {ms,sums}
}
let a=run(before,false),b=run(after,false);assert.deepEqual(a.sums,b.sums);
console.log('PASS',a.sums.length,'classic/fallback blade patches exact mesh hashes and counts; old ms',a.ms,'new ms',b.ms);
