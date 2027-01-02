/* Exercise source placement and actual mesh emission against every backend tile. */
const fs=require('fs'),vm=require('vm'),acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('node:assert/strict'),cp=require('node:child_process');
const raw=JSON.parse(cp.execFileSync('python',['-c',`import json,wc_new_city_tiles as w;q=w.world();print(json.dumps([q.tile(14,x,z) for x,z in sorted(q.houses)]))`],{maxBuffer:64*1024*1024}));
const filenames=['wc_local_world.js','wc_house_access.js','wc_facade_runtime.js','wc_original_assets.js','wc_landscape.js'];
const d=new Map();for(const file of filenames){const s=fs.readFileSync(file,'utf8'),ast=acorn.parse(s,{ecmaVersion:'latest'});for(const n of ast.body){if(n.type==='FunctionDeclaration')d.set(n.id.name,s.slice(n.start,n.end));if(n.type==='VariableDeclaration')for(const q of n.declarations)if(q.id.type==='Identifier')d.set(q.id.name,s.slice(n.start,n.end));}}
const names=['wcLocalTileDecode','wcPointRing','wcLocalHarborZone','wcLocalLandIndex','wcLocalLandContains','wcLocalOnLand','WC_LOCAL_SIDEWALK','wcLocalRoadMaskIndex','wcRoadDistance','wcLocalRoadClearance','wcLocalRoadSegments','wcGridCandidateMemo','wcSpatialBuildings','wcRoadLocal','wcFacadeRoadScore','wcChooseEntry','wcRectEdges','wcCourtyardEntry','WC_ARCH_FAMILIES','wcArchitecturalStyle','wcLocalMassing','wcArchShape','wcTowerShape'];
for(const k of names)assert(d.has(k),k);
const art=JSON.parse(fs.readFileSync('wc_city_posters_manifest.json')).sources;
const sandbox={Math,WC_POSTER_ART:art,wcLocalMetadata:{landmarks:{}},wcLocalNewCityActive:()=>true,bbox:r=>[Math.min(...r.map(p=>p[0])),Math.min(...r.map(p=>p[1])),Math.max(...r.map(p=>p[0])),Math.max(...r.map(p=>p[1]))],inRing:(x,z,r)=>sandbox.wcPointRing(x,z,r),Mesh:class{constructor(){this.v=[];}upload(){return {n:this.v.length/10,vertices:this.v.slice()};}}};
const ctx=vm.createContext(sandbox);vm.runInContext(names.map(k=>d.get(k)).join('\n')+'\n'+fs.readFileSync('wc_city_posters.js','utf8'),ctx);
let count=0,triangles=0,tiles=0,owned=new Set(),styles=new Set(),kinds={archive:0,graffiti:0,sticker:0},doors=0,maxTile=0,allRecords=[];
for(const data of raw){
 const t=sandbox.wcLocalTileDecode(data);t.wcRoadAt=sandbox.wcRoadLocal(sandbox.wcLocalRoadSegments(t.roads));t.wcRoadMaskAt=sandbox.wcLocalRoadMaskIndex(sandbox.wcLocalRoadSegments(t.roadMask));const near=sandbox.wcSpatialBuildings(t.buildings,f=>f.b),tangent=sandbox.wcRoadLocal(sandbox.wcLocalRoadSegments(t.roads));
 for(const f of t.buildings){if(!f.owned)continue;const clear=(x,z)=>sandbox.wcLocalOnLand(t,x,z)&&sandbox.wcLocalRoadClearance(t,x,z)>=.15&&!near(x,z,.35).some(o=>o!==f&&sandbox.wcPointRing(x,z,o.rings[0]));f.wcEntry=sandbox.wcCourtyardEntry(f,sandbox.wcRectEdges(f),clear)||sandbox.wcChooseEntry(sandbox.wcRectEdges(f),tangent(f.x,f.z),clear,f.a);if(f.wcEntry)doors++;}
 const mask=sandbox.wcLocalRoadMaskIndex(sandbox.wcLocalRoadSegments(t.roadMask),5),road=(x,z)=>Math.min(Infinity,...mask(x,z).map(seg=>sandbox.wcRoadDistance(x,z,seg)-seg.w/2)),clear=(x,z,f)=>sandbox.wcLocalOnLand(t,x,z)&&!near(x,z,.1).some(o=>o!==f&&sandbox.wcPointRing(x,z,o.rings[0]));
 let local=0;for(const f of t.buildings){if(local>=64)break;const p=sandbox.wcPosterSelect(f,road,clear);if(!p)continue;
  assert(f.owned);assert(!f.courtyard);assert(!owned.has(p.lot),'duplicate poster owner');owned.add(p.lot);kinds[p.kind]++;styles.add(p.index);count++;local++;allRecords.push(p);
  assert(p.w+.10<p.strip+1e-6);assert(p.edge>=.85&&p.edge<=8);const part=sandbox.wcLocalMassing(f)[0],floor=part.h/sandbox.wcTowerShape(part)[2];assert(p.y-p.h/2>=.42&&p.y+p.h/2<=floor-.24+1e-6);const e=sandbox.wcRectEdges(f)[p.e];assert(Math.abs(p.offset)<e.w/2);if(p.e===f.wcEntry.edge)assert(Math.hypot(p.x-f.wcEntry.x,p.z-f.wcEntry.z)>p.w/2+(f.wcEntry.width||1.38)/2+.24);
  const b=new sandbox.Mesh();sandbox.wcPosterEmit(b,p);assert.equal(b.v.length/30,p.kind==='archive'?12:2);for(let i=0;i<b.v.length;i+=10){const row=b.v.slice(i,i+10);assert(row.every(Number.isFinite));const along=(row[0]-p.x)*p.nx+(row[2]-p.z)*p.nz;assert(along<=0&&along>=-.236);if(row[9]===-60)assert(row[6]>=art[p.index].uv[0]-1e-7&&row[6]<=art[p.index].uv[2]+1e-7&&row[7]>=art[p.index].uv[1]-1e-7&&row[7]<=art[p.index].uv[3]+1e-7);}
  triangles+=b.v.length/30;
 }
 const uploaded=[];for(const _ of sandbox.wcPosterBuildSteps(t,near,uploaded)){};assert.equal(t.wcPosterCount||0,local);assert.equal(uploaded.length,local?1:0);if(local){tiles++;assert(t.wcPosterMesh.wcCityPoster);assert(t.meshes.includes(t.wcPosterMesh));maxTile=Math.max(maxTile,local);}
}
assert(count>300,`not enough visible urban boards ${count}`);assert(tiles>=20);assert(styles.size===16);console.log(JSON.stringify({count,tiles,triangles,maxTile,doors,kinds,styles:styles.size},null,2));
