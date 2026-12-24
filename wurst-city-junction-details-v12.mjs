// V12.10 junction helpers. Y up; distances in metres.
// Conservative controller: only one incoming approach receives green at a time.
export function signalPhases(ids,seconds,{green=18,yellow=3,clear=2,offset=0}={}){
 if(!ids.length||new Set(ids).size!==ids.length||![seconds,green,yellow,clear,offset].every(Number.isFinite)||Math.min(green,yellow,clear)<=0)throw new Error("Invalid signal schedule");
 const slot=green+yellow+clear,cycle=slot*ids.length,t=((seconds+offset)%cycle+cycle)%cycle;
 const active=Math.floor(t/slot),local=t%slot;
 return Object.fromEntries(ids.map((id,i)=>[id,i!==active?0:local<green?2:local<green+yellow?1:0]));
}
export function applySignals(groups,seconds,options){
 const phases=signalPhases(Object.keys(groups),seconds,options);
 for(const [id,g] of Object.entries(groups))g.traverse(o=>{if(o.userData.lamps)o.userData.lamps.forEach((m,i)=>m.emissiveIntensity=i===phases[id]?2:0);});
 return phases;
}
export function labelSign(THREE,label,{width=.95,height=.24}={}){
 const canvas=document.createElement("canvas");canvas.width=1024;canvas.height=256;
 const ctx=canvas.getContext("2d");ctx.fillStyle="#285e91";ctx.fillRect(0,0,1024,256);ctx.strokeStyle="#fff";ctx.lineWidth=12;ctx.strokeRect(12,12,1000,232);ctx.fillStyle="#fff";ctx.font="bold 100px sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(String(label),512,128,950);
 const map=new THREE.CanvasTexture(canvas);if(THREE.SRGBColorSpace)map.colorSpace=THREE.SRGBColorSpace;
 return new THREE.Mesh(new THREE.PlaneGeometry(width,height),new THREE.MeshBasicMaterial({map,side:THREE.DoubleSide}));
}
// Quadratic curb fillet between supplied tangent points and their corner intersection.
export function curbFillet(a,corner,b,segments=16){
 if(!Number.isInteger(segments)||segments<2||segments>256||![a,corner,b].every(p=>p.length===3&&p.every(Number.isFinite)))throw new Error("Invalid curb points");
 return Array.from({length:segments+1},(_,i)=>{const t=i/segments,s=1-t;return a.map((v,k)=>s*s*v+2*s*t*corner[k]+t*t*b[k]);});
}
export function buildRoundedCurb(THREE,a,corner,b,{width=.18,height=.17,segments=16}={}){
 if(!(width>0&&height>0))throw new Error("Invalid curb dimensions");
 const p=curbFillet(a,corner,b,segments),v=[],idx=[];
 for(let i=0;i<p.length;i++){const u=p[Math.max(0,i-1)],w=p[Math.min(p.length-1,i+1)],dx=w[0]-u[0],dz=w[2]-u[2],n=Math.hypot(dx,dz);if(!n)throw new Error("Degenerate curb");for(const [s,h] of [[-1,0],[-1,height],[1,height],[1,0]])v.push(p[i][0]-dz/n*s*width/2,p[i][1]+h,p[i][2]+dx/n*s*width/2);if(i)for(let j=0;j<4;j++){const k=(i-1)*4+j,l=(i-1)*4+(j+1)%4;idx.push(k,l,l+4,k,l+4,k+4);}}
 idx.push(0,2,1,0,3,2);const e=v.length/3-4;idx.push(e,e+1,e+2,e,e+2,e+3);
 const g=new THREE.BufferGeometry();g.setAttribute("position",new THREE.Float32BufferAttribute(v,3));g.setIndex(idx);g.computeVertexNormals();return new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0x99958c,roughness:.94,side:THREE.DoubleSide}));
}
// Caller must supply real road names, approach IDs and tangent points.
