// Regression for exact reuse of façade metrics within a single frame.
// Actual layout's 1260 lots; actual production priority, architecture,
// massing and draw dispatch functions. GPU and downstream facade mesh
// functions are stubs that record all arguments and consume a deterministic
// mock budget; this tests dispatch/order, not measured GPU FPS.
const assert=(ok,msg)=>{if(!ok)throw Error(msg||'assertion failed');};
const patch=[["function wcLocalFacadeScore(f,eye){\n return (wcLocalFacadeVisible(f,eye)?0:10000)+wcLocalFacadeDistance(f,eye);\n}","function wcLocalFacadeScore(f,eye,metrics=null){\n const visible=wcLocalFacadeVisible(f,eye),distance=wcLocalFacadeDistance(f,eye);\n if(metrics){metrics.facadeVisible=visible;metrics.facadeDistance=distance;}\n return (visible?0:10000)+distance;\n}"],["  rows.push({f,dist,score:newCity?wcLocalFacadeScore(f,eye):0});","  const row={f,dist,score:0};if(newCity)row.score=wcLocalFacadeScore(f,eye,row);rows.push(row);"],["function wcLocalMassingDraw(f,eye,shadow=false){\n const parts=wcLocalMassing(f),col=wcLocalPalette(f.id)[0],distance=wcLocalFacadeDistance(f,eye),detailEligible=!shadow&&wcLocalFacadeVisible(f,eye);let podiumDetailed=false;\n for(const part of parts){\n  const source=wcTowerSource(part),seed=wcTowerSeed(f),common={...part,source,seed},variant=part.arch.variant;","function wcLocalMassingDraw(f,eye,shadow=false,metrics=null){\n const parts=wcLocalMassing(f),col=wcLocalPalette(f.id)[0];\n // Shadow shells never use camera detail, source facade selections or seeds.\n if(shadow){for(const part of parts)draw(wcLocalNewCityShell(f.id,true),part.x,part.y,part.z,part.a,col,[part.w-.22,part.h,part.d-.22]);return false;}\n // Selection just measured the same rotated footprint and camera cone. Reuse\n // those numbers for this draw only; do not cache camera-dependent values.\n const distance=metrics?metrics.facadeDistance:wcLocalFacadeDistance(f,eye),detailEligible=metrics?metrics.facadeVisible:wcLocalFacadeVisible(f,eye);let podiumDetailed=false;\n for(const part of parts){\n  const source=wcTowerSource(part),seed=wcTowerSeed(f),common={...part,source,seed},variant=part.arch.variant;"],[" for(const {f,dist} of wcLocalOrderedBuildings(t,eye,newCity)){const a=wcLocalMetadata.assets[f.id],near=dist<(quality===1?42:80);\n  if(newCity){const detailed=wcLocalMassingDraw(f,eye,false);"," for(const row of wcLocalOrderedBuildings(t,eye,newCity)){const {f,dist}=row;\n  if(newCity){const detailed=wcLocalMassingDraw(f,eye,false,row);"],["  const full=near&&wcLocalMetadata.detailModels?.includes(f.id)?wcLocalAsset(f.id,true):null;","  const a=wcLocalMetadata.assets[f.id],near=dist<(quality===1?42:80);\n  const full=near&&wcLocalMetadata.detailModels?.includes(f.id)?wcLocalAsset(f.id,true):null;"]];
function exercise(next,layout,facade){
 let old=next;for(const [a,b] of patch){assert(old.split(b).length===2,'candidate hunk missing');old=old.replace(b,a);}
 const pick=(s,name)=>{const a=s.indexOf('function '+name+'(');assert(a>=0,name);let b=s.indexOf('{',a),depth=1;for(b++;b<s.length&&depth;b++){if(s[b]==='{')depth++;else if(s[b]==='}')depth--;}assert(!depth,name);return s.slice(a,b);};
 const families=next.slice(next.indexOf('const WC_ARCH_FAMILIES='),next.indexOf('function wcArchitecturalStyle('));
 const archShape=pick(facade,'wcArchShape');
 const names=['wcArchitecturalStyle','wcLocalMassing','wcTowerShape','wcTowerSource','wcTowerSeed','wcLocalFacadeDistance','wcLocalFacadeVisible','wcLocalFacadeScore','wcLocalOrderedBuildings','wcLocalMassingDraw','wcLocalDrawTile'];
 const wrapper=(s)=>Function(families+archShape+'\n'+names.map(x=>pick(s,x)).join('\n')+`
  let log=[],counts={},quality,mode,vBudget,lBudget,wcFacadeView,wcLocalNewCityDoor=null,wcMidFacadeLastDoorInset=false;
  const white=[1,1,1],unit=[1,1,1],wcLocalAssetCache=new Map(),wcLocalMetadata={assets:Array.from({length:1260},()=>[0,0,10,10,10]),detailModels:[]};
  const wcLocalNewCityActive=()=>mode,wcLocalPalette=id=>[[id%7/7,.4,.7]],wcAssetHash=(x,z,k)=>((x*x+z*z+k)%99)/99;
  const wcLocalAsset=()=>null,wcLocalNewCityShell=(id)=>'shell:'+id,wcLocalClosedShell=(id)=>'closed:'+id;
  class Mesh{constructor(){this.v=[];}upload(){return 'door';}}function wcFacadeDoor(){return {v:[1,2,3]};}
  function cc45Range(...a){log.push(['range',...a]);}
  function draw(...a){log.push(['draw',...a]);}
  function wcFurnitureDrawTile(t,eye,shadow){log.push(['furniture',t.id,eye,shadow]);}
  function wcDrawFacade(...a){log.push(['facade',...a]);return vBudget-->0;}
  function wcTowerLODDraw(...a){log.push(['lod',...a]);wcMidFacadeLastDoorInset=lBudget%3===0;return lBudget-->0;}
  function wcArchDecorDraw(...a){log.push(['decor',...a]);}
  for(const name of ['wcLocalFacadeDistance','wcLocalFacadeVisible','wcTowerSource','wcTowerSeed']){
    const orig=eval(name);eval(name+'=(...a)=>{counts[name]=(counts[name]||0)+1;return orig(...a);}');
  }
  return (t,eye,v,q,n,shadow,direct=false)=>{
    log=[];counts={};wcFacadeView=v;quality=q;mode=n;vBudget=8;lBudget=30;wcLocalNewCityDoor=null;wcMidFacadeLastDoorInset=false;
    if(direct)wcLocalMassingDraw(t.buildings[0],eye,shadow);else wcLocalDrawTile(t,eye,shadow);
    return {log:JSON.stringify(log),counts};
  };
 `)();
 const before=wrapper(old),after=wrapper(next);
 const tiles=new Map();
 for(const l of layout.lots){
   const key=Math.floor(l.x/512)+','+Math.floor(l.z/512);
   if(!tiles.has(key))tiles.set(key,{id:key,buildings:[],meshes:['terrain']});
   // Lot dimensions, facing, zones, architecture profiles and entries are
   // extracted from the real authored layout. Synthetic model id affects
   // only the deterministic colour/seed fixtures, not footprint geometry.
   tiles.get(key).buildings.push({id:l.id,lotId:l.id,x:l.x,z:l.z,w:l.w,d:l.d,h:l.height,a:l.a,owned:true,zone:l.zone,assetProfile:l.asset_profile,wcEntry:l.door?{x:l.door[0],z:l.door[1],a:l.a}:null});
 }
 assert(layout.lots.length===1260);
 const tall=layout.lots.filter(l=>l.height>=26).slice(0,8);
 const cameras=[[0,1.67,0],[-148,1.67,25.5],[-280,12,-100],[140,2,160],[-55,2,-300],[220,30,-100],[1138,2,1200],[120,2,399],[0,2,-145],[-511,2,0],[511,2,0],...tall.map(l=>[l.x,l.height*.65,l.z])];
 const totals={old:{},next:{}},shadows={old:{},next:{}},modes={old:{},next:{}};
 const add=(a,b)=>{for(const [k,v] of Object.entries(b))a[k]=(a[k]||0)+v;};
 let cases=0,commands=0,high=0;
 for(const t of tiles.values())for(const eye of cameras)for(const view of [null,[1,0],[0,1],[-1,0],[0,-1]])for(const q of [1,2,3])for(const shadow of [false,true]){
   const A=before(t,eye,view,q,true,shadow),B=after(t,eye,view,q,true,shadow);
   assert(A.log===B.log,'new city dispatch '+t.id+' '+eye+' '+view+' '+q+' '+shadow);cases++;
   const commandsHere=JSON.parse(A.log);commands+=commandsHere.length;high+=commandsHere.filter(x=>x[0]==='facade'&&x[1].floors).length;
   const dest=shadow?shadows:totals;add(dest.old,A.counts);add(dest.next,B.counts);
 }
 // Classic dispatch uses the same unchanged draw/fallback calls.
 for(const t of tiles.values())for(const eye of cameras)for(const shadow of [false,true]){
   const A=before(t,eye,null,3,false,shadow),B=after(t,eye,null,3,false,shadow);assert(A.log===B.log,'classic dispatch');add(modes.old,A.counts);add(modes.next,B.counts);cases++;
 }
 // Other callers lacking frame metrics remain correct.
 for(const t of tiles.values())for(const shadow of [false,true]){
   const A=before(t,[0,2,0],null,3,true,shadow,true),B=after(t,[0,2,0],null,3,true,shadow,true);assert(A.log===B.log,'direct call');cases++;
 }
 assert(high>0,'upper-storey path not tested');assert(totals.next.wcLocalFacadeVisible*1.9<totals.old.wcLocalFacadeVisible,'visible not reduced');
 assert(totals.next.wcLocalFacadeDistance*1.8<totals.old.wcLocalFacadeDistance,'distance not reduced');
 assert(!shadows.next.wcLocalFacadeDistance&&!shadows.next.wcLocalFacadeVisible&&!shadows.next.wcTowerSource&&!shadows.next.wcTowerSeed,'shadow work remains');
 return {cases,commands,high,tiles:tiles.size,lots:layout.lots.length,totals,shadows,modes};
}

if(typeof module!=='undefined'&&require.main===module){const fs=require('node:fs');const a=exercise(fs.readFileSync('wc_local_world.js','utf8'),JSON.parse(fs.readFileSync('wc_new_city_layout.json','utf8')),fs.readFileSync('wc_facade_runtime.js','utf8'));console.log('PASS exact staged draw call sequence/arguments and CPU counters',JSON.stringify(a));}
