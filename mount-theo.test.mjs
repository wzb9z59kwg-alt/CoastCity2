import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {mountTheo,mountTheoHeightM,mountTheoRoadIntersects,outsideMountTheoBuildings,outsideMountTheoGeometry} from './mount-theo-layout.mjs';
import {parseNativeGLB,nativeVertices} from './v12-native-mesh.mjs';
import {surfaceIndex} from './v12-paving-runtime.mjs';
import {buildTrafficGraph} from './v12-traffic.mjs';
const read=p=>readFileSync(new URL(p,import.meta.url));
const parse=p=>{const b=read(p);return parseNativeGLB(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));};
test('original mountain remains byte exact',()=>{
 const m=JSON.parse(read('./assets/mount-theo/manifest.json'));const all=Buffer.concat(m.parts.map(p=>{const b=read('./assets/mount-theo/'+p.file);assert.equal(b.length,p.bytes);assert.equal(createHash('sha256').update(b).digest('hex'),p.sha256);return b;}));
 assert.equal(all.length,m.bytes);assert.equal(createHash('sha256').update(all).digest('hex'),m.sha256);assert.equal(all.readUInt32LE(0),0x46546c67);
});
test('native terrain and forest decode; collision follows the 2400-metre summit and slope',()=>{
 const v=nativeVertices(parse('./packs/v12-terrain-only.glb')).vertices,s=surfaceIndex(v,128);const [x,y,z]=mountTheo.summit;
 assert.ok(Math.abs(s.height(x,z)-y)<.01);assert.ok(Math.abs(mountTheoHeightM(x,z)-y)<.01);
 for(let i=0;i<5;i++){const a=9500+300*i,b=-9000;assert.ok(Math.abs(s.height(a,b)-mountTheoHeightM(a,b))<.01);}
 assert.ok(nativeVertices(parse('./packs/mount-theo-forest.glb')).vertices.length>0);
});
test('reservation excludes crossing buildings and triangles but keeps other locations',()=>{
 const a=[0,0,0,9400,0,-9000,Math.PI/4],b=[0,0,0,2000,0,-9000,0];assert.deepEqual(outsideMountTheoBuildings([a,b],[{width:12,depth:8}]),[b]);
 const v=new Float32Array(60);for(let i=0;i<30;i+=10){v[i]=10000;v[i+2]=-9000;}for(let i=30;i<60;i+=10){v[i]=2000;v[i+2]=-9000;}assert.equal(outsideMountTheoGeometry(v).length,30);
});
test('traffic graph removes roads crossing mountain, not nearby unaffected roads',()=>{
 const crossing={id:1,a:1,b:2,lanes:2,points:[[9000,0,-9000],[17000,0,-9000]]},safe={id:2,a:3,b:4,lanes:2,points:[[9000,0,-5000],[17000,0,-5000]]};
 assert.equal(mountTheoRoadIntersects(crossing),true);assert.equal(mountTheoRoadIntersects(safe),false);
 const g=buildTrafficGraph([crossing,safe]);assert.deepEqual([...g.edges.keys()],[2]);assert.equal(g.nodes.size,2);
});
