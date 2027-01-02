const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/wc_local_world.js','utf8'),start=src.indexOf('const WC_ARCH_FAMILIES'),end=src.indexOf('function wcLocalBox',start);
const c=vm.createContext({});vm.runInContext(src.slice(start,end)+';this.parts=wcLocalMassing;',c);
const layout=JSON.parse(fs.readFileSync(__dirname+'/wc_new_city_layout.json','utf8'));
let podiums=0,towers=0;
for(const f of layout.lots){
 const p=c.parts({...f,h:f.height});assert.equal(p[0].y,0);assert.equal(p[0].w,f.w);assert.equal(p[0].d,f.d);
 assert.equal(p[0].x,f.x);assert.equal(p[0].z,f.z);assert.equal(p[0].a,f.a);
 assert(Math.abs(p.at(-1).y+p.at(-1).h-f.height)<1e-6);
 // actual tile records use h, not layout.height
 const q=c.parts({...f,h:f.height});
 assert(Math.abs(q.at(-1).y+q.at(-1).h-f.height)<1e-6);
 if(f.height>=26&&q.length>=2&&!q[1].roofType){podiums++;assert(q[0].h>=9&&q[0].h<=15);assert(q[1].w<q[0].w&&q[1].d<q[0].d);assert(q[1].w>3.5&&q[1].d>3.5);assert.equal(q[1].y,q[0].h);}
 if(f.height>30)towers++;
}
assert.equal(layout.lots.length,1260);assert(towers>=90&&podiums>70);
console.log('PASS',layout.lots.length,'building footprints and heights preserved,',towers,'towers,',podiums,'streetwall podiums');
