const fs=require('fs'),vm=require('vm'),assert=require('assert');
for(const name of ['main','peace']){
 const s=fs.readFileSync(process.argv[name==='main'?2:3]||__dirname+'/occupants-'+name+'.js','utf8'),a=s.indexOf('const wcCabinHumanBounds='),b=s.indexOf('const wcBodyRest=',a);assert(a>0&&b>a);const state={calls:[],fallback:[]};let ctx=vm.createContext({console,Math,performance:{now:()=>1},window:{wcV3DrawCabinOccupant:(c,p,k,n)=>state.calls.push({p,k,n}),wcV3DrawDriver:(...x)=>state.fallback.push(x)},car:null,quality:3,fps:50,wcOriginalEye:[0,0,0],wcMoreSourceKey:c=>c.key,carLightPoint:(c,x,z)=>({x:c.x+x,z:c.z+z})});
 vm.runInContext(s.slice(a,b)+'\nthis.fit=wcTrafficCabinFit;this.roster=wcTrafficRoster;this.draw=wcDrawCarOccupant;this.config=wcTrafficCabins;this.bounds=wcCabinHumanBounds;',ctx);
 let rosterCounts=[0,0,0,0],models=Object.keys(ctx.bounds);assert(models.length>=40);let fits=0,maxHip=0,maxRatio=0;
 for(const [key,q] of Object.entries(ctx.config)){for(let i=0;i<2000;i++){const c={x:i*.02,z:i*3.1,key,t:[.2,.3,.4],mode:'traffic',geoTraffic:true,kind:key==='suv'||key==='van'};const r=ctx.roster(c,key);assert(r[0].i===0&&r[0].driver);assert(r.length>=1&&r.length<=(['sport','hyper'].includes(key)?2:4));assert.equal(new Set(r.map(p=>p.i)).size,r.length);assert.equal(new Set(r.map(p=>p.wcV2Seed)).size,r.length);c.x+=90;c.z-=200;assert.strictEqual(ctx.roster(c,key)[0],r[0]);if(key==='sedan')rosterCounts[r.length-1]++;}
  for(const name of models)for(let i=0;i<(['sport','hyper'].includes(key)?2:4);i++){
   const f=ctx.fit(key,{name}, {i}),p=ctx.bounds[name][i===0?0:1],rear=i>=2;
   const ceiling=q[rear?6:5],cushion=q[rear?4:3];assert(f.y+p[1]*f.size[1]<=ceiling-.0278);assert(f.y+(p[3]+Math.min(.52,f.footLift))*f.size[1]>=q[9]-.035);assert(f.size[0]*p[2]<=q[8]+.0001);assert(f.y+p[0]*f.size[1]>=cushion-.0001);maxHip=Math.max(maxHip,f.y+p[0]*f.size[1]-cushion);maxRatio=Math.max(maxRatio,f.size[1]/f.size[0]);fits++;
  }
 }
 assert(rosterCounts[0]>900&&rosterCounts[0]<1350&&rosterCounts[1]>350&&rosterCounts[2]>100&&rosterCounts[3]>30);assert(maxHip<.00001);
 const aCar={x:2,z:5,key:'sedan',mode:'traffic',geoTraffic:true,kind:0,t:[.3,.4,.5]};ctx.draw(aCar);assert(state.calls.some(x=>x.p.i===0));const count=state.calls.length;for(const c of [{...aCar,mode:'park'},{...aCar,wcDriverOut:true},{...aCar,mode:'uncontrolled'}])ctx.draw(c);assert.equal(state.calls.length,count);assert.equal(state.fallback.length,0);
 ctx.draw({...aCar,geoTraffic:false});assert.equal(state.fallback.length,1);ctx.car={...aCar,mode:'player'};ctx.draw(ctx.car);assert.equal(state.fallback.length,2);
 assert(s.includes('function ivBase_drawCarDamage(o){wcDrawCarOccupant(o);'));assert(s.includes("if(!f.driver){state.carPose='carSeat';state.action=0;}"));assert(s.includes('WCHumanV3.render(m,seat,state'));assert(s.includes('function geoDrawRiders(c,id)'));
 console.log(name,'actual game code cabin roster, stable unique seeds, 2/4 seats, true source fit',fits,'max pelvis cushion offset',maxHip.toFixed(3),'max scale ratio',maxRatio.toFixed(2),'solo/one/two/three',rosterCounts,'PASS');
}
