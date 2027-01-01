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
    # Keep visual attachments in the same display transform as the character body.
    one(b'function showEquipment(m,p,x,y,z,a,amount,elapsed,drawFn){',b'function showEquipment(m,p,x,y,z,a,amount,elapsed,drawFn,size=unit){')
    one(b'const tx=x+c*(h[0]-pivot[0])+q*(h[2]-pivot[2]),tz=z-q*(h[0]-pivot[0])+c*(h[2]-pivot[2]);',b'const tx=x+c*(h[0]*size[0]-pivot[0])+q*(h[2]*size[2]-pivot[2]),tz=z-q*(h[0]*size[0]-pivot[0])+c*(h[2]*size[2]-pivot[2]);const attachmentY=y+(m?.wcPresentationLift||0)+h[1]*size[1]-pivot[1],visual=wcRefGearDisplay(equipped,p);if(!visual)return;')
    one(b'drawFn(carriedEquipment[equipped].wcCarryMesh,tx,y+h[1]-pivot[1],tz,a+angles[1],white,unit,angles[0]',b'const propSize=wcRefGearVisualSize(equipped,size),displayPivot=WCHumanV3.carryRotate([.265*propSize[0],.82*propSize[1],.055*propSize[2]],angles),dx=pivot[0]-displayPivot[0],dz=pivot[2]-displayPivot[2];drawFn(visual,tx+c*dx+q*dz,attachmentY+pivot[1]-displayPivot[1],tz-q*dx+c*dz,a+angles[1],white,propSize,angles[0]')
    one(b'own?performance.now()-recoilAt:Infinity,oldDraw);',b'own?performance.now()-recoilAt:Infinity,oldDraw,size);')
    one(b'y+h[1]*size[1],z-q*h[0]*size[0]',b'y+(m?.wcPresentationLift||0)+h[1]*size[1],z-q*h[0]*size[0]')
    one(b'/* No back-mounted inventory in the alternate player draw. */',b'''/* No back-mounted inventory in the alternate player draw. */
   if(active()&&ccLoadoutOn()){
    const held=ccHeld(player,character?.[3]||0,tilt),visualModel=m&&(m.wcHumanV3||!failed)?m:null;
    if(held>0&&held<4)showEquipment(visualModel,player,x,y,z,a,gestureAmount,Infinity,draw,size);
    else if(held>=4&&held<=5)ccHandExtra(held,visualModel,x,y,z,a,size,gestureAmount,draw);
   }''')
    one(b'ccLoadoutOn()&&carriedEquipment.includes(mesh)',b'ccLoadoutOn()&&(carriedEquipment.includes(mesh)||wcRefGearMeshIs(mesh))')
    one(b'const pivot=WCHumanV3.carryRotate([.265,.82,.055],angles);',b'const pivot=WCHumanV3.carryRotate([.265*size[0],.82*size[1],.055*size[2]],angles);')
    one(b'const carryMix=clamp(m?.carryMix||0,0,1),angles=WCHumanV3.carryAngles(!!m?.wcHumanV3).map(v=>v*carryMix);',b'const carryMix=clamp(m?.carryMix||0,0,1),angles=wcRefGearRestAngles(equipped,WCHumanV3.carryAngles(!!m?.wcHumanV3).map(v=>v*carryMix),amount>.5?0:carryMix);')
    one(b'drawFn(ccHandGear[i],x+c*h[0]*size[0]+q*h[2]*size[2],y+(m?.wcPresentationLift||0)+h[1]*size[1],z-q*h[0]*size[0]+c*h[2]*size[2],a,white,size);',b'const decorative=wcRefGearRestAngles(i,[0,0],amount>.5?0:1);drawFn(wcRefHeldExtra(i,ccHandGear[i]),x+c*h[0]*size[0]+q*h[2]*size[2],y+(m?.wcPresentationLift||0)+h[1]*size[1],z-q*h[0]*size[0]+c*h[2]*size[2],a+decorative[1],white,wcRefGearVisualSize(i,size),decorative[0]);')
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
