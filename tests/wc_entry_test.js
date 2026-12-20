const fs=require('fs'),vm=require('vm');
let js=fs.readFileSync('wc_entry_runtime.js','utf8');
let ctx={console,Math,PI:Math.PI};
vm.createContext(ctx);
vm.runInContext(`
let vehicleEntry=null,car=null,roomAt=null,cars=[],player={x:2.9,z:.6,a:0},people=[],edges=[{L:50}],NPC_HP=100,clock=0,jump=0,jv=0,aim=false,
 clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t,D=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),angle=(a,b)=>Math.atan2(b.x-a.x,b.z-a.z),turn=(a,b,u)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*Math.min(1,u),
 carLightPoint=(c,x,z)=>({x:c.x+x,z:c.z+z}),clearWalk=()=>true,entryRoute=(c,p)=>[p],entryPathClear=()=>true,rnd=(a,b)=>(a+b)/2,damageLevels=()=>[],carMesh=()=>({body:1,door:2}),release=()=>{},resetInput=()=>{},closeWheel=()=>{},notice=()=>{},soundEvent=()=>{},freeEntryMeshes=()=>{},cancelVehicleEntry=()=>{vehicleEntry=null},finishVehicleEntry=c=>{car=c;c.mode='player';};
`+js+`
for(const occupied of [false,true]){
 let c={x:0,z:0,a:0,v:0,mode:occupied?'traffic':'park',kind:0};cars=[c];car=null;player={x:2.9,z:.6,a:0};people=[];
 if(!beginVehicleEntry(c))throw Error('entry rejected');
 if(Boolean(vehicleEntry.driver)!==occupied)throw Error('incorrect occupancy');
 let poses=new Set(),doorMax=0,last=null;for(let i=0;i<800&&vehicleEntry;i++){tickVehicleEntry(.016);if(vehicleEntry){poses.add(vehicleEntry.pPose);doorMax=Math.max(doorMax,vehicleEntry.open);if(!Number.isFinite(player.x+player.z+vehicleEntry.pY))throw Error('invalid pose');last=vehicleEntry.pY;}}
 if(vehicleEntry||car!==c||people.length!==Number(occupied)||!poses.has('carDoor')||!poses.has('carStep')||!poses.has('carClose')||doorMax<.99||last>-.23||poses.has('carPull')!==occupied)throw Error('invalid stage sequence');
 console.log('game',occupied?'occupied':'empty',[...poses],doorMax,people.length);
}
`,ctx);
