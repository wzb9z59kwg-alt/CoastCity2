"""Install source UV atlas vehicle rendering after the current source/damage vehicle patches."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).parent
KEYS=('black','classic','luxury','sport','hyper','van','sedan','suv')
def asset_revision(key):
    # Immutable browser cache key tracks actual bytes, including future mid
    # or tiny UV LOD assets. A repaired atlas never silently reuses old paint.
    h=hashlib.sha256()
    for name in ('wc_texcar_'+key+'.webp','wc_texcar_'+key+'_near.bin.gz','wc_texcar_'+key+'_mid.bin.gz','wc_texcar_'+key+'_tiny.bin.gz'):
        p=HERE/name
        if p.is_file():h.update(p.read_bytes())
    return h.hexdigest()[:20]
JS=('const wcTexCarAssetRev='+json.dumps({k:asset_revision(k) for k in KEYS},separators=(',',':'))+';\n').encode()+Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('source texture anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'float wcRangeFog=0.;',b'''// Source vehicle atlas: RGB contains the original diffuse details with neutralized paint only.
 // Encoded alpha <=.5 is paint mask; >.5 is the independent pane mask.
 bool wcTexCar=C.b<-.50&&C.b> -1.10&&((M>=0.&&M<4.045)||(M>35.44&&M<35.50));
 vec4 wcTexCarSample=vec4(1.,1.,1.,.5);
 bool wcTexCarPane=M>4.006&&M<4.045;
 if(wcTexCar){wcTexCarSample=texture2D(wcHumanTex,C.xy);
  bool glassPixel=wcTexCarSample.a>.75;
  if(wcTexCarPane!=glassPixel)discard;
 }
 float wcRangeFog=0.;''')
    one(b'vec3 col=wcLeafBase*wcHumanPixel.rgb,n=normalize(N);',b'vec3 col=wcTexCar?wcTexCarSample.rgb*clamp(-C.b,.55,1.):wcLeafBase*wcHumanPixel.rgb,n=normalize(N);')
    one(b'if(M>2.5&&M<3.5){col=wcP4Paint(C*wcSurfaceTint,n,normalize(eye-P),localP,wet);}',b'''if(wcTexCar){
 // Sampled solid paint mask only: source tyres, lamps, grille, chrome and normal trim retain source color.
 float mask=clamp((.50-wcTexCarSample.a)/.375,0.,1.);float wear=clamp(-C.b,.55,1.);
 if(mask>.003){vec3 albedo=wcTexCarSample.rgb*tint*wear;vec3 painted=mix(albedo,wcP4Paint(albedo,n,normalize(eye-P),localP,wet),.70);col=mix(col,painted,mask);}
 }else if(M>2.5&&M<3.5){col=wcP4Paint(C*wcSurfaceTint,n,normalize(eye-P),localP,wet);}''')
    one(b'col+=C*vec3(.09,.065,.038)*pool;',b'col+=(wcTexCar?wcTexCarSample.rgb:C)*vec3(.09,.065,.038)*pool;')
    one(b'if(M>35.44&&M<35.50){float wheelZ=localP.z<0.?-1.34:1.34;float angle=atan(localP.y-.355,localP.z-wheelZ);float tread=1.-smoothstep(.06,.17,abs(fract(angle*12.+abs(localP.x)*21.)-.5));float df=1.-smoothstep(4.,15.,dist);col*=1.-.34*tread*df*(1.-abs(n.x));col+=vec3(.012)*df*noise2(localP.yz*140.);}',b'''if(M>35.44&&M<35.50){
 // The authored UV has its real tread and sidewall lettering. Never stamp a
 // guessed 1.34m axle / .355m radius pattern onto any source tire.
 if(wcTexCar){vec3 rubberV=normalize(eye-P),rubberH=normalize(rubberV+normalize(sunDirection)+vec3(.00001));
  float rubberNH=max(0.,dot(n,rubberH)),rubberNL=max(0.,dot(n,sunDirection));
  float rubberSpec=rubberNH*rubberNH;rubberSpec*=rubberSpec;rubberSpec*=rubberSpec;
  col=col*(1.-wet*.10)+vec3(.028,.027,.025)*rubberSpec*rubberNL*light*(1.+wet*.55);
 }else{float wheelZ=localP.z<0.?-1.34:1.34;float angle=atan(localP.y-.355,localP.z-wheelZ);float tread=1.-smoothstep(.06,.17,abs(fract(angle*12.+abs(localP.x)*21.)-.5));float df=1.-smoothstep(4.,15.,dist);col*=1.-.34*tread*df*(1.-abs(n.x));col+=vec3(.012)*df*noise2(localP.yz*140.);}
}''')
    # Candidate pane triangles are drawn in two mutually exclusive pixel mask passes.
    # Preserve raw/interactions mesh once; duplicate GPU submission only for source pane-frame triangles.
    one(b'for(let i=0;i<b.v.length;i+=30){const m=b.v[i+9];(m>4.006&&m<4.045?glass:opaque).v.push(...b.v.slice(i,i+30));}',b'''for(let i=0;i<b.v.length;i+=30){
  const m=b.v[i+9],row=b.v.slice(i,i+30),pane=m>4.006&&m<4.045;
  if(pane){glass.v.push(...row);if(row[8]<-.50){row[9]=row[19]=row[29]=0;opaque.v.push(...row);}}
  else opaque.v.push(...row);
 }''')
    one(b'gl.uniform1f(U.wcVehicleTint,m.wcVehicle?1:0);',b'gl.uniform1f(U.wcVehicleTint,m.wcVehicle?1:0);if(m.wcSourceTexture)wcTexCarBind(m);')
    one(b'function wcMorePump(){',JS+b'\nfunction wcMorePump(){')
    one(b"fetch('/assets/wc-morecar-'+next.key+'-'+next.level+'-v1.bin').then(r=>{\n  if(!r.ok)throw Error('source car HTTP '+r.status);return r.arrayBuffer();\n }).then(data=>{",b"wcTexCarFetch(next.key,next.level).then(data=>{")
    one(b'wcMoreVehicleDecode(data,next.key,next.level)',b'(data.ref?wcTexCarDecode(data,next.key):wcMoreVehicleDecode(data,next.key,next.level))')
    one(b'wcMoreFailures.set(next.id,wcMoreTick+1800);',b"wcMoreFailures.set(next.id,wcMoreTick+(e.message==='source texture cache budget'?180:1800));")
    return source

ROUTE_ANCHOR="        if path=='/assets/wc-original-v1.pack':"
ROUTE="""        if path.startswith('/assets/wc-texcar-'):
            import re
            match=re.fullmatch(r'/assets/wc-texcar-(black|classic|luxury|sport|hyper|van|sedan|suv)(-near)?-v1\\.(webp|bin)',path)
            if not match or (match.group(2) is not None)!=(match.group(3)=='bin'):
                return self.respond(404,{'error':'Original UV car asset not found'})
            key=match.group(1);binary=match.group(3)=='bin'
            p=Path(__file__).with_name('wc_texcar_'+key+('_near.bin.gz' if binary else '.webp'))
            if not p.is_file():return self.respond(503,{'error':'Original UV source asset missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','application/octet-stream' if binary else 'image/webp')
            if binary:self.send_header('Content-Encoding','gzip')
            self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
"""
