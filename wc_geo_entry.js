// Fixed door positions are generated with the tile mesh, rather than inventing a door
// on whichever wall the player happens to approach.
function geoNearby(){
 const special=geoPlaces.find(g=>D(g.door,player)<3.5);if(special)return special;
 if(!need(player.x,player.z))return null;
 let best=null,dist=3.5;const X=Math.floor(player.x/32),Z=Math.floor(player.z/32);
 for(const t of tiles.values()){
  if(!t.wcEntries)continue;
  for(let i=X-1;i<=X+1;i++)for(let j=Z-1;j<=Z+1;j++)for(const f of t.wcEntries.get(i+','+j)||[]){
   const e=f.wcEntry,p=e.p,d=D(p,player);if(d>=dist||!geoClear(p.x,p.z)||wetAt(p.x,p.z))continue;best=f;dist=d;}
 }
 if(!best)return null;
 let obj=geoDoorCache.get(best);
 if(!obj){
  const e=best.wcEntry,x=(best.b[0]+best.b[2])/2,z=(best.b[1]+best.b[3])/2,id=Math.floor(wcAssetHash(x,z,81)*2147483646)+1;
  const style=best.h>30?'office':'apartment';obj={id,name:'Gebäude '+id,type:'explore',style,door:{...e.p},x,z,w:best.b[2]-best.b[0],d:best.b[3]-best.b[1],h:best.h};geoDoorCache.set(best,obj);
 }
 return {obj,door:obj.door,label:obj.name};
}
