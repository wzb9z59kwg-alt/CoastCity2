const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict'),crypto=require('node:crypto');
// Actual original near/mid/tiny source tyres, legacy and UV. CPU geometry and
// rotational contact checks only; collision, handling, wheel spin and assets
// are deliberately unchanged.
const root=process.env.WC_TEST_ASSETS||__dirname,src=process.env.WC_TEST_SOURCE||__dirname;
const near=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'),'utf8')).vehicles.map(v=>[v.key,v.triangles]));
const mid=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_mid_manifest.json'),'utf8')).map(o=>[o.key,o.triangles]));
const files=[];
for(const k of Object.keys(near))for(const level of ['near','mid','tiny']){
 const name=level==='near'&&['sedan','suv'].includes(k)?'wc_reference_'+k:'wc_morecar_'+k+'_'+level;
 files.push({k,level,uv:false,name:name+'.bin.gz'});
 if(level!=='tiny')files.push({k,level,uv:true,name:'wc_texcar_'+k+'_'+level+'.bin.gz'});
}
function read(o){
 const bytes=zlib.gunzipSync(fs.readFileSync(path.join(root,o.name))),d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),step=o.uv?15:14,end=o.uv?(o.level==='near'?near:mid)[o.k]*3*step:bytes.length;
 assert(end<=bytes.length&&end%step===0);
 const v=new Float32Array(end/step*10);
 for(let i=0,j=0;i<end;i+=step,j+=10){
  v.set([d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,o.uv?d.getUint16(i+9,true)/65535:d.getUint8(i+9)/255,o.uv?d.getUint16(i+11,true)/65535:d.getUint8(i+10)/255,o.uv?-1:d.getUint8(i+11)/255,d.getUint16(i+step-2,true)*.01],j);
 }
 return v;
}
const digest=v=>crypto.createHash('sha256').update(Buffer.from(v.buffer,v.byteOffset,v.byteLength)).digest('hex');
function run(s,name){
 const a=s.indexOf('function wcMoreDeform('),b=s.indexOf('function wcMoreUploadDamage(',a);
 assert(a>=0&&b>a,'actual installed deformation function');
 const c=vm.createContext({Math,Float32Array});vm.runInContext(s.slice(a,b)+'\nthis.deform=wcMoreDeform;',c);
 let groups=0,checked=0,seams=0,minVisual=Infinity,maxWidth=0,maxLift=0,groundGap=0;
 for(const o of files){
  const v=read(o),sha=digest(v),ws=Array.from({length:4},()=>({tire:[],rigid:[],positions:new Set(),outer:0,width:0}));
  for(let i=0;i<v.length;i+=10){
   const x=v[i],y=v[i+1],z=v[i+2],tag=v[i+9];if(tag<99)continue;
   const rear=tag>=199,index=(x<0?0:2)+(rear?0:1),g=ws[index],r=Math.hypot(y-.355,z-(rear?-1.34:1.34)),tire=tag-(rear?200:100)>35;
   g.width=Math.max(g.width,Math.abs(x));if(tire){g.tire.push([i,r]);g.outer=Math.max(g.outer,r);}else{g.rigid.push(i);g.positions.add([x,y,z].join(':'));}
  }
  for(let k=0;k<4;k++){
   const w=ws[k],label=o.name+' wheel '+k;assert(w.tire.length,label+' actual rubber group');assert(w.outer>.335,label+' original contact envelope');
   const d=c.deform(v,v.length,o.k,{levels:[0,0,0,0],flat:1<<k,burn:false},o.uv),hz=k%2?1.34:-1.34;
   let changed=0,extent=0,outer=0;
   const tireIdx=new Set(w.tire.map(x=>x[0]));
   for(let i=0;i<v.length;i+=10){
    for(let j=6;j<10;j++)assert(d[i+j]===v[i+j],label+' exact original UV/color/material');
    const delta=Math.hypot(d[i]-v[i],d[i+1]-v[i+1],d[i+2]-v[i+2]);
    if(!tireIdx.has(i))assert(delta<1e-7,label+' unhit wheel, rim or body moved');
    else {
     const x=v[i],y=v[i+1],z=v[i+2],r=Math.hypot(y-.355,z-hz);
     if(w.positions.has([x,y,z].join(':'))){assert(delta<1e-7,label+' rubber/rim shared seam detached');seams++;}
     if(r>=.345)assert(delta<1e-7,label+' inflated outer tread changed: loses ground contact under spin');
     if(!w.rigid.length&&r<=.30)assert(delta<1e-7,label+' ambiguous legacy inner rim changed');
     changed=Math.max(changed,delta);extent=Math.max(extent,Math.abs(d[i]));outer=Math.max(outer,Math.hypot(d[i+1]-.355,d[i+2]-hz));
    }
   }
   assert(changed>.045&&changed<.085,label+' sidewall visibly deforms without excessive folding '+changed);
   assert(extent<=w.width+.03501,label+' sidewall outward protrusion capped');
   assert(outer>=w.outer-.00001&&outer<=w.outer+.00001,label+' outer tyre radius preserved');
   // Shader wheel roll rotates the local tyre around its exact .355m/+/-1.34m
   // hub. The new shape must not lose ground contact at any sampled spin angle.
   for(let j=0;j<24;j++){
    const a=j*Math.PI/12,cos=Math.cos(a),sin=Math.sin(a);
    let oldY=Infinity,newY=Infinity;
    for(const [i] of w.tire){oldY=Math.min(oldY,.355+cos*(v[i+1]-.355)-sin*(v[i+2]-hz));newY=Math.min(newY,.355+cos*(d[i+1]-.355)-sin*(d[i+2]-hz));}
    assert(newY<=oldY+.00002,label+' wheel spins into air: '+(newY-oldY));
    assert(newY>=oldY-.012,label+' changed tread penetrates ground excessively');
    maxLift=Math.max(maxLift,newY-oldY);groundGap=Math.max(groundGap,Math.abs(newY-oldY));checked++;
   }
   assert.equal(digest(v),sha,'original source input immutable');groups++;minVisual=Math.min(minVisual,changed);maxWidth=Math.max(maxWidth,extent-w.width);
  }
 }
 console.log(name,'PASS '+files.length+' actual source variants, '+groups+' individual damaged tyres, '+checked+' rolling contact angles, '+seams+' intact seam vertices; minimum visible deformation '+minVisual.toFixed(3)+'m, max additional width '+maxWidth.toFixed(3)+'m; max lifted contact '+maxLift.toFixed(6)+'m, absolute contact difference '+groundGap.toFixed(4)+'m');
}
if(process.argv.length>2){for(const p of process.argv.slice(2))run(fs.readFileSync(p,'utf8'),path.basename(p));}else run(fs.readFileSync(path.join(src,'wc_more_vehicles.js'),'utf8'),'source');
