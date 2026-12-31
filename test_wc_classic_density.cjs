const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
function roads(filename){
 const src=fs.readFileSync(filename,'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'}),wanted=new Set(['cc49Layout','cc49Roads','cc34Inside','cc46StuntReserve']);
 const funcs=ast.body.filter(n=>n.type==='FunctionDeclaration'&&wanted.has(n.id.name)).map(n=>src.slice(n.start,n.end)).join('\n');
 const cx=vm.createContext({Math});
 vm.runInContext(funcs+'\nconst D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);',cx);
 return vm.runInContext(`(()=>{const nodes=[],roads=[],addNode=(x,z)=>{let i=nodes.length;nodes.push({x,z,i,links:[]});return i},road=(i,j,bend,w)=>{const a=nodes[i],b=nodes[j];a.links.push({v:b});b.links.push({v:a});roads.push({a,b,bend,w})};cc49Roads(nodes,addNode,road,roads);const seen=new Set(),q=[nodes[0]];while(q.length){const a=q.pop();if(seen.has(a))continue;seen.add(a);q.push(...a.links.map(e=>e.v));}return {nodes:nodes.length,edges:roads.length,connected:seen.size,isolated:nodes.filter(n=>!n.links.length).length,layout:cc49Layout().islands.map(v=>v.poly),districts:cc49Layout().islands.map(v=>({name:v.name,nodes:nodes.filter(n=>cc34Inside(v.poly,n.x,n.z)).length,roads:roads.filter(r=>cc34Inside(v.poly,r.a.x,r.a.z)&&cc34Inside(v.poly,r.b.x,r.b.z)).length}))};})()`,cx,{timeout:60000});
}
const a=roads(process.argv[2]),b=roads(process.argv[3]);console.log('old',a.nodes,a.edges,a.connected,a.isolated,'new',b.nodes,b.edges,b.connected,b.isolated);assert.deepEqual(JSON.parse(JSON.stringify(a.layout)),JSON.parse(JSON.stringify(b.layout)));assert(b.nodes>a.nodes&&b.edges>a.edges);assert(b.isolated<=a.isolated);assert(b.connected/b.nodes>=a.connected/a.nodes-.02);

console.log('district comparison',JSON.stringify(a.districts.map((v,i)=>[v.name,v.nodes,b.districts[i].nodes,v.roads,b.districts[i].roads])));for(let i=0;i<11;i++){assert(b.districts[i].nodes>=a.districts[i].nodes);assert(b.districts[i].roads>=a.districts[i].roads);}
