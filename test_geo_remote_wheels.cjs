const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
// Use the served engine scripts, and verify all actual original UV/compact models
// carry four independently addressed wheel groups. The mock records the real
// uniform calls and draw order; no GPU/frame-rate or physics accuracy claim.
const root=process.env.WC_TEST_ASSETS||__dirname;
function verifyWheels(){
 let files=0,verts=0;
 const levels=['tiny','mid','near'];
 const mid=JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_mid_manifest.json'),'utf8'));
 const uvCounts=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'),'utf8')).vehicles.map(v=>[v.key,v.triangles]));
 for(const k of Object.keys(uvCounts))for(const level of levels){
  const uv=level!=='tiny',name=uv?'wc_texcar_'+k+'_'+level+'.bin.gz':'wc_morecar_'+k+'_tiny.bin.gz';
  const raw=zlib.gunzipSync(fs.readFileSync(path.join(root,name))),d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
  const step=uv?15:14,end=uv?(level==='near'?uvCounts[k]:mid.find(x=>x.key===k).triangles)*3*step:raw.length;
  assert(end<=raw.length&&end%step===0);
  const groups=[0,0,0,0];
  for(let i=0;i<end;i+=step){const tag=d.getUint16(i+step-2,true)*.01;if(tag<99)continue;const ix=(d.getInt16(i,true)<0?0:2)+(tag>=199?0:1);groups[ix]++;verts++;}
  assert(groups.every(x=>x>0),k+' '+level+' original four wheels');files++;
 }
 return {files,verts};
}
const {files,verts}=verifyWheels();
for(const script of process.argv.slice(2)){
 const js=fs.readFileSync(script,'utf8'),fs0=js.indexOf('const wcMoreSourceFits='),fs1=js.indexOf('function wcMoreUploadFitted',fs0),start=js.indexOf('const uWheelRoll=gl.getUniformLocation'),stop=js.indexOf('  // Passanten:',start);
 assert(fs0>=0&&fs1>fs0&&start>=0&&stop>start,'actual wheel wrapper installed');
 const entry='window.coastCity63.drawWheels(o,()=>{wcCabinRenderRemote(o);',a=js.indexOf(entry),b=js.indexOf('}else{human(o,o.phase,o.slot%5);}',a);
 assert(a>=0&&b>a,'geographic peer render branch installed');
 let now=0,uniform={},events=[],source={level:'tiny'},failure=false;
 const gl={getUniformLocation:(_,n)=>n,uniform2f:(n,...v)=>uniform[n]=v,uniform4fv:(n,v)=>uniform[n]=Array.from(v),uniform3f:(n,...v)=>uniform[n]=v};
 const ctx=vm.createContext({console,Math,Float32Array,TAU:Math.PI*2,performance:{now:()=>now},gl,prog:{},window:{},car:null,clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),wcMoreSourceKey:o=>o.key,
 geoDrawOccupant:(...x)=>events.push(['driver',...x]),geoDrawRiders:(...x)=>events.push(['rider',...x]),wcCabinRenderRemote:o=>events.push(['cabin',o]),wcMoreVehicleModel:()=>source,carModels:[{}],
 draw:(m,...args)=>{events.push(['model',m,args,uniform.wcWheelSteer.slice(),uniform.wcWheelRoll.slice()]);if(failure)throw Error('draw interrupted');}});
 vm.runInContext(js.slice(fs0,fs1)+`\nconst mem=new WeakMap(),uWheel='wheel';function baseCar(o){return 'draw';}let drawCarDamage;\n`+js.slice(start,stop)+'\nthis.fits=wcMoreSourceFits;',ctx);
 const peerDraw=vm.runInContext('(o)=>{'+js.slice(a,b)+'}',ctx);
 for(const [key,fit] of Object.entries(ctx.fits)){
 const remote={key,x:0,z:0,a:0,v:12,car:true,vehicleId:'car-1',t:[.2,.3,.4]};
 const near=(a,b)=>assert(Math.abs(a-b)<2e-6,a+' expected '+b);
 function render({dt=17,x=remote.x,z=remote.z,a=remote.a,v=remote.v,level=source.level}={}){
  now+=dt;Object.assign(remote,{x,z,a,v});source={level};events=[];peerDraw(remote);
  assert.deepEqual(events.map(x=>x[0]),['cabin','model']);assert(events[1][1]===source);
  assert(events[1][2][4]===remote.t,'original remote tint preserved');assert.equal(uniform.wcWheelSteer[2],0,'wheel uniform restored');assert.equal(events[1][3][2],1);
  return {roll:events[1][4],steer:events[1][3]};}
 assert(render().roll.every(n=>n===0));
 let f=render({z:.355});for(let i=0;i<4;i++)near(f.roll[i],1/fit.wheels[i][4]);
 for(let i=0;i<4;i++)near(render({dt:0}).roll[i],f.roll[i]);
 for(let i=0;i<4;i++)near(render({dt:25,v:0,level:'mid'}).roll[i],f.roll[i]);
 assert(render({z:0,v:-8,level:'near'}).roll.every(n=>Math.abs(n)<2e-6||Math.abs(n-2*Math.PI)<2e-6));
 const c=render({x:.03,z:.355,a:.12,v:8});assert(c.steer[1]>c.steer[0]&&c.steer[0]>0);assert(c.roll[0]>c.roll[1]);
 const stopped=render({v:0});for(let i=0;i<4;i++)near(stopped.roll[i],c.roll[i]);
 const tele=render({dt:600,x:remote.x,z:remote.z+100});for(let i=0;i<4;i++)near(tele.roll[i],stopped.roll[i]);
 remote.vehicleId='car-2';assert(render().roll.every(n=>n===0));
 failure=true;assert.throws(()=>peerDraw(remote),/draw interrupted/);assert.equal(uniform.wcWheelSteer[2],0);failure=false;
 }
 console.log(path.basename(script),'PASS actual geographic peer model/tint/driver/rider/cabin, all 8 source radii and per-wheel roll/steer, LOD, redraw, reverse, stationary, teleport, change vehicle, shader state restore; '+files+' source LODs, '+verts+' wheel vertices');
}
assert(process.argv.length>=3,'provide actual generated engine script(s)');
