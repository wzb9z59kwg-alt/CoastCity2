// Munich footprint collision helper; standalone, not yet wired into engine.
function collisionAPI(){
 function inside(p,r){let yes=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])yes=!yes;}return yes;}
 function distance2(p,a,b){const x=b[0]-a[0],z=b[1]-a[1],d=x*x+z*z,t=d?Math.max(0,Math.min(1,((p[0]-a[0])*x+(p[1]-a[1])*z)/d)):0;return (p[0]-a[0]-t*x)**2+(p[1]-a[1]-t*z)**2;}
 function hits(p,radius,rings){if(inside(p,rings[0])&&!rings.slice(1).some(r=>inside(p,r)))return true;return rings.some(r=>r.some((a,i)=>distance2(p,a,r[(i+1)%r.length])<=radius*radius));}
 function query(world,x,z,radius=0){if(!Number.isFinite(x)||!Number.isFinite(z)||!Number.isFinite(radius)||radius<0||radius>100)throw Error("Invalid collision query");const ids=new Set(),s=world.size;for(let i=Math.floor((x-radius)/s);i<=Math.floor((x+radius)/s);i++)for(let j=Math.floor((z-radius)/s);j<=Math.floor((z+radius)/s);j++)for(const id of world.chunks[`${i},${j}`]?.buildings??[])ids.add(id);return [...ids].filter(id=>hits([x,z],radius,world.buildings[id].rings));}
 return {query,hits};
}
module.exports=collisionAPI();
