"""Mediump-safe window-only color seeds and authored source palette."""
# All integer products below stay under 2^10; power-of-two moduli preserve
# distinctions even when the fragment platform implements binary16 mediump.
# Leave the global scene noise/hash and every geometry/material mask alone.
PAIRS = (
    (b'float shadowDepth(vec4 t)', b'''float wcArchitecturalSeed(vec3 keys){
 vec3 k=mod(floor(keys+.5),vec3(32.));
 return (mod(k.x*7.+k.y*11.+k.z*13.,64.)+.5)/64.;
}
vec3 wcArchitecturalAuthoredGlow(vec3 authored,float seed){
 vec3 color=clamp(authored,0.,1.);
 float peak=max(color.r,max(color.g,color.b));
 float spread=peak-min(color.r,min(color.g,color.b));
 // Authored source/venue window hues must survive; subdued fallback colors
 // still light with the stable room palette instead of remaining dark.
 if(peak>.45&&spread>.12)return color/peak*(1.12+.32*fract(seed*17.73))+vec3(.025);
 return wcArchitecturalGlow(seed);
}
float shadowDepth(vec4 t)'''),
    (b'float wcSeed=hash2(vec2(wcKey.r*7.+wcKey.b*3.,wcKey.g*11.+wcKey.b*5.));',
     b'float wcSeed=wcArchitecturalSeed(wcKey);'),
    (b'wcWindowMask=1.;wcWindowRadiance=wcArchitecturalGlow(wcSeed);',
     b'wcWindowMask=1.;wcWindowRadiance=wcArchitecturalAuthoredGlow(C,wcSeed);'),
    (b'float seed=hash2(floor(C.xy)+vec2(stableSeed*73.,stableSeed*151.));',
     b'float seed=wcArchitecturalSeed(vec3(floor(C.xy),stableSeed));'),
    (b'wcWindowRadiance=wcArchitecturalGlow(room);',
     b'wcWindowRadiance=wcArchitecturalGlow(wcArchitecturalSeed(vec3(floor(uv)+vec2(floor(P.x/17.),floor(P.z/19.)),0.)));'),
)

def apply(source):
    for old,new in PAIRS:
        if source.count(old)!=1:
            raise RuntimeError('window palette anchor '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    return source
