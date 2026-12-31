import {mountTheoRoadIntersects} from './mount-theo-layout.mjs';
// Actual surveyed V12 road graph. Conservative signal phases give one approach right of way.
export function buildTrafficGraph(roads){
 const nodes=new Map(),edges=new Map();const node=(id,p)=>{let n=nodes.get(id);if(!n){n={id,position:p.slice(),out:[]};nodes.set(id,n);}else if(Math.hypot(...p.map((x,i)=>x-n.position[i]))>.002)throw Error('Disconnected endpoint '+id);return n;};
 for(const r of roads){if(edges.has(r.id)||!Array.isArray(r.points)||r.points.length<2||![2,4].includes(r.lanes)||r.a===r.b)throw Error('Invalid edge');const a=node(r.a,r.points[0]),b=node(r.b,r.points.at(-1)),lengths=[0];for(let i=1;i<r.points.length;i++){const p=r.points[i],q=r.points[i-1];const d=Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]);if(!Number.isFinite(d)||d<.001)throw Error('Invalid length');lengths.push(lengths.at(-1)+d);}const e={id:r.id,a:a.id,b:b.id,points:r.points,lengths,length:lengths.at(-1),lanes:r.lanes,speed:r.lanes===4?50/3.6:30/3.6};edges.set(e.id,e);a.out.push({edge:e,forward:true,to:b.id});b.out.push({edge:e,forward:false,to:a.id});}
 const originalNodes=new Map([...nodes].map(([id,n])=>[id,{degree:n.out.length,arterial:n.out.some(a=>a.edge.lanes===4),edges:new Set(n.out.map(a=>a.edge.id))}]));
 const removedEdges=new Set(roads.filter(mountTheoRoadIntersects).map(r=>r.id));
 for(const id of removedEdges)edges.delete(id);
 for(const [id,n] of nodes){n.out=n.out.filter(a=>!removedEdges.has(a.edge.id));if(!n.out.length){nodes.delete(id);continue;}n.out.sort((a,b)=>a.edge.id-b.edge.id);}
 return {nodes,edges,reservationRemovedEdges:removedEdges,reservationOriginalNodes:originalNodes};
}
class Heap{constructor(){this.a=[];}push(x){const a=this.a;a.push(x);let i=a.length-1;while(i){const p=(i-1)>>1;if(a[p].f<=x.f)break;a[i]=a[p];i=p;}a[i]=x;}pop(){const a=this.a,r=a[0],x=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&a[j+1].f<a[j].f)j++;if(a[j].f>=x.f)break;a[i]=a[j];i=j;}a[i]=x;}return r;}}
export function fastestRoute(graph,start,goal){
 const {nodes}=graph;if(!nodes.has(start)||!nodes.has(goal))throw Error('Unknown node');const h=id=>Math.hypot(...nodes.get(id).position.map((x,i)=>x-nodes.get(goal).position[i]))/(50/3.6),open=new Heap(),cost=new Map([[start,0]]),prev=new Map();open.push({id:start,g:0,f:h(start)});
 while(open.a.length){const p=open.pop();if(p.g!==cost.get(p.id))continue;if(p.id===goal){const path=[];let id=goal;while(id!==start){const q=prev.get(id);path.push({edge:q.arc.edge.id,forward:q.arc.forward,from:q.from,to:id});id=q.from;}return {seconds:p.g,segments:path.reverse()};}for(const arc of nodes.get(p.id).out){const g=p.g+arc.edge.length/arc.edge.speed;if(g<(cost.get(arc.to)??Infinity)){cost.set(arc.to,g);prev.set(arc.to,{from:p.id,arc});open.push({id:arc.to,g,f:g+h(arc.to)});}}}return null;
}
export function lanePose(edge,forward,lane,distance){
 if(!Number.isInteger(lane)||lane<0||lane>=edge.lanes/2||!Number.isFinite(distance))throw Error('Invalid lane');const at=Math.max(0,Math.min(edge.length,forward?distance:edge.length-distance));let lo=0,hi=edge.lengths.length-1;while(hi-lo>1){const m=(lo+hi)>>1;if(edge.lengths[m]<=at)lo=m;else hi=m;}const p=edge.points[lo],q=edge.points[hi],t=(at-edge.lengths[lo])/(edge.lengths[hi]-edge.lengths[lo]),dir=forward?1:-1,dx=(q[0]-p[0])*dir,dz=(q[2]-p[2])*dir,L=Math.hypot(dx,dz),offset=(lane+.5)*3.25;if(L<.001)throw Error('Invalid horizontal direction');return {x:p[0]+(q[0]-p[0])*t+dz/L*offset,y:p[1]+(q[1]-p[1])*t,z:p[2]+(q[2]-p[2])*t-dx/L*offset,heading:Math.atan2(dx,dz)};
}
export function applySignalManifest(graph,manifest){
 if(manifest.policyVersion===undefined)return;
 if(manifest.policyVersion!==1||!Array.isArray(manifest.controlledNodes)||new Set(manifest.controlledNodes).size!==manifest.controlledNodes.length||manifest.controlledJunctions!==manifest.controlledNodes.length)throw Error("Invalid sparse signal policy");
 const selected=new Set(manifest.controlledNodes);let expected=0;for(const id of selected){const n=graph.reservationOriginalNodes?.get(id),live=graph.nodes.get(id);if(n){if(n.degree<3||!n.arterial)throw Error('Invalid controlled junction');expected+=n.degree;}else{if(!live||live.out.length<3||!live.out.some(a=>a.edge.lanes===4))throw Error('Invalid controlled junction');expected+=live.out.length;}}if(expected!==manifest.placed||manifest.missing!==0||manifest.expectedApproaches!==expected)throw Error("Incomplete controlled junction");
 for(const n of graph.nodes.values())n.signalControlled=selected.has(n.id)&&n.out.length>=3&&n.out.some(a=>a.edge.lanes===4);
}
export function junctionPhase(node,time,{green=12,amber=3,allRed=2,walk=10}={}){
 if(!Number.isFinite(time)||![green,amber,allRed,walk].every(x=>Number.isFinite(x)&&x>0))throw Error('Invalid signal time');const count=node.out.length;if(count<3||node.signalControlled===false)return {signals:node.out.map(a=>({edge:a.edge.id,state:'uncontrolled'})),pedestrian:false};const phase=green+amber+allRed,cycle=count*phase+walk+allRed;let t=((time+((node.id*17)%cycle))%cycle+cycle)%cycle;let active=Math.floor(t/phase),pedestrian=active>=count&&t<count*phase+walk,within=t%phase;return {signals:node.out.map((a,i)=>({edge:a.edge.id,state:i!==active||active>=count?'red':within<green?'green':within<green+amber?'amber':'red'})),pedestrian};
}

