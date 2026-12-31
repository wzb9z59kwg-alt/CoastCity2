"""Install source game prop visuals into both generated variants; no gameplay rule changes."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('reference gear anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'const carriedEquipment=(()=>{',JS+b'\nconst carriedEquipment=(()=>{')
    one(b'draw(carriedEquipment[armed],p.x,h,p.z,a,white,bodyScale,0,',b'draw(wcRefGearFor(armed,p),p.x,h,p.z,a,white,bodyScale,0,')
    one(b'drawFn(carriedEquipment[equipped].wcCarryMesh,tx,',b'drawFn(wcRefGearFor(equipped,p).wcCarryMesh,tx,')
    one(b'ccLoadoutOn()&&carriedEquipment.includes(mesh)',b'ccLoadoutOn()&&(carriedEquipment.includes(mesh)||wcRefGearMeshIs(mesh))')
    one(b'draw(m.grenade,g.x,g.y,g.z,now*.008);',b'draw(wcRefThrownGear(m.grenade),g.x,g.y,g.z,now*.008);')
    return source

ROUTE_ANCHOR="        if path=='/assets/wc-original-v1.pack':"
ROUTE="""        if path in ('/assets/wc-refprop-pistol-v1.bin','/assets/wc-refprop-long-v1.bin','/assets/wc-refprop-throw-v1.bin'):
            name=path.removeprefix('/assets/wc-refprop-').removesuffix('-v1.bin')
            p=Path(__file__).with_name('wc_refprop_'+name+'.bin.gz')
            if not p.is_file():return self.respond(503,{'error':'Reference prop asset missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Encoding','gzip')
            self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
"""
