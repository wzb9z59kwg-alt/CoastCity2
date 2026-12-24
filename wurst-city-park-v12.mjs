// Local metre coordinates; caller supplies approved park polygon and terrain sampler.
export function buildPark(THREE,{bounds,contains,heightAt,paths=[],seed=18}){
 const root=new THREE.Group();let n=seed;const rand=()=>((n=Math.imul(n,1664525)+1013904223|0)>>>0)/4294967296;
 const mat=c=>new THREE.MeshStandardMaterial({color:c});
 const grass=mat(0x567b39),leaf=mat(0x32633b),flower=mat(0xe4a2bd),wood=mat(0x805638),metal=mat(0x454a4b),stone=mat(0xb7b0a0),water=mat(0x399db1);
 const distance=(x,z,a,b)=>{let dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz)};
 const near=(x,z)=>Math.min(Infinity,...paths.flatMap(p=>p.slice(1).map((b,i)=>distance(x,z,p[i],b))));
 const box=(w,h,d,x,y,z,m)=>{let o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);o.position.set(x,y,z);root.add(o);return o};
 const batches=[[],[],[]],dummy=new THREE.Object3D();
 for(let i=0;i<12000;i++){let x=bounds[0]+rand()*(bounds[2]-bounds[0]),z=bounds[1]+rand()*(bounds[3]-bounds[1]);if(!contains(x,z)||near(x,z)<2.5)continue;let y=heightAt(x,z);if(!Number.isFinite(y))continue;batches[i%20===0?2:i%7===0?1:0].push([x,y,z,rand()]);}
 [new THREE.ConeGeometry(.09,.35,3),new THREE.IcosahedronGeometry(.65,1),new THREE.SphereGeometry(.09,6,4)].forEach((geo,j)=>{const m=new THREE.InstancedMesh(geo,[grass,leaf,flower][j],batches[j].length);batches[j].forEach(([x,y,z,r],i)=>{dummy.position.set(x,y+[.17,.45,.28][j],z);dummy.rotation.set(0,r*6.28,0);dummy.scale.setScalar(.7+r*.6);dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix)});m.computeBoundingSphere();root.add(m)});
 for(const p of paths)for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(!l)continue;const steps=Math.ceil(l/2);for(let k=0;k<steps;k++){const t=(k+.5)/steps,x=a[0]+(b[0]-a[0])*t,z=a[1]+(b[1]-a[1])*t;if(!contains(x,z))continue;const y=heightAt(x,z);if(!Number.isFinite(y))continue;box(3,.08,l/steps+.03,x,y+.04,z,stone).rotation.y=Math.atan2(b[0]-a[0],b[1]-a[1]);if(k%15===0){const bx=x+3*(b[1]-a[1])/l,bz=z-3*(b[0]-a[0])/l;if(contains(bx,bz)){const by=heightAt(bx,bz);if(Number.isFinite(by)){box(1.8,.12,.55,bx,by+.48,bz,wood);box(1.8,.5,.1,bx,by+.75,bz+.25,wood);for(const d of [-.65,.65])box(.12,.48,.45,bx+d,by+.24,bz,metal);}}}}}
 return root;
}
export function addFountain(THREE,parent,x,y,z){const g=new THREE.Group();g.position.set(x,y,z);for(const [r,h,cy,c] of [[3,.5,.25,0xb7b0a0],[2.7,.08,.54,0x399db1],[.35,1.8,1.1,0xb7b0a0]]){const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,h,48),new THREE.MeshStandardMaterial({color:c}));m.position.y=cy;g.add(m)}parent.add(g);return g;}
// Runtime activation and visual tests require actual park polygons, paths and terrain.
