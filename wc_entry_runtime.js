function beginVehicleEntry(c){
 if(vehicleEntry||car||roomAt||!['traffic','park'].includes(c.mode))return false;
 if(Math.abs(c.v||0)>3.2){notice('Warte, bis das Auto langsamer wird');return false;}
 const occupied=c.mode==='traffic',stand=carLightPoint(c,1.60,.05),route=entryRoute(c,stand);
 if(!route){notice('Geh zur linken Fahrertür');return false;}
 const pullStand=carLightPoint(c,2.16,.05);
 const escape=occupied?[carLightPoint(c,2.7,-1.02),carLightPoint(c,2.45,1.15),carLightPoint(c,2.15,-1.7)].find(p=>clearWalk(p.x,p.z)&&entryPathClear(stand,p)):null;
 if(occupied&&(!escape||!clearWalk(pullStand.x,pullStand.z)||!entryPathClear(stand,pullStand))){notice('Nicht genug Platz neben der Fahrertür');return false;}
 const pts=[{x:player.x,z:player.z},...route],seat=carLightPoint(c,.43,.20);
 let distance=0;for(let i=1;i<pts.length;i++)distance+=D(pts[i-1],pts[i]);
 let driver=null;if(occupied){let edge=c.e||edges[0];if(!edge)return false;
 driver={...seat,a:c.a,e:edge,s:clamp(c.s||edge.L/2,3,edge.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true};}
 let models=carMesh(!!c.kind,damageLevels(c),true);
 vehicleEntry={c,driver,stand,pullStand,escape,seat,pts,distance,walkTime:Math.max(.12,distance/3.5),t:0,open:0,models,pPose:'walk',pAction:0,pY:0,dSit:1,dY:-.25,dWalk:0};
 release(c);c.crossing=null;c.next=null;c.mode='entry';c.v=0;aim=false;jump=jv=0;resetInput();closeWheel();notice('Zur Fahrertür gehen');return true;
}
function tickVehicleEntry(dt){
 const e=vehicleEntry;if(!e)return;const c=e.c;if(!cars.includes(c)||roomAt){cancelVehicleEntry();return;}
 clock+=dt;e.t+=dt;const t=e.t-e.walkTime,sm=x=>{x=clamp(x,0,1);return x*x*(3-2*x);},at=(p,a,b,k)=>{p.x=mix(a.x,b.x,k);p.z=mix(a.z,b.z,k);};
 const facing=angle(e.stand,c);
 if(t<0){let d=e.distance*clamp(e.t/e.walkTime,0,1);e.pPose='walk';e.pY=0;for(let i=1;i<e.pts.length;i++){let a=e.pts[i-1],b=e.pts[i],l=D(a,b);if(d<=l||i===e.pts.length-1){at(player,a,b,clamp(d/Math.max(.001,l),0,1));if(l>.01)player.a=angle(a,b);break;}d-=l;}return;}
 const occupied=!!e.driver,openEnd=.90,pullEnd=occupied?2.45:openEnd,seatEnd=pullEnd+2.10,closeEnd=seatEnd+.65;
 if(t<openEnd){
  at(player,e.stand,e.stand,0);player.a=turn(player.a,facing,dt*12);e.pPose='carDoor';e.pAction=sm(t/.25);
  e.open=sm((t-.22)/.68);
  if(t>.22&&!e.doorSound){e.doorSound=true;soundEvent('door');}
 }else if(occupied&&t<pullEnd){
  const u=sm((t-openEnd)/(pullEnd-openEnd));e.open=1;e.pPose='carPull';e.pAction=u;at(player,e.stand,e.pullStand,u);player.a=facing;
  const k=sm((t-openEnd-.12)/1.14);at(e.driver,e.seat,e.stand,k);e.dSit=1-k;e.dY=-.25*(1-k);e.driver.a=c.a-Math.PI/2;
  if(!e.pullNotice){e.pullNotice=true;notice('Fahrer aussteigen lassen');}
 }else if(t<seatEnd){
  e.open=1;const a=occupied?e.pullStand:e.stand,u=sm((t-pullEnd)/2.10),walk=sm(u/.30),step=sm((u-.30)/.70);
  if(occupied){const k=sm((t-pullEnd)/1.30);at(e.driver,e.stand,e.escape,k);e.driver.a=angle(e.stand,e.escape);e.dY=0;e.dSit=0;e.dWalk=k<.99?1:0;e.driver.phase+=dt*8;}
  if(u<.30){at(player,a,e.stand,walk);e.pPose='walk';e.pAction=0;player.a=facing;}
  else{at(player,e.stand,e.seat,step);e.pPose='carStep';e.pAction=step;player.a=turn(player.a,c.a,dt*8*sm((u-.38)/.40));}
  e.pY=-.25*sm((u-.65)/.35);
  if(!e.enterNotice){e.enterNotice=true;notice('Einsteigen');}
 }else{
  at(player,e.seat,e.seat,0);player.a=c.a;e.pY=-.25;e.pPose='carClose';e.pAction=1;e.open=1-sm((t-seatEnd)/.65);
  if(occupied){at(e.driver,e.escape,e.escape,0);e.dSit=0;e.dY=0;e.dWalk=0;}
  if(t>=closeEnd){
   if(occupied){const driver=e.driver;driver.a=angle(c,driver);driver.driverUntil=clock+5;driver.driverSource={x:c.x,z:c.z};driver.returning=true;driver.formerDriver=true;people.push(driver);
    if(people.filter(p=>p.formerDriver).length>18){let far=people.filter(p=>p.formerDriver&&D(p,player)>70).sort((a,b)=>D(b,player)-D(a,player))[0];if(far)people.splice(people.indexOf(far),1);}}
   freeEntryMeshes(e);vehicleEntry=null;finishVehicleEntry(c);notice('Eingestiegen');
  }
 }
}
