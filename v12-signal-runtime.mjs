import {mountTheoContains} from './mount-theo-layout.mjs';
import {junctionPhase,applySignalManifest} from './v12-traffic.mjs';
import {uploadNativeMesh} from './v12-native-mesh.mjs';
const SIZE=512,STATES=['red','amber','green'];
const COLORS=[[1,.035,.02],[1,.55,.015],[.035,.85,.075]],DARK=[[.16,.025,.02],[.13,.08,.015],[.02,.12,.04]];
// Native interleaved vertices. Local +Z faces the approaching driver.
export function signalGeometry(state){
 if(!STATES.includes(state))throw Error('Invalid signal state');const out=[];
 const tri=(a,b,c,color)=>{const u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],l=Math.hypot(...n);if(l<1e-10)throw Error('Degenerate signal geometry');for(const p of [a,b,c])out.push(...p,...n.map(x=>x/l),...color,0);};
 const quad=(a,b,c,d,col)=>{tri(a,b,c,col);tri(a,c,d,col);};
 function box(x,y,z,w,h,d,col){const a=[x-w/2,y-h/2,z-d/2],b=[x+w/2,y-h/2,z-d/2],c=[x+w/2,y+h/2,z-d/2],e=[x-w/2,y+h/2,z-d/2],f=[a[0],a[1],z+d/2],g=[b[0],b[1],z+d/2],i=[c[0],c[1],z+d/2],j=[e[0],e[1],z+d/2];quad(a,e,c,b,col);quad(f,g,i,j,col);quad(a,f,j,e,col);quad(b,c,i,g,col);quad(e,j,i,c,col);quad(a,b,g,f,col);}
 const metal=[.28,.32,.34],black=[.035,.038,.042];
 function pole(radius,y0,y1,col){for(let i=0;i<16;i++){const a=i*Math.PI/8,b=(i+1)*Math.PI/8,p=[Math.cos(a)*radius,y0,Math.sin(a)*radius],q=[Math.cos(b)*radius,y0,Math.sin(b)*radius],r=[q[0],y1,q[2]],s=[p[0],y1,p[2]];quad(p,s,r,q,col);tri([0,y1,0],r,s,col);}}
 pole(.16,0,.09,metal);pole(.065,.09,3.55,metal);box(0,3.14,0,.31,.86,.27,black);
 for(let k=0;k<3;k++){const y=3.40-k*.26,col=state===STATES[k]?COLORS[k]:DARK[k];for(let i=0;i<24;i++){const a=i*Math.PI/12,b=(i+1)*Math.PI/12,p=[Math.cos(a)*.098,y+Math.sin(a)*.098,.143],q=[Math.cos(b)*.098,y+Math.sin(b)*.098,.143];tri([0,y,.145],p,q,col);}}
 return new Float32Array(out);
}
export function validateSignalRows(rows,entry,graph){if(!Array.isArray(rows)||rows.length!==entry.count)throw Error('Signal count mismatch');const seen=new Set(),retained=[];for(const r of rows){if(!Array.isArray(r)||r.length!==6||!r.every(Number.isFinite)||Math.floor(r[2]/SIZE)+','+Math.floor(r[4]/SIZE)!==entry.key)throw Error('Invalid signal coordinates');const n=graph.nodes.get(r[0]),key=r[0]+','+r[1];if(seen.has(key))throw Error('Duplicate signal approach');seen.add(key);const old=graph.reservationOriginalNodes?.get(r[0]);const removed=old?.edges.has(r[1])&&(graph.reservationRemovedEdges?.has(r[1])||!n||n.out.length<3||!n.out.some(a=>a.edge.lanes===4));if(removed||mountTheoContains(r[2],r[4]))continue;if(!n||n.signalControlled===false||n.out.length<3||!n.out.some(a=>a.edge.id===r[1]))throw Error('Invalid signal approach');retained.push(r);}return retained;}
export async function createSignalRenderer(gl,base,graph,{fetcher=globalThis.fetch,radius=180,maxTiles=16}={}){
 const get=async(path,signal)=>{const r=await fetcher(new URL(path,base).href,{signal});if(!r.ok)throw Error('Signal data HTTP '+r.status);return r.json();};
 const manifest=await get('manifest.json');if(manifest.tileSize!==SIZE||!Array.isArray(manifest.files)||manifest.files.reduce((n,f)=>n+f.count,0)!==manifest.placed||manifest.placed+manifest.missing!==manifest.expectedApproaches)throw Error('Invalid signal manifest');
 const entries=new Map();for(const f of manifest.files){if(!/^signals--?\d+--?\d+\.json$/.test(f.file)||entries.has(f.key)||f.origin.length!==3||!f.origin.every(Number.isFinite)||!Number.isInteger(f.count)||f.count<=0||f.key!==f.origin[0]/SIZE+','+f.origin[2]/SIZE)throw Error('Invalid signal tile');entries.set(f.key,f);}
 applySignalManifest(graph,manifest);
 const meshes=new Map(STATES.map(s=>[s,uploadNativeMesh(gl,signalGeometry(s))])),loaded=new Map();let busy=false,closed=false,controller=null,visible=[];
 const distance=(f,x,z)=>Math.hypot(Math.max(f.origin[0]-x,0,x-f.origin[0]-SIZE),Math.max(f.origin[2]-z,0,z-f.origin[2]-SIZE));
 return {manifest,async update(x,z){if(busy||closed)return;if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid signal camera');busy=true;controller=new AbortController();try{const next=[];for(let i=Math.floor((x-radius)/SIZE);i<=Math.floor((x+radius)/SIZE);i++)for(let j=Math.floor((z-radius)/SIZE);j<=Math.floor((z+radius)/SIZE);j++){const f=entries.get(i+','+j);if(f&&distance(f,x,z)<=radius)next.push(f);}next.sort((a,b)=>distance(a,x,z)-distance(b,x,z));const wanted=next.slice(0,maxTiles),keys=new Set(wanted.map(f=>f.key));for(const k of loaded.keys())if(!keys.has(k))loaded.delete(k);for(const f of wanted){if(loaded.has(f.key))continue;const rows=validateSignalRows(await get(f.file,controller.signal),f,graph);if(closed)return;loaded.set(f.key,rows);}visible=[...loaded.values()].flat().filter(r=>Math.hypot(r[2]-x,r[4]-z)<=radius);}finally{busy=false;controller=null;}},
 draw(drawMesh,time,origin=[0,0,0]){const cache=new Map();let n=0;for(const r of visible){let phase=cache.get(r[0]);if(!phase){phase=junctionPhase(graph.nodes.get(r[0]),time);cache.set(r[0],phase);}const state=phase.signals.find(s=>s.edge===r[1])?.state;if(!meshes.has(state))throw Error('Signal phase mismatch');drawMesh(meshes.get(state),r[2]-origin[0],r[3]-origin[1],r[4]-origin[2],r[5]);n++;}return n;},
 blocked(x,z,radius=.35){return visible.some(r=>Math.hypot(r[2]-x,r[4]-z)<radius+.16);},stats(){return {tiles:loaded.size,visible:visible.length,busy};},dispose(){if(closed)return;closed=true;controller?.abort();for(const m of meshes.values())gl.deleteBuffer(m.b);meshes.clear();loaded.clear();visible=[];}};
}

