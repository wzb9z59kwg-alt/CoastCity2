// Real rights-cleared artwork on physically attached small street notice boards.
// A single texture and one batched mesh per resident tile, no collision volume.
function wcPosterHash(id,salt){let h=Math.imul(id+1,0x9e3779b1)^Math.imul(salt+1,0x85ebca6b);h=Math.imul(h^(h>>>16),0x7feb352d);h=Math.imul(h^(h>>>15),0x846ca68b);return ((h^(h>>>16))>>>0)/4294967296;}
function wcPosterSelect(f,road,clear){
 if(!f.owned||f.courtyard||!f.wcEntry||f.w<3.6||f.d<3.6)return null;
 const id=f.lotId??f.id,arch=wcArchitecturalStyle(f),part=wcLocalMassing(f)[0],[cols,rows,floors]=wcTowerShape(part),floor=part.h/floors;
 if(!Number.isFinite(id)||wcPosterHash(id,0)>.40)return null;
 const entry=((Math.round((f.wcEntry.a-f.a)/(Math.PI/2))%4)+4)%4;
 const kindHash=wcPosterHash(id,1),industrial=f.zone==='industrial'||f.assetProfile==='warehouse'||f.assetProfile==='workshop';
 // More artwork in active commercial streets; sprayed tags stay occasional.
 const kind=kindHash<(industrial?.55:.75)?'archive':kindHash<(industrial?.91:.86)?'graffiti':'sticker';
 const index=kind==='archive'?Math.floor(wcPosterHash(id,2)*8):kind==='graffiti'?8+Math.floor(wcPosterHash(id,2)*4):12+Math.floor(wcPosterHash(id,2)*4),a=WC_POSTER_ART[index];
 const choices=[];
 for(const e of wcRectEdges(f)){
  // Only joints between source masonry bays; doorway bay excluded below.
  const nb=e.edge%2?rows:cols;if(nb<2)continue;
  const bay=e.w/nb,nx=Math.sin(e.a),nz=Math.cos(e.a),ux=Math.cos(e.a),uz=-Math.sin(e.a);
  // Adjacent window modules leave a real masonry pilaster between openings.
  // Conservative factory largest aperture |x|<=1.125; urban <=.950.
  const strip=2*(1.5-(arch.source==='factory'?1.125:.950))*bay/3;
  const maxWidth=Math.min(strip-.12,kind==='archive'?.66:kind==='graffiti'?.60:.25);
  if(maxWidth<(kind==='archive'?.30:kind==='graffiti'?.23:.14))continue;
  const w=maxWidth*(.85+.15*wcPosterHash(id,3)),h=w*a.height/a.width;
  // Safe eye level, below source facade lintels and above the base/plinth.
  const y=kind==='sticker'?1.31+wcPosterHash(id,4)*.36:1.55+(.5-wcPosterHash(id,4))*.20;
  if(y-h*.5<.42||y+h*.5>floor-.24)continue;
  for(let j=1;j<nb;j++){
   const off=-e.w/2+j*bay,x=e.x+ux*off,z=e.z+uz*off;
   // On the entrance side, exclude both joints bordering the doorway bay.
   const doorOff=(f.wcEntry.x-e.x)*ux+(f.wcEntry.z-e.z)*uz,entryBay=Math.max(0,Math.min(nb-1,Math.floor(doorOff/bay+nb/2)));
   if(e.edge===entry&&(j===entryBay||j===entryBay+1||Math.abs(off-doorOff)<(f.wcEntry.width||1.38)*.5+w*.5+.25))continue;
   const edge=road(x,z),front=road(x+nx*.65,z+nz*.65);
   // Front wall must actually face a nearby street. Clear full board width
   // and outside observation strip against other buildings and water.
   if(!(edge>=.85&&edge<=8&&front>=.15&&front<edge-.12))continue;
   if(![-w*.5-.045,0,w*.5+.045].every(k=>[.05,.48,.85].every(q=>clear(x+ux*k+nx*q,z+uz*k+nz*q,f))))continue;
   choices.push({x,z,e:e.edge,a:e.a,j,offset:off,strip,w,h,y,index,kind,nx,nz,ux,uz,edge,score:front+wcPosterHash(id,e.edge*23+j)*2,lot:id});
  }
 }
 choices.sort((a,b)=>a.score-b.score||a.e-b.e||a.j-b.j);return choices[0]||null;
}
function wcPosterEmit(b,p){
 const {nx,nz,ux,uz}=p,art=WC_POSTER_ART[p.index];
 // Board front lies slightly ahead of the .1m flat wall, back intersects
 // true -.18m masonry. Signs are thin framed plaques, not floating planes.
 // Stickers/paint stay at -.165m on recessed close source masonry. They are
 // intentionally occluded by distant flat LOD rather than floating off it.
 const pt=(x,y,d)=>[p.x+ux*x+nx*d,p.y+y,p.z+uz*x+nz*d],N=[nx,0,nz];
 const push=(q,n,c,tag)=>b.v.push(...q,...n,...c,tag);
 function quad(points,n,colors,tag){for(const i of [0,1,2,0,2,3])push(points[i],n,colors[i],tag);}
 const rect=(w,h,d)=>[pt(-w/2,-h/2,d),pt(w/2,-h/2,d),pt(w/2,h/2,d),pt(-w/2,h/2,d)];
 const l=p.w*.5,r=p.h*.5,archive=p.kind==='archive';
 if(archive){
  const w=p.w+.05,h=p.h+.05,front=rect(w,h,-.073),back=rect(w,h,-.235),c=[.24,.23,.21],cols=[c,c,c,c];
  // A small weathered wood/metal backing can project naturally from masonry.
  quad(front,N,cols,33.5);
  for(const [i,j,n] of [[0,1,[0,-1,0]],[1,2,[ux,0,uz]],[2,3,[0,1,0]],[3,0,[-ux,0,-uz]]])quad([front[i],back[i],back[j],front[j]],n,cols,33.5);
 }
 const d=archive?-.065:-.162,[u0,v0,u1,v1]=art.uv;
 quad(rect(l*2,r*2,d),N,[[u0,v1,0],[u1,v1,0],[u1,v0,0],[u0,v0,0]],-60.);
}
function* wcPosterBuildSteps(t,near,uploaded){
 if(!wcLocalNewCityActive()||t.z!==14)return;
 const mask=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask),5),b=new Mesh(),rows=[];
 const road=(x,z)=>{let d=Infinity;for(const seg of mask(x,z))d=Math.min(d,wcRoadDistance(x,z,seg)-seg.w/2);return d;};
 const clear=(x,z,f)=>wcLocalOnLand(t,x,z)&&!near(x,z,.1).some(o=>o!==f&&wcPointRing(x,z,o.rings[0]));
 // Ranked source owner order and deterministic cap. Two triangles per decal;
 // board backs add ten. At most 64 items (768 tris) per resident 512m tile.
 for(const f of t.buildings){yield;if(rows.length>=64)break;const p=wcPosterSelect(f,road,clear);if(p){rows.push(p);wcPosterEmit(b,p);}}
 if(!b.v.length)return;
 yield;const m=b.upload();m.wcCityPoster=true;t.wcPosterMesh=m;t.wcPosterCount=rows.length;
 uploaded.push(m);t.meshes.push(m);
}
const wcPosterShared={state:'idle',texture:null};
function wcPosterAtlas(){
 const s=wcPosterShared;if(s.texture)return s;if(s.state!=='idle')return null;
 s.state='loading';const image=new Image();image.onerror=()=>{s.state='missing';};image.onload=()=>{
  let tex=null;const unit=gl.getParameter(gl.ACTIVE_TEXTURE),flip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL),premul=gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL);
  try{if(image.width!==1024||image.height!==1024||gl.getParameter(gl.MAX_TEXTURE_SIZE)<1024)throw Error('poster atlas bounds');tex=gl.createTexture();if(!tex)throw Error('poster atlas allocation');gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,tex);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.generateMipmap(gl.TEXTURE_2D);
   if(gl.getError()!==gl.NO_ERROR)throw Error('poster atlas upload');s.texture=tex;s.state='ready';
  }catch(e){if(tex)gl.deleteTexture(tex);s.state='missing';console.warn('Street poster atlas',e.message);}
  finally{gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,flip);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,premul);gl.activeTexture(unit);}
 };image.src=WC_POSTER_URL;return null;
}
function wcPosterDrawTile(t,eye,shadow){
 if(shadow||!t.wcPosterMesh||!wcLocalNewCityActive())return;
 const b=t.bounds,dist=Math.hypot(Math.max(0,b[0]-eye[0],eye[0]-b[2]),Math.max(0,b[1]-eye[2],eye[2]-b[3]));if(dist>85)return;
 const atlas=wcPosterAtlas();if(!atlas?.texture)return;
 // Reuse existing source UV draw binding (unit 6) just like original cars.
 // Cars and figures already rebind their own texture when drawn.
 const m=t.wcPosterMesh;m.wcSourceTexture=atlas;draw(m);
}
