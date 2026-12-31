const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert');
const src=fs.readFileSync(process.argv[2]||'large-main.js','utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const decl=new Map(),fn=ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>src.slice(n.start,n.end));
for(const n of ast.body)if(n.type==='VariableDeclaration')for(const d of n.declarations)if(d.id.type==='Identifier'&&d.init)decl.set(d.id.name,src.slice(d.init.start,d.init.end));
let geo;for(const n of ast.body)if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))geo=n.expression.callee.body.body;
assert(geo,'world IIFE missing');for(const n of geo)if(n.type==='FunctionDeclaration'&&['area','inRing','inside','bbox','flatten','poly'].includes(n.id.name))fn.push(src.slice(n.start,n.end));
const c=vm.createContext({console,assert,Math,performance,URLSearchParams,atob,window:{},setTimeout(){},navigator:{},location:{search:'?world=newcity',pathname:''},document:{getElementById(){return {style:{}}}},gl:{deleteBuffer(){},createBuffer(){return {}},bindBuffer(){},bufferData(_,v){this.last=v},ARRAY_BUFFER:1,STATIC_DRAW:2}});
vm.runInContext(fn.join('\n'),c);
const meshDecl=ast.body.find(n=>n.type==='ClassDeclaration'&&n.id.name==='Mesh');assert(meshDecl);vm.runInContext(src.slice(meshDecl.start,meshDecl.end)+`
Mesh.prototype.upload=function(){return {b:{},n:this.v.length/10,wcOriginal:this.wcOriginal,wcSurface:[]}};const white=[1,1,1],unit=[1,1,1];let triangulate,bound;`,c);
c.meta=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):{airport:null,landmarks:{}};vm.runInContext(fs.readFileSync(process.argv[5]||'wc_local_world.js','utf8')+'\ntriangulate=wcLocalTriangulate;wcLocalMetadata=meta;',c);
function load(name,stack=[]){if(stack.includes(name))throw Error('cycle '+name);if(!decl.has(name))throw Error('no declaration '+name);let init=decl.get(name);if(init.length>100000||/\b(document|window|fetch|localStorage|sessionStorage|requestAnimationFrame)\b/.test(init))throw Error('unsafe initializer '+name);
 for(let i=0;i<80;i++){try{vm.runInContext('var '+name+'=('+init+');',c);return;}catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1],[...stack,name]);}}}
// Real generated streaming-city actor initialization, not hand-authored counts.
for(const n of geo)if(n.type==='FunctionDeclaration'&&['lifeFor','wcGeoSidewalkRoute','wcGeoPose'].includes(n.id.name))vm.runInContext(src.slice(n.start,n.end),c);
vm.runInContext('const wcLocalWorld=true;const geoLife=new WeakMap();function makeCar(x,z,a){return {x,z,a,w:1.9,d:4.3}};function heightAt(x,z){return wcLocalHeight(t,x,z)};function wetAt(x,z){return !wcLocalOnLand(t,x,z)};function geoCarClear(o,x,z,a){return [0,-.8,.8].every(side=>[0,-1.7,1.7].every(d=>{const X=x+Math.cos(a)*side+Math.sin(a)*d,Z=z-Math.sin(a)*side+Math.cos(a)*d;return wcLocalOnLand(t,X,Z)&&!(t.grid.get(Math.floor(X/32)+","+Math.floor(Z/32))||[]).some(f=>wcPointRing(X,Z,f.rings[0]));}))}',c);


