import {nativeVertices} from './v12-native-mesh.mjs';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function bounds(v){const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(let i=0;i<v.length;i+=10)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[i+k]);hi[k]=Math.max(hi[k],v[i+k]);}return {lo,hi};}
function decode(g,a,children){const root=a.sourceNodes[0],nodes=g.doc.nodes.slice();nodes[root]={...nodes[root],children};const r=nativeVertices({...g,doc:{...g.doc,nodes}},[root],a.anchor),v=r.vertices;for(let i=0;i<v.length;i+=10){const x=v[i],y=v[i+1],z=v[i+2],nx=v[i+3],ny=v[i+4],nz=v[i+5];v[i]=-y;v[i+1]=z;v[i+2]=-x;v[i+3]=-ny;v[i+4]=nz;v[i+5]=-nx;}return r;}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],sub=(a,b)=>a.map((v,k)=>v-b[k]),dot=(a,b)=>a.reduce((s,v,k)=>s+v*b[k],0),unit=a=>{const l=Math.hypot(...a);return l>1e-12?a.map(v=>v/l):[0,1,0]};
// Generate curved, open roadster body around original wheel contacts and actual vehicle dimensions.
function roadsterBody(a,body,wheels,cabin=null){const bb=bounds(body),W=Math.max(-bb.lo[0],bb.hi[0]),L=a.length/2,base=bb.lo[1],top=bb.hi[1],wheel=bounds(wheels),wheelY=(wheel.lo[1]+wheel.hi[1])/2,rad=(wheel.hi[1]-wheel.lo[1])/2+.035;
 const axles=[...new Set(a.contacts.map(c=>c[1].toFixed(5)))].map(Number);const paint=Array.from(body.slice(6,9)).map(v=>.035+v*.43),dark=[.065,.070,.075],rubber=[.045,.049,.052],glass=[.19,.33,.41],metal=[.38,.41,.43],out=[],glassOut=[];
 const front=cabin?.frontBase??.39*L,rear=cabin?.rearBase??-.43*L,inner=cabin?Math.min(W*.75,cabin.bottomWidth-.04):W*.72,floor=.31;
 function width(z){const t=Math.abs(z/L);return W*(1-.17*Math.pow(t,8));}
 function deck(z){const t=Math.abs(z/L),f=z>=0?1:0;return cabin?top-.035+.055*Math.min(1,z<rear?(rear-z)/.35:z>front?(z-front)/.35:0)*Math.sin(Math.PI*(1-t)*.65)-.055*Math.pow(t,6):top+.075*(1-t*t)-.075*Math.pow(t,5)+(f?.02:0);}
 function bottom(z){let y=base;for(const c of axles){const dz=z-c;if(Math.abs(dz)<rad)y=Math.max(y,wheelY+Math.sqrt(Math.max(0,rad*rad-dz*dz)));}return Math.min(y,deck(z)-.055);}
 // Indexed grids with averaged normals, no faceted shading on the curved panels.
 function grid(rows,cols,fn,col,expected){const p=[],n=[],faces=[];for(let i=0;i<rows;i++)for(let j=0;j<cols;j++){p.push(fn(i,j));n.push([0,0,0]);}function tri(a,b,c){let v=cross(sub(p[b],p[a]),sub(p[c],p[a]));if(Math.hypot(...v)<1e-9)return;const e=typeof expected==='function'?expected(p[a]):expected;if(dot(v,e)<0){[b,c]=[c,b];v=v.map(x=>-x);}faces.push([a,b,c]);for(const k of [a,b,c])for(let q=0;q<3;q++)n[k][q]+=v[q];}for(let i=0;i<rows-1;i++)for(let j=0;j<cols-1;j++){let k=i*cols+j;tri(k,k+1,k+cols+1);tri(k,k+cols+1,k+cols);}for(const f of faces)for(const k of f)(col===glass?glassOut:out).push(...p[k],...unit(n[k]),...col,0);}
 const z=[...new Set([...Array.from({length:97},(_,i)=>-L+2*L*i/96),rear,front,...axles.flatMap(c=>Array.from({length:17},(_,i)=>c-rad*Math.cos(Math.PI*i/16)))].filter(v=>v>=-L&&v<=L))].sort((a,b)=>a-b);
 for(const sign of [-1,1]){
  grid(z.length,9,(i,j)=>{const zz=z[i],t=j/8,lo=bottom(zz),hi=deck(zz);return [sign*width(zz)*(.86+.14*Math.sin(Math.PI*t*.85)),lo+(hi-lo)*t,zz];},paint,[sign,0,0]);
  // Body top divided into front/rear decks and two narrow sills; cockpit stays open.
  for(const [a0,b0,open] of [[-L,rear,false],[rear,front,true],[front,L,false]]){
   const zs=z.filter(v=>v>=a0-1e-9&&v<=b0+1e-9);
   grid(zs.length,12,(i,j)=>{const zz=zs[i],t=j/11,outer=width(zz)*(.86+.14*Math.sin(Math.PI*.85)),inside=open?inner:0;return [sign*(outer+(inside-outer)*t),deck(zz)+.025*Math.sin(t*Math.PI/2),zz];},paint,[0,1,0]);
  }
  const zs=z.filter(v=>v>=rear-1e-9&&v<=front+1e-9);
  grid(zs.length,5,(i,j)=>[sign*inner,deck(zs[i])+.025+(floor-deck(zs[i])-.025)*j/4,zs[i]],dark,[-sign,0,0]);
  // Lower side trim below doors, and subtly raised dark cockpit rim.
  grid(zs.length,2,(i,j)=>[sign*(inner+j*.021),deck(zs[i])+.031,zs[i]],rubber,[0,1,0]);
 }
 grid(2,2,(i,j)=>[(j*2-1)*inner,floor,i?front:rear],dark,[0,1,0]);
 for(const end of [rear,front])grid(5,12,(i,j)=>[(j/11*2-1)*inner,floor+(deck(end)+.025-floor)*i/4,end],dark,[0,0,end===rear?1:-1]);
 // Recessed front and rear fascia with flush light housings, grille and lower trim.
 function fascia(sign,u,t,raise=0){const zz=sign*L;return [u*width(zz)*(.86+.14*Math.sin(Math.PI*t*.85)),base+(deck(zz)-base)*t+.025*(1-u*u)*t,sign*Math.min(L,L-.065*(1-u*u)*Math.sin(Math.PI*t)+raise)];}
 for(const sign of [-1,1]){
  grid(17,41,(i,j)=>fascia(sign,j/40*2-1,i/16),paint,[0,0,sign]);
  grid(3,27,(i,j)=>fascia(sign,(j/26*2-1)*.84,.13+i*.038,.006),dark,[0,0,sign]);
  for(const side of [-1,1]){
   const lamp=(u,t,raise)=>fascia(sign,side*(.43+.46*u),.65+.24*t-.09*u,raise);
   grid(5,15,(i,j)=>lamp(j/14,i/4,.004),dark,[0,0,sign]);
   grid(4,17,(i,j)=>lamp(.035+.93*j/16,.12+.76*i/3,.010),sign>0?[.61,.71,.76]:[.48,.018,.026],[0,0,sign]);
   grid(2,17,(i,j)=>lamp(.035+.93*j/16,.67+i*.13,.013),sign>0?[.90,.94,.96]:[.94,.035,.038],[0,0,sign]);
  }
  if(sign>0){grid(7,23,(i,j)=>fascia(sign,(j/22*2-1)*.39,.31+i*.053,.006),dark,[0,0,sign]);for(let k=0;k<5;k++)grid(2,21,(i,j)=>fascia(sign,(j/20*2-1)*.375,.345+k*.059+i*.018,.012),metal,[0,0,sign]);}
  else{grid(2,2,(i,j)=>fascia(sign,(j*2-1)*.24,.39+i*.26,.008),dark,[0,0,sign]);grid(2,2,(i,j)=>fascia(sign,(j*2-1)*.19,.43+i*.18,.013),[.77,.76,.70],[0,0,sign]);}
 }
 // Windscreen with continuous curved surface and thin surround, not an upright box.
 if(!cabin){
 const screen=(u,t)=>[u*inner*(1-.13*t),deck(front)+.045+t*(Math.min(a.height-.055,1.22)-deck(front)-.045),front+.07-.31*t+.075*u*u];
 grid(8,25,(i,j)=>screen(j/24*2-1,i/7),glass,[0,0,1]);
 for(const side of [-1,1])grid(8,2,(i,j)=>{const p=screen(side,i/7);return [p[0]+side*j*.023,p[1],p[2]+.006];},metal,[0,0,1]);
 for(const t of [0,1])grid(2,25,(i,j)=>{const p=screen(j/24*2-1,t);return [p[0],p[1]+(i-.5)*.032,p[2]+.008];},metal,[0,0,1]);
 }else{
  // Measured front/rear/roof extents from this particular original car, not a shared box.
  const {frontTop,rearTop,frontBase,rearBase,bottomWidth,topWidth,roofY}=cabin,edgeY=roofY-.045,baseY=top-.035;
  const frontZ=t=>frontBase+(frontTop-frontBase)*t,rearZ=t=>rearBase+(rearTop-rearBase)*t;
  const half=t=>bottomWidth+(topWidth-bottomWidth)*t;
  const end=(sign,u,t)=>[u*half(t),baseY+(edgeY-baseY)*t+.012*(1-u*u)*Math.sin(Math.PI*t), (sign>0?frontZ(t):rearZ(t))+sign*.045*(1-u*u)*Math.sin(Math.PI*t)];
  const side=(sign,u,t)=>[sign*(half(t)+.018*Math.sin(Math.PI*u)*Math.sin(Math.PI*t)),baseY+(edgeY-baseY)*t,rearZ(t)+(frontZ(t)-rearZ(t))*u];
  for(const sign of [-1,1]){
   grid(11,25,(i,j)=>end(sign,j/24*2-1,i/10),glass,[0,0,sign]);
   for(const t of [0,1])grid(2,25,(i,j)=>{const p=end(sign,j/24*2-1,Math.max(0,Math.min(1,t+(t===0?i:-i)*.055)));p[2]+=sign*.004;return p;},rubber,[0,0,sign]);
   grid(10,31,(i,j)=>side(sign,j/30,i/9),glass,[sign,0,0]);
   // A/B/C pillars and bottom/top seals, built on the same curved window surface.
   const pillars=a.name.endsWith('_Coupe')||a.name.endsWith('_Supercar')?[0,1]:[0,.52,1];
   for(const u of pillars)grid(11,3,(i,j)=>{const p=side(sign,Math.max(0,Math.min(1,u+(j-1)*.025)),i/10);p[0]+=sign*.007;return p;},u===.52?rubber:paint,[sign,0,0]);
   for(const t of [0,1])grid(2,31,(i,j)=>{const p=side(sign,j/30,Math.max(0,Math.min(1,t+(t===0?i:-i)*.045)));p[0]+=sign*.006;return p;},rubber,[sign,0,0]);
  }
  grid(25,31,(i,j)=>{const u=j/30*2-1,t=i/24;return [u*topWidth,edgeY+.045*Math.sqrt(Math.max(0,1-u*u))*(.85+.15*Math.sin(Math.PI*t)),rearTop+(frontTop-rearTop)*t];},paint,[0,1,0]);
  // Structural edge strips close the gap between the glass and the crown.
  for(const sign of [-1,1])grid(2,25,(i,j)=>[sign*topWidth,edgeY+i*.012,rearTop+(frontTop-rearTop)*j/24],paint,[sign,0,0]);
  // Door shut lines, dark sills and handles already retained from the original car.
  for(const sign of [-1,1])for(const u of [.14,.58,.88]){const zz=rear+(front-rear)*u;if(axles.some(q=>Math.abs(zz-q)<rad+.035))continue;grid(9,2,(i,j)=>{const t=.12+.80*i/8,z0=zz+(j-.5)*.014;return [sign*(width(z0)*(.86+.14*Math.sin(Math.PI*t*.85))+.002),bottom(z0)+(deck(z0)-bottom(z0))*t,z0];},dark,[sign,0,0]);}
 }
 // Hood shut lines and dark side intakes remain within the original bounding box.
 for(const side of [-1,1]){
  const zs=z.filter(v=>v>=front+.08&&v<=L-.16);
  grid(zs.length,2,(i,j)=>{const zz=zs[i],t=.52+j*.012;return [side*width(zz)*(.86+.14*Math.sin(Math.PI*.85))*(1-t),deck(zz)+.025*Math.sin(t*Math.PI/2)+.002,zz];},[.085,.095,.102],[0,1,0]);
 }

 return {body:new Float32Array(out),glass:new Float32Array(glassOut)};
}
function curvedRoadsterSeats(v){
 const out=[];const leather=[.095,.079,.062],insert=[.16,.135,.104];
 const signpow=(x,e)=>Math.sign(x)*Math.pow(Math.abs(x),e);
 function cushion(center,half,tilt,color){
  const p=[],n=[],faces=[],rows=15,cols=29;const c=Math.cos(tilt),s=Math.sin(tilt);
  for(let i=0;i<rows;i++)for(let j=0;j<cols;j++){const a=-Math.PI/2+i*Math.PI/(rows-1),b=-Math.PI+j*2*Math.PI/(cols-1),x=half[0]*signpow(Math.cos(a),.58)*signpow(Math.cos(b),.58),y=half[1]*signpow(Math.sin(a),.58),z=half[2]*signpow(Math.cos(a),.58)*signpow(Math.sin(b),.58);p.push([center[0]+x,center[1]+y*c-z*s,center[2]+y*s+z*c]);n.push([0,0,0]);}
  for(let i=0;i<rows-1;i++)for(let j=0;j<cols-1;j++){const k=i*cols+j;for(let [a,b,c0] of [[k,k+1,k+cols+1],[k,k+cols+1,k+cols]]){let q=cross(sub(p[b],p[a]),sub(p[c0],p[a]));if(Math.hypot(...q)<1e-10)continue;if(dot(q,sub(p[a],center))<0){[b,c0]=[c0,b];q=q.map(x=>-x);}faces.push([a,b,c0]);for(const l of [a,b,c0])for(let t=0;t<3;t++)n[l][t]+=q[t];}}
  for(const f of faces)for(const k of f)out.push(...p[k],...unit(n[k]),...color,0);
 }
 for(const side of [-1,1]){const vals=[];for(let i=0;i<v.length;i+=10)if(v[i]*side>0)vals.push(...v.subarray(i,i+10));const bb=bounds(vals),x=(bb.lo[0]+bb.hi[0])/2,w=(bb.hi[0]-bb.lo[0])/2,y0=bb.lo[1],h=bb.hi[1]-y0,z0=(bb.lo[2]+bb.hi[2])/2;
  cushion([x,y0+h*.095,z0+.035],[w*.93,h*.09,(bb.hi[2]-bb.lo[2])*.46],0,leather);
  cushion([x,y0+h*.49,bb.lo[2]+.115],[w*.91,h*.345,.073],-.13,leather);
  cushion([x,y0+h*.49,bb.lo[2]+.171],[w*.58,h*.286,.033],-.13,insert);
  cushion([x,y0+h*.88,bb.lo[2]+.07],[w*.57,h*.095,.074],-.13,leather);
 }
 return new Float32Array(out);
}
export function refinedCarNativeVertices(g,a){
 if(a.sourceUp!=='+Z'||a.sourceForward!=='-X'||a.sourceNodes.length!==1)throw Error('Unexpected original car axes');
 const root=g.doc.nodes[a.sourceNodes[0]],children=root.children??[],part=n=>g.doc.nodes[n].name.slice(a.name.length+1),seat=children.filter(n=>/^(seat|back|headrest)\d+$/.test(part(n))),roof=children.filter(n=>part(n)==='roof'),body=children.filter(n=>part(n)==='body'),wheel=children.filter(n=>/^tire\d+$/.test(part(n))),open=/_Roadster$/i.test(a.name);
 if(!seat.length||!body.length||!wheel.length||(!open&&!roof.length))return decode(g,a,children);
 const s=decode(g,a,seat),sb=bounds(s.vertices),rb=roof.length?bounds(decode(g,a,roof).vertices):null,bb=bounds(decode(g,a,body).vertices);
 const named=n=>bounds(decode(g,a,children.filter(i=>part(i)===n)).vertices),steering=named('steering'),cushion=named('seat0');
 const limit=open?Math.min(a.height-.11,1.105):rb.lo[1]-.075,scaleY=open?Math.min(1,(limit-.39)/(sb.hi[1]-sb.lo[1])):1;
 // A human needs headroom above the cushion. Lower low-car seats, but keep the seat on its rails above the actual floor.
 const shiftY=open?.39-sb.lo[1]*scaleY:Math.max(.34-sb.lo[1],Math.min(0,limit-sb.hi[1],limit-.84-cushion.hi[1]));
 const scaleX=open?Math.min(1,(Math.max(-bb.lo[0],bb.hi[0])*.68)/Math.max(-sb.lo[0],sb.hi[0])):Math.min(1,Math.min(-rb.lo[0],rb.hi[0])*.94/Math.max(-sb.lo[0],sb.hi[0]));
 for(let i=0;i<s.vertices.length;i+=10){const v=s.vertices;v[i]*=scaleX;v[i+1]=v[i+1]*scaleY+shiftY;const n=unit([v[i+3]/scaleX,v[i+4]/scaleY,v[i+5]]);v.set(n,i+3);}
 if(open)s.vertices=curvedRoadsterSeats(s.vertices);
 const oldCabin=n=>/^(roof|windshield|rear_glass|window-?1|pillar.*)$/.test(part(n)),others=decode(g,a,children.filter(n=>!seat.includes(n)&&!body.includes(n)&&!oldCabin(n)&&! /^(headlight|taillight)/.test(part(n))));
 const fw=open?null:named('windshield'),rw=open?null:named('rear_glass'),cabin=open?null:{frontBase:fw.hi[2],rearBase:rw.lo[2],frontTop:rb.hi[2],rearTop:rb.lo[2],bottomWidth:fw.hi[0],topWidth:rb.hi[0],roofY:rb.hi[1]};
 const shell=roadsterBody(a,decode(g,a,body).vertices,decode(g,a,wheel).vertices,cabin),opaque=new Float32Array(others.vertices.length+s.vertices.length+shell.body.length);opaque.set(others.vertices);opaque.set(s.vertices,others.vertices.length);opaque.set(shell.body,others.vertices.length+s.vertices.length);
 const vertices=new Float32Array(opaque.length+shell.glass.length);vertices.set(opaque);vertices.set(shell.glass,opaque.length);
 const sx=(cushion.lo[0]+cushion.hi[0])/2*scaleX,sy=cushion.hi[1]*scaleY+shiftY,sz=(cushion.lo[2]+cushion.hi[2])/2-.08;
 const driverFit={seat:[sx,sy,sz],roof:open?a.height+.18:limit,steering:steering.lo.map((v,i)=>(v+steering.hi[i])/2),halfWidth:open?Math.max(-bb.lo[0],bb.hi[0])*.72:rb.hi[0],front:open?.39*a.length/2:cabin.frontBase,rear:open?-.43*a.length/2:cabin.rearBase,open};
 return {vertices,opaqueVertices:opaque,glassVertices:shell.glass,triangles:vertices.length/30,degenerate:others.degenerate+s.degenerate,driverFit,repair:{roadster:open,seatTop:bounds(s.vertices).hi[1],seatLimit:limit,seatShift:shiftY,seatScaleX:scaleX,seatScaleY:scaleY,originalParts:children.length,bodyReplaced:true,bodyTriangles:(shell.body.length+shell.glass.length)/30}};
}
