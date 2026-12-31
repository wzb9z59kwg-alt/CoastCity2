export async function loadCommerceModels(loader,parent,data,base="./"){
 const [shops,resort]=await Promise.all([loader.loadAsync(base+"V12_15_Geschaefte.glb"),loader.loadAsync(base+"V12_15_Resort.glb")]);
 const [x,z]=data.resort.translation_m;resort.scene.position.set(x,0,z);parent.add(shops.scene,resort.scene);return {shops:shops.scene,resort:resort.scene};
}
// Assets supplied separately. Replace old building IDs and resolve terrain heights before runtime activation.
