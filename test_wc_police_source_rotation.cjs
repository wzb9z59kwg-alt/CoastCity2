// Actual emitted main source role selection; five verified source families,
// no geometry/traffic fallback and no Peaceful dispatcher. Existing real
// road/collision event unit uses 005 and continues to verify actual spawn.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');const src=fs.readFileSync(process.argv[2],'utf8'),a=src.indexOf('function wcPoliceSourceKey(){'),b=src.indexOf('function wcPoliceSnapshot',a);
if(src.includes('wcAuthorSpecialAllowed=false')){assert(a<0,'Peaceful must not contain source police dispatcher');console.log('PASS Peaceful no police model rotation');process.exit(0)}
assert(a>=0&&b>a);const keys=['pursuit-saloon','police-suv','police-car','pursuit-coupe','car-073-sixties-patrol-car'];let loaded=new Set(),requests=[],fit=Object.fromEntries(keys.map(k=>[k,{}]));const c=vm.createContext({window:{wcAuthorRequestSpecial:k=>requests.push(k)},wcMoreSourceFits:fit,wcPoliceSerial:0,wcAuthorFamilyReady:k=>loaded.has(k)});vm.runInContext(src.slice(a,b)+'\nthis.choose=wcPoliceSourceKey;',c);
for(let i=0;i<30;i++){const k=keys[i%keys.length];c.wcPoliceSerial=i;loaded.clear();assert.equal(c.choose(),null);assert.equal(requests.at(-1),k);loaded.add(k);assert.equal(c.choose(),k)}console.log('PASS 5 exact source police classes rotate only through callout request; no model-before-residency fallback');
