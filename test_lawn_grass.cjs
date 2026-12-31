const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const dir=process.argv[2]||__dirname;
const source=fs.readFileSync(path.join(dir,'wc_landscape.js'),'utf8'),c=vm.createContext({console,atob,Uint8Array,Float32Array,Math,URLSearchParams,location:{search:'?world=newcity'}});
vm.runInContext(source,c);
const result=vm.runInContext(`(()=>{const chunks=[];for(let i=-5;i<5;i++)for(let j=-5;j<5;j++){let b={v:[]};let detail=Math.hypot((i+.5)*4,(j+.5)*4)<4.6;let n=wcGrassPatch(b,i*4,j*4,4,detail?.34:.35,()=>0,true);let medium=0,bermuda=0;for(let k=0;k<b.v.length;k+=30){const tag=b.v[k+9];if(tag===6.4||tag===6.43)medium++;else if(tag===6.37)bermuda++;else throw Error('procedural geometry');if(!b.v.slice(k,k+30).every(Number.isFinite))throw Error('finite');}chunks.push({i,j,n,triangles:b.v.length/30,medium,bermuda});}
let b={v:[]};const n=wcGrassPatch(b,0,0,4,.35,(x,z)=>x<2&&z<2?0:null,true);for(let i=0;i<b.v.length;i+=10)if(b.v[i]>=2.001||b.v[i+2]>=2.001)throw Error('grass over boundary');return{chunks,quarter:n,quarters:b.v.length/30,models:WC_DENSE_GRASS.length+WC_LAWN_GRASS.length};})()`,c);
const max=Math.max(...result.chunks.map(t=>t.triangles)),avg=result.chunks.reduce((n,t)=>n+t.triangles,0)/result.chunks.length;
const visible=result.chunks.filter(t=>Math.hypot((t.i+.5)*4,(t.j+.5)*4)<12.8).reduce((n,t)=>n+t.triangles,0);
assert(result.models===18);assert(max<50000);assert(visible<650000);assert(result.quarter<100);console.log({max,average:avg,maximumVisibleFullTurfTriangles:visible,quarter:result.quarter,sourceModels:result.models});
