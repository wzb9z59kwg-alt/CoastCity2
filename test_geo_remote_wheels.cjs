const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
// Use the served engine scripts, and verify all actual original UV/compact models
// carry four independently addressed wheel groups. The mock records the real
// uniform calls and draw order; no GPU/frame-rate or physics accuracy claim.
const root=process.env.WC_TEST_ASSETS||__dirname;
function verifyWheels(){
 let files=0,verts=0;
 const levels=['tiny','mid','near'];
 const mid=JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_mid_manifest.json'),'utf8'));
 const uvCounts={sedan:19326,suv:19136,black:19940,classic:19192,luxury:19262,sport:18376,hyper:19092,van:19518};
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
 const js=fs.readFileSync(script,'utf8'),start=js.indexOf('/* Wurst City 6.3 — drehende Räder, schlauere Passanten */'),stop=js.indexOf('  // Passanten:',start);
 assert(start>=0&&stop>start,'wheel wrapper installed');
 const entry='geoDrawOccupant(o,o,0);geoDrawRiders(o,o.vehicleId);',a=js.indexOf(entry),b=js.indexOf('}else{human(o,o.phase,o.slot%5);}',a);
 assert(a>=0&&b>a,'geographic peer render branch installed');
 let now=0,uniform=[0,0],events=[],source={level:'tiny'},failure=false;
 const ctx=vm.createContext({Math,TAU:Math.PI*2,performance:{now:()=>now},gl:{getUniformLocation:()=>1,uniform2f:(u,a,b)=>{uniform=[a,b]}},prog:{},window:{},car:null,clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),
 drawCarDamage:o=>events.push(['local',o,uniform.slice()]),geoDrawOccupant:(...x)=>events.push(['driver',...x]),geoDrawRiders:(...x)=>events.push(['rider',...x]),wcMoreVehicleModel:()=>source,carModels:[{}],
 draw:(m,...args)=>{events.push(['model',m,args,uniform.slice()]);if(failure)throw Error('draw interrupted');}});
 vm.runInContext(js.slice(start,stop)+'})();',ctx);
 const peerDraw=vm.runInContext('(o)=>{'+js.slice(a,b)+'}',ctx);
 const remote={x:0,z:0,a:0,v:12,car:true,vehicleId:'car-1',t:[.2,.3,.4]};
 function near(actual,expected,why){assert(Math.abs(actual-expected)<1e-8,why+' '+actual+' expected '+expected);}
 function render({dt=17,x=remote.x,z=remote.z,a=remote.a,v=remote.v,level=source.level}={}){
  now+=dt;Object.assign(remote,{x,z,a,v});source={level};events=[];peerDraw(remote);
  assert.deepEqual(events.map(x=>x[0]),['driver','rider','model']);assert(events[2][1]===source);
  assert(events[2][2][4]===remote.t,'original remote tint preserved');assert.deepEqual(uniform,[0,0],'wheel uniform restored');
  const w=events[2][3];return {spin:w[0],steer:w[1]};
 }
 near(render().spin,0,'new peer stationary');
 let f=render({z:.355});near(f.spin,1,'signed observed travel drives remote wheel phase');
 near(render({dt:0}).spin,1,'duplicate draw in same frame cannot increment rotation');
 near(render({dt:25,v:0,level:'mid'}).spin,1,'stationary peer and LOD change preserve phase');
 near(render({z:0,v:-8,level:'near'}).spin,0,'reverse travel reverses wheels');
 const c=render({x:.03,z:.355,a:.12,v:8});assert(c.steer>0,'forward corner steers original wheels');assert(c.spin>0);
 const stopped=render({v:0});near(stopped.spin,c.spin,'no wheel spin when stationary');assert(Math.abs(stopped.steer)<Math.abs(c.steer));
 // Signed observed travel at slower frames, and long teleport suppression.
 remote.a=0;now+=17;peerDraw(remote);const before=ctx.window.coastCity63.wheel(remote).spin;
 const slow=render({dt:200,z:remote.z+12,v:60});near(slow.spin,(before+12/.355)%(Math.PI*2),'low FPS forward travel does not freeze');
 const tele=render({dt:600,x:remote.x,z:remote.z+100});near(tele.spin,slow.spin,'long absent / teleport step skipped');
 remote.vehicleId='car-2';near(render().spin,0,'peer swaps vehicle without inheriting prior phase');
 failure=true;assert.throws(()=>peerDraw(remote),/draw interrupted/);assert.deepEqual(uniform,[0,0]);failure=false;
 const local={x:0,z:0,a:0,steer:.3};ctx.car=local;ctx.drawCarDamage(local);now+=17;local.z=.355;ctx.drawCarDamage(local);const last=events.at(-1);assert.equal(last[0],'local');near(last[2][0],1,'local wrapper still rolls');assert(last[2][1]<0,'local steering input retained');assert.deepEqual(uniform,[0,0]);
 console.log(path.basename(script),'PASS actual geo draw path, source/tint/occupants retained, forward/reverse, redraw/stationary, slow frame, teleport, change vehicle, interrupted draw; '+files+' source LODs, '+verts+' wheel vertices (mock uniform calls)');
}
assert(process.argv.length>=3,'provide actual generated engine script(s)');
