"""Bound exact streaming GPU uploads, without changing source geometry or quality."""
from pathlib import Path
JS=Path(__file__).with_name('wc_geo_upload_queue.js').read_bytes()+b'\n'
def apply(source):
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        if source.count(a)!=1:raise RuntimeError('Geo upload anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'function wcFurnitureBatch(cell,key,items){',JS+b'function wcFurnitureBatch(cell,key,items){')
    one(' t.wcFurnitureCells=null;\n}', ' for(const c of t.wcFurnitureCells||[])wcFurniturePending.delete(c);\n t.wcFurnitureCells=null;\n}')
    one('if(tiny||builds>0){if(!tiny)builds--;mesh=wcFurnitureBatch(cell,key,items);}', 'if(tiny||builds>0){if(!tiny)builds--;mesh=wcFurnitureBatchDemand(cell,key,items,d);if(!mesh)for(const [a,meta] of items)wcFurnitureIndividual(a,meta);}')
    one('mesh=wcFurnitureBatch(cell,fallbackKey,fallback);','mesh=wcFurnitureBatchDemand(cell,fallbackKey,fallback,d);if(!mesh)for(const [a,meta] of fallback)wcFurnitureIndividual(a,meta);')
    one("return true;}return false;\n}\nfunction wcRegisterStreetFurniture", "return true;}return allowUpload&&wcFurniturePump();\n}\nfunction wcRegisterStreetFurniture")
    # Exact facility VBO is uploaded in bounded chunks and is not published
    # until all bytes are resident. Keep synchronous standalone tests intact.
    one('return wcFacilityUpload(out);\n}\n\n// Loading one original facility tile', 'return await wcFacilityUploadProgressive(out,valid);\n}\n\n// Loading one original facility tile')
    # Human textures share existing per-frame cold body/model budget. The
    # original direct upload remains available if cropped image bitmap is
    # unsupported, or for noninteractive tools that do not call beginFrame.
    one('const coldFull=[];', 'const coldFull=[],coldImages=[];let coldImageBusy=false;')
    one('try{next.entry.model=upload(next.o);evict();next.resolve();}catch(e){next.reject(e);}}','try{next.entry.model=upload(next.o);evict();next.resolve();}catch(e){next.reject(e);}}else if(coldImages.length&&!coldImageBusy){lodBudget=1;wcHumanImageStep();}')
    a=b'const el=new Image();el.onload=()=>{try{const {gl}=gpu;t.texture=gl.createTexture();'
    p=source.index(a);q=source.index(b';el.onerror=',p)
    old=source[p:q]
    new=b'''
  if(coldActive){coldImages.push({t,path,el:null,y:0,texture:null});return t;}
  const el=new Image();el.onload=()=>wcHumanImageDirect(t,el)'''
    source=source[:p]+new+source[q:]
    marker=b' function image(path){'
    code=Path(__file__).with_name('wc_geo_human_atlas_queue.js').read_bytes()
    if b'LINEAR_MIPMAP_LINEAR' in old and b'generateMipmap' in old:code=code.replace(b'/*WC_HUMAN_MIP_POLICY*/false',b'/*WC_HUMAN_MIP_POLICY*/true')
    one(marker,b'\n'+code+b'\n'+marker)
    return source
