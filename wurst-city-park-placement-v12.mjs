export async function attachTheoPark(loader,parent,{url,heightAt}){const x=23489.79935657633,z=23149.28266731469;const y=heightAt(x,z);if(!Number.isFinite(y))throw Error("Invalid terrain");const {scene}=await loader.loadAsync(url);scene.position.set(x,y,z);parent.add(scene);return scene;}
// V12_20_Park.glb external asset; flat 100m preview, not full park. Requires runtime invocation.
