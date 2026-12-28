import {mountTheo,mountTheoReferenceHeight,mountTheoLandWeight} from './mount-theo-layout.mjs';
export function terrainHeight(x,y,coastDistance,baseRelief=0,island="main"){
 if(![x,y,coastDistance,baseRelief].every(Number.isFinite))throw new TypeError("Invalid terrain coordinates");
 const h=island==="main"?mountTheoReferenceHeight(x,y):null;
 const base=Math.max(0,baseRelief+4)*Math.max(0,Math.min(1,coastDistance/18));
 if(h!==null)return h+(1-mountTheoLandWeight(x*(100/3),-y*(100/3)))*base;
 return base;
}
export const towerPacks=Object.freeze([[1,12],[13,24],[25,50],[51,75],[76,100]]);
export const terrainSettings=Object.freeze({peak:[mountTheo.summit[0]*.03,-mountTheo.summit[2]*.03],peakHeightMeters:2400,provisionalMetersPerUnit:100/3,gridStep:4,footprintMeters:[6800,6000]});


