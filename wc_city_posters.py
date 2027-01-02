"""Late optional San Velora poster feature, preserving other source shader patches."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).parent
MANIFEST=json.loads((HERE/'wc_city_posters_manifest.json').read_text())
ASSET=(HERE/MANIFEST['atlas']).read_bytes()
assert hashlib.sha256(ASSET).hexdigest()==MANIFEST['sha256']
PATH='/assets/wc-city-posters-'+MANIFEST['sha256'][:16]+'.webp'
JS=(f'const WC_POSTER_URL={json.dumps(PATH)};const WC_POSTER_ART='+json.dumps([{k:r[k] for k in ('width','height','uv')} for r in MANIFEST['sources']],separators=(',',':'))+';\n').encode()+Path(__file__).with_suffix('.js').read_bytes()
def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('city poster anchor '+repr(a[:100])+' x '+str(source.count(a)))
  source=source.replace(a,b,1)
 one(b'function* wcLocalBuildSteps(t,uploaded=[]){',JS+b'\nfunction* wcLocalBuildSteps(t,uploaded=[]){')
 one(b'// Grass always uses the same road, sidewalk, building and water mask as this tile.',b'if(wcLocalNewCityActive())yield* wcPosterBuildSteps(t,near,uploaded);\n // Grass always uses the same road, sidewalk, building and water mask as this tile.')
 one(b'for(const m of t.meshes){if(m.wcFacility&&shadow',b'for(const m of t.meshes){if(m.wcCityPoster)continue;if(m.wcFacility&&shadow')
 one(b'wcFurnitureDrawTile(t,eye,shadow,newCity);',b'wcFurnitureDrawTile(t,eye,shadow,newCity);wcPosterDrawTile(t,eye,shadow);')
 one(b'vec3 wcLeafBase=wcTreeCard||wcGrassCard?wcTreeSample.rgb:C;',b'''bool wcCityPoster=M>-60.5&&M<-59.5;vec4 wcPosterPixel=vec4(1.);
 if(wcCityPoster){wcPosterPixel=texture2D(wcHumanTex,C.xy);if(wcPosterPixel.a<.42)discard;}
 vec3 wcLeafBase=wcCityPoster?wcPosterPixel.rgb:(wcTreeCard||wcGrassCard?wcTreeSample.rgb:C);''')
 # The shared façade lighting/near lamp and atmosphere still execute. No new
 # shader sampler, no new light pass and no UV effect on other material tags.
 one(b'if(wcBakedFacade){',b'''if(wcCityPoster){
 wcFaceAlbedo=wcPosterPixel.rgb;
 col=wcUrbanBRDF(wcFaceAlbedo,n,normalize(eye-P),normalize(sunDirection),.93,0.,.86,sunVisibility(P,normalize(N)));
 }else if(wcBakedFacade){''')
 return source

def route(path):
 if path==PATH:return ASSET
 return None
