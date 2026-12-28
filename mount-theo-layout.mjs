import {mountainX,mountainZ,mountainHeights} from './mount-theo-height-data.mjs';
// World coordinates are metres, glTF Y-up, +Z north; original asset uses metre units.
export const mountTheo=Object.freeze({
 center:Object.freeze([12800,-9000]),width:6800,depth:6000,height:2400,
 bounds:Object.freeze([9400,-12000,16200,-6000]),
 summit:Object.freeze([12552.0830078125,2400,-9229.1669921875]),
 originalTerrainFootprint:Object.freeze([2639.9599609375, -9689.1298828125,12209.244140625,-1315.010009765625]),
 assetPath:'assets/mount-theo/',terrainPath:'packs/v12-terrain-only.glb',forestPath:'packs/mount-theo-forest.glb'
});
const [minX,minZ,maxX,maxZ]=mountTheo.bounds;
export function mountTheoIntersects(x0,z0,x1,z1){
 return x0<=maxX && x1>=minX && z0<=maxZ && z1>=minZ;
}
export function mountTheoContains(x,z,pad=0){return mountTheoIntersects(x-pad,z-pad,x+pad,z+pad);}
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
 for(const [p,q] of [[-dx,a[0]-minX+r],[dx,maxX+r-a[0]],[-dz,a[2]-minZ+r],[dz,maxZ+r-a[2]]]){if(Math.abs(p)<1e-12){if(q<0){ok=false;break;}}else{const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi){ok=false;break;}}}if(ok)return true;
 }return false;
}
const bytes=Uint8Array.from(atob(mountainHeights),c=>c.charCodeAt(0)),heights=new Float32Array(bytes.buffer);
function interval(a,v){let lo=0,hi=a.length-1;while(hi-lo>1){let m=(hi+lo)>>1;if(a[m]<=v)lo=m;else hi=m;}return [lo,Math.max(0,Math.min(1,(v-a[lo])/(a[hi]-a[lo])))];}
// Same diagonal split as the native terrain GLB, not a second approximate cone.
export function mountTheoHeightM(x,z){
 if(!mountTheoContains(x,z))return null;
 const [i,u]=interval(mountainX,(x-minX)/6800*576),[j,v]=interval(mountainZ,(maxZ-z)/6000*576);
 const w=mountainX.length,a=heights[j*w+i],b=heights[j*w+i+1],c=heights[(j+1)*w+i+1],d=heights[(j+1)*w+i];
 return u>=v?a+(b-a)*u+(c-b)*v:a+(c-d)*u+(d-a)*v;
}
export function mountTheoReferenceHeight(x,y){return mountTheoHeightM(x*(100/3),-y*(100/3));}
