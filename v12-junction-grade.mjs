// Reconcile shared endpoint heights, without moving X/Z or lowering any surveyed road.
// Raise adjacent samples only as far as required to satisfy the longitudinal grade.
export function reconcileRoadGrades(roads,maxGrade=.102){
 if(!Number.isFinite(maxGrade)||maxGrade<=0)throw RangeError('Invalid grade');
 const nodes=new Map(),edges=[],adj=[],points=[];
 const add=p=>{if(!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite))throw Error('Invalid point');const i=points.length;points.push(p.slice());adj.push([]);return i;};
 const endpoint=(id,p)=>{if(!nodes.has(id)){nodes.set(id,add(p));return nodes.get(id);}const i=nodes.get(id),q=points[i];if(Math.hypot(p[0]-q[0],p[2]-q[2])>.002)throw Error('Mismatched node coordinates');q[1]=Math.max(q[1],p[1]);return i;};
 for(const r of roads){if(!Array.isArray(r.points)||r.points.length<2)throw Error('Invalid road');const ids=r.points.map((p,i)=>i===0?endpoint(r.a,p):i===r.points.length-1?endpoint(r.b,p):add(p));edges.push(ids);for(let i=1;i<ids.length;i++){const a=ids[i-1],b=ids[i],d=Math.hypot(points[a][0]-points[b][0],points[a][2]-points[b][2]);if(d<.001)throw Error('Degenerate edge');adj[a].push([b,d]);adj[b].push([a,d]);}}
 const queue=points.map((_,i)=>i),queued=new Uint8Array(points.length).fill(1);let cursor=0;
 while(cursor<queue.length){const a=queue[cursor++];queued[a]=0;for(const [b,d] of adj[a]){const min=points[a][1]-maxGrade*d;if(min>points[b][1]+1e-8){points[b][1]=min;if(!queued[b]){queued[b]=1;queue.push(b);}}}}
 let raised=0,maxRaise=0,worstGrade=0;
 const result=roads.map((r,j)=>{const pp=edges[j].map((id,i)=>{const p=points[id].slice(),delta=p[1]-r.points[i][1];if(delta>1e-7){raised++;maxRaise=Math.max(maxRaise,delta);}return p;});for(let i=1;i<pp.length;i++)worstGrade=Math.max(worstGrade,Math.abs(pp[i][1]-pp[i-1][1])/Math.hypot(pp[i][0]-pp[i-1][0],pp[i][2]-pp[i-1][2]));return {...r,points:pp};});
 return {roads:result,stats:{junctionNodes:nodes.size,raisedSamples:raised,maxRaise,worstGrade}};
}
