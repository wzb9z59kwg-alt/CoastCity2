// Surveyed pilot: metres, glTF Y-up, +Z north as assumed for this map.
export const pilot = Object.freeze({center:[28666.166449652785,-24290.328776041668],length:220,corridor:33.3333333333,lanes:4,laneWidth:3.5,parkingWidth:2.5,sidewalkWidth:7,originalNodes:34300,removed:[21130,21636,21638,21640],firstNew:34300,lastNew:34495,houseCount:37});
function requireThat(ok,message){if(!ok)throw new Error(message);}
export function readPilotGLB(input){
 const bytes=input instanceof Uint8Array?input:new Uint8Array(input),v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 requireThat(bytes.length>=28 && v.getUint32(0,true)===0x46546c67 && v.getUint32(4,true)===2 && v.getUint32(8,true)===bytes.length,'Invalid GLB header');
 const size=v.getUint32(12,true),offset=20+size;
 requireThat(size%4===0 && offset+8<=bytes.length && v.getUint32(16,true)===0x4e4f534a,'Invalid JSON chunk');
 const doc=JSON.parse(new TextDecoder().decode(bytes.subarray(20,offset)));
 const binSize=v.getUint32(offset,true);
 requireThat(binSize%4===0 && v.getUint32(offset+4,true)===0x004e4942 && offset+8+binSize===bytes.length,'Invalid BIN chunk');
 const bin=bytes.subarray(offset+8);requireThat(doc.buffers?.length===1 && doc.buffers[0].byteLength<=bin.length,'Missing buffer');
 for(const a of doc.bufferViews??[])requireThat(a.buffer===0 && (a.byteOffset??0)>=0 && a.byteLength>=0 && (a.byteOffset??0)+a.byteLength<=bin.length,'Buffer view out of range');
 return {doc,bin};
}
export function validatePilot(input,original){
 const {doc,bin}=readPilotGLB(input),nodes=doc.nodes,children=new Set(nodes[0].children);
 requireThat(nodes.length===pilot.lastNew+1,'Unexpected node count');
 for(let i=1;i<pilot.originalNodes;i++)requireThat(children.has(i)===!pilot.removed.includes(i),`Original reference changed: ${i}`);
 const houses=[],sidewalks=[];
 for(let i=pilot.firstNew;i<=pilot.lastNew;i++){
  const n=nodes[i];requireThat(children.has(i)&&Number.isInteger(n.mesh)&&doc.meshes[n.mesh],'Missing pilot node');
  if(n.name.startsWith('Pilot_Original_'))houses.push(n);
  if(n.name.startsWith('Pilot_Gehweg_'))sidewalks.push(n);
 }
 requireThat(houses.length===pilot.houseCount && new Set(houses.map(n=>n.extras.asset)).size===houses.length,'Original house identity mismatch');
 requireThat(sidewalks.length===2,'Missing sidewalk');
 if(original){
  const old=readPilotGLB(original);
  requireThat(old.doc.nodes.length===pilot.originalNodes,'Wrong source map');
  for(let i=1;i<=4;i++)requireThat(JSON.stringify(nodes[i])===JSON.stringify(old.doc.nodes[i]),'Terrain/road node changed');
  for(let i=0;i<old.doc.meshes.length;i++)requireThat(JSON.stringify(doc.meshes[i])===JSON.stringify(old.doc.meshes[i]),'Original mesh definition changed');
  for(let i=0;i<old.bin.length;i++)requireThat(bin[i]===old.bin[i],'Original binary data changed');
 }
 return {houses:houses.length,sidewalks:sidewalks.length,newNodes:pilot.lastNew-pilot.firstNew+1,sourceCompared:Boolean(original)};
}
// Caller supplies a GLTFLoader, scene parent and actual pilot GLB URL. No fallback assets.
export async function loadV12Pilot(loader,parent,url,{fetcher=globalThis.fetch,resourcePath=''}={}){
 const response=await fetcher(url);requireThat(response.ok,`GLB fetch failed: ${response.status}`);
 const bytes=await response.arrayBuffer();const audit=validatePilot(bytes);
 const gltf=await loader.parseAsync(bytes,resourcePath);requireThat(gltf.scene,'Missing loaded scene');
 gltf.scene.name='Wurst City V12 surveyed pilot';parent.add(gltf.scene);return {scene:gltf.scene,audit};
}
