const fs=require('fs'),vm=require('vm'),assert=require('assert');const s=fs.readFileSync(0,'utf8');
const part=(a,b)=>{let x=s.indexOf(a),y=s.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return s.slice(x,y)};
const fits=JSON.parse(part('const wcMoreSourceFits=',';').slice('const wcMoreSourceFits='.length));
const q={Math,Number,console,performance:{now:()=>1},active:()=>true,cars:[],car:null,player:{},resetInput:()=>{},notice:()=>{},wcAuthorReady:c=>!!fits[c.key],wcMoreSourceKey:c=>c.key,wcMoreVehicleFit:k=>fits[k],wcTrafficCabinFit:(k,m,i)=>({x:fits[k].sourceSeat[0],y:.10,z:fits[k].sourceSeat[1],size:[.75,.65,.75],footLift:0}),wcCabinMotionSeat:(c,f)=>[f.x,f.y,f.z,0,f.size,0,0],wcCabinMotionSkin:()=>true,window:{wcV3RenderCabin:()=>true}};
vm.createContext(q);vm.runInContext(part('let wcAuthorExitState=null;','function wcCabinRenderBody(')+'\nthis.start=wcAuthorExitStart;this.tick=wcAuthorExitTick;this.pose=wcAuthorExitPose;this.state=()=>wcAuthorExitState;',q);
let checks=0,frames=0;
for(const [key,f] of Object.entries(fits))for(const side of [1,-1])for(const a of [0,.83,2.4,-1.7]){
 let c={key,x:100,z:200,a,mode:'player',v:0,wcSVPlate:12345};q.car=c;q.cars=[c];const target={x:c.x+Math.cos(a)*2.1*side,z:c.z-Math.sin(a)*2.1*side};let completed=0,allowed=true;
 assert(q.start(c,target,()=>completed++,()=>allowed));assert(!q.start(c,target,()=>{},()=>true));let e=q.state();assert.equal(e.key,key);
 let last=null;
 for(let i=0;i<53;i++){
  const p=q.pose(e,{},q.wcTrafficCabinFit(key));assert(p.size.every(Number.isFinite));assert(Number.isFinite(p.x));assert(Number.isFinite(p.y));assert(Number.isFinite(p.z));
  if(!p.inside)assert(Math.abs(p.x)>=f.dimensions[0]*.5+.25);if(last)assert(Math.abs(p.x-last.x)<.22);last=p;frames++;
  q.tick(1/30);
  if(i<52){assert.equal(q.car,c);assert.equal(c.mode,'player');assert.equal(completed,0);}
 }
 assert.equal(q.car,null);assert.equal(c.mode,'park');assert.equal(c.wcSVPlate,12345);assert.equal(completed,1);assert.equal(q.player.x,target.x);assert.equal(q.player.z,target.z);checks++;
 q.car=c;c.mode='player';assert(q.start(c,target,()=>completed++,()=>false));for(let i=0;i<53;i++)q.tick(1/30);assert.equal(q.car,c);assert.equal(c.mode,'player');assert.equal(completed,1);assert(!q.state());
 q.car=c;assert(q.start(c,target,()=>completed++,()=>true));c.x+=.3;q.tick(1/30);assert.equal(q.car,c);assert(!q.state());assert.equal(completed,1);
}
assert(s.includes('if(local&&i===0&&wcAuthorExitState?.c===c)return wcAuthorExitSkin(m,row,c);'));
assert(s.includes('while(acc>=1/30){wcAuthorExitTick(1/30);physics(1/30);'));
console.log(JSON.stringify({genuineFamilies:Object.keys(fits).length,completeExitCases:checks,continuousSourcePoseFrames:frames,blockedAndMovedVehicleCancellation:checks*2,registrationRetained:true}));
