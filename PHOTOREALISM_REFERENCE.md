# Wurst City visual quality target – street-level photographic reference

The user's two street photographs (30 December 2026) establish the minimum
visual ambition for future renderer and asset work, not a claim that the current
build already meets it. Keep the existing map, original assets, gameplay and
placement rules; do not copy private identifiers from the photos into the game.

## What to match
- Normal eye-height views, natural perspective and daylight white balance.
- Mid-rise cream plaster/concrete facades; real projecting balcony slabs,
  thin metallic railings with corner returns, window reveals, mullions,
  reflective glazing, sills, AC units, rain runoff and subtle weathering.
- Buildings and sidewalks meet without conspicuous gaps; material differences
  are visible at walking distance. Pavement has varied large slabs, narrow dark
  joints, cracks and dirt; asphalt has aggregate, repair patches and gutters.
- Realistic car paint, glass, curved bodywork, rims, tires and contact shadows;
  non-repetitive colors. Retain the game's established parking placement rules.
- Natural tree branch and foliage silhouettes; small street details with
  consistent real-world scale. Shadows must anchor every object.
- Preserve legibility at distance and performance on WebGL/iPad. Do not trade
  geometry or texture fidelity for excessive bloom, blur or saturation.

## Phase 3 implemented
Depth-aware camera motion blur, opt-in focus blur, depth/height fog and
screen-space sun scattering, GPU luminance adaptation, water-specific SSR,
slab paving, and bounded modeled facade detail in both renderer paths.
These are screen-space/analytic approximations. The scene buffer is LDR;
this is not a full linear HDR pipeline or volumetric raymarcher.

## Verification for subsequent work
Run the regression suite and server release checks. Compile both shader
variants. Then capture actual daytime, rainy-night and street-level scenes
on desktop and iPad Safari; check frame times, silhouettes, glazing, shading,
building/sidewalk continuity, material scale and visual similarity to the
reference. Do not represent compiler success as a photo-quality assessment.
