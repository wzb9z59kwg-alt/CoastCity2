"""Source-preserving fictional license plate graphics, measured from authored models."""
from pathlib import Path
import json
HERE=Path(__file__).parent
GEO=json.loads((HERE/'wc_sv_plate_geometry.json').read_text())
# Original geometric plate lettering. Continuous stroke distance gives a
# legible non-pixelated plate even during close camera inspection; no glyph atlas.
PATHS=[
[[(.18,.16),(.30,.08),(.54,.08),(.66,.16),(.66,.84),(.54,.92),(.30,.92),(.18,.84),(.18,.16)]],
[[(.27,.23),(.44,.08),(.44,.92)],[(.25,.92),(.64,.92)]],
[[(.18,.20),(.29,.09),(.53,.09),(.65,.19),(.65,.37),(.18,.88),(.18,.92),(.66,.92)]],
[[(.18,.09),(.57,.09),(.66,.19),(.66,.39),(.55,.50),(.33,.50)],[(.55,.50),(.66,.61),(.66,.82),(.56,.92),(.18,.92)]],
[[(.57,.08),(.18,.62),(.18,.67),(.70,.67)],[(.57,.08),(.57,.92)]],
[[(.66,.08),(.18,.08),(.18,.48),(.56,.48),(.66,.60),(.66,.82),(.56,.92),(.18,.92)]],
[[(.63,.09),(.29,.09),(.18,.21),(.18,.82),(.29,.92),(.55,.92),(.66,.82),(.66,.59),(.55,.49),(.18,.49)]],
[[(.17,.09),(.67,.09),(.37,.92)]],
[[(.28,.09),(.56,.09),(.66,.19),(.66,.39),(.55,.50),(.29,.50),(.18,.39),(.18,.19),(.28,.09)],[(.29,.50),(.18,.61),(.18,.82),(.29,.92),(.56,.92),(.66,.82),(.66,.61),(.55,.50)]],
[[(.18,.91),(.55,.91),(.66,.79),(.66,.20),(.55,.09),(.29,.09),(.18,.20),(.18,.43),(.29,.53),(.66,.53)]],
[[(.66,.13),(.55,.08),(.27,.08),(.18,.19),(.18,.39),(.29,.50),(.55,.50),(.66,.61),(.66,.81),(.55,.92),(.27,.92),(.18,.86)]], # S
[[(.13,.08),(.40,.92),(.47,.92),(.73,.08)]], # V
]
def shader():
 rows=[]
 for i,paths in enumerate(PATHS):
  pairs=[(a,b) for path in paths for a,b in zip(path,path[1:])]
  stmt=''.join(f'd=min(d,wcSVStroke(p,vec2({a[0]:.3f},{a[1]:.3f}),vec2({b[0]:.3f},{b[1]:.3f})));' for a,b in pairs)
  rows.append(('if' if i==0 else 'else if')+f'(ch<{i+.5:.1f}){{'+stmt+'}')
 return """uniform vec4 wcSVPlateDigits;uniform float wcSVPlateLast;
float wcSVStroke(vec2 p,vec2 a,vec2 b){vec2 q=b-a;return length((p-a)-q*clamp(dot(p-a,q)/dot(q,q),0.,1.));}
float wcSVGlyph(float ch,vec2 cell){
 vec2 p=vec2(cell.x*.84,cell.y);float d=10.;"""+''.join(rows)+"""
 return 1.-smoothstep(.043,.068,d);
}
vec3 wcSVPlateColor(vec2 uv){
 vec3 paper=vec3(.91,.93,.95),ink=vec3(.018,.021,.027);
 float x=(uv.x-.045)/.91*8.,y=(.82-uv.y)/.64;
 if(x<0.||x>=8.||y<0.||y>=1.)return paper;
 float slot=floor(x),u=(fract(x)-.10)/.8;if(slot>1.5&&slot<2.5||u<0.||u>=1.)return paper;
 float ch=slot<.5?10.:slot<1.5?11.:slot<3.5?wcSVPlateDigits.x:slot<4.5?wcSVPlateDigits.y:slot<5.5?wcSVPlateDigits.z:slot<6.5?wcSVPlateDigits.w:wcSVPlateLast;
 return mix(paper,ink,wcSVGlyph(ch,vec2(u,y)));
}
"""
def apply(source):
 def one(a,b,n=1):
  nonlocal source
  if isinstance(a,str):a=a.encode()
  if isinstance(b,str):b=b.encode()
  if source.count(a)!=n:raise RuntimeError('SV plate anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b)
 one('function wcMoreVehicleDecode(raw,key,level){','const wcSVPlateGeometry='+json.dumps(GEO,separators=(',',':'))+';\n'+(HERE/'wc_sv_plates.js').read_text()+'\nfunction wcMoreVehicleDecode(raw,key,level){')
 # Mark only the originally authored plate faces in both decode formats.
 one('const model=wcMoreUploadFitted(b,key,count*3);model.wcMoreKey=key;','wcSVPlateTag(b,key,level);const model=wcMoreUploadFitted(b,key,count*3);model.wcMoreKey=key;')
 one('const model=wcMoreUploadFitted(b,key,count*3);\n model.wcMoreKey=key;','wcSVPlateTag(b,key,level);const model=wcMoreUploadFitted(b,key,count*3);\n model.wcMoreKey=key;')
 # Use the per-vehicle registration on each actual shared-source model draw,
 # including damage variants; no texture objects/memory proportional to cars.
 one('return source?wcMoreDamageModel(c,source):null;','const m=source?wcMoreDamageModel(c,source):null;if(m)m.wcSVPlate=wcSVPlateFor(c);return m;')
 one('if(m.wcSourceTexture)wcTexCarBind(m);wcMoreBindWheelFit(m);','if(m.wcSourceTexture)wcTexCarBind(m);wcSVPlateBind(m);wcMoreBindWheelFit(m);')
 one('varying mediump vec2 wcHumanTexUV;uniform sampler2D wcHumanTex;','varying mediump vec2 wcHumanTexUV;uniform sampler2D wcHumanTex;'+shader())
 one('if(M<=-8.&&M>-9.){','if(abs(M-38.125)<.015&&abs(C.b-.25)<.005){vec3 n=normalize(N);float l=.35+.55*light+.10*max(0.,dot(n,normalize(vec3(.25,.9,.3))));gl_FragColor=vec4(wcP4Output(wcSVPlateColor(C.xy)*l),1.);return;}if(M<=-8.&&M>-9.){')
 # Owned vehicles' explicit stable registration travels in their existing
 # locally-saved state; actual same object remains unchanged on ownership.
 one('v.fuel=o.fuel??100;','v.fuel=o.fuel??100;v.wcSVPlate=wcSVPlateFor(o);',2)
 one('ownedId:id,damage:v.damage,panelDamage:v.panelDamage.slice(),fuel:v.fuel','ownedId:id,damage:v.damage,panelDamage:v.panelDamage.slice(),fuel:v.fuel,wcSVPlate:v.wcSVPlate')
 return source
