// V12.3 terrain profile; coordinates in reference-map units, heights in metres.
// Existing relief sampler must be supplied by the world loader.
export function terrainHeight(x,y,coastDistance,baseRelief=0,island="main"){
 if(![x,y,coastDistance,baseRelief].every(Number.isFinite))throw new TypeError("Invalid terrain coordinates");
 const fade=Math.max(0,Math.min(1,coastDistance/18));
 const r=Math.hypot((x-385)/65,(y-220)/52);
 if(island==="main"&&x===385&&y===220)return 2400;
 return fade*(Math.max(0,baseRelief)+4+(island==="main"?Math.max(0,1-r)**2*2396:0));
}
export const towerPacks=Object.freeze([[1,12],[13,24],[25,50],[51,75],[76,100]]);
export const terrainSettings=Object.freeze({peak:[385,220],peakHeightMeters:2400,provisionalMetersPerUnit:10,gridStep:4});
