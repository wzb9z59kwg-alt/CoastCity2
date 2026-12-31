import {mountTheo,mountTheoReferenceHeight} from './mount-theo-layout.mjs';
// Actual original alpine asset sampled from its mesh; old cone/peak prototypes retired.
export const peaks=Object.freeze([{x:mountTheo.summit[0]*.03,y:-mountTheo.summit[2]*.03,h:2400}]);
export function mountTheoHeight(x,y,coastDistance){
 if(![x,y,coastDistance].every(Number.isFinite))throw new TypeError("Invalid terrain input");
 return mountTheoReferenceHeight(x,y)??0;
}
export const referenceRules=Object.freeze({roadSource:"V10 street map; orange annotated roads replace old roads locally",infillSource:"red annotated areas",preserve:["Grand Ocean Resort","Stunt Island","International Airport","Theo Park","Harbour Basin"],status:"Original mountain integrated into native V12 terrain; reservation applied to world streamers"});

