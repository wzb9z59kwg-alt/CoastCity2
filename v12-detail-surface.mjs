// Original centimetre-sized objects can lie in the gutter as well as on the sidewalk.
// Keep old manifests strict; only explicitly opted-in, approved litter kinds get road placement.
export const roadLitterKinds=Object.freeze(['Zigarettenfilter','cigarette_butt','Aludose','soda_can','crushed_can','paper_scrap','receipt','wrapper','Papiertaschentuch','Bonbonpapier','Plastikflasche','plastic_bottle','Glasflasche','glass_bottle','Kronkorken','Flaschendeckel','fallen_leaves','Blatt']);
const litter=new Set(roadLitterKinds);
export function detailAllowedOnSurface(a,surface,allowRoadLitter=false){
 if(!a||![0,1].includes(surface))return false;
 return surface===0?a.surface==='sidewalk':a.surface==='asphalt'||(allowRoadLitter===true&&a.surface==='sidewalk'&&litter.has(a.kind));
}
