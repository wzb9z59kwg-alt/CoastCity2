"""Install vehicle visuals into assembled game HTML before revision/cache calculation."""
from pathlib import Path
JS = Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:
            raise ValueError(f'vehicle patch anchor count {source.count(old)}: {old[:80]!r}')
        source=source.replace(old,new,1)
    replace(b'uniform vec3 eye,tint,sky;', b'uniform vec3 eye,tint,sky;uniform float wcVehicleTint;')
    replace(b'vec4 wcHumanPixel=vec4(1.);', b'vec3 wcSurfaceTint=(wcVehicleTint>.5&&!(M>2.5&&M<3.5))?vec3(1.):tint;vec4 wcHumanPixel=vec4(1.);')
    source=source.replace(b'C*tint', b'C*wcSurfaceTint')
    replace(b'const model=opaque.upload();model.cc99Vertices=raw;', b'const model=opaque.upload();model.wcVehicle=true;model.cc99Vertices=raw;')
    replace(b"gl.uniform3fv(U.tint,t);gl.uniform2f(U.bend", b"gl.uniform3fv(U.tint,t);gl.uniform1f(U.wcVehicleTint,m.wcVehicle?1:0);gl.uniform2f(U.bend")
    replace(b"'eye','tint','sky','light'", b"'eye','tint','wcVehicleTint','sky','light'")
    replace(b"function cc12SportModel(id){", JS+b"\nfunction cc12SportModel(id){")
    replace(b'const mat=j===0||j===1||j===9?0:3;b.tri(A,B,C,mat?paint:carbon',b'if(j===5&&i>=3&&i<=5)continue;const mat=j===0||j===1||j===9?0:3;b.tri(A,B,C,mat?paint:carbon')
    replace(b'panel(.045,.955,glass,4.0);',b'panel(.045,.955,glass,[4.02,4.04,4.01,4.03][i]);')
    replace(b'b.quad(hi[3],hi[2],hi[1],hi[0],bolide?carbon:paint,bolide?0:3);',
      b'b.quad(hi[3],hi[2],hi[1],hi[0],bolide?carbon:paint,bolide?0:3);\n b.box(0,.35,-.10,1.28,.07,1.45,carbon);for(const x of [-.31,.31]){b.box(x,.43,-.10,.47,.12,.48,carbon);b.ell(x,.57,-.15,.22,.06,.24,[.19,.20,.21],8,4);b.box(x,.51,-.32,.46,.38,.11,carbon);b.ell(x,.94,-.36,.13,.09,.07,carbon,8,4);}b.box(0,.56,.43,1.24,.15,.24,carbon);b.ell(-.30,.76,.42,.15,.15,.028,carbon,10,5);')
    replace(b'const m=b.upload();m.cc99Vertices=new Float32Array(b.v);cc12CarMeshes.set(id,m);return m;', b'const m=wcVehicleUpload(b);cc12CarMeshes.set(id,m);return m;')
    replace(b"modelForCar=function(c){return c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);};",
      b"if(!releaseCatalog.some(c=>c.id==='coast-luxury'))releaseCatalog.push({id:'coast-luxury',name:'Royal Grand',price:60000,kind:1,t:[.16,.18,.21],label:'Luxuslimousine',speed:230/3.6,accel:1.55,steer:.90});\nmodelForCar=function(c){return c.ownedId==='coast-luxury'?wcLuxuryModel():c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);};")
    replace(b'if(vehicleEntry?.c===o&&vehicleEntry.models){let m=vehicleEntry.models;', b"if(vehicleEntry?.c===o&&vehicleEntry.models&&!['coast-luxury','coast-lambo','coast-bolide'].includes(o.ownedId)){let m=vehicleEntry.models;")
    replace(b"for(const key of ['coast-lambo','coast-bolide'])",b"for(const key of ['coast-lambo','coast-bolide','coast-luxury'])")
    replace(b'art.innerHTML=bolide?',b'''art.innerHTML=key==='coast-luxury'?'<svg viewBox="0 0 220 70" width="100%"><path d="M8 49L16 32L56 30L68 16L150 16L174 31L208 33L214 53L8 53Z" fill="#404650"/><path d="M70 18H149L169 31H60Z" fill="#97aebe"/><path d="M200 34H210V48H200Z" fill="#ccc"/><circle cx="49" cy="53" r="13" fill="#181a20" stroke="#b3b6bc" stroke-width="4"/><circle cx="174" cy="53" r="13" fill="#181a20" stroke="#b3b6bc" stroke-width="4"/></svg>':bolide?''')
    return source
