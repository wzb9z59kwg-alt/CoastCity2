import {mainlandEdges} from './mount-theo-land.mjs';
import {mountainX,mountainZ,mountainHeights} from './mount-theo-height-data.mjs';
// World coordinates are metres, glTF Y-up, +Z north; original asset uses metre units.
export const mountTheo=Object.freeze({
 center:Object.freeze([12800,-9000]),width:6800,depth:6000,height:2400,
 bounds:Object.freeze([9400,-12000,16200,-6000]),
 summit:Object.freeze([12552.0830078125,2400,-9229.1669921875]),
 originalTerrainFootprint:Object.freeze([2639.9599609375, -9689.1298828125,12209.244140625,-1315.010009765625]),
 assetPath:'assets/mount-theo/',terrainPath:'mount-packs/manifest.json',forestPath:'mount-packs/manifest.json'
});
const [minX,minZ,maxX,maxZ]=mountTheo.bounds;
// The original mainland mesh boundary (including inlet/lake outlines) is
// the only land mask. No rectangular land extension is allowed.
function segmentHitsRect(a,b,x0,z0,x1,z1){
 let lo=0,hi=1,dx=b[0]-a[0],dz=b[1]-a[1];
 for(const [p,q] of [[-dx,a[0]-x0],[dx,x1-a[0]],[-dz,a[1]-z0],[dz,z1-a[1]]]){
  if(Math.abs(p)<1e-12){if(q<0)return false;}
  else{const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi)return false;}
 }return true;
}
export function mainlandContains(x,z){
 let inside=false;
 for(const [[a,b],[c,d]] of mainlandEdges){
  const u=c-a,v=d-b,l=u*u+v*v,t=((x-a)*u+(z-b)*v)/l;
  if(t>=0&&t<=1&&Math.abs((x-a)*v-(z-b)*u)<=1e-4*Math.sqrt(l))return true;
  if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)inside=!inside;
 }return inside;
}
export function mountTheoIntersects(x0,z0,x1,z1){
 x0=Math.max(x0,minX);z0=Math.max(z0,minZ);x1=Math.min(x1,maxX);z1=Math.min(z1,maxZ);
 if(x0>x1||z0>z1)return false;
 if(mainlandContains(x0,z0)||mainlandContains(x1,z0)||mainlandContains(x0,z1)||mainlandContains(x1,z1))return true;
 return mainlandEdges.some(([a,b])=>segmentHitsRect(a,b,x0,z0,x1,z1));
}
export function mountTheoContains(x,z,pad=0){return mountTheoIntersects(x-pad,z-pad,x+pad,z+pad);}
const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);};
export function mountTheoLandWeight(x,z){
 if(!mountTheoContains(x,z))return 0;
 let distance=Infinity;
 for(const [[a,b],[c,d]] of mainlandEdges){const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(z-b)*v)/(u*u+v*v)));distance=Math.min(distance,Math.hypot(x-a-t*u,z-b-t*v));}
 return smooth(Math.min(x-minX,maxX-x,z-minZ,maxZ-z)/450)*smooth(distance/350);
}
export function outsideMountTheoBuildings(rows,catalog){
 return rows.filter(r=>{const a=catalog[r[0]],c=Math.abs(Math.cos(r[6])),s=Math.abs(Math.sin(r[6])),rx=(a.width*c+a.depth*s)/2,rz=(a.width*s+a.depth*c)/2;return !mountTheoIntersects(r[3]-rx,r[5]-rz,r[3]+rx,r[5]+rz);});
}
// Clip existing paving, marking and plaza/furniture triangles from the reserved footprint.
export function outsideMountTheoGeometry(v,origin=[0,0,0]){
 if(!(v instanceof Float32Array)||v.length%30)throw Error('Invalid terrain overlay');
 if(!v.length)return v;
 let x0=Infinity,z0=Infinity,x1=-Infinity,z1=-Infinity;
 for(let i=0;i<v.length;i+=10){x0=Math.min(x0,v[i]);z0=Math.min(z0,v[i+2]);x1=Math.max(x1,v[i]);z1=Math.max(z1,v[i+2]);}
 if(!mountTheoIntersects(x0+origin[0],z0+origin[2],x1+origin[0],z1+origin[2]))return v;
 const out=new Float32Array(v.length);let at=0;
 for(let i=0;i<v.length;i+=30){const ax=v[i],bx=v[i+10],cx=v[i+20],az=v[i+2],bz=v[i+12],cz=v[i+22];if(mountTheoIntersects(Math.min(ax,bx,cx)+origin[0],Math.min(az,bz,cz)+origin[2],Math.max(ax,bx,cx)+origin[0],Math.max(az,bz,cz)+origin[2]))continue;out.set(v.subarray(i,i+30),at);at+=30;}
 return out.slice(0,at);
}
// Exact line/rectangle intersection (including road corridor width).
export function mountTheoRoadIntersects(road){
 const r=(road.width??(road.lanes===4?13:6.5))/2+(road.sidewalk??0);
 for(let i=1;i<road.points.length;i++){const a=road.points[i-1],b=road.points[i];let lo=0,hi=1,dx=b[0]-a[0],dz=b[2]-a[2],ok=true;
 for(const [p,q] of [[-dx,a[0]-minX+r],[dx,maxX+r-a[0]],[-dz,a[2]-minZ+r],[dz,maxZ+r-a[2]]]){if(Math.abs(p)<1e-12){if(q<0){ok=false;break;}}else{const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi){ok=false;break;}}}if(ok){
   const x0=a[0]+lo*dx,z0=a[2]+lo*dz,x1=a[0]+hi*dx,z1=a[2]+hi*dz;
   const steps=Math.max(1,Math.ceil(Math.hypot(x1-x0,z1-z0)/25));
   for(let j=0;j<=steps;j++){const t=j/steps;if(mountTheoContains(x0+(x1-x0)*t,z0+(z1-z0)*t,r))return true;}
  }
 }return false;
}
const bytes=Uint8Array.from(atob(mountainHeights),c=>c.charCodeAt(0)),heights=new Float32Array(bytes.buffer);
function interval(a,v){let lo=0,hi=a.length-1;while(hi-lo>1){let m=(hi+lo)>>1;if(a[m]<=v)lo=m;else hi=m;}return [lo,Math.max(0,Math.min(1,(v-a[lo])/(a[hi]-a[lo])))];}
// Original mountain relief, coast-tapered. Native collision uses the exact corrected GLB triangles.
export function mountTheoHeightM(x,z){
 if(!mountTheoContains(x,z))return null;
 const [i,u]=interval(mountainX,(x-minX)/6800*576),[j,v]=interval(mountainZ,(maxZ-z)/6000*576);
 const w=mountainX.length,a=heights[j*w+i],b=heights[j*w+i+1],c=heights[(j+1)*w+i+1],d=heights[(j+1)*w+i];
 return (u>=v?a+(b-a)*u+(c-b)*v:a+(c-d)*u+(d-a)*v)*mountTheoLandWeight(x,z);
}
export function mountTheoReferenceHeight(x,y){return mountTheoHeightM(x*(100/3),-y*(100/3));}

