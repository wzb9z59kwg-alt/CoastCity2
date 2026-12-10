// Offline OSM GeoJSON import for a future Coast City map. Not a game runtime.
// Source data: OpenStreetMap contributors, ODbL 1.0. No Google data.
function convertMunich(data) {
  if(data?.type!=="FeatureCollection"||!Array.isArray(data.features))throw Error("Expected OSM GeoJSON FeatureCollection");
  const origin=[11.57549,48.13743], bounds=[11.34,48.04,11.75,48.26], rad=Math.PI/180, R=6378137;
  const valid=p=>Array.isArray(p)&&Number.isFinite(p[0])&&Number.isFinite(p[1])&&p[0]>=-180&&p[0]<=180&&p[1]>=-90&&p[1]<=90;
  const project=p=>[+(R*(p[0]-origin[0])*rad*Math.cos(origin[1]*rad)).toFixed(2),+(-R*(p[1]-origin[1])*rad).toFixed(2)];
  const intersects=points=>{if(!points.length||!points.every(valid))return false;let west=180,east=-180,south=90,north=-90;for(const [lon,lat] of points){west=Math.min(west,lon);east=Math.max(east,lon);south=Math.min(south,lat);north=Math.max(north,lat)}return west<=bounds[2]&&east>=bounds[0]&&south<=bounds[3]&&north>=bounds[1]};
  const num=s=>{if(typeof s==="number")return Number.isFinite(s)&&s>0?s:null;if(typeof s!=="string"||!/^\d+(?:[.,]\d+)?\s*(?:m)?$/.test(s.trim()))return null;const n=parseFloat(s.replace(",","."));return n>0?n:null};
  const roads=[],buildings=[];
  for(const f of data.features){const g=f?.geometry, p=f?.properties||{},t={...p,...(p.tags||{})};if(!g)continue;
    if(t.highway&&["LineString","MultiLineString"].includes(g.type)){
      const lines=g.type==="LineString"?[g.coordinates]:g.coordinates;
      for(const line of lines){if(line.length<2||!intersects(line))continue;roads.push({id:f.id??p["@id"]??null,name:t.name??null,highway:t.highway,lanes:num(t.lanes),widthM:num(t.width),bridge:t.bridge??null,tunnel:t.tunnel??null,layer:t.layer??null,oneway:t.oneway??null,points:line.map(project)})}
    }
    if(t.building&&t.building!=="no"&&["Polygon","MultiPolygon"].includes(g.type)){
      const polygons=g.type==="Polygon"?[g.coordinates]:g.coordinates;
      for(const rings of polygons){if(!rings.length||rings[0].length<4||!intersects(rings[0])||!rings.every(r=>r.length>=4&&r.every(valid)&&r[0][0]===r[r.length-1][0]&&r[0][1]===r[r.length-1][1]))continue;const height=num(t.height),levels=num(t["building:levels"]);buildings.push({id:f.id??p["@id"]??null,type:t.building,heightM:height??(levels?levels*3:9),heightSource:height?"osm_height":levels?"estimated_from_levels":"estimated_default",rings:rings.map(r=>r.map(project))})}
    }
  }
  return {format:"coast-city-munich-geometry-v1",originLonLat:origin,boundsLonLat:bounds,axes:"x east, z south, meters",source:"OpenStreetMap contributors",license:"ODbL 1.0",attribution:"https://www.openstreetmap.org/copyright",roads,buildings};
}

module.exports={convertMunich};
if(require.main===module){const fs=require("node:fs");const [, ,input,output]=process.argv;if(!input||!output)throw Error("Usage: node tools/munich-import.cjs input.geojson output.json");const world=convertMunich(JSON.parse(fs.readFileSync(input,"utf8")));fs.writeFileSync(output,JSON.stringify(world));console.log(`${world.roads.length} roads, ${world.buildings.length} buildings`);}
