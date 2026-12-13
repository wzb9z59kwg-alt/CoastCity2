/* CAVENTRA CITY IV — offline OSM world compiler.
 * Data attribution: © OpenStreetMap contributors, ODbL.
 * https://www.openstreetmap.org/copyright
 * No remote requests, no tiles, no real-height claim. */
(function(root){
"use strict";
const ORIGIN={lat:33.929,lon:-118.281}, CELL=256;
const ATTRIBUTION="© OpenStreetMap contributors (ODbL)";
function metres(lat,lon,origin=ORIGIN){
 const r=Math.PI/180,lat0=origin.lat*r;
 const a=6378137,e2=0.00669437999014,s=Math.sin(lat0),d=Math.sqrt(1-e2*s*s);
 return {x:(lon-origin.lon)*r*a/d*Math.cos(lat0),z:(lat-origin.lat)*r*a*(1-e2)/(d*d*d)};
}
function positive(v){if(typeof v!=="string"&&typeof v!=="number")return null;
 const s=String(v).trim(),m=s.match(/^(\d+(?:\.\d+)?)\s*(m|ft|')?$/i);
 if(!m)return null;const n=Number(m[1])*(m[2]&&m[2]!=="m"?0.3048:1);
 return n>0&&Number.isFinite(n)?n:null;}
function buildingHeight(t){const h=positive(t.height),l=positive(t["building:levels"]);
 return h!==null?{value:h,source:"osm-height"}:l!==null?{value:l*3,source:"estimated-levels"}:{value:6,source:"estimated-default"};}
function roadLayer(t){const n=Number(t.layer);return t.layer!==undefined&&Number.isInteger(n)&&Math.abs(n)<=8?n:t.bridge&&t.bridge!=="no"?1:t.tunnel&&t.tunnel!=="no"?-1:0;}
function roadWidth(t){const width=positive(t.width),lanes=positive(t.lanes);
 const count=lanes&&Number.isInteger(lanes)&&lanes<=16?lanes:(t.highway==="motorway"?3:t.highway?.endsWith("_link")?1:2);
 return {width:width||count*3.5,lanes:count,source:width?"osm-width":lanes?"estimated-lanes":"estimated-default"};}
function roadMesh(a,b,width){const dx=b.x-a.x,dz=b.z-a.z,L=Math.hypot(dx,dz);if(L<.01)return null;
 const ux=-dz/L*width/2,uz=dx/L*width/2;
 const v=[[a.x+ux,a.y,a.z+uz],[a.x-ux,a.y,a.z-uz],[b.x-ux,b.y,b.z-uz],[b.x+ux,b.y,b.z+uz]];
 return {vertices:v,triangles:[[0,1,2],[0,2,3]],length:Math.hypot(L,b.y-a.y)};}
function supportedRoad(t){return /^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service)(_link)?$/.test(t.highway||"");}
function roadDecor(a,b,width,lanes,elevated){
 const dx=b.x-a.x,dz=b.z-a.z,L=Math.hypot(dx,dz),nx=-dz/L,nz=dx/L;
 const at=(u,off,y=0)=>[a.x+dx*u+nx*off,a.y+(b.y-a.y)*u+y,a.z+dz*u+nz*off];
 const markings=[];
 for(let i=1;i<lanes;i++){const off=-width/2+width*i/lanes;markings.push([at(0,off,.015),at(1,off,.015)]);}
 const rails=elevated?[-1,1].map(s=>[at(0,s*width/2,.75),at(1,s*width/2,.75)]):[];
 return {markings,rails};
}
// Query the same road strip used by rendering/collision; never snap to a different deck.
function surfaceAt(road,x,z,referenceY,maxStep=1.5){
 const a=road.start,b=road.end,dx=b.x-a.x,dz=b.z-a.z,L2=dx*dx+dz*dz;
 if(!Number.isFinite(referenceY)||L2<.0001)return null;
 const u=((x-a.x)*dx+(z-a.z)*dz)/L2;
 if(u<0||u>1)return null;
 const side=((x-a.x)*(-dz)+(z-a.z)*dx)/Math.sqrt(L2);
 if(Math.abs(side)>road.width/2)return null;
 const y=a.y+(b.y-a.y)*u;
 return Math.abs(y-referenceY)<=maxStep?{y,u,side,road:road.id}:null;
}
function compile(raw,origin=ORIGIN){
 if(!raw||!Array.isArray(raw.elements))throw Error("OSM JSON with elements required");
 if(raw.elements.length>250000)throw Error("Import exceeds local reference-area budget");
 const nodes=new Map(),ways=[],buildings=[],roads=[],graph={},chunks={},warnings={missingNodes:0,unsupportedRelations:0,estimatedBuildingHeights:0,estimatedRoadElevations:0,ambiguousRampEnds:0,steepRamps:0,connectedRamps:0};
 for(const n of raw.elements){
 if(n.type==="node"&&Number.isFinite(n.lat)&&Number.isFinite(n.lon))nodes.set(n.id,metres(n.lat,n.lon,origin));
 else if(n.type==="way"&&Array.isArray(n.nodes))ways.push(n);
 else if(n.type==="relation"&&n.tags?.building)warnings.unsupportedRelations++;
 }
 // Only real shared OSM node IDs can connect road levels. Coordinate crossings cannot.
 const levels=new Map();
 for(const w of ways){const t=w.tags||{};if(!supportedRoad(t)||t.highway.endsWith("_link")||w.nodes.some(id=>!nodes.has(id)))continue;
 for(const id of w.nodes){if(!levels.has(id))levels.set(id,new Set());levels.get(id).add(roadLayer(t));}}
 function rampEnd(id,layer){
 const candidates=levels.get(id);if(!candidates||!candidates.size)return layer;
 if(candidates.size===1)return [...candidates][0];
 warnings.ambiguousRampEnds++;return layer;
 }
 function index(kind,id,pts){const xs=pts.map(p=>p.x),zs=pts.map(p=>p.z);
 const x0=Math.floor(Math.min(...xs)/CELL),x1=Math.floor(Math.max(...xs)/CELL),z0=Math.floor(Math.min(...zs)/CELL),z1=Math.floor(Math.max(...zs)/CELL);
 if((x1-x0+1)*(z1-z0+1)>256)throw Error("Feature spans excessive chunks");
 for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++){const key=x+","+z;const c=chunks[key]||(chunks[key]={roads:[],buildings:[]});c[kind].push(id);}}
 function addEdge(a,b,id){(graph[a]||(graph[a]=[])).push({to:b,road:id});if(!graph[b])graph[b]=[];}
 for(const w of ways){const t=w.tags||{},pts=w.nodes.map(id=>nodes.get(id));
 if(pts.length<2||pts.some(p=>!p)){warnings.missingNodes++;continue;}
 if(t.building&&t.building!=="no"&&w.nodes[0]===w.nodes[w.nodes.length-1]&&pts.length>=4){
 const id="b"+w.id, h=buildingHeight(t),footprint=pts.slice(0,-1);
 if(h.source!=="osm-height")warnings.estimatedBuildingHeights++;
 buildings.push({id,footprint,height:h.value,heightSource:h.source});index("buildings",id,footprint);
 }
 if(!supportedRoad(t))continue;
 const layer=roadLayer(t),width=roadWidth(t),link=t.highway.endsWith("_link");
 const fromLayer=link?rampEnd(w.nodes[0],layer):layer,toLayer=link?rampEnd(w.nodes[w.nodes.length-1],layer):layer;
 const dist=[0];for(let i=1;i<pts.length;i++)dist.push(dist[i-1]+Math.hypot(pts[i].x-pts[i-1].x,pts[i].z-pts[i-1].z));
 const total=dist[dist.length-1];if(total<.01)continue;
 const transition=link&&fromLayer!==toLayer,grade=(toLayer-fromLayer)*5.5/total;
 if(transition&&Math.abs(grade)>.12){warnings.steepRamps++;continue;}
 if(transition)warnings.connectedRamps++;
 const height=i=>(fromLayer+(toLayer-fromLayer)*dist[i]/total)*5.5;
 const key=i=>w.nodes[i]+":"+(i===0?fromLayer:i===pts.length-1?toLayer:transition?"ramp-"+w.id:layer);
 const reverse=t.oneway==="-1",one=reverse||t.oneway==="yes"||t.oneway==="1"||(t.highway==="motorway"&&t.oneway!=="no");
 for(let i=1;i<pts.length;i++){
 const a={...pts[i-1],y:height(i-1)},b={...pts[i],y:height(i)},mesh=roadMesh(a,b,width.width);if(!mesh)continue;
 const id="r"+w.id+":"+i,from=key(i-1),to=key(i);
 roads.push({id,from,to,layer,transition,grade,start:a,end:b,elevationSource:transition?"estimated-ramp":"estimated-layer",width:width.width,widthSource:width.source,lanes:width.lanes,mesh,collider:mesh,decor:roadDecor(a,b,width.width,width.lanes,Math.min(a.y,b.y)>1)});
 warnings.estimatedRoadElevations++;
 if(!reverse)addEdge(from,to,id);if(!one||reverse)addEdge(to,from,id);
 index("roads",id,mesh.vertices.map(v=>({x:v[0],z:v[2]})));
 }}
 return {world:"los-angeles",origin,units:"metres",chunkSize:CELL,attribution:ATTRIBUTION,license:"https://www.openstreetmap.org/copyright",buildings,roads,graph,chunks,warnings};
}
function activeChunks(world,x,z,radius=1){const cx=Math.floor(x/world.chunkSize),cz=Math.floor(z/world.chunkSize),r=Math.max(0,Math.min(3,Math.floor(radius))),roads=new Set(),buildings=new Set();
 for(let i=cx-r;i<=cx+r;i++)for(let j=cz-r;j<=cz+r;j++){const c=world.chunks[i+","+j];if(c){c.roads.forEach(v=>roads.add(v));c.buildings.forEach(v=>buildings.add(v));}}
 return {roads:[...roads],buildings:[...buildings]};}
const api={compile,metres,buildingHeight,roadMesh,activeChunks,surfaceAt,ORIGIN,ATTRIBUTION};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.CCIVLA=api;
})(typeof globalThis!=="undefined"?globalThis:this);
