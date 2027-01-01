"""Keep the active-map player vehicle contact geometry and bounded road recovery."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Player vehicle contact anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # Match the authored renderer's actual availability, without loading or
    # swapping a model in the collision loop. Special native body meshes remain solid.
    one(b'function clearCar(c,x,z,a,impact=false){',b'''function wcVehicleCollisionPresent(o){
 if(!o)return false;
 if(o===car||o.geoOwned==='tank'||o.geoOwned==='flyer')return true;
 const k=o.wcSourceModel||o.wcGeoVehicleKey;
 return typeof wcAuthorNearReady!=='function'||!!k&&wcAuthorNearReady(k);
}
function clearCar(c,x,z,a,impact=false){''')
    one(b'other=cars.find(o=>o!==c&&cc101Blocks(c,test,o,impact));',b'other=cars.find(o=>o!==c&&(c!==car||wcVehicleCollisionPresent(o))&&cc101Blocks(c,test,o,impact));')
    one(b'if(impact&&c===car){let v=Math.abs(c.v-(other?.v||0)*Math.cos(c.a-(other?.a||0)));damageCar(c,v,wall||other);',b'if(impact&&c===car){let v=Math.abs(c.v-(other?.v||0)*Math.cos(c.a-(other?.a||0)));c.wcContactImpact=other?{other,clock,relative:Math.hypot(Math.sin(c.a)*c.v-Math.sin(other.a||0)*(other.v||0),Math.cos(c.a)*c.v-Math.cos(other.a||0)*(other.v||0))}:null;damageCar(c,v,wall||other);')
    one(b'if(!wcGeoSourceCollisionActive(c))return cars.find(o=>o!==c&&D(o,{x,z})<3.2&&boxHit(x,z,.9,o));',b'if(!wcGeoSourceCollisionActive(c))return cars.find(o=>o!==c&&wcVehicleCollisionPresent(o)&&D(o,{x,z})<3.2&&boxHit(x,z,.9,o));')
    one(b'if(o===c||Math.abs(o.x-x)>6||Math.abs(o.z-z)>6)continue;',b'if(o===c||!wcVehicleCollisionPresent(o)||Math.abs(o.x-x)>6||Math.abs(o.z-z)>6)continue;')
    # Classic's recovery previously queried legacy buildings during New City
    # driving, then jumped up to 3.2m. Native geographic hull retreat remains
    # the authority for geographic movement. Classic recovery is now a tiny
    # continuous step, only where every existing contact improves or clears.
    a=source.index(b'cc101Recover=function(c,dt,th){');b=source.index(b'const cc102Crash=cc84Crash;',a)
    prior=source[a:b]
    if b'Object.assign(c,p)' not in prior or b'3.2' not in prior:raise RuntimeError('Classic recovery anchor mismatch')
    source=source[:a]+b'''function wcClassicRecoveryContacts(c,test){
 const m=new Map(),add=(o,shape=o)=>{const d=cc101Depth(test,shape);if(d>1e-6)m.set(o,d);},r=Math.hypot(c.w,c.d)/2+1;
 for(const o of cc36Nearby(blocks,test.x,test.z,r))if((o.h??1)>.18)add(o);
 for(const o of cars)if(o!==c&&wcVehicleCollisionPresent(o)&&D(test,o)<8)add(o);
 for(const o of localProps(test.x,test.z,6))if((o.fixed||o.kind==='tree')&&o.y<1.6)add(o,cc101PropShape(o));
 for(const o of ccSignals().placed)if(o.brokenAt===null&&D(test,o)<5)add(o);
 return m;
}
cc101Recover=function(c,dt,th){
 if(window.wcV3GeoActive?.()||c!==car||mpPassenger||race||c.cc93Wreck||c.airborne||c.loop||(c.airY||0)>.2||Math.abs(th)<.1||Math.abs(c.v||0)>1.3){c.cc102Blocked=0;return;}
 const old=wcClassicRecoveryContacts(c,c);if(!old.size){c.cc102Blocked=0;return;}
 c.cc102Blocked=(c.cc102Blocked||0)+dt;if(c.cc102Blocked<.20)return;
 const heading=c.a+(th<0?Math.PI:0),step=Math.min(.075,Math.max(0,dt)*1.0);if(step<=0)return;
 const score=m=>Array.from(m.values()).reduce((a,b)=>a+b,0);let best=score(old),candidate=null;
 for(const d of [0,.5,-.5,1,-1,1.57,-1.57,2.3,-2.3,Math.PI]){
  const test={...c,x:c.x+Math.sin(heading+d)*step,z:c.z+Math.cos(heading+d)*step};
  if(!cc102Bounds(c,test.x,test.z))continue;
  const next=wcClassicRecoveryContacts(c,test);
  if([...next].some(([o,v])=>!old.has(o)||v>(old.get(o)||0)+1e-7))continue;
  const q=score(next);if(q<best-1e-6){best=q;candidate=test;}
 }
 if(candidate){c.x=candidate.x;c.z=candidate.z;c.v=0;c.cc77Heading=c.a;if(best<.001)c.cc102Blocked=0;}
};
'''+source[b:]
    # Classic's old stunt response used absolute player speed only. A light
    # bumper touch against a co-moving vehicle must not initiate an aerial launch.
    one(b'const test={x,z,a,w:c.w,d:c.d},other=cars.find(o=>o!==c&&overlaps(test,o)),wall=blocks.find(o=>overlaps(test,o));if(!other&&!wall)return false;',b'''const test={x,z,a,w:c.w,d:c.d},other=cars.find(o=>o!==c&&wcVehicleCollisionPresent(o)&&cc101Blocks(c,test,o,true)),wall=blocks.find(o=>(o.h??1)>.18&&Math.min(o.w||0,o.d||0)>.8&&cc101Blocks(c,test,o,true));if(!other&&!wall)return false;
 if(other&&!wall){const saved=c.wcContactImpact,relative=saved?.other===other&&saved.clock===clock?saved.relative:Math.hypot(Math.sin(a)*c.v-Math.sin(other.a||0)*(other.v||0),Math.cos(a)*c.v-Math.cos(other.a||0)*(other.v||0));if(relative<10)return false;}''')
    one(b'cars.some(o=>o!==c&&cc101Blocks(c,test,o,true));',b'cars.some(o=>o!==c&&wcVehicleCollisionPresent(o)&&cc101Blocks(c,test,o,true));')
    return source
