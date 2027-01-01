// Real authored New City/Classic tile terrain queries; old/new land and
// height outputs compared bit-exactly, including harbor override and edge ties.
// Counts inRing calls, height source reads, and one-time index scope; no FPS.
const fs=require('node:fs'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict');
const patch=[["function wcLocalOnLand(t,x,z){const h=wcLocalHarborZone(x,z);return !!t&&(h==='water'?false:h==='land'?true:t.land.some(r=>inRing(x,z,r)));}","// Streamed land rings are immutable until the tile is rebuilt. Index their\n// padded bounds once by original land-array identity, and release with the\n// tile. Keep the original inRing test and source harbor override authoritative.\nconst wcLocalLandIndex=new WeakMap(),WC_LOCAL_LAND_CELL=64;\nfunction wcLocalLandContains(land,x,z){\n if(land.length<=2||!Number.isFinite(x)||!Number.isFinite(z))return land.some(r=>inRing(x,z,r));\n let index=wcLocalLandIndex.get(land);\n if(!index||index.length!==land.length){\n  const boxes=[];let cells=new Map(),slots=0,valid=true;\n  for(const ring of land){\n   let X=Infinity,Z=Infinity,U=-Infinity,V=-Infinity;\n   // Nonfinite or outlier geometry uses the original exact scan; the source\n   // map coordinates are finite and below this conservative bound.\n   for(const p of ring){if(!Number.isFinite(p[0])||!Number.isFinite(p[1])||Math.abs(p[0])>1e6||Math.abs(p[1])>1e6){valid=false;break;}X=Math.min(X,p[0]);Z=Math.min(Z,p[1]);U=Math.max(U,p[0]);V=Math.max(V,p[1]);}\n   if(!valid)break;if(!ring.length)continue;\n   // One micrometre slack retains ray-edge comparisons even immediately\n   // outside exact extrema (floating-point interpolation at map scale).\n   const box={ring,X:X-1e-6,Z:Z-1e-6,U:U+1e-6,V:V+1e-6};boxes.push(box);\n   if(cells){\n    const a=Math.floor(box.X/WC_LOCAL_LAND_CELL),b=Math.floor(box.Z/WC_LOCAL_LAND_CELL),c=Math.floor(box.U/WC_LOCAL_LAND_CELL),d=Math.floor(box.V/WC_LOCAL_LAND_CELL);\n    slots+=(c-a+1)*(d-b+1);\n    // Huge overview/custom bounds retain a bounded AABB list, not a grid.\n    if(slots>8192){cells=null;continue;}\n    for(let i=a;i<=c;i++)for(let j=b;j<=d;j++){const k=i+','+j;if(!cells.has(k))cells.set(k,[]);cells.get(k).push(box);}\n   }\n  }\n  index={length:land.length,boxes,cells,valid};wcLocalLandIndex.set(land,index);\n }\n if(!index.valid)return land.some(r=>inRing(x,z,r));\n const rows=index.cells?(index.cells.get(Math.floor(x/WC_LOCAL_LAND_CELL)+','+Math.floor(z/WC_LOCAL_LAND_CELL))||[]):index.boxes;\n return rows.some(b=>x>=b.X&&x<=b.U&&z>=b.Z&&z<=b.V&&inRing(x,z,b.ring));\n}\nfunction wcLocalOnLand(t,x,z){const h=wcLocalHarborZone(x,z);return !!t&&(h==='water'?false:h==='land'?true:wcLocalLandContains(t.land,x,z));}"],["function wcLocalHeight(t,x,z){\n if(!t?.wcRoadMaskAt&&!t?.wcRoadAt)return 0;let asphalt=null,pavement=null;\n for(const r of (t.wcRoadMaskAt||t.wcRoadAt)(x,z)){const L=r.l;if(L<.01)continue;const q=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/L)),D0=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz),edge=D0-r.w/2,y=r.src.heights[0]*(1-q)+r.src.heights[1]*q;\n  if(edge<=.01&&(!asphalt||edge<asphalt.edge))asphalt={edge,y};else if(edge<=WC_LOCAL_SIDEWALK&&!r.src.bridge&&!r.src.airport&&(!pavement||edge<pavement.edge))pavement={edge,y:y+WC_LOCAL_CURB};\n }\n return asphalt?.y??pavement?.y??t.wcFrontageHeightAt?.(x,z)??0;\n}","function wcLocalHeight(t,x,z){\n if(!t?.wcRoadMaskAt&&!t?.wcRoadAt)return 0;\n // Same ordered candidate scan and strict edge tie rules; only interpolate\n // the elevation when a road wins its asphalt/pavement slot. No per-hit objects.\n let asphaltEdge=Infinity,pavementEdge=Infinity,asphaltY,pavementY;\n for(const r of (t.wcRoadMaskAt||t.wcRoadAt)(x,z)){const L=r.l;if(L<.01)continue;const q=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/L)),D0=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz),edge=D0-r.w/2;\n  if(edge<=.01&&edge<asphaltEdge){asphaltEdge=edge;asphaltY=r.src.heights[0]*(1-q)+r.src.heights[1]*q;}\n  else if(edge<=WC_LOCAL_SIDEWALK&&!r.src.bridge&&!r.src.airport&&edge<pavementEdge){pavementEdge=edge;pavementY=r.src.heights[0]*(1-q)+r.src.heights[1]*q+WC_LOCAL_CURB;}\n }\n return asphaltY??pavementY??t.wcFrontageHeightAt?.(x,z)??0;\n}"]];
const raw=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):cp.execFileSync('python',['-B','-c',"import contextlib,io,re,sys;exec('with contextlib.redirect_stdout(io.StringIO()):\\n import server');m=[s for s in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',server.HTML,re.S) if b'class Mesh{' in s];sys.stdout.buffer.write(m[0] if m else server._IV_MAIN_MODULE)"],{maxBuffer:24*1024*1024}).toString();
let prev=raw;for(const [a,b] of patch){assert.equal(prev.split(b).length,2,b.slice(0,100));prev=prev.replace(b,a);}
const map=JSON.parse(cp.execFileSync('python',['-B','-c',`import json,math
from wc_new_city_tiles import world
from wc_world_data import world as classic
w=world();m=w.meta()
coords=set(w.houses)|set(w.roads[14])|set(w.land[14])|set(tuple(p) for p in m['airportTiles'])|set(tuple(p) for p in m['landmarks']['harbor']['tiles'])
# Include every original NewCity detail tile containing authored terrain,
# lots, approach roads or source facility data, plus a few classic tiles.
old=classic();s=old.spawn;tx,ty=math.floor(s[0]/512),math.floor(s[1]/512)
samples=[old.tile(14,x,z) for x,z in [(tx,ty),(tx+1,ty),(tx,ty+1),(tx-1,ty),(tx,ty-1)]]
print(json.dumps({'newMeta':m,'newTiles':[w.tile(14,x,z) for x,z in sorted(coords)],'classicMeta':{'airport':old.airport,'landmarks':old.landmarks},'classicTiles':samples}))
`],{maxBuffer:48*1024*1024}));
function pick(src,name){
 const a=src.indexOf('function '+name+'(');assert(a>=0,'missing '+name);
 let p=src.indexOf('{',a),depth=1;for(p++;p<src.length&&depth;p++){if(src[p]==='{')depth++;else if(src[p]==='}')depth--;}
 assert.equal(depth,0,name);return src.slice(a,p);
}
function harness(s,isNext,meta){
 const counts={rings:0,heightReads:0,hypot:0,frontage:0};
 const M=Object.create(Math);M.hypot=(...a)=>{counts.hypot++;return Math.hypot(...a);};
 const ctx=vm.createContext({Math:M,wcLocalMetadata:meta,hitRing(){counts.rings++;},readHeight(){counts.heightReads++;},frontage(){counts.frontage++;return .075;}});
 const names=['inRing','bbox','wcLocalTileDecode','wcLocalHarborZone','wcLocalOnLand','wcLocalRoadSegments','wcLocalRoadMaskIndex','wcLocalHeight'];
 const helper=isNext?s.slice(s.indexOf('const wcLocalLandIndex='),s.indexOf('function wcLocalOnLand(')):'';assert(!isNext||helper.includes('function wcLocalLandContains('));
 vm.runInContext(names.map(n=>pick(s,n)).join('\n')+'\n'+helper+`
 const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15,originalInRing=inRing;
 inRing=(...a)=>{hitRing();return originalInRing(...a);};
 function fixture(r){
  const t=wcLocalTileDecode(r);
  for(const src of [...t.roads,...t.roadMask]){
   const h=src.heights;src.heights=new Proxy(h,{get(a,k){if(k==='0'||k==='1')readHeight();return Reflect.get(a,k);}});
  }
  t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));
  t.wcRoadAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roads));
  t.wcFrontageHeightAt=(x,z)=>Math.abs(x*13+z*17)%7<1?frontage():undefined;
  return t;
 }
 this.F={fixture,onLand:wcLocalOnLand,height:wcLocalHeight,index:typeof wcLocalLandIndex==='undefined'?()=>null:t=>wcLocalLandIndex.get(t.land)||null};
 `,ctx);
 return {F:ctx.F,counts,reset(){for(const k of Object.keys(counts))counts[k]=0;}};
}
function fixturePoints(r){
 const [x0,z0,x1,z1]=r.bounds,P=[];
 // Every 8m over actual streamed tile, including land/water and remote road
 // cells. Add source ring extrema/vertices and sub-micrometre edge neighbors.
 for(let x=x0;x<=x1;x+=8)for(let z=z0;z<=z1;z+=8)P.push([x,z]);
 for(const ring of r.land)for(const [x,z] of ring)for(const d of [0,-1e-8,1e-8,-1e-6,1e-6]){P.push([x+d,z]);P.push([x,z+d]);}
 // Real road/intersection/sidewalk height sampling on authored slopes and
 // source access bridges, especially the exact asphalt/pavement thresholds.
 for(const [a,b,w,kind] of r.roadMask||r.roads){
  const dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<.01)continue;
  const nx=-dz/L,nz=dx/L;
  for(const f of [.05,.5,.95])for(const side of [-1,1])for(const d of [0,w/2,w/2+.01,w/2+.01000001,w/2+1,w/2+2,w/2+2.00000001]){
    const x=a[0]+dx*f+nx*d*side,z=a[1]+dz*f+nz*d*side;
    if(x>=x0&&x<=x1&&z>=z0&&z<=z1)P.push([x,z]);
  }
 }
 for(const h of (r.houses||[]))if(h[7]){P.push([h[1],h[2]]);P.push([h[1]+h[4]/2,h[2]+h[6]/2]);}
 return P;
}
function equal(A,B,a,b,x,z,label){
 const land=A.onLand(a,x,z),land2=B.onLand(b,x,z);assert.equal(land2,land,label+' land '+x+','+z);
 const h=A.height(a,x,z),h2=B.height(b,x,z);assert(Object.is(h2,h),label+' height '+x+','+z+' '+h2+' vs '+h);
 return [land,h];
}
function sample(name,meta,tiles){
 const old=harness(prev,false,meta),next=harness(raw,true,meta);
 let queries=0,rings=0,roads=0,indexed=0,indexSlots=0,indexedBoxes=0;
 old.reset();next.reset();
 const pairs=tiles.map(t=>[old.F.fixture(t),next.F.fixture(t)]);
 for(let i=0;i<tiles.length;i++){
  const t=tiles[i],P=fixturePoints(t),[A,B]=pairs[i];rings+=t.land.length;roads+=(t.roadMask||t.roads).length;
  for(const [x,z] of P){equal(old.F,next.F,A,B,x,z,name+' '+t.tx+','+t.ty);queries++;}
  // Explicit warm repeat at actual tile corner and center.
  for(let n=0;n<40;n++)for(const [x,z] of [t.bounds.slice(0,2),[(t.bounds[0]+t.bounds[2])*.5,(t.bounds[1]+t.bounds[3])*.5]]){equal(old.F,next.F,A,B,x,z,name+' warm');queries++;}
  const idx=next.F.index(B);if(idx){indexed++;indexedBoxes+=idx.boxes.length;indexSlots+=idx.cells?.size||0;}
 }
 assert.equal(next.counts.hypot,old.counts.hypot,'height hypot path changed');
 assert.equal(next.counts.frontage,old.counts.frontage,'frontage callback count changed');
 assert(next.counts.heightReads<old.counts.heightReads,'height interpolation work not reduced');
 if(name==='NewCity')assert(next.counts.rings<old.counts.rings*.65,'land point-in-ring work not reduced');
 console.log('PASS bit-exact '+name,JSON.stringify({tiles:tiles.length,rings,roads,queries,indexed,indexedBoxes,indexSlots,old:old.counts,next:next.counts}));
 return {old,next};
}
const {old,next}=sample('NewCity',map.newMeta,map.newTiles);
sample('Classic',map.classicMeta,map.classicTiles);
// Harbor water/land override at exact ellipse axes, channel thresholds and
// +/- one ulp-like offset, independent of streamed land array.
const H=map.newMeta.landmarks.harbor.center;
for(const dx of [-310,-215,0,190,190.00000001,215,310])for(const dz of [-200,-119,-49,-48.99999999,0,49,119,200]){
 const t={land:[]};equal(old.F,next.F,t,t,H[0]+dx,H[1]+dz,'harbor boundary');
}
// Cache replacement follows identity and growth. Faulty geometry, huge
// custom bounds and nonfinite sample values retain original ring behavior.
const ring=(x,z,w)=>[[x,z],[x+w,z],[x+w,z+w],[x,z+w]];
const A={land:[ring(0,0,5),ring(9,9,3),ring(15,15,2)]},B=JSON.parse(JSON.stringify(A));
for(const [x,z] of [[1,1],[10,10],[16,16],[100,100],[-1e-10,2],[5,4]])equal(old.F,next.F,A,B,x,z,'initial index');
const index=next.F.index(B);assert(index&&index.valid);
A.land.push(ring(30,30,4));B.land.push(ring(30,30,4));
equal(old.F,next.F,A,B,31,31,'length invalidation');assert.notStrictEqual(next.F.index(B),index);
A.land=A.land.map(r=>r.map(([x,z])=>[x+100,z+100]));B.land=JSON.parse(JSON.stringify(A.land));
equal(old.F,next.F,A,B,101,101,'array identity replacement');equal(old.F,next.F,A,B,1,1,'no obsolete cell');
const huge={land:[ring(-10000,-10000,20000),ring(0,0,5),ring(100,100,3)]};
equal(old.F,next.F,huge,huge,500,500,'bounded huge grid fallback');assert.equal(next.F.index(huge).cells,null);
const invalid={land:[ring(0,0,4),[[NaN,0],[1,1],[2,2]],ring(20,20,3)]};
equal(old.F,next.F,invalid,invalid,21,21,'invalid coordinate fallback');assert.equal(next.F.index(invalid).valid,false);equal(old.F,next.F,invalid,invalid,NaN,0,'nonfinite query');
const tie=(y,bridge=false,airport=false)=>({a:[-5,0],dx:10,dz:0,l:100,w:10,src:{heights:[y,y],bridge,airport}});
for(const rows of [[tie(.05),tie(.07)],[tie(.07),tie(.05)],[tie(NaN),tie(.05)],[tie(.05,true),tie(.1)],[tie(.05,false,true)],[{...tie(.2),l:0}]]){
 const t={wcRoadAt:()=>rows,wcFrontageHeightAt:()=>.12345};
 for(const x of [-5,0,5,6])for(const z of [-7,-5.01,-5,0,5,5.01,5.0100000001,7,7.000000001]){assert(Object.is(old.F.height(t,x,z),next.F.height(t,x,z)),'height tie/edge/fallback');}
}
assert.equal(old.F.height(null,0,0),next.F.height(null,0,0));
console.log('PASS exact cache cold/warm/replacement/growth, bounded large/fault fallback, harbor override and height strict ties');
