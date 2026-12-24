// Load the separately exported V12.13 building layer (Y up, metres).
export async function loadBuildings(loader,url,parent){
 const gltf=await loader.loadAsync(url);
 if(!gltf.scene)throw new Error("Missing building scene");
 gltf.scene.name="Wurst City V12.13 Buildings";
 parent.add(gltf.scene);return gltf.scene;
}
export const buildingLayer={instances:28675,variants:400,asset:"V12_13_Gebaeude.glb",coastCentersCorrected:10,scaleMetresPerMapUnit:50000/1500};
// GLB must be supplied separately; collision and terrain integration pending.
