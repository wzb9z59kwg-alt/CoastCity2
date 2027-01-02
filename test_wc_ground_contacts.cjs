/* Exercise the exact emitted collision helpers, the actual Classic contact
   hook and the source New City hull against real map lots, not mock car art. */
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'}),names=['wcGroundContactNormal','wcGroundContactRectangle','wcGroundContactZone','wcGroundContactMotion','cc84Crash','wcGeoPlayerHull','wcGeoOverlapArea','geoInitRamps'];const code=[];
function find(n){if(n.type==='FunctionDeclaration'&&names.includes(n.id.name))code.push(src.slice(n.start,n.end));if(n.type==='VariableDeclaration')for(const q of n.declarations)if(['wcGeoCarHullMM','wcGeoCarHull'].includes(q.id?.name))code.push(src.slice(n.start,n.end));if(n.type==='ExpressionStatement'&&n.expression.type==='CallExpression'&&n.expression.callee.type==='FunctionExpression'&&src.slice(n.start,n.start+200).includes('const wcNewCity='))for(const x of n.expression.callee.body.body)find(x);}
for(const n of ast.body)find(n);
for(const n of names)assert(code.some(q=>q.startsWith('function '+n+'(')),n);
const c=vm.createContext({Math,console});vm.runInContext(code.join('\n')+`
let blocks=[],cars=[],race=false,people=[],guards=[],car=null;
let wcNewCity=true,geoRamps=[],geoStunt=null,geoStuntHeight=0;const player={x:0,z:0};function need(){return {roads:[{w:9,points:[[100,100],[155,100]]}]};}function wetAt(){return false;}function D(a,b){return Math.hypot(a.x-b.x,a.z-b.z);}
function rampCases(){wcNewCity=true;geoInitRamps();const newCity=geoRamps.length;wcNewCity=false;geoInitRamps();return [newCity,geoRamps.length];}

function wcMoreSourceKey(o){return o.model||'fastback'}function wcVehicleCollisionPresent(){return true;}function cc93Land(){return true;}
function cc101Blocks(c,t,o){return wcGeoOverlapArea(wcGroundContactRectangle(o),wcGroundContactRectangle(t))>1e-8;}
function clearCar(c,x,z,a){const t={...c,x,z,a};return ![...blocks,...cars.filter(q=>q!==c)].some(o=>cc101Blocks(c,t,o));}
function wcPedContact(){return false;}function cc84Launch(){throw Error('arbitrary contact launch');}
const body=(v=3)=>({x:0,z:0,a:0,w:2,d:4.3,v,airY:0,airVY:0,airborne:false});
function cases(){const out=[];
 for(const v of [1.5,4,10,20,40,-3]){const c=body(v),wall=wcGroundContactRectangle({x:0,z:v<0?-3.2:3.2,w:8,d:2,a:0});let allowed=0;
  wcGroundContactMotion(c,0,v<0?-.3:.3,0,wall,()=>{allowed++;return true});out.push([c.v,c.x,c.z,c.airY,c.airborne,allowed]);}
 const hit=body(6),side=wcGroundContactRectangle({x:2,z:0,w:2,d:8,a:0});let attempts=0;
 const slid=wcGroundContactMotion(hit,.2,.30,0,side,(x,z,a)=>{attempts++;return Math.abs(x)<.00001&&z>0});
 const bad=body(6);wcGroundContactMotion(bad,.2,.30,0,side,()=>false);
 car=body(3);blocks=[{x:0,z:3.15,w:8,d:2,a:0,h:1}];cars=[car];const stopped=cc84Crash(car,0,.2,0),classic=[car.v,car.airY,car.airborne];
 car=body(18);blocks=[];const other={...body(1),z:4.2};cars=[car,other];const carStop=cc84Crash(car,0,.3,0),classicOther=[car.v,car.airY,car.airborne,other.v,other.airY,other.airborne];
 return {out,slide:[slid,hit.x,hit.z,hit.v,hit.airY,attempts],blocked:[bad.x,bad.z,bad.v],stopped,classic,carStop,classicOther};
}
`,c);
const q=vm.runInContext('cases()',c);for(const row of q.out)assert.deepEqual(Array.from(row),[0,0,0,0,false,0]);assert(q.slide[0]&&Math.abs(q.slide[1])<1e-6&&q.slide[2]>0&&q.slide[2]<.30&&q.slide[3]>0&&q.slide[3]<6&&q.slide[4]===0&&q.slide[5]===1);assert.deepEqual(Array.from(q.blocked),[0,0,0]);assert(q.stopped&&q.carStop);assert.deepEqual(Array.from(q.classic),[0,0,false]);assert.deepEqual(Array.from(q.classicOther),[0,0,false,1,0,false]);
// Actual source houses and 3 authored vehicle shapes. A source footprint
// near its long face, contact-normal cursor into that face + along it.
// Find the exact first overlap using the production polygon overlap helper.
c.fixture=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const result=vm.runInContext(`(()=>{let sample=0,slide=0,head=0;for(const h of fixture){const [id,x,z,a,w,H,d]=h;const ring=wcGroundContactRectangle({x,z,a,w,d});const C=Math.cos(a),S=Math.sin(a),norm=[C,-S],tangent=[S,C];
 for(const model of ['fastback','crew-pickup','pursuit-saloon']){
  const c={x:x+norm[0]*(w/2+1.6),z:z+norm[1]*(w/2+1.6),a:a,w:2,d:4.3,model,v:6,airY:0,airborne:false};
  const overlap=(X,Z,A)=>wcGeoOverlapArea(ring,wcGeoPlayerHull(c,X,Z,A));if(overlap(c.x,c.z,a)>1e-7)continue;let found=false;
  for(let k=0;k<100;k++){const X=c.x-norm[0]*.025,Z=c.z-norm[1]*.025;if(overlap(X,Z,a)>1e-7){found=true;break;}c.x=X;c.z=Z;}
  if(!found)continue;const X=c.x-norm[0]*.12+tangent[0]*.32,Z=c.z-norm[1]*.12+tangent[1]*.32;if(overlap(X,Z,a)<=1e-7)continue;
  const oldX=c.x,oldZ=c.z;c.v=6;const moved=wcGroundContactMotion(c,X,Z,a,ring,(X,Z,A)=>overlap(X,Z,A)<=1e-7);sample++;
  if(moved){slide++;if(overlap(c.x,c.z,a)>1e-7||Math.hypot(c.x-oldX,c.z-oldZ)>.35||c.v>6||c.airY!==0||c.airborne)throw Error('unsafe slide');}
  const hcar={...c,x:oldX,z:oldZ,v:20},hx=oldX-norm[0]*.4,hz=oldZ-norm[1]*.4;
  wcGroundContactMotion(hcar,hx,hz,a,ring,()=>true);if(hcar.v!==0||hcar.airborne||hcar.airY!==0)throw Error('head-on launch');head++;
 }}return {sample,slide,head};})()`,c);
assert(result.sample>=12&&result.slide>=12&&result.head>=12,JSON.stringify(result));
assert.deepEqual(Array.from(vm.runInContext('rampCases()',c)),[0,1]);
assert(src.includes('cc84Launch(c,Math.max(2,forward*p.h/p.len)'),'authored ramp launch kept');assert(src.includes('function cc84AirStep('));
assert(src.includes('if(!wcGeoPlayerCarClear(car,x,z,a)){\n const contacts=')&&src.includes('wcGeoPlayerCarLoaded(car,X,Z,A)&&wcGeoPlayerCarClear(car,X,Z,A)&&!geoFootprint(car,X,Z,A,geoWet)&&!wcGeoPlayerVehicleContact(car,X,Z,A)&&!wcPedContact'));
console.log('PASS emitted classic low/high-speed, reverse, gentle static/car, bounded tangent movement, safe rejection, original ramp, actual New City source hull contacts',result);
