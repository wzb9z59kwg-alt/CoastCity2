const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const dir=process.argv[2]||__dirname;
const source=fs.readFileSync(path.join(dir,'wc_landscape.js'),'utf8');
const sandbox={console,atob,Uint8Array,Float32Array,Math,URLSearchParams,location:{search:'?world=newcity'}};
vm.createContext(sandbox);vm.runInContext(source,sandbox);
const result=vm.runInContext(`
(()=>{let b={v:[]};let calls=0,plants=wcGrassPatch(b,0,0,4,.35,(x,z)=>{calls++;return (x<2&&z<2)?0:null;},true);
 if(plants<=0||plants>=calls||b.v.length%30)throw Error('grass mask/triangle geometry');
 let max=0;for(let i=0;i<b.v.length;i+=10){if(!b.v.slice(i,i+10).every(Number.isFinite)||b.v[i+6]<0||b.v[i+6]>1||b.v[i+7]<0||b.v[i+7]>1||![6.37,6.40,6.43].includes(b.v[i+9]))throw Error('source vertex/uv');max=Math.max(max,b.v[i+1]);}
 let all={v:[]},n=wcGrassPatch(all,0,0,4,.35,()=>0,true);
 return {plants,calls,triangles:b.v.length/30,fullChunkPlants:n,fullChunkTriangles:all.v.length/30,maxHeight:max,sourceVariantCount:WC_SOURCE_GRASS.length};})()
`,sandbox);
assert.equal(result.sourceVariantCount,21);assert(result.fullChunkTriangles<50000);assert(result.maxHeight<.35);
console.log(result);
