// Project Infinity: renderer-independent skyline geometry and animated advertising.
// Coordinates and dimensions in metres. Integrate with chunk streaming before use in game.
export function towerFloors({x=0,z=0,width=36,depth=36,floors=40,kind='twist',yaw=0}={}){
 if(![x,z,width,depth,floors,yaw].every(Number.isFinite)||width<=0||depth<=0||floors<1||floors>120||!Number.isInteger(floors))throw new RangeError('tower dimensions');
 const rings=[];
 for(let i=0;i<=floors;i++){
  const t=i/floors,a=yaw+(kind==='twist'?t*Math.PI/2:0),s=kind==='spire'?1-.65*t:kind==='stepped'?1-.12*Math.floor(t*4):1;
  rings.push([[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>[x+s*(u*width/2*Math.cos(a)-v*depth/2*Math.sin(a)),i*3.8,z+s*(u*width/2*Math.sin(a)+v*depth/2*Math.cos(a))]));
 }
 const facade=[];
 for(let i=0;i<floors;i++)for(let j=0;j<4;j++)facade.push([rings[i][j],rings[i][(j+1)%4],rings[i+1][(j+1)%4],rings[i+1][j]]);
 return {rings,facade,roof:rings[floors],height:floors*3.8};
}
export function twinTowers({x=0,z=0,width=40,depth=40,floors=65,gap=24,yaw=0}={}){
 const offset=(width+gap)/2;
 return [-1,1].map(s=>towerFloors({x:x+s*offset*Math.cos(yaw),z:z+s*offset*Math.sin(yaw),width,depth,floors,kind:'straight',yaw}));
}
const palettes=[[1,.12,.32],[.1,.65,1],[.6,.15,1],[.1,1,.65],[1,.65,.1]];
export function billboardFrame(seconds,seed=0,night=0,animated=true){
 const t=Number.isFinite(seconds)?seconds:0, n=Math.max(0,Math.min(1,Number.isFinite(night)?night:0)),id=Math.abs(Math.trunc(Number.isFinite(seed)?seed:0))%5;
 const cycle=animated?((t%12)+12)%12:0, scene=Math.floor(cycle/4),phase=(cycle%4)/4;
 const color=palettes[(id+scene)%5].slice(),next=palettes[(id+scene+1)%5],blend=animated?Math.max(0,(phase-.85)/.15):0;
 const rgb=color.map((v,i)=>v+(next[i]-v)*blend);
 return {scene,phase,scroll:animated?phase:0,rgb,emissive:animated?.7+1.8*n:0,lightRadius:animated?12*n:0,lightRGB:rgb.map(v=>v*n)};
}
