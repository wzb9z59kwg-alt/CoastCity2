/* Exact New City map cartography. No world geometry or physics edits. */
const wcMapDisplay=(()=>{
 const finite=v=>typeof v==='number'&&Number.isFinite(v);
 const bounds=polys=>polys.flat().reduce((b,p)=>[Math.min(b[0],p[0]),Math.min(b[1],p[1]),Math.max(b[2],p[0]),Math.max(b[3],p[1])],[Infinity,Infinity,-Infinity,-Infinity]);
 const fit=(w,h,b,pad=.10)=>Math.min(w/Math.max(1,(b[2]-b[0])*(1+pad)),h/Math.max(1,(b[3]-b[1])*(1+pad)));
 const view=(w,h,b,pad)=>({x:(b[0]+b[2])/2,z:(b[1]+b[3])/2,zoom:fit(w,h,b,pad)});
 const point=(x,z,c,a,k,w,h,rotate)=>{
  const dx=x-c.x,dz=z-c.z,s=Math.sin(a),q=Math.cos(a);
  return rotate?[w/2+(-q*dx+s*dz)*k,h/2-(s*dx+q*dz)*k]:[w/2+dx*k,h/2+dz*k];
 };
 function north(g,w,h,dx,dy){
  const n=Math.hypot(dx,dy)||1;dx/=n;dy/=n;const mx=w/2,my=h/2,inset=12;
  const r=Math.min((mx-inset)/Math.max(1e-8,Math.abs(dx)),(my-inset)/Math.max(1e-8,Math.abs(dy)));
  const x=mx+dx*r,y=my+dy*r;g.save();g.fillStyle='#19252dee';g.beginPath();g.arc(x,y,10,0,Math.PI*2);g.fill();g.strokeStyle='#e8cc8d';g.lineWidth=1;g.stroke();g.font='bold 11px system-ui';g.fillStyle='white';g.textAlign='center';g.textBaseline='middle';g.fillText('N',x,y);g.restore();return [x,y];
 }
 const caches=new WeakMap();
 function paint(g,canvas,d,center,k,angle,rotate,mini){
  if(!d||!d.land?.length)return false;
  const w=canvas.width,h=canvas.height,key=[w,h,center.x,center.z,k,rotate?angle:0,mini].join('|');
  let row=caches.get(canvas);
  // Large map only redraws the static cartography on zoom/pan/resize. Mini draws
  // cheap paths directly and omits tiny footprints; no per-frame texture uploads.
  if(!mini&&row?.key===key&&row.data===d){g.drawImage(row.c,0,0);return true;}
  let ctx=g,back=null;
  if(!mini){back=document.createElement('canvas');back.width=w;back.height=h;ctx=back.getContext('2d');}
  const pr=(x,z)=>point(x,z,center,angle,k,w,h,rotate);
  const path=ps=>{ps.forEach((v,i)=>{const a=pr(v[0],v[1]);i?ctx.lineTo(...a):ctx.moveTo(...a);});ctx.closePath();};
  const inside=(x,z,r=0)=>{const a=pr(x,z);return a[0]>=-r&&a[0]<=w+r&&a[1]>=-r&&a[1]<=h+r;};
  ctx.fillStyle='#234d61';ctx.fillRect(0,0,w,h);
  ctx.fillStyle='#617761';ctx.strokeStyle='#526c58';ctx.lineWidth=1;
  for(const p of d.land){ctx.beginPath();path(p);ctx.fill();ctx.stroke();}
  // Exact harbor water/open channel from authoritative source harbor surface mask.
  if(d.harbor){const [x,z]=d.harbor;ctx.save();ctx.translate(...pr(x,z));if(rotate)ctx.rotate(Math.PI+angle);ctx.fillStyle='#234d61';ctx.beginPath();ctx.ellipse(0,0,215*k,119*k,0,0,2*Math.PI);ctx.fill();ctx.beginPath();ctx.rect(190*k,-49*k,140*k,98*k);ctx.fill();ctx.restore();}
  for(const park of d.parks||[]){const [x,z]=pr(...park.center);if(!inside(...park.center,park.radius*k))continue;ctx.fillStyle='#466f52';ctx.beginPath();ctx.arc(x,z,park.radius*k,0,Math.PI*2);ctx.fill();
   for(const trail of park.paths||[]){ctx.beginPath();trail.pts.forEach((v,i)=>{const a=pr(...v);i?ctx.lineTo(...a):ctx.moveTo(...a);});ctx.lineWidth=Math.max(.65,trail.w*k);ctx.strokeStyle='#b9bca1';ctx.stroke();}
  }
  if(k>.55){ctx.strokeStyle='#c2c7b1';ctx.lineWidth=Math.max(.65,k*1.35);ctx.beginPath();for(const path of d.courtyardPaths||[]){path.pts.forEach((v,i)=>{const a=pr(...v);i?ctx.lineTo(...a):ctx.moveTo(...a);});}ctx.stroke();}
  if(k>.22){ctx.fillStyle='#a5afa4';ctx.beginPath();for(const b of d.buildings||[]){const [x,z,a,w0,h0]=b;if(!inside(x,z,Math.max(w0,h0)*k))continue;const cs=Math.cos(a),sn=Math.sin(a);path([[-w0/2,-h0/2],[w0/2,-h0/2],[w0/2,h0/2],[-w0/2,h0/2]].map(([X,Z])=>[x+cs*X+sn*Z,z-sn*X+cs*Z]));}ctx.fill();}
  const batches=new Map();for(const r of d.roads||[]){const [x,z,X,Z,width,kind]=r,midX=(x+X)/2,midZ=(z+Z)/2;if(!inside(midX,midZ,(Math.hypot(X-x,Z-z)/2+width)*k+4))continue;const key=kind+','+Math.max(.7,Math.min(16,width*k)).toFixed(1);if(!batches.has(key))batches.set(key,[]);batches.get(key).push(r);}
  ctx.lineCap=ctx.lineJoin='round';
  for(const outline of [true,false])for(const [key,rs] of batches){const [kind,lw]=key.split(',').map(Number);ctx.beginPath();for(const [x,z,X,Z] of rs){ctx.moveTo(...pr(x,z));ctx.lineTo(...pr(X,Z));}ctx.lineWidth=lw+(outline?1.5:0);ctx.strokeStyle=outline?'#3d4c50':kind===2?'#ead6a4':kind===1?'#e4d3ab':'#c3d0c7';ctx.stroke();}
  if(!mini){
   const b=d.airportBounds;if(b){ctx.save();ctx.setLineDash([5,4]);ctx.strokeStyle='#dfd1a3';ctx.lineWidth=1;ctx.beginPath();path([[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]]]);ctx.stroke();ctx.restore();}
   const placed=[];for(const [name,x,z] of d.labels||[]){const p=pr(x,z);if(!inside(x,z,-12))continue;ctx.font='bold 13px system-ui';const textW=ctx.measureText(name).width+14,rect=[p[0]-textW/2,p[1]-11,textW,22];if(rect[0]<0||rect[0]+rect[2]>w||placed.some(q=>rect[0]<q[0]+q[2]&&rect[0]+rect[2]>q[0]&&Math.abs(q[1]-rect[1])<24))continue;placed.push(rect);ctx.fillStyle='#182a32e8';ctx.fillRect(...rect);ctx.fillStyle='#f0e2ba';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(name,...p);}
   const approx=90/k,base=Math.pow(10,Math.floor(Math.log10(Math.max(1,approx)))),step=[1,2,5,10].find(n=>n*base>=approx*.65)||10,metres=step*base,px=metres*k;ctx.fillStyle='#182a32df';ctx.fillRect(12,h-39,Math.max(112,px+14),28);ctx.strokeStyle='#fff0cc';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(19,h-20);ctx.lineTo(19+px,h-20);ctx.stroke();ctx.fillStyle='#fff';ctx.font='11px system-ui';ctx.textAlign='left';ctx.fillText(metres>=1000?(metres/1000)+' km':metres+' m',19,h-26);
   caches.set(canvas,{key,data:d,c:back});g.drawImage(back,0,0);
  }
  return true;
 }
 return {bounds,fit,view,point,north,paint};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=wcMapDisplay;
