"""Optional compact source UV mid LOD extension, apply after wc_texcar.apply.
No additional atlas allocation for mid-only vehicles: upgrade mid when its near atlas is already resident."""
from pathlib import Path
import json
COUNTS={x['key']:x['triangles'] for x in json.loads(Path(__file__).with_name('wc_texcar_mid_manifest.json').read_text())}
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('source texture mid anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'if(wcTexCarPane!=glassPixel)discard;',b'if(wcTexCarPane&&!glassPixel)discard;else if(!wcTexCarPane&&abs(M-.45)<.004&&glassPixel)discard;')
    one(b'row[9]=row[19]=row[29]=0;opaque.v.push(...row);',b'row[9]=row[19]=row[29]=.45;opaque.v.push(...row);')
    one(b'const wcTexCarTextures=new Map();',('const wcTexCarMidCounts='+json.dumps(COUNTS,separators=(',',':'))+';\n').encode()+b'const wcTexCarTextures=new Map();')
    one(b'function wcTexCarDecode(pack,key){\n const d=new DataView(pack.data),count=wcTexCarCounts[key],ext=count*3*15,cab=d.byteLength-ext;',b"function wcTexCarDecode(pack,key,level='near'){\n const d=new DataView(pack.data),count=(level==='mid'?wcTexCarMidCounts:wcTexCarCounts)[key],ext=count*3*15,cab=d.byteLength-ext;")
    one(b"model.wcMoreKey=key;model.wcMoreLevel='near';model.wcMoreExteriorVertices=count*3;",b"model.wcMoreKey=key;model.wcMoreLevel=level;model.wcMoreExteriorVertices=count*3;")
    one(b"return get('/assets/wc-morecar-'+key+'-'+level+'-v1.bin');",b"""if(level==='mid'&&wcTexCarMidCounts[key]){
  let ref=wcTexCarTextures.get(key);
  // Closest Performance traffic may load the compact original UV mesh and
  // its source atlas without needing the expensive 19k-triangle near mesh.
  if(ref?.texture||wcTexCarDriverKey()===key||(typeof wcMorePriorityKeys!=='undefined'&&wcMorePriorityKeys.has(key))||(typeof quality==='number'&&(quality<2||fps<25))){
   try{
    ref=ref?.texture?ref:await wcTexCarAtlas(key);
    const rev=typeof wcTexCarAssetRev==='undefined'?'':'?v='+wcTexCarAssetRev[key];
    const data=await get('/assets/wc-texcar-'+key+'-mid-v1.bin'+rev);if(ref.texture)return {data,ref};
   }catch(e){wcMoreFailures.set(key+'-mid',wcMoreTick+(e.message==='source texture cache budget'?180:1800));console.debug('Source UV mid fallback:',e.message);}
  }
 }
 return get('/assets/wc-morecar-'+key+'-'+level+'-v1.bin'+(['hyper','sport','black','luxury'].includes(key)&&typeof wcTexCarAssetRev!=='undefined'?'?v='+wcTexCarAssetRev[key]:''));""")
    # Upgrade legacy mid buffer when current player's near asset is ready, not from scratch for distant cars.
    one(b'function wcMorePump(){',b"""function wcTexCarQueueMid(key){
 const id=key+'-mid',v=wcMoreCache.get(id),own=typeof wcTexCarDriverKey==='function'&&wcTexCarDriverKey()===key;
 if(!wcTexCarMidCounts[key]||!v||v.model.wcSourceTexture||!(own||wcTexCarTextures.get(key)?.texture||(typeof wcMorePriorityKeys!=='undefined'&&wcMorePriorityKeys.has(key))||(typeof quality==='number'&&(quality<2||fps<25)&&wcTexCarTextures.size<4))||wcMoreActive===id||wcMoreWanted.has(id)||(wcMoreFailures.get(id)||0)>wcMoreTick)return;
 if(own&&wcMoreWanted.size>=16){
  let victim=null;for(const [k,r] of wcMoreWanted)if(r.priority<10&&(!victim||r.priority<victim[1].priority||r.priority===victim[1].priority&&r.frame<victim[1].frame))victim=[k,r];
  if(victim)wcMoreWanted.delete(victim[0]);
 }
 if(wcMoreWanted.size<(own?16:8))wcMoreWanted.set(id,{key,level:'mid',priority:own?10:2,frame:wcMoreTick,upgrade:true});
}
function wcMorePump(){""")
    one(b'if(wcMoreCache.has(id)||wcMoreTick-v.frame>90){wcMoreWanted.delete(id);continue;}',b'if((wcMoreCache.has(id)&&!v.upgrade)||wcMoreTick-v.frame>90){wcMoreWanted.delete(id);continue;}')
    # Replace cached legacy mid only after successful real UV buffer upload.
    one(b"const decode=()=>{try{wcMoreCache.set(next.id,{model:(data.ref?wcTexCarDecode(data,next.key):wcMoreVehicleDecode(data,next.key,next.level)),frame:wcMoreTick});ok();}catch(e){fail(e);}};",b"""const decode=()=>{try{
 const model=data.ref?wcTexCarDecode(data,next.key,next.level):wcMoreVehicleDecode(data,next.key,next.level);
 const old=wcMoreCache.get(next.id)?.model;
 if(old&&old!==model){wcTexCarDeleteModel(old);}
 wcMoreCache.set(next.id,{model,frame:wcMoreTick});
 if(next.level==='near'&&model.wcSourceTexture)wcTexCarQueueMid(next.key);
 ok();
 }catch(e){fail(e);}};""")
    one(b'if(v){v.frame=wcMoreTick;wcMoreCache.delete(id);wcMoreCache.set(id,v);return v.model;}',b"if(v){v.frame=wcMoreTick;wcMoreCache.delete(id);wcMoreCache.set(id,v);if(level==='mid'&&!v.model.wcSourceTexture)wcTexCarQueueMid(key);return v.model;}")
    one(b'</div><footer id="releaseGuideFooter">',b'<p class="wcAssetCredit"><b>Fahrzeugmodell Hyper:</b> &bdquo;Free Bugatti Chiron&ldquo; von <a href="https://sketchfab.com/ALIEEEN">ALIEEEN</a>, <a href="https://sketchfab.com/3d-models/free-bugatti-chiron-374890e62c5a44e9a739ca638b6e0a18">Originalmodell</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Abgeleitet von <a href="https://github.com/freaxnx01/game-rhyflitzer/blob/main/assets/hyper.LICENSE.md">Rhyflitzer</a>; neue Spiel-LODs, Lackmaterialien, Fahrzeugsitze und Radachsen.</p><p class="wcAssetCredit"><b>Fahrzeugmodell Sport:</b> &bdquo;McLaren P1&ldquo; von <a href="https://sketchfab.com/hartwelkisaka">hartwelkisaka</a>, <a href="https://sketchfab.com/3d-models/mclaren-p1-e791b5aee5c6497c83994f4e5f1db84b">Originalmodell</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Abgeleitet von <a href="https://github.com/freaxnx01/game-rhyflitzer/blob/main/assets/mclaren.LICENSE.md">Rhyflitzer</a>; neue Spiel-LODs, Lackmaterialien, Fahrzeugsitze und Radachsen.</p><p class="wcAssetCredit"><b>Fahrzeugmodell Black:</b> &bdquo;Chevrolet Caprice Classic Sedan&ldquo; von <a href="https://sketchfab.com/popit228fm">popit228fm</a>, <a href="https://sketchfab.com/3d-models/chevrolet-caprice-classic-sedan-96200ce146014b858e2b284c123bbe42">Originalmodell</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Abgeleitet von <a href="https://github.com/freaxnx01/game-rhyflitzer/blob/main/assets/bulldog.LICENSE.md">Rhyflitzer</a>; neue Spiel-LODs, neutraler Lack, originales Serienfahrzeug ohne Rennanbauteile.</p><p class="wcAssetCredit"><b>Fahrzeugmodell Luxury:</b> &bdquo;Flagship Luxury Saloon&ldquo; von <a href="https://vinish.dev/free-3d-models/premium-vehicles">vinish.dev</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Originalmodell mit neuen kompakten Spiel-LODs, Originaltexturabtastung, dynamischem Lenkrad und Quell-Radachsen.</p></div><footer id="releaseGuideFooter">')
    return source

# Install this route before wc_texcar.ROUTE (which rejects unmatched /assets/wc-texcar- prefixes).
ROUTE_ANCHOR="        if path.startswith('/assets/wc-texcar-'):"
ROUTE="""        if path.startswith('/assets/wc-texcar-') and path.endswith('-mid-v1.bin'):
            import re
            match=re.fullmatch(r'/assets/wc-texcar-(black|classic|luxury|sport|hyper|van|sedan|suv)-mid-v1\\.bin',path)
            if not match:return self.respond(404,{'error':'Original UV car mid asset not found'})
            p=Path(__file__).with_name('wc_texcar_'+match.group(1)+'_mid.bin.gz')
            if not p.is_file():return self.respond(503,{'error':'Original UV car mid asset missing'})
            data=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Encoding','gzip')
            self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=31536000, immutable')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
            return
"""
