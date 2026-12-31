const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const source=fs.readFileSync(process.argv[2]||'landscape-main.js','utf8'),ast=acorn.parse(source,{ecmaVersion:'latest'});
const c=vm.createContext({console,Math});vm.runInContext(ast.body.filter(n=>n.type==='FunctionDeclaration').map(n=>source.slice(n.start,n.end)).join('\n'),c);
vm.runInContext(`
function tri(v,a,b,c,color,m){for(const p of [a,b,c])v.push(...p,0,1,0,...color,m);}
function floor(v,x,z,X,Z,y,color,m){tri(v,[x,y,z],[x,y,Z],[X,y,Z],color,m);tri(v,[x,y,z],[X,y,Z],[X,y,z],color,m);}
let vertices=[];floor(vertices,-12,-12,12,12,0,[.35,.49,.25],6);floor(vertices,-3,-12,3,12,.02,[.4,.4,.4],32);floor(vertices,5,4,9,8,.014,[.08,.4,.48],7);floor(vertices,-9,4,-5,8,.04,[.6,.6,.6],9.6);
var sampler=wcGroundIndex([{wcSurface:wcSurfaceTriangles(vertices)}],(x,z)=>x>8&&z<-8);
var result=[sampler(-5,-5),sampler(0,0),sampler(6,5),sampler(-7,6),sampler(9,-9),sampler(14,14)];
var patch={v:[],tri(a,b,c,col,m){this.v.push(...a,...b,...c,...col,m)}},one=wcGrassPatch(patch,-4,-4,4,.10,sampler),first=JSON.stringify(patch.v);patch.v=[];var two=wcGrassPatch(patch,-4,-4,4,.10,sampler);
var samples=[];for(let x=-100;x<100;x+=3)for(let z=-100;z<100;z+=3)samples.push(wcGroundDecay(x,z));
var road={a:[-30,0],dx:60,dz:0,l:3600,w:8},safeRoad=wcRoadLotClear({x:0,z:13,w:8,d:6},[road]),badRoad=wcRoadLotClear({x:0,z:6,w:8,d:6},[road]);
var rows=[{x:-18,z:13,w:9,d:10,h:8},{x:18,z:13,w:9,d:10,h:9},{x:-18,z:-13,w:9,d:10,h:8},{x:18,z:-13,w:9,d:10,h:9}],added=wcFillStreetGaps({roads:[{w:8,pts:[{x:-40,z:0},{x:40,z:0}]}],blocks:rows,land:(x,z)=>Math.abs(x)<40&&Math.abs(z)<22,reserved:(x,z,r)=>x>24,roadDist:(x,z)=>Math.abs(z)-4,emit(){}});
var noRoadCollision=added.every(o=>wcRoadLotClear(o,[road])&&o.x<=24&&Math.abs(o.z)>6);
`,c);
assert.deepEqual(Array.from(c.result),[0,null,null,null,null,null]);assert(c.one>100&&c.one===c.two);assert.equal(c.first,JSON.stringify(c.patch.v));assert(Math.min(...c.samples)<.01&&Math.max(...c.samples)>.99);
assert(c.safeRoad&&!c.badRoad);assert(c.added.length>0&&c.noRoadCollision);
console.log('PASS surface masks: paved road, water, walkway, building exclusion, outside land');console.log('PASS deterministic grass, '+c.one+' blades on partial patch, living-to-decayed range 0–1');console.log('PASS infill: '+c.added.length+' new lots; protected areas and road envelopes kept clear');
