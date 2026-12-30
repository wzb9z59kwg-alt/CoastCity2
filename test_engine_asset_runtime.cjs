"use strict";
const assert=require("node:assert/strict");
const {parseGLB,readAccessor,decodeGeometry}=require("./engine_asset_runtime.js");
function testAssets(assert){
  let n=0;const check=(v,m)=>{assert(v,m);n++;},throws=(fn,m)=>{let hit=false;try{fn()}catch{hit=true}check(hit,m);};
  function fixture(change=()=>{},mutate=()=>{}){
    const data=new ArrayBuffer(48),d=new DataView(data);
    [0,0,0,1,0,0,0,1,0].forEach((v,i)=>d.setFloat32(i*4,v,true));
    [0,1,2].forEach((v,i)=>d.setUint16(36+i*2,v,true));
    new Uint8Array(data,42,6).set([255,0,0,255,255,0]);
    const doc={asset:{version:"2.0"},buffers:[{byteLength:48}],bufferViews:[{buffer:0,byteLength:36},{buffer:0,byteOffset:36,byteLength:6}],accessors:[{bufferView:0,componentType:5126,type:"VEC3",count:3},{bufferView:1,componentType:5123,type:"SCALAR",count:3}],meshes:[{primitives:[{attributes:{POSITION:0},indices:1}]}],nodes:[{mesh:0}],scenes:[{nodes:[0]}],scene:0};
    change(doc);mutate(d);
    const raw=Uint8Array.from(JSON.stringify(doc),c=>c.charCodeAt(0)),size=Math.ceil(raw.length/4)*4,b=new ArrayBuffer(28+size+data.byteLength),out=new DataView(b),bytes=new Uint8Array(b);
    out.setUint32(0,0x46546c67,true);out.setUint32(4,2,true);out.setUint32(8,b.byteLength,true);out.setUint32(12,size,true);out.setUint32(16,0x4e4f534a,true);bytes.fill(32,20,20+size);bytes.set(raw,20);
    out.setUint32(20+size,data.byteLength,true);out.setUint32(24+size,0x004e4942,true);bytes.set(new Uint8Array(data),28+size);return b;
  }
  const b=fixture(),g=decodeGeometry(b);check(g.vertices===3&&g.geometry[0].positions.length===9,"valid indexed triangle");check(g.geometry[0].normals.join()==="0,0,1,0,0,1,0,0,1","generated normals");check(g.geometry[0].colors.every(v=>v===1),"default color");
  check(decodeGeometry(fixture(d=>{d.materials=[{pbrMetallicRoughness:{baseColorFactor:[.5,.4,.3,1]}}];d.meshes[0].primitives[0].material=0;})).geometry[0].colors[0]===.5,"material color");
  check(decodeGeometry(fixture(d=>delete d.meshes[0].primitives[0].indices)).vertices===3,"nonindexed");
  throws(()=>decodeGeometry(fixture(d=>d.nodes[0].children=[0])),"node cycle");
  throws(()=>decodeGeometry(fixture(d=>d.scenes[0].nodes=[0,0])),"duplicate root");
  throws(()=>decodeGeometry(fixture(d=>d.nodes[0].mesh=9)),"bad mesh");
  throws(()=>decodeGeometry(fixture(d=>d.nodes[0].matrix=[1,2])),"bad transform");
  throws(()=>decodeGeometry(fixture(d=>d.accessors[0].count=99999999)),"allocation budget");
  throws(()=>decodeGeometry(fixture(d=>d.bufferViews[0].byteLength=4)),"view bounds");
  throws(()=>decodeGeometry(fixture(d=>d.accessors[0].byteOffset=2)),"misaligned");
  throws(()=>decodeGeometry(fixture(d=>d.accessors[1].componentType=5126)),"float indices");
  throws(()=>decodeGeometry(fixture(()=>{},d=>d.setUint16(36,9,true))),"index outside");
  throws(()=>decodeGeometry(fixture(()=>{},d=>d.setFloat32(0,NaN,true))),"NaN vertex");
  throws(()=>decodeGeometry(fixture(d=>d.buffers[0].uri="remote.bin")),"external buffer");
  throws(()=>decodeGeometry(fixture(d=>d.asset.version="1.0")),"wrong version");
  throws(()=>decodeGeometry(fixture(d=>d.meshes[0].primitives[0].mode=1)),"nontriangle");
  throws(()=>decodeGeometry(b,{maxVertices:2}),"vertex cap");
  const bad=b.slice(0);new DataView(bad).setUint32(8,10,true);throws(()=>parseGLB(bad),"bad total size");
  throws(()=>parseGLB(b,{maxBytes:32}),"byte cap");
  const wrong=b.slice(0);new DataView(wrong).setUint32(16,0x004e4942,true);throws(()=>parseGLB(wrong),"wrong first chunk");
  return n;
}
console.log(testAssets((v,m)=>assert.ok(v,m))+" GLB checks passed");
