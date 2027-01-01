const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const close=(a,b,tol=2e-6)=>assert(Math.abs(a-b)<tol,`${a} vs ${b}`);
for(const path of process.argv.slice(2)){
 const src=fs.readFileSync(path,'utf8'),fs0=src.indexOf('const wcMoreSourceFits='),fs1=src.indexOf('function wcMoreUploadFitted',fs0),a=src.indexOf('const uWheelRoll=gl.getUniformLocation'),b=src.indexOf('  // Passanten:',a);
 assert(fs0>=0&&fs1>fs0&&a>=0&&b>a);
 assert(src.includes('sourceWheel=wcWheelFitOn>.5&&wcWheelSteer.z>.5'));
 assert(src.includes('vec3 w=rx(p-hub,spin)+hub;vec3 wn=rx(n,spin);if(!back)'));
 assert(src.includes('float steer=sourceWheel?(p.x<0.?wcWheelSteer.x:wcWheelSteer.y):wheel.y'));
 assert(src.includes('window.coastCity63.drawWheels(o,()=>{wcCabinRenderRemote(o);draw(wcMoreVehicleModel(o)'));
 assert(src.includes('drawCarDamage=function(o){return drawWheels(o,()=>baseCar(o));}'));
 let now=0,uniform={};const gl={getUniformLocation:(_,n)=>n,uniform2f:(n,...v)=>uniform[n]=v,uniform4fv:(n,v)=>uniform[n]=Array.from(v),uniform3f:(n,...v)=>uniform[n]=v};
 const cx=vm.createContext({console,Math,Float32Array,gl,prog:{},performance:{now:()=>now},window:{},car:null,dummy:null,TAU:Math.PI*2,clamp:(v,a,b)=>Math.max(a,Math.min(b,v)),wcMoreSourceKey:o=>o.key});
 vm.runInContext(src.slice(fs0,fs1)+`\nconst mem=new WeakMap(),uWheel='wheel';function baseCar(o){return 'draw';}let drawCarDamage;\n`+src.slice(a,b)+'\nthis.adapter=window.coastCity63;this.fits=wcMoreSourceFits;this.local=o=>{car=o;};this.draw=()=>drawCarDamage(car);',cx);
 let checked=0;
 for(const [key,fit] of Object.entries(cx.fits)){
  for(const kind of ['local','traffic','peer']){
   const o={key,x:0,z:0,a:0,v:10,steer:0,...kind==='peer'?{car:true,vehicleId:'one'}:{}};
   cx.local(kind==='local'?o:null);now+=20;
   const call=()=>cx.adapter.drawWheels(o,()=>{assert.equal(uniform.wcWheelSteer[2],1);assert.equal(uniform.wcWheelRoll.length,4);return uniform.wcWheelRoll.slice()});
   call();now+=100;o.z=1;
   let roll=call(),w=cx.adapter.wheel(o);
   for(let i=0;i<4;i++)close(roll[i],1/(.355*fit.wheels[i][4]));
   assert.equal(uniform.wcWheelSteer[2],0);
   // stationary local steering produces front turn without false wheel roll.
   if(kind==='local'){const old=roll.slice();now+=100;o.steer=-.44;roll=call();for(let i=0;i<4;i++)close(roll[i],old[i]);assert(w.front[1]>w.front[0]&&w.front[0]>0);}
   // A real positive-heading arc: actual inner wheel goes a shorter distance,
   // outer wheel longer; front wheels turn at different angles and rear are not steered.
   const before=Array.from(w.roll);now+=100;const da=.16,d=.8;o.a=da;o.x+=Math.sin(da*.5)*d;o.z+=Math.cos(da*.5)*d;o.steer=-.44;roll=call();
   assert(w.front[1]>w.front[0]&&w.front[0]>0,`${key} ${kind} ${w.front}`);
   const dz=fit.wheels[0][2],od=fit.wheels[1][2],distL=((roll[0]-before[0]+Math.PI*2)%(Math.PI*2))*.355*fit.wheels[0][4],distR=((roll[1]-before[1]+Math.PI*2)%(Math.PI*2))*.355*fit.wheels[1][4];assert(distL>distR);
   // Reverse on a straight heading must rotate backward using actual measured radii.
   const rev=roll.slice();now+=100;o.x-=Math.sin(o.a)*.25;o.z-=Math.cos(o.a)*.25;o.v=-2;roll=call();for(let i=0;i<4;i++){const actual=(rev[i]-roll[i]+Math.PI*2)%(Math.PI*2);close(actual,.25/(.355*fit.wheels[i][4]));}
   // Teleport/culling jump cannot spin or steer a non-local car.
   const jumped=roll.slice();now+=100;o.x+=500;roll=call();for(let i=0;i<4;i++)close(roll[i],jumped[i]);
   // Vehicle identity/source replacement invalidates stale phases.
   if(kind==='peer'){o.vehicleId='other';now+=100;assert(call().every(n=>n===0));}
   o.key=key==='sedan'?'suv':'sedan';now+=100;assert(call().every(n=>n===0));
   // Render exception must reset shader flag, so the next body cannot inherit wheels.
   assert.throws(()=>cx.adapter.drawWheels(o,()=>{throw Error('draw');}));assert.equal(uniform.wcWheelSteer[2],0);
   checked++;
  }
 }
 assert.equal(checked,24);
 console.log('PASS', path, '24 actual emitted local/NPC/peer cases, all 8 source radii; straight/reverse, Ackermann inner/outer, independent roll, stop/teleport, uniform restore');
}
