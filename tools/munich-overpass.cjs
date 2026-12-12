// Convert Overpass JSON into OSM GeoJSON for munich-import.cjs.
// Source data: OpenStreetMap contributors, ODbL 1.0. No external dependencies.
function overpassToGeoJSON(input) {
  if(!Array.isArray(input?.elements)||input.remark)throw Error("Invalid or incomplete Overpass response");
  const nodes=new Map(),ways=new Map(),features=[],skipped={missingGeometry:0,buildingRelations:0};
  for(const e of input.elements){if(e.type==="node"&&Number.isFinite(e.lon)&&Number.isFinite(e.lat))nodes.set(e.id,[e.lon,e.lat]);if(e.type==="way")ways.set(e.id,e);}
  const coordinates=e=>{const a=e.geometry?.map(p=>p&&[p.lon,p.lat])??e.nodes?.map(id=>nodes.get(id));return Array.isArray(a)&&a.length>=2&&a.every(p=>p&&Number.isFinite(p[0])&&Number.isFinite(p[1]))?a:null;};
  const closed=a=>a.length>=4&&a[0][0]===a.at(-1)[0]&&a[0][1]===a.at(-1)[1];
  const join=(parts)=>{let remaining=parts.map(p=>p.slice()),rings=[];const eq=(a,b)=>a[0]===b[0]&&a[1]===b[1];while(remaining.length){let ring=remaining.shift();while(!closed(ring)){const idx=remaining.findIndex(p=>eq(p[0],ring.at(-1))||eq(p.at(-1),ring.at(-1)));if(idx<0)return null;let p=remaining.splice(idx,1)[0];if(!eq(p[0],ring.at(-1)))p.reverse();ring=ring.concat(p.slice(1));}rings.push(ring);}return rings;};
  const inside=(p,ring)=>{let hit=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],b=ring[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;};
  const memberWays=new Set();
  for(const e of input.elements){const t=e.tags??{};if(e.type!=="relation"||t.type!=="multipolygon"||!t.building||t.building==="no")continue;
    const groups={outer:[],inner:[]};let bad=false;
    for(const m of e.members??[]){if(m.type!=="way"||!["outer","inner",""].includes(m.role??""))continue;const a=coordinates(m)??coordinates(ways.get(m.ref)??{});if(!a){bad=true;break;}groups[m.role==="inner"?"inner":"outer"].push(a);}
    const outer=bad?null:join(groups.outer),inner=bad?null:join(groups.inner);
    if(!outer?.length||!inner){skipped.buildingRelations++;continue;}
    const polys=outer.map(r=>[r]);for(const r of inner){const owners=polys.filter(p=>inside(r[0],p[0]));if(owners.length!==1){bad=true;break;}owners[0].push(r);}if(bad){skipped.buildingRelations++;continue;}
    features.push({type:"Feature",id:`relation/${e.id}`,properties:t,geometry:{type:"MultiPolygon",coordinates:polys}});for(const m of e.members??[])if(m.type==="way")memberWays.add(m.ref);
  }
  for(const e of ways.values()){const t=e.tags??{};if(!t.highway&&(!t.building||t.building==="no"||memberWays.has(e.id)))continue;const a=coordinates(e);if(!a){skipped.missingGeometry++;continue;}
    if(t.highway)features.push({type:"Feature",id:`way/${e.id}`,properties:{...t,building:undefined},geometry:{type:"LineString",coordinates:a}});
    if(t.building&&t.building!=="no"&&!memberWays.has(e.id)){if(!closed(a)){skipped.missingGeometry++;continue;}features.push({type:"Feature",id:`way/${e.id}`,properties:{...t,highway:undefined},geometry:{type:"Polygon",coordinates:[a]}});}
  }
  return {type:"FeatureCollection",features,skipped,source:"OpenStreetMap contributors",license:"ODbL 1.0",attribution:"https://www.openstreetmap.org/copyright"};
}
module.exports={overpassToGeoJSON};
if(require.main===module){const fs=require('node:fs');const [,,input,output]=process.argv;if(!input||!output)throw Error('Usage: node tools/munich-overpass.cjs input.json output.geojson');const data=overpassToGeoJSON(JSON.parse(fs.readFileSync(input,'utf8')));fs.writeFileSync(output,JSON.stringify(data));console.log(JSON.stringify({features:data.features.length,skipped:data.skipped}));}
