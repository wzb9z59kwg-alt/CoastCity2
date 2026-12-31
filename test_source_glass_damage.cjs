const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const js=fs.readFileSync('wc_vehicle_physics.js','utf8');
const start=js.indexOf('let wcCrashGlassProgram='),end=js.indexOf('function wcDrawCarOccupant',start);
assert(start>=0&&end>start);
const calls=[],gl={BLEND:1,DEPTH_WRITEMASK:2,SRC_ALPHA:3,ONE_MINUS_SRC_ALPHA:4,isEnabled:()=>false,getParameter:()=>true,getUniformLocation:()=>9,uniform4fv:(_,v)=>calls.push(['glass',...v]),enable:()=>{},disable:()=>{},blendFunc:()=>{},depthMask:v=>calls.push(['depth',v])};
let interrupt=false;
const c={gl,prog:{},Float32Array,wcVehicleRawDraw(){if(interrupt)throw Error('test interruption');},console};
vm.createContext(c);vm.runInContext(js.slice(start,end),c);
c.wcVehicleDrawGlass({wcGlass:{},wcMoreGlassDamage:[1,0,.5,0]},0,0,0,0,[1,1,1],[1,1,1],0,[0,0,0,0],[0,0,0,0],0,[0,0,0,0]);
assert.deepEqual(calls,[['glass',1,0,.5,0],['depth',false],['glass',0,0,0,0],['depth',true]]);
calls.length=0;interrupt=true;assert.throws(()=>c.wcVehicleDrawGlass({wcGlass:{},wcMoreGlassDamage:[1,1,1,1]},0,0,0,0,[1,1,1],[1,1,1],0,[0,0,0,0],[0,0,0,0],0,[0,0,0,0]));assert.deepEqual(calls.slice(-2),[['glass',0,0,0,0],['depth',true]]);
for(const p of process.argv.slice(2)){const s=fs.readFileSync(p,'utf8');assert(s.includes('uniform vec4 wcCrashGlass;'));assert(s.includes('if(broken>.5||impact>.90)discard;'));assert(s.includes('fracture=max(radial,rings*.72)'));assert(s.includes('const sourceModel=wcMoreVehicleModel(o);if(sourceModel)return sourceModel;'));}
console.log('PASS source damage glass uniform and draw-state reset, including interrupted draw; both assembled game branches wired');
