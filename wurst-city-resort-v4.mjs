// Reconstructed resort prototype, local metres, Y up. Not the recovered original.
export function buildGrandOceanResort(THREE){
 const g=new THREE.Group();g.name="Grand Ocean Resort V4 reconstruction";
 const mat=(color,roughness=.7)=>new THREE.MeshStandardMaterial({color,roughness});
 const stone=mat(0xe9dfca),glass=mat(0x397b91,.18),water=mat(0x16a8bd,.12),green=mat(0x387c45),wood=mat(0x99734b);
 function box(w,h,d,x,y,z,m){const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);o.position.set(x,y,z);g.add(o);return o;}
 function oval(rx,rz,h,y,m,x=0,z=0){const o=new THREE.Mesh(new THREE.CylinderGeometry(1,1,h,96),m);o.scale.set(rx,1,rz);o.position.set(x,y,z);g.add(o);return o;}
 oval(112,175,2,1,stone);
 for(let i=0;i<32;i++){const y=4+i*4;const s=1-.18*i/31;oval(65*s,100*s,3.55,y+1.8,glass);oval(68*s,103*s,.45,y+3.8,stone);}
 oval(57,86,4.95,134.475,glass);
 oval(60,89,.35,136.775,stone);
 for(const x of [-34,34]){box(22,.3,42,x,132.15,0,water);box(24,.2,44,x,131.95,0,stone);}
 for(const x of [-82,82]){oval(16,35,.25,2.15,green,x,15);for(let i=0;i<6;i++){const z=-10+i*10;const trunk=new THREE.Mesh(new THREE.CylinderGeometry(.3,.55,7,10),wood);trunk.position.set(x,5.5,z);g.add(trunk);const crown=new THREE.Mesh(new THREE.SphereGeometry(3,12,8),green);crown.scale.y=.35;crown.position.set(x,9,z);g.add(crown);}}
 box(12,.6,75,0,1.3,198,wood);for(const x of [-23,23])for(let i=0;i<4;i++)box(40,.5,3,x,1.2,175+i*17,wood);
 return g;
}
export function attachResort(THREE,parent,{x,y,z,previous=null}){const next=buildGrandOceanResort(THREE);next.position.set(x,y,z);if(previous)previous.removeFromParent();parent.add(next);return next;}
// Requires island footprint fit, runtime call, detailed yacht and palm assets, and visual validation.
