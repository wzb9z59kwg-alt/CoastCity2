"""Install six additional Mint CC0 vehicle source meshes and their LODs in both play modes."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('more vehicle anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'function modelForCar(o){let levels=damageLevels(o);',JS+b'\nfunction modelForCar(o){let levels=damageLevels(o);')
    one(b'if(!levels.some(Boolean)&&!flat&&!burn)return wcRefCarModel(o)||carModels[o.kind];',b'const sourceModel=wcMoreVehicleModel(o);if(sourceModel)return sourceModel;if(!levels.some(Boolean)&&!flat&&!burn)return wcRefCarModel(o)||carModels[o.kind];')
    one(b'function wcRefCarFrame(){wcRefCarNear.clear();}',b'function wcRefCarFrame(){wcRefCarNear.clear();wcMoreVehicleFrame();}')
    one(b'draw(carModels[o.kind],o.x,.04,o.z,o.a,o.t)',b'draw(wcMoreVehicleModel(o)||carModels[o.kind],o.x,.04,o.z,o.a,o.t)')
    one(b"modelForCar=function(c){return c.ownedId==='coast-luxury'?wcLuxuryModel():c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);}",b"modelForCar=function(c){if(wcMoreSpecial[c.ownedId]){const source=wcMoreVehicleModel(c);if(source)return source;}return c.ownedId==='coast-luxury'?wcLuxuryModel():c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);}")
    return source

ROUTE_ANCHOR="        if path=='/assets/wc-original-v1.pack':"
ROUTE="""        if path.startswith('/assets/wc-morecar-'):
            import re
            match=re.fullmatch(r'/assets/wc-morecar-(black|classic|luxury|sport|hyper|van|sedan|suv)-(near|mid|tiny)-v1\\.bin',path)
            if not match:return self.respond(404,{'error':'Vehicle asset not found'})
            p=Path(__file__).with_name(('wc_reference_'+match.group(1) if match.group(1) in ('sedan','suv') and match.group(2)=='near' else 'wc_morecar_'+match.group(1)+'_'+match.group(2))+'.bin.gz')
            if not p.is_file():return self.respond(503,{'error':'Vehicle source asset missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Encoding','gzip')
            self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
"""
