const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');assert(geo.some(n=>n.type==='FunctionDeclaration'&&n.id?.name==='wcTrafficOverlap'),'traffic contact must be defined in the same geographic scope as wcGeoTick');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly','wcGeoColliderPresent'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({console,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){const walkTriangles=[];for(let i=0;i<this.v.length;i+=30){if(Math.abs(this.v[i+9]-9.65)<.001&&Math.min(this.v[i+1],this.v[i+11],this.v[i+21])>.11)walkTriangles.push([0,10,20].map(j=>[this.v[i+j],this.v[i+j+2]]));}return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[],walkTriangles}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};const local=src.slice(src.indexOf('// The large hand-drawn V14 world'),src.indexOf('async function elevation('));assert(local.includes('wcWorkSiteStatus'));vm.runInContext(local+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}



const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),results=[];
for(const raw of raws){c.raw=raw;let result;for(let i=0;i<100;i++)try{
 const t=vm.runInContext('(()=>{const t=wcLocalTileDecode(raw);wcLocalBuild(t);return t;})()',c,{timeout:60000});c.t=t;
 result=vm.runInContext(`(()=>{
  const all=[...new Set([...t.grid.values()].flat())],out=t.wcWorkSites,contacts=all.filter(f=>f.wcWorkSite),errors=[];
  if(contacts.length!==out.reduce((n,q)=>n+q.props.length,0))errors.push('source/collision count');
  if(out.length&&!t.wcWorkSiteStatus?.ready)errors.push('missing upload visibility');
  for(const p of out){if(!wcWorkSiteGround(t,p.x,p.z)||t.wcGround(p.x,p.z)!==null)errors.push('ground foliage mask');for(const [x,z] of p.ring)if(!wcLocalOnLand(t,x,z)||wcLocalRoadClearance(t,x,z)<2.4||wcLocalReserved(x,z,.1))errors.push('site geometry clearance');}
  for(const f of contacts){if(!wcGeoColliderPresent(f))errors.push('missing collider');t.wcWorkSiteStatus.ready=false;if(wcGeoColliderPresent(f))errors.push('invisible collider');t.wcWorkSiteStatus.ready=true;}
  const triangles=out.reduce((n,p)=>n+384+p.props.reduce((k,r)=>k+wcWorkSource(r[0]).length,0),0);return {tx:t.tx,tz:t.ty,sites:out.length,construction:out.filter(p=>p.kind==='construction').length,neglected:out.filter(p=>p.kind==='neglected').length,props:contacts.length,triangles,errors};
 })()`,c);break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
 assert(result);results.push(result);console.log(JSON.stringify(result));assert.equal(result.errors.length,0);assert(result.sites<=2&&result.triangles<=6000);
}
const total=results.reduce((a,b)=>({sites:a.sites+b.sites,construction:a.construction+b.construction,neglected:a.neglected+b.neglected,props:a.props+b.props,triangles:a.triangles+b.triangles}),{sites:0,construction:0,neglected:0,props:0,triangles:0});assert(total.construction>=3&&total.neglected>=3,JSON.stringify(total));console.log('PASS actual emitted New City runtime/worksite collision visibility',total);
