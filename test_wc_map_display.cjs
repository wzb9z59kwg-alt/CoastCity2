const assert=require('node:assert/strict'),m=require('./wc_map_display.js');
const center={x:100,z:200};for(const [a,expected] of [[0,[0,100]],[Math.PI/2,[-100,0]],[Math.PI,[0,-100]],[Math.PI*1.5,[100,0]]]){
 const p=m.point(center.x,center.z-100,center,a,1,240,160,true);assert(Math.abs(p[0]-120-expected[0])<1e-8);assert(Math.abs(p[1]-80-expected[1])<1e-8);
 const f=m.point(center.x+Math.sin(a)*10,center.z+Math.cos(a)*10,center,a,1,240,160,true);assert(Math.abs(f[0]-120)<1e-8);assert(Math.abs(f[1]-70)<1e-8);
 const r=m.point(center.x-Math.cos(a)*10,center.z+Math.sin(a)*10,center,a,1,240,160,true);assert(Math.abs(r[0]-130)<1e-8);assert(Math.abs(r[1]-80)<1e-8);
}
const p=m.point(3,4,{x:0,z:0},Math.PI/2,2,240,160,false);assert.deepEqual(p,[126,88]);
assert.deepEqual(m.bounds([[[-397,-391],[209,389]],[[330,460],[2030,4430]]]),[-397,-391,2030,4430]);
const city=m.view(800,800,[-397,-391,209,389],.18),all=m.view(800,800,[-397,-391,2030,4430],.1);assert(city.zoom>5*all.zoom);
const calls=[],g=new Proxy({},{get:(o,k)=>typeof o[k]==='undefined'?((...a)=>calls.push([k,...a])):o[k],set:(o,k,v)=>(o[k]=v,true)});
for(const [dx,dy,x,y] of [[0,-1,120,12],[1,0,228,80],[0,1,120,148],[-1,0,12,80]]){assert.deepEqual(m.north(g,240,160,dx,dy),[x,y]);}
console.log('Geo heading cardinal projections, forward arrow, right side, north edge and city zoom passed');
