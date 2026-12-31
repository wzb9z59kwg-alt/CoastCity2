// Project Infinity: renderer-independent skyline geometry and animated advertising.
// Coordinates and dimensions in metres. Integrate with chunk streaming before use in game.
export function towerFloors({x=0,z=0,width=36,depth=36,floors=40,kind='twist',yaw=0}={}){
 if(![x,z,width,depth,floors,yaw].every(Number.isFinite)||width<=0||depth<=0||floors<1||floors>120||!Number.isInteger(floors))throw new RangeError('tower dimensions');
 const rings=[];
 for(let i=0;i<=floors;i++){
  const t=i/floors,a=yaw+(kind==='twist'?t*Math.PI/2:0),s=kind==='spire'?1-.65*t:kind==='stepped'?1-.12*Math.floor(t*4):1;
  rings.push([[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>[x+s*(u*width/2*Math.cos(a)-v*depth/2*Math.sin(a)),i*3.8,z+s*(u*width/2*Math.sin(a)+v*depth/2*Math.cos(a))]));
 }
 if(!rings.every(ring=>ring.every(vertex=>vertex.every(Number.isFinite))))throw new RangeError('tower coordinate overflow');
 const facade=[];
 for(let i=0;i<floors;i++)for(let j=0;j<4;j++)facade.push([rings[i][j],rings[i][(j+1)%4],rings[i+1][(j+1)%4],rings[i+1][j]]);
 return {rings,facade,roof:rings[floors],height:floors*3.8};
}
export function twinTowers({x=0,z=0,width=40,depth=40,floors=65,gap=24,yaw=0}={}){
 if(!Number.isFinite(gap)||gap<0)throw new RangeError('tower gap');
 const offset=width/2+gap/2;
 if(!Number.isFinite(offset))throw new RangeError('tower offset');
 return [-1,1].map(s=>towerFloors({x:x+s*offset*Math.cos(yaw),z:z+s*offset*Math.sin(yaw),width,depth,floors,kind:'straight',yaw}));
}
const palettes=[[1,.12,.32],[.1,.65,1],[.6,.15,1],[.1,1,.65],[1,.65,.1]];
export function billboardFrame(seconds,seed=0,night=0,animated=true){
 const t=Number.isFinite(seconds)?seconds:0, n=Math.max(0,Math.min(1,Number.isFinite(night)?night:0)),id=Math.abs(Math.trunc(Number.isFinite(seed)?seed:0))%5;
 const cycle=animated?((t%12)+12)%12:0, scene=Math.floor(cycle/4),phase=(cycle%4)/4;
 const color=palettes[(id+scene)%5].slice(),next=palettes[(id+(scene+1)%3)%5],blend=animated?Math.max(0,(phase-.85)/.15):0;
 const rgb=color.map((v,i)=>v+(next[i]-v)*blend);
 return {scene,phase,scroll:animated?phase:0,rgb,emissive:animated?.7+1.8*n:0,lightRadius:animated?12*n:0,lightRGB:rgb.map(v=>v*n)};
}

// Local architectural lighting. No global ambient contribution.
export function skylineLights(tower,{night=0,seed=0,accent=[.15,.45,1],budget=96}={}){
 const n=Math.max(0,Math.min(1,Number.isFinite(night)?night:0));
 const cap=Math.max(0,Math.min(256,Math.floor(Number.isFinite(budget)?budget:96)));
 if(!n||!cap)return [];
 const out=[],rings=tower.rings;
 const rgb=Array.from({length:3},(_,i)=>{const v=Array.isArray(accent)?accent[i]:undefined;return Math.max(0,Math.min(1,Number.isFinite(v)?v:0));});
 const push=(position,color,power,radius,kind)=>{if(out.length<cap)out.push({position,color,power:power*n,radius,kind});};
 const mix=(a,b,t)=>a.map((v,i)=>v*(1-t)+b[i]*t);
 const top=rings[rings.length-1];
 for(let j=0;j<4;j++)push(mix(top[j],top[(j+1)%4],.5),rgb,3,18,'crown');
 const step=Math.max(1,Math.ceil((rings.length-1)*4/Math.max(1,cap-4)));
 for(let i=0;i<rings.length-1;i+=step)for(let j=0;j<4;j++){
  const safeSeed=Number.isFinite(seed)?(Math.abs(seed)>Number.MAX_SAFE_INTEGER?seed%1048576:seed):0;
  const h=Math.sin((i+1)*127.1+(j+1)*311.7+safeSeed*19.19)*43758.5453;
  const r=h-Math.floor(h);
  if(r>=.72)continue;
  const a=mix(rings[i][j],rings[i][(j+1)%4],.5),b=mix(rings[i+1][j],rings[i+1][(j+1)%4],.5);
  push(mix(a,b,.5),r<.4?[1,.77,.48]:[.7,.85,1],.6,.07,'window');
 }
 return out;
}
export function stringLights(a,b,{night=0,spacing=1.5,sag=.8,budget=48}={}){
 if(!Array.isArray(a)||!Array.isArray(b)||a.length!==3||b.length!==3||![...a,...b,spacing,sag].every(Number.isFinite)||spacing<=0||sag<0)return [];
 if(!Number.isFinite(Math.hypot(...a.map((v,i)=>v-b[i]))))return [];
 const n=Math.max(0,Math.min(1,Number.isFinite(night)?night:0));
 const length=Math.hypot(...a.map((v,i)=>v-b[i]));
 if(length===0)return [];
 const count=Math.min(128,Math.max(0,Math.floor(Number.isFinite(budget)?budget:48)),Math.ceil(length/spacing)+1);
 if(!n||count<2)return [];
 return Array.from({length:count},(_,i)=>{const t=i/(count-1),position=a.map((v,j)=>v+(b[j]-v)*t);position[1]-=sag*(4*t*(1-t));return {position,color:[1,.73,.38],power:.3*n,radius:2.5,kind:'string'};}).filter(light=>light.position.every(Number.isFinite));
}
export function localLightAt(light,point){
 if(!light||!Array.isArray(light.position)||light.position.length!==3||!Array.isArray(point)||point.length!==3||!Array.isArray(light.color)||light.color.length!==3||![...light.position,...point,...light.color,light.radius,light.power].every(Number.isFinite)||light.radius<=0||light.power<0)return [0,0,0];
 const d=Math.hypot(...light.position.map((v,i)=>v-point[i]));
 if(d>=light.radius)return [0,0,0];
 // Keep the near-field clamp inside small emitters, preserving existing metre-scale lights.
 const near=Math.min(1,light.radius*.25);
 const distance=Math.max(near,d);
 const fade=(1-(d/light.radius)**2)**2;
 return light.color.map(v=>{
  const color=Math.max(0,Math.min(1,v));
  if(!color||!light.power||!fade)return 0;
  const value=(color*fade)*(light.power/distance/distance);
  return Number.isFinite(value)?value:Number.MAX_VALUE;
 });
}
