/* Actual emitted 3D steering geometry and the production driving-input adapter. */
const assert=require('node:assert/strict'),vm=require('vm'),fs=require('fs');
const s=fs.readFileSync(0,'utf8'),part=(a,b)=>{let x=s.indexOf(a),y=s.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return s.slice(x,y);};
let now=0,uniform={},draws=[];const cx=vm.createContext({console,Math,Float32Array,performance:{now:()=>now},window:{},prog:{},car:null,uniform,draws,white:[1,1,1],unit:[1,1,1],
 wcMoreSourceKey:o=>o.key,wcTrafficCabinKey:o=>o.key,wcTrafficCabinView:o=>({visible:true,d:o.dist??1}),
 gl:{ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return{}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v},getUniformLocation:(_,n)=>n,uniform2f(){},uniform4fv:(n,v)=>uniform[n]=Array.from(v),uniform3f:(n,...v)=>uniform[n]=v},wcSurfaceTriangles:()=>null,
 draw:(...args)=>draws.push(args)});
const code=`const PI=Math.PI,TAU=PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(v,b)),sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};let bound=null;
`+part('class Mesh{','\nlet bound=null;')+part('const wcMoreSourceFits=','function wcMoreUploadFitted(')+part('function carLightPoint(','function signalSides(')+part('function wcVehicleLampPoint(','function extraDrawCar(')+part('const wcCabinMotionFrames=','function wcDrawCarOccupant(')+
'\nconst mem=new WeakMap(),uWheel="wheel";function baseCar(o){return true;}let drawCarDamage;\n'+part('const uWheelRoll=gl.getUniformLocation','  // Passanten:')+
'\nthis.adapter=window.coastCity63;this.keys=Object.keys(wcMoreSourceFits);this.state=wcCabinSteeringState;this.build=wcCabinBuildSteeringMesh;this.orientation=wcCabinWheelOrientation;this.rx=wcCabinRx;this.ry=wcCabinRy;this.rz=wcCabinRz;this.renderWheel=wcCabinDrawSteering;';
vm.runInContext(code,cx);
let maxNear=0,maxFar=0,minDepth=Infinity,minCol=Infinity,meshes=0,maxAxis=0;
for(const key of cx.keys){
 const c={key,x:0,z:0,a:.3,v:0,steer:0,dist:1};cx.car=c;
 const w=cx.state(c,key);const mount=cx.rx([0,0,w.columnLength],w.tilt);assert(Math.abs(w.center[1]+mount[1]-w.dash[1])<1e-8&&Math.abs(w.center[2]+mount[2]-w.dash[0])<1e-8,'column connected to dashboard surface '+key);
 for(const near of [true,false]){
  const m=cx.build(key,w,near),v=m.b.v,g=m.wcCabinSolid;assert(v.every(Number.isFinite));
  assert.equal(v.length/30,g.triangles);assert(g.rimEnd>100&&g.shaftStart>g.rimEnd&&g.triangles>g.shaftStart);
  let minZ=Infinity,maxZ=-Infinity,minR=Infinity,maxR=0;
  for(let i=0;i<g.rimEnd*30;i+=10){
    minZ=Math.min(minZ,v[i+2]);maxZ=Math.max(maxZ,v[i+2]);minR=Math.min(minR,Math.hypot(v[i],v[i+1]));maxR=Math.max(maxR,Math.hypot(v[i],v[i+1]));
    assert(Math.abs(Math.hypot(v[i+3],v[i+4],v[i+5])-1)<1e-5);
  }
  for(let i=0;i<g.rimEnd*30;i+=30){const a=v.slice(i,i+3),b=v.slice(i+10,i+13),c=v.slice(i+20,i+23),e=b.map((x,k)=>x-a[k]),f=c.map((x,k)=>x-a[k]),n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]];assert(n[0]*v[i+3]+n[1]*v[i+4]+n[2]*v[i+5]>0,'outward non-degenerate rim');}
  assert(maxZ-minZ>.019&&maxR-minR>.018&&Math.abs(maxR-w.radius)<1e-6);
  let end=-Infinity;
  for(let i=g.shaftStart*30;i<v.length;i+=10)end=Math.max(end,v[i+2]);assert(Math.abs(end-g.columnEnd)<1e-6&&end>.21);
  minDepth=Math.min(minDepth,maxZ-minZ);minCol=Math.min(minCol,end);meshes++;
  if(near)maxNear=Math.max(maxNear,g.triangles);else maxFar=Math.max(maxFar,g.triangles);
 }
 function tick(value,n){let out=[];for(let i=0;i<n;i++){now+=16.666;c.steer=value;cx.adapter.drawWheels(c,()=>{const q=cx.state(c,key);draws.length=0;cx.renderWheel(c,{lift:.8,pitch:.4,roll:.7});assert.equal(draws.length,1);out.push(q.angle);});}return out;}
 const right=tick(.40,45),hold=tick(.40,15);assert(right.at(-1)>.55&&Math.abs(hold.at(-1)-hold[0])<1e-4);
 const center=tick(0,45);assert(Math.abs(center.at(-1))<1e-4);const idle=tick(0,15);assert(Math.max(...idle.map(Math.abs))<1e-4);
 const left=tick(-.40,45);assert(left.at(-1)<-.55);assert(Math.abs(left.at(-1)+right.at(-1))<1e-4);
 const transforms=[0,.6,-.6].map(a=>cx.orientation(.35,.52,1.3,w.tilt,a)).map(o=>cx.ry(cx.rz(cx.rx([0,0,.2],o[1]),o[2]),o[0]));
 for(const p of transforms)maxAxis=Math.max(maxAxis,Math.hypot(...p.map((x,i)=>x-transforms[0][i])));
}
assert(maxNear<=900&&maxFar<=420&&maxAxis<1e-7);
console.log(JSON.stringify({meshes,maxNear,maxFar,minRimDepth:minDepth,minColumnEnd:minCol,maxAxis,keys:cx.keys.length,heldDirection:true,neutralReturns:true,oneDrawPerWheel:true}));