const raws=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),results=[];
for(const raw of raws.filter(t=>t.houses.length)){c.raw=raw;let result;
 for(let retry=0;retry<60;retry++)try{
 result=vm.runInContext(`(()=>{const t=wcLocalTileDecode(raw),near=wcSpatialBuildings(t.buildings,f=>f.b),tangent=wcRoadLocal(wcRoadSegments(t.roads)),b=new Mesh(),time=performance.now();
 t.wcRoadAt=wcRoadLocal(wcLocalRoadSegments(t.roads));t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));t.wcJunctionNodes=wcLocalJunctionIndex(t);
 t.wcPavingAudit={seamTriangles:0,frontagePolygons:0};t.wcWalkBuildingAt=(x,z)=>near(x,z,.08).some(f=>wcPointRing(x,z,f.rings[0]));
 for(const r of t.roads)wcLocalRoadMesh(b,r,t);wcLocalRoadJoints(b,t);
 if(typeof wcLocalPavingNodeFills==='function')wcLocalPavingNodeFills(b,t);
 t.wcWalkBuildingAt=null;t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);
 for(const f of t.buildings){if(!f.owned)continue;const edges=wcRectEdges(f),clear=(x,z)=>wcLocalOnLand(t,x,z)&&wcLocalRoadClearance(t,x,z)>=.15&&!near(x,z,.35).some(o=>o!==f&&wcPointRing(x,z,o.rings[0]));f.wcEntry=wcChooseEntry(edges,tangent(f.x,f.z),clear,f.a);}
 if(typeof wcLocalFrontagePaving==='function')wcLocalFrontagePaving(b,t,near,wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask),5));
 let frontageSamples=0,frontageArea=0,maxGrade=0,badFrontage=0;
 const frontageRecords=new Set([...t.wcFrontageGrid.values()].flat());
 for(const o of frontageRecords){
  assert(o.heights.length===o.ring.length);
  for(let i=1;i+1<o.ring.length;i++){
   const A=o.ring[0],B=o.ring[i],C=o.ring[i+1],x=(A[0]+B[0]+C[0])/3,z=(A[1]+B[1]+C[1])/3,
   y=(o.heights[0]+o.heights[i]+o.heights[i+1])/3,edge=wcLocalRoadClearance(t,x,z);
   const area=Math.abs((B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]))*.5;frontageArea+=area;
   if(area<1e-8)continue;
   const top=t.wcFrontageHeightAt(x,z);
   if(edge<1.86||!t.wcPavedFrontAt(x,z)||wcLocalGrassGround(t,x,z)!==null||top===null||top<y-.002||top>.21||top<0)badFrontage++;
   if(edge>2.005){frontageSamples++;if(Math.abs(wcLocalHeight(t,x,z)-top)>.001)badFrontage++;}
   maxGrade=Math.max(maxGrade,...o.heights);
  }
 }

 const cells=new Map(),roads=[],pave=[],bad=[];let curbCaps=0,paintTriangles=0;
 function cover(x,z,T){const [a,b,c]=T,sign=(q,p,r)=>(q[0]-r[0])*(p[1]-r[1])-(p[0]-r[0])*(q[1]-r[1]),d=[sign([x,z],a,b),sign([x,z],b,c),sign([x,z],c,a)];return !(d.some(q=>q<-.00001)&&d.some(q=>q>.00001));}
 for(let i=0;i<b.v.length;i+=30){const tag=b.v[i+9];if(Math.abs(tag-33.55)<.001||Math.abs(tag+15)<.001){const x=(b.v[i]+b.v[i+10]+b.v[i+20])/3,z=(b.v[i+2]+b.v[i+12]+b.v[i+22])/3,edge=wcLocalRoadClearance(t,x,z);if(Math.abs(tag-33.55)<.001){curbCaps++;if(edge<-.025)bad.push([x,z,'curb cap over road']);}else{paintTriangles++;if(edge>-.08)bad.push([x,z,'paint outside asphalt']);}continue;}if(tag>31.95&&tag<32.1){roads.push(...b.v.slice(i,i+30));continue;}if(tag<9.635||tag>9.685)continue;
 const tri=[0,10,20].map(o=>[b.v[i+o],b.v[i+o+2]]),bb=[Math.min(...tri.map(p=>p[0])),Math.min(...tri.map(p=>p[1])),Math.max(...tri.map(p=>p[0])),Math.max(...tri.map(p=>p[1]))],Y=b.v[i+1];
 for(let x=Math.floor(bb[0]/4);x<=Math.floor(bb[2]/4);x++)for(let z=Math.floor(bb[1]/4);z<=Math.floor(bb[3]/4);z++){const k=x+','+z;if(!cells.has(k))cells.set(k,[]);cells.get(k).push(tri);}
 if(Y>.135&&Y<.145&&tag===9.65){const X=tri.reduce((a,p)=>a+p[0],0)/3,Z=tri.reduce((a,p)=>a+p[1],0)/3;if(wcLocalRoadClearance(t,X,Z)<-.03)bad.push([X,Z,'road overlap']);}
 if(tag===9.65&&b.v[i+4]<0)bad.push([tri[0][0],tri[0][1],'downward sidewalk/forecourt normal']);if(Y>.009&&Y<.013&&tag===9.65){const X=tri.reduce((a,p)=>a+p[0],0)/3,Z=tri.reduce((a,p)=>a+p[1],0)/3;if(wcLocalRoadClearance(t,X,Z)<1.86)bad.push([X,Z,'frontage too near road']);if(!t.wcPavedFrontAt?.(X,Z)||wcLocalGrassGround(t,X,Z)!==null)bad.push([X,Z,'frontage grass mask']);}
 }
 let samples=0,covered=0,localSamples=0,localCovered=0;
 for(const r of t.roads){if(r.bridge||r.airport)continue;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)continue;for(let i=.25;i<L;i+=.55)for(const side of [-1,1])for(const pad of [.35,1.05,1.72]){
 const x=A[0]+dx*i/L-dz/L*side*(r.w/2+pad),z=A[1]+dz*i/L+dx/L*side*(r.w/2+pad);
 if(x<t.bounds[0]||x>=t.bounds[2]||z<t.bounds[1]||z>=t.bounds[3])continue;const d=wcLocalRoadClearance(t,x,z);
 if(d<.20||d>1.92||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z)||near(x,z,.08).some(f=>wcPointRing(x,z,f.rings[0])))continue;
 const ok=(cells.get(Math.floor(x/4)+','+Math.floor(z/4))||[]).some(T=>cover(x,z,T));
 samples++;if(ok)covered++;if(Math.hypot(x+126,z-20)<55){localSamples++;if(ok)localCovered++;}
 }}
 return {tx:t.tx,ty:t.ty,samples,covered,localSamples,localCovered,curbCaps,paintTriangles,bad,frontageSamples,frontageArea,maxGrade,badFrontage,audit:t.wcPavingAudit,time:performance.now()-time,roads};
 })()`,c,{timeout:60000});break;
 }catch(e){let m=e.message.match(/^([\w$]+) is not defined$/);if(!m)throw e;load(m[1]);}
 if(!result)throw Error('no result');
 const hash=require('crypto').createHash('sha256').update(Buffer.from(Float64Array.from(result.roads).buffer)).digest('hex');delete result.roads;result.roadHash=hash;console.log(result);results.push(result);
}
if(process.argv[6])fs.writeFileSync(process.argv[6],JSON.stringify(results,null,2));
const samples=results.reduce((a,t)=>a+t.samples,0),covered=results.reduce((a,t)=>a+t.covered,0);assert(covered/samples>.999);assert(results.every(t=>!t.bad.length&&!t.badFrontage));assert(results.reduce((n,t)=>n+t.frontageSamples,0)>2000);assert(results.reduce((n,t)=>n+t.curbCaps,0)>1000);assert(results.reduce((n,t)=>n+t.paintTriangles,0)>1000);console.log('PASS actual sidewalk coverage',covered,samples,'zero tested road overlaps or grass leaks');
