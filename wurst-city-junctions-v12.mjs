// V12 junction geometry and street furniture. Coordinates in metres, Y up.
// Caller supplies junction approaches with outward unit direction and road width.
export function junctionLayout(center, approaches, sidewalk=4){
 if(approaches.length<2)throw new Error("At least two approaches required");
 const a=approaches.map(p=>{const n=Math.hypot(p.dx,p.dz);if(!n||!(p.width>0))throw new Error("Invalid approach");return {...p,dx:p.dx/n,dz:p.dz/n};}).sort((p,q)=>Math.atan2(p.dz,p.dx)-Math.atan2(q.dz,q.dx));
 const radius=Math.max(...a.map(p=>p.width/2))+sidewalk+3;
 const boundary=[], furniture=[], cuts=[];
 for(const p of a){
 const nx=-p.dz,nz=p.dx;
 const at=(d,s)=>[center[0]+p.dx*d+nx*s,center[1],center[2]+p.dz*d+nz*s];
 boundary.push(at(radius,-p.width/2),at(radius,p.width/2));
 cuts.push({id:p.id,trimDistance:radius,center:at(radius,0)});
 furniture.push({type:a.length>=3?"signal":"yield",position:at(radius+1,p.width/2+0.8),heading:Math.atan2(-p.dx,-p.dz)});
 furniture.push({type:"streetName",position:at(radius+2,-p.width/2-0.8),heading:Math.atan2(-p.dx,-p.dz),label:p.name||"Straße"});
 }
 return {boundary,cuts,furniture,radius};
}
export function buildJunction(THREE,layout){
 const group=new THREE.Group(),shape=new THREE.Shape(layout.boundary.map(p=>new THREE.Vector2(p[0],-p[2])));
 const road=new THREE.Mesh(new THREE.ShapeGeometry(shape),new THREE.MeshStandardMaterial({color:0x454545,roughness:.96,side:THREE.DoubleSide}));
 road.rotation.x=-Math.PI/2;road.position.y=layout.boundary[0][1]+.005;group.add(road);
 for(const f of layout.furniture){
 const g=new THREE.Group();g.position.set(...f.position);g.rotation.y=f.heading;
 const mat=c=>new THREE.MeshStandardMaterial({color:c,roughness:.8});
 const pole=new THREE.Mesh(new THREE.CylinderGeometry(.055,.075,3.2,12),mat(0x55595b));pole.position.y=1.6;g.add(pole);
 if(f.type==="signal"){
 const housing=new THREE.Mesh(new THREE.BoxGeometry(.32,.85,.25),mat(0x222222));housing.position.y=3;g.add(housing);
 const lamps=[];[0xff2222,0xffbb22,0x22dd55].forEach((c,i)=>{const m=new THREE.MeshStandardMaterial({color:c,emissive:c,emissiveIntensity:0});const l=new THREE.Mesh(new THREE.SphereGeometry(.09,16,12),m);l.position.set(0,3.27-i*.27,.14);g.add(l);lamps.push(m);});g.userData.lamps=lamps;
 }else{
 const sign=new THREE.Mesh(f.type==="yield"?new THREE.CylinderGeometry(.32,.32,.045,3):new THREE.BoxGeometry(.95,.24,.05),mat(f.type==="yield"?0xcc3333:0x285e91));sign.position.y=2.8;if(f.type==="yield")sign.rotation.x=Math.PI/2;g.add(sign);g.userData.label=f.label;
 }group.add(g);
 }return group;
}
export function updateSignal(group,phase){if(![0,1,2].includes(phase))throw new RangeError("Invalid signal phase");group.traverse(o=>{if(o.userData.lamps)o.userData.lamps.forEach((m,i)=>m.emissiveIntensity=i===phase?2:0);});}
// Integration must trim incoming road and sidewalk meshes using cuts.
// Sign lettering, curb corner patches and traffic phase coordination remain pending.
