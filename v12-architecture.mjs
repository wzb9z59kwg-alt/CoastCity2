// Additions are separate geometry, sampled from the original mesh; no base triangles replaced.
export function architecturalDetails(v,asset){
 if(!(v instanceof Float32Array)||v.length%30||!v.length)throw Error('Invalid original geometry');
 const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity],tri=[];
 for(let i=0;i<v.length;i+=30){const t=[0,10,20].map(j=>Array.from(v.subarray(i+j,i+j+3)));for(const p of t)for(let k=0;k<3;k++){min[k]=Math.min(min[k],p[k]);max[k]=Math.max(max[k],p[k]);}tri.push(t);}
 const out=[],counts={};const add=k=>counts[k]=(counts[k]??0)+1;
 function triangle(a,b,c,col){const u=b.map((x,i)=>x-a[i]),w=c.map((x,i)=>x-a[i]),n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]],l=Math.hypot(...n);if(l<1e-10)return;for(const p of [a,b,c])out.push(...p,...n.map(x=>x/l),...col,0);}
 function box(x,y,z,w,h,d,c){if(w<=0||h<=0||d<=0)return;const p=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(a=>[x+a[0]*w/2,y+a[1]*h/2,z+a[2]*d/2]);for(const [a,b,c0,e] of [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2],[0,1,5,4]]){triangle(p[a],p[b],p[c0],c);triangle(p[a],p[c0],p[e],c);}}
 // Ray along one axis; barycentric interpolation on actual triangles.
 function hit(axis,u,w,high){const j=(axis+1)%3,k=(axis+2)%3;let best=null;for(const t of tri){const a=t[0],b=t[1],c=t[2],ux=b[j]-a[j],uy=b[k]-a[k],vx=c[j]-a[j],vy=c[k]-a[k],det=ux*vy-uy*vx;if(Math.abs(det)<1e-10)continue;const s=((u-a[j])*vy-(w-a[k])*vx)/det,q=(ux*(w-a[k])-uy*(u-a[j]))/det;if(s< -1e-6||q< -1e-6||s+q>1+1e-6)continue;const h=a[axis]+s*(b[axis]-a[axis])+q*(c[axis]-a[axis]);if(best===null||(high?h>best:h<best))best=h;}return best;}
 const cx=(min[0]+max[0])/2,cz=(min[2]+max[2])/2,W=max[0]-min[0],D=max[2]-min[2],H=max[1]-min[1],dark=[.12,.14,.15],metal=[.39,.42,.43],stone=[.53,.50,.46];
 function roof(x,z,w,d){const samples=[[-1,-1],[-1,1],[1,-1],[1,1],[0,0]].map(([a,b])=>hit(1,z+b*d/2,x+a*w/2,true));if(samples.some(y=>y===null)||Math.max(...samples)-Math.min(...samples)>.085||Math.min(...samples)<max[1]-1.5)return null;return Math.max(...samples);}
 for(const [x,z] of [[cx-W*.22,cz-D*.18],[cx+W*.22,cz+D*.18],[cx,cz]]){const w=Math.min(1.05,W*.16),d=Math.min(.85,D*.17),y=roof(x,z,w,d);if(y===null)continue;box(x,y+.22,z,w,.44,d,metal);box(x,y+.46,z,w*.82,.04,d*.82,dark);for(let n=0;n<5;n++)box(x-w*.35+n*w*.175,y+.49,z,.035,.025,d*.74,metal);add('roofVent');break;}
 if(asset.kind!=='tower'){const x=cx+W*.22,z=cz-D*.22,y=roof(x,z,.44,.44);if(y!==null){box(x,y+.42,z,.42,.84,.42,[.38,.22,.16]);box(x,y+.86,z,.55,.09,.55,stone);add('chimney');}}
 if(asset.kind==='tower'||asset.kind==='shop'){const x=cx-W*.2,z=cz+D*.22,w=Math.min(W*.25,2.4),d=Math.min(D*.2,1.45),y=roof(x,z,w,d);if(y!==null){box(x,y+.12,z,w,.12,d,[.045,.085,.14]);for(let k=0;k<5;k++)box(x-w/2+w*k/4,y+.19,z,.026,.025,d,metal);add('solarPanel');}}
 // Front is -Z according to the existing frontage catalog. Only attach to a sampled planar wall.
 function wall(x,y,w,h){const pts=[[-1,-1],[-1,1],[1,-1],[1,1],[0,0]].map(([a,b])=>hit(2,x+a*w/2,y+b*h/2,false));if(pts.some(z=>z===null)||Math.max(...pts)-Math.min(...pts)>.09)return null;return Math.min(...pts);}
 function entrance(){const y=min[1]+1.12,w=Math.min(1.28,W*.22),h=2.05;for(const x of [cx,cx-W*.22,cx+W*.22]){const z=wall(x,y,w,h);if(z===null||z-min[2]<.055)continue;box(x,y,z-.025,w,h,.045,dark);box(x,y+.03,z-.055,w*.81,h*.85,.025,[.19,.25,.27]);for(const side of [-1,1])box(x+side*w*.49,y,z-.06,.065,h+.08,.06,stone);box(x,y+h/2,z-.06,w+.1,.085,.06,stone);box(x+w*.28,y-.08,z-.09,.06,.22,.04,metal);add('entrance');const d=Math.min(.72,z-min[2]-.03);if(d>.24){box(x,y+h/2+.24,z-d/2,w+.35,.095,d,metal);add('canopy');}return;}}
 entrance();
 if(asset.kind==='shop'){const y=min[1]+2.65,w=Math.min(W*.54,4.6),z=wall(cx,y,w,.25);if(z!==null){const d=Math.min(.95,z-min[2]-.025);if(d>.24){for(let i=0;i<8;i++)box(cx-w/2+(i+.5)*w/8,y,z-d/2,w/8,.115,d,i%2?[.85,.78,.62]:[.42,.14,.11]);box(cx,y-.14,z-d,w,.24,.055,[.42,.14,.11]);add('awning');}}}
 if(asset.kind==='house'&&H>6.2){for(const y of [min[1]+3.0,min[1]+6.05]){if(y+1.1>max[1]-.5)continue;const w=Math.min(W*.44,3.2),z=wall(cx,y+.43,w,.8);if(z===null)continue;const d=Math.min(.82,z-min[2]-.035);if(d<.40)continue;box(cx,y,z-d/2,w,.15,d,stone);for(let i=0;i<=6;i++)box(cx-w/2+i*w/6,y+.50,z-d+.035,.045,.93,.045,metal);box(cx,y+.95,z-d+.035,w+.045,.055,.065,metal);for(const side of [-1,1])box(cx+side*(w/2-.14),y+.24,z-d+.18,.26,.23,.27,[.38,.23,.14]);add('balcony');}}
 // Reject entire generated variant if any new geometry leaves the audited XZ footprint.
 for(let i=0;i<out.length;i+=10)if(out[i]<min[0]-1e-5||out[i]>max[0]+1e-5||out[i+2]<min[2]-1e-5||out[i+2]>max[2]+1e-5)return {vertices:new Float32Array(),counts:{},rejected:true};
 return {vertices:new Float32Array(out),counts,rejected:false};
}
