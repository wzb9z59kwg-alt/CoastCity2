// Offline spatial index and road graph. Not yet connected to the game renderer.
function buildMunichChunks(world,size=256){
 if(world?.format!=="coast-city-munich-geometry-v1"||!Array.isArray(world.roads)||!Array.isArray(world.buildings)||!Number.isFinite(size)||size<64||size>1024)throw Error("Invalid world or chunk size");
 const chunks=Object.create(null),nodes=[],edges=[],nodeIds=new Map(),seen=new Set();
 const cell=(x,z)=>{const k=`${x},${z}`;return chunks[k]??=( {roads:[],buildings:[]} );};
 const cover=(points,kind,id,pad=0)=>{let x=Infinity,z=Infinity,X=-Infinity,Z=-Infinity;for(const p of points){if(!Array.isArray(p)||!Number.isFinite(p[0])||!Number.isFinite(p[1])||Math.abs(p[0])>100000||Math.abs(p[1])>100000)throw Error("Invalid projected point");x=Math.min(x,p[0]);X=Math.max(X,p[0]);z=Math.min(z,p[1]);Z=Math.max(Z,p[1]);}if(!points.length)throw Error("Empty geometry");for(let i=Math.floor((x-pad)/size);i<=Math.floor((X+pad)/size);i++)for(let j=Math.floor((z-pad)/size);j<=Math.floor((Z+pad)/size);j++)cell(i,j)[kind].push(id);};
 const node=(p,layer)=>{const key=`${p[0]},${p[1]},${layer}`;if(!nodeIds.has(key)){nodeIds.set(key,nodes.length);nodes.push({x:p[0],z:p[1],layer});}return nodeIds.get(key);};
 for(const r of world.roads){if(!r.points||r.points.length<2)continue;const layer=String(r.layer??(r.bridge&&r.bridge!=="no"?1:r.tunnel&&r.tunnel!=="no"?-1:0));const width=Math.max(1,Math.min(40,r.widthM||((r.lanes||2)*3.2)));for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i];if(a[0]===b[0]&&a[1]===b[1])continue;const id=edges.length;cover([a,b],"roads",id,width/2);const u=node(a,layer),v=node(b,layer);edges.push({u,v,width,highway:r.highway,name:r.name,oneway:r.oneway,layer,sourceId:r.id});}}
 for(let i=0;i<world.buildings.length;i++){const b=world.buildings[i];if(!b.rings?.length)throw Error("Missing footprint");cover(b.rings[0],"buildings",i);}
 return {format:"coast-city-munich-chunks-v1",size,source:world.source,license:world.license,attribution:world.attribution,originLonLat:world.originLonLat,nodes,edges,buildings:world.buildings,chunks};
}
module.exports={buildMunichChunks};
if(require.main===module){const fs=require('node:fs');const [,,input,output]=process.argv;if(!input||!output)throw Error('Usage: node tools/munich-chunks.cjs input.json output.json');fs.writeFileSync(output,JSON.stringify(buildMunichChunks(JSON.parse(fs.readFileSync(input,'utf8')))));}
