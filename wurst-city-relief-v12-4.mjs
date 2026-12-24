// V12.4 reference constraints and provisional multi-peak terrain sampler.
// Map coordinates match wurst-city-coast-v12.mjs; metres vertically.
export const peaks = Object.freeze([
 {x:385,y:220,h:2400,rx:38,ry:44},
 {x:350,y:245,h:2050,rx:32,ry:42},
 {x:415,y:205,h:2200,rx:36,ry:40},
 {x:440,y:255,h:1550,rx:55,ry:62}
]);
export function mountTheoHeight(x,y,coastDistance){
 if(![x,y,coastDistance].every(Number.isFinite))throw new TypeError("Invalid terrain input");
 const fade=Math.min(1,Math.max(0,coastDistance/18));
 let h=0;
 for(const p of peaks){const r=Math.hypot((x-p.x)/p.rx,(y-p.y)/p.ry);h=Math.max(h,p.h*Math.max(0,1-r)**1.25);}
 return h*fade;
}
export const referenceRules=Object.freeze({
 roadSource:"V10 street map; orange annotated roads replace old roads locally",
 infillSource:"red annotated areas",
 preserve:["Grand Ocean Resort","Stunt Island","International Airport","Theo Park","Harbour Basin"],
 status:"Mountain sampler prototype; annotated road tracing and runtime integration pending"
});
