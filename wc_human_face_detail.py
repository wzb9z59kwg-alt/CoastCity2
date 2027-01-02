"""Distance-bounded microcontrast from the existing licensed Human V3 atlas.
No new art, sampler, vertex attributes or geometry. Preserve source hue/alpha,
separate eye surfaces, UVs and original character identity. Four adjacent
texture reads only on close full-resolution portrait fragments.
"""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('Face detail anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'uniform float wcHumanTexOn,wcHumanAlpha,wcHumanSkin;',b'uniform float wcHumanTexOn,wcHumanAlpha,wcHumanSkin;uniform vec4 wcHumanFaceDetail;')
    one(b'if(wcHumanAlpha>.5&&wcHumanPixel.a<.45)discard;}',b'''if(wcHumanAlpha>.5&&wcHumanPixel.a<.45)discard;
 // A model's own rest-space head height is measured once from source vertices.
 // Do not modify the source atlas or distant actors; maintain the original
 // alpha/cutout and dedicated eye material. Keep tiny source contrast only.
 if(wcHumanFaceDetail.w>.5&&shadowPass<.5&&wcHumanPixel.a>.92){
  vec3 wcPortraitToEye=eye-P;float wcPortraitDist2=dot(wcPortraitToEye,wcPortraitToEye);
  float wcPortraitMask=smoothstep(wcHumanFaceDetail.x-.32,wcHumanFaceDetail.x-.24,localP.y)*(1.-smoothstep(9.,36.,wcPortraitDist2));
  if(wcPortraitMask>.002){
   vec2 wcPortraitStep=wcHumanFaceDetail.yz*1.6;
   vec4 wcPortrait0=texture2D(wcHumanTex,wcHumanTexUV+vec2(wcPortraitStep.x,0.));
   vec4 wcPortrait1=texture2D(wcHumanTex,wcHumanTexUV-vec2(wcPortraitStep.x,0.));
   vec4 wcPortrait2=texture2D(wcHumanTex,wcHumanTexUV+vec2(0.,wcPortraitStep.y));
   vec4 wcPortrait3=texture2D(wcHumanTex,wcHumanTexUV-vec2(0.,wcPortraitStep.y));
   vec3 wcPortraitLum=vec3(.2126,.7152,.0722);
   float wcPortraitL=dot(wcHumanPixel.rgb,wcPortraitLum);
   float wcPortraitMean=dot((wcPortrait0.rgb+wcPortrait1.rgb+wcPortrait2.rgb+wcPortrait3.rgb)*.25,wcPortraitLum);
   // An alpha neighbour is often a cutout edge, not photographic texture detail.
   float wcPortraitOpaque=smoothstep(.84,.98,min(min(wcPortrait0.a,wcPortrait1.a),min(wcPortrait2.a,wcPortrait3.a)));
   float wcPortraitDelta=clamp(wcPortraitL-wcPortraitMean,-.065,.065);
   float wcPortraitGain=clamp(1.+.62*wcPortraitDelta/max(.13,wcPortraitL),.87,1.13);
   // Multiplicative luminance contrast preserves skin tones/melanin, lips, eye
   // colour and hair; prevent clipping or a white halo on bright texels.
   float wcPortraitPeak=max(max(wcHumanPixel.r,wcHumanPixel.g),wcHumanPixel.b);
   wcPortraitGain=min(wcPortraitGain,1./max(.001,wcPortraitPeak));
   wcHumanPixel.rgb*=mix(1.,wcPortraitGain,wcPortraitMask*wcPortraitOpaque);
  }
 }
}''')
    return source
