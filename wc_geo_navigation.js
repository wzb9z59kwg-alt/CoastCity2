/* New City GPS: conservative routes on actual geographic tile road segments.
   No guessed connectors, no route over water/airport runway/unmapped interiors. */
const WCGeoNavigation=(()=>{
 const finite=v=>typeof v==='number'&&Number.isFinite(v);
 const key=(p,h)=>[Math.round(p[0]*100),Math.round(p[1]*100),Math.round(h*20)].join(',');
 function build(tiles){
  const nodes=[],segments=[],ids=new Map(),edges=new Set();
  const node=(p,h)=>{
   const k=key(p,h);if(ids.has(k))return ids.get(k);
   const id=nodes.length;ids.set(k,id);nodes.push({p:p.slice(0,2),links:[]});return id;
  };
  for(const tile of tiles)for(const r of tile.roads||[]){
   if(r.water||r.airport||!finite(r.w)||r.w<5||!Array.isArray(r.points))continue;
   for(let i=1;i<r.points.length;i++){
    const a=r.points[i-1],b=r.points[i],h0=r.heights?.[i-1],h1=r.heights?.[i];
    if(!Array.isArray(a)||a.length<2||!Array.isArray(b)||b.length<2||!a.slice(0,2).every(finite)||!b.slice(0,2).every(finite)||!finite(h0)||!finite(h1))continue;
    const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz);if(length<.01)continue;
    const u=node(a,h0),v=node(b,h1);if(u===v)continue;
    const k=u<v?u+':'+v:v+':'+u;if(edges.has(k))continue;edges.add(k);
    const seg={a:a.slice(0,2),b:b.slice(0,2),u,v,length,dx,dz};segments.push(seg);
    nodes[u].links.push({to:v,cost:length});nodes[v].links.push({to:u,cost:length});
   }
  }
  return {nodes,segments};
 }
 function snap(graph,p,limit){
  if(!p||!finite(p.x)||!finite(p.z))return null;
  let best=null,dist=limit;
  for(const s of graph.segments){
   const f=Math.max(0,Math.min(1,((p.x-s.a[0])*s.dx+(p.z-s.a[1])*s.dz)/(s.length*s.length)));
   const q=[s.a[0]+f*s.dx,s.a[1]+f*s.dz],d=Math.hypot(p.x-q[0],p.z-q[1]);
   if(d<=dist&&(!best||d<dist)){dist=d;best={s,f,p:q,d};}
  }
  return best;
 }
 function heap(){
  const q=[];return {
   push(v){q.push(v);for(let i=q.length-1;i;){const p=(i-1)>>1;if(q[p][0]<=q[i][0])break;[q[p],q[i]]=[q[i],q[p]];i=p;}},
   pop(){if(!q.length)return null;const top=q[0],last=q.pop();if(q.length){q[0]=last;for(let i=0;;){let j=i*2+1;if(j>=q.length)break;if(j+1<q.length&&q[j+1][0]<q[j][0])j++;if(q[i][0]<=q[j][0])break;[q[i],q[j]]=[q[j],q[i]];i=j;}}return top;}
  };
 }
 function find(graph,from,to){
  if(!graph.segments.length)return {status:'empty'};
  const a=snap(graph,from,18),b=snap(graph,to,35);
  if(!a)return {status:'start-offroad'};
  if(!b)return {status:'target-offroad'};
  if(a.s===b.s)return {status:'route',points:[a.p,b.p],meters:Math.abs(a.f-b.f)*a.s.length,targetOffset:b.d};
  const n=graph.nodes.length,dist=new Float64Array(n),parent=new Int32Array(n);dist.fill(Infinity);parent.fill(-1);
  const pending=heap(),goals=new Map([[b.s.u,b.f*b.s.length],[b.s.v,(1-b.f)*b.s.length]]);
  for(const [id,d] of [[a.s.u,a.f*a.s.length],[a.s.v,(1-a.f)*a.s.length]]){dist[id]=d;pending.push([d,id]);}
  let best=Infinity,end=-1,item;
  while((item=pending.pop())){
   const [cost,id]=item;if(cost!==dist[id])continue;if(cost>=best)break;
   if(goals.has(id)&&cost+goals.get(id)<best){best=cost+goals.get(id);end=id;}
   for(const e of graph.nodes[id].links){const d=cost+e.cost;if(d<dist[e.to]){dist[e.to]=d;parent[e.to]=id;pending.push([d,e.to]);}}
  }
  if(end<0)return {status:'disconnected'};
  const path=[];for(let p=end;p>=0;p=parent[p])path.push(graph.nodes[p].p);path.reverse();
  return {status:'route',points:[a.p,...path,b.p],meters:best,targetOffset:b.d};
 }
 function worldPoint(c,view,p,minZoom){
  const k=Math.max(view.zoom,minZoom);if(!finite(k)||k<=0)return null;
  return {x:view.x+(p.x-c.width/2)/k,z:view.z+(p.y-c.height/2)/k};
 }
 function taps(threshold=8){
  const active=new Map();let multi=false;
  return {
   down(id,x,y,primary=true){if(!active.size)multi=false;active.set(id,{x,y,valid:primary});if(active.size>1)multi=true;},
   move(id,x,y){const p=active.get(id);if(p&&Math.hypot(x-p.x,y-p.y)>threshold)p.valid=false;},
   up(id,x,y){this.move(id,x,y);const p=active.get(id);active.delete(id);return !!p?.valid&&!multi;},
   cancel(id){active.delete(id);},reset(){active.clear();multi=false;}
  };
 }
 return {build,find,worldPoint,taps};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCGeoNavigation;

const wcGeoNavTap=WCGeoNavigation.taps(),wcGeoNav={target:null,graph:null,tiles:[],route:null,from:null,checked:0};
function wcGeoNavClear(){wcGeoNav.target=null;wcGeoNav.route=null;wcGeoNav.from=null;wcGeoNav.checked=0;wcGeoNavTap.reset();}
function wcGeoNavSelect(e){
 if(mapView.zoom<mapFit(mapCanvas))mapReset(mapCanvas);
 const q=WCGeoNavigation.worldPoint(mapCanvas,mapView,pos(e),mapFit(mapCanvas));
 if(!q||!within(q.x,q.z)){notice('Ziel außerhalb der Karte');return;}
 wcGeoNav.target=q;wcGeoNav.route=null;wcGeoNav.from=null;wcGeoNav.checked=0;notice('GPS-Ziel gesetzt');scheduleMap();
}
function wcGeoNavStatus(p){
 if(!wcGeoNav.target)return 'Tippen: GPS-Ziel · Ziehen/Zoomen: Karte';
 const goal=wcGeoNav.target;
 if(Math.hypot(p.x-goal.x,p.z-goal.z)<6){wcGeoNav.route=null;return 'GPS · Ziel erreicht';}
 const rows=[...overviewTiles.values()],now=performance.now();
 const changed=rows.length!==wcGeoNav.tiles.length||rows.some((v,i)=>v!==wcGeoNav.tiles[i]);
 if(changed||!wcGeoNav.graph){wcGeoNav.tiles=rows;wcGeoNav.graph=WCGeoNavigation.build(rows);wcGeoNav.route=null;}
 if(!wcGeoNav.route||!wcGeoNav.from||Math.hypot(p.x-wcGeoNav.from.x,p.z-wcGeoNav.from.z)>10&&now-wcGeoNav.checked>500){
  wcGeoNav.route=WCGeoNavigation.find(wcGeoNav.graph,p,goal);wcGeoNav.from={x:p.x,z:p.z};wcGeoNav.checked=now;
 }
 const r=wcGeoNav.route;
 if(r.status==='route')return 'GPS · '+(r.meters>=1000?(r.meters/1000).toFixed(1)+' km':Math.round(r.meters)+' m Straße')+(r.targetOffset>4?' · Ziel abseits':'');
 const a=tileXY(range[0],range[2],11),b=tileXY(range[1],range[3],11),expected=(b[0]-a[0]+1)*(b[1]-a[1]+1);
 if(rows.length<expected)return 'GPS · Straßenkarte lädt …';
 if(r.status==='start-offroad')return 'GPS · Zu einer kartierten Straße gehen';
 if(r.status==='target-offroad')return 'GPS · Ziel ohne kartierten Straßenanschluss';
 return 'GPS · Keine verbundene kartierte Route';
}
function wcGeoNavPaint(g,pr,p,mini){
 const status=wcGeoNavStatus(p);
 if(!mini){const title=$g('maptitle'),hint=$g('bigmap').querySelector('span');if(title&&title.textContent!=='WURST CITY · NEUE STADT')title.textContent='WURST CITY · NEUE STADT';if(hint&&hint.textContent!==status)hint.textContent=status;}
 if(!wcGeoNav.target)return;
 const r=wcGeoNav.route;
 g.save();g.lineJoin=g.lineCap='round';
 if(r?.status==='route'&&r.points.length>1){
  g.beginPath();r.points.forEach((v,i)=>{const a=pr(...v);if(i)g.lineTo(...a);else g.moveTo(...a);});
  g.strokeStyle='#45216b';g.lineWidth=mini?5:7;g.stroke();g.strokeStyle='#c148ff';g.lineWidth=mini?3:4;g.stroke();
 }
 const [x,y]=pr(wcGeoNav.target.x,wcGeoNav.target.z);
 g.beginPath();g.arc(x,y,mini?5:7,0,Math.PI*2);g.fillStyle='#c148ff';g.fill();g.strokeStyle='#fff';g.lineWidth=1.5;g.stroke();
 if(mini&&r?.status==='route'){
  const c=g.canvas;g.font='bold 11px system-ui';g.textAlign='center';g.fillStyle='#20102d';g.fillRect(c.width*.24,c.height*.81,c.width*.52,17);
  g.fillStyle='#e7c2ff';g.fillText(r.meters>=1000?(r.meters/1000).toFixed(1)+' km':Math.round(r.meters)+' m',c.width/2,c.height*.81+12);
 }
 g.restore();
}
