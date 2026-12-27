import {readFile,writeFile} from 'node:fs/promises';
import {resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseNativeGLB} from './v12-native-mesh.mjs';
import {treeNativeVertices,validateTreeCatalog} from './v12-tree-runtime.mjs';
const root=pathToFileURL(resolve(process.argv[2]??'.')+sep),doc=JSON.parse(await readFile(new URL('catalog.json',root))),catalog=validateTreeCatalog(doc),profiles=[];let triangles=0,degenerate=0;
for(const p of doc.packs){const g=parseNativeGLB(await readFile(new URL(p.file,root)));for(const a of catalog.filter(a=>a.pack===p.file)){const r=treeNativeVertices(g,a);profiles[a.id]={id:a.id,trunkRadius:r.trunkRadius,triangles:r.triangles,degenerate:r.degenerate};triangles+=r.triangles;degenerate+=r.degenerate;}}
await writeFile(new URL('profile.json',root),JSON.stringify(profiles));console.log({models:profiles.length,triangles,degenerate,maxTrunkRadius:Math.max(...profiles.map(x=>x.trunkRadius)),minTrunkRadius:Math.min(...profiles.map(x=>x.trunkRadius))});
