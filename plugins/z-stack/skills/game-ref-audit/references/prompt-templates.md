# Dual-Conditioned 1:1 Target Synthesis Prompt Templates

Use these templates when invoking an image-editing model (`image-generator` / Nano Banana, Gemini Image, Flux, GPT Image) with **two** input references:
1. **Image 1 — Game Screenshot:** strict 1:1 geometry, camera, FOV, architecture, vehicles, foliage, props, and composition anchor.
2. **Image 2 — Verified Real-World Photo:** real-world lighting physics, material reflectance, sky color, foliage translucency, wet reflection behavior, and 35mm photography optics donor.

Always inspect the generated target side-by-side against Image 1 before using it for audit. Reject and re-run if geometry shifts, FOV changes, foreign props leak in from Image 2, or time of day drifts.

---

## Core Prompt Skeleton (All Scenes)

```text
You have TWO reference images:
1. GAME SCREENSHOT (strict 1:1 layout, geometry & camera anchor): <ABS_PATH_TO_BASELINE_PNG>
2. REAL-WORLD PHOTO OF THIS EXACT SPOT / ANALOG (<LOCATION_AND_LIGHTING>): <ABS_PATH_TO_REAL_PHOTO>

TASK: Edit image 1 (the game screenshot) into an ULTRA-REALISTIC 1:1 real-world 35mm photograph matching the EXACT real-world lighting physics, material tones, roughness contrast, sky/atmosphere, reflections, and optical realism of image 2, while keeping 100% 1:1 layout, geometry, and camera fidelity to image 1.

STRICT 1:1 LOCK RULES:
- Preserve image 1's EXACT camera angle, lens focal length, horizon line, building silhouettes, window grids, street/terrain layout, markings, trees, vehicles, characters, poles, and foreground props.
- Do NOT copy foreign objects, vehicles, tents, signs, banners, or people from image 2 into image 1.
- Do NOT invent new architecture or redesign geometry that a real-time renderer's shaders/lighting could not reproduce.

VISUAL TRUTH TO TRANSFER FROM IMAGE 2 ONTO IMAGE 1:
<INSERT REGIME BLOCK BELOW>
- Real full-frame 35mm photography image formation: clean AgX/filmic highlight roll-off (no neon primary clipping), true black depth (no milky grey floor), natural color balance, crisp micro-contrast, and subtle organic photographic grain.

Generate a single <ASPECT_RATIO> ultra-realistic image and return its saved file path.
```

---

## Regime-Specific Visual Truth Blocks

### 1. Clear Daylight (Midday / Afternoon Exterior)
```text
- Clear daylight sun-to-shadow physics: bright luminous sunlit surfaces (clean natural cream/white highlights, never dull compressed grey) contrasted sharply against cool sky-lit shadow planes with warm sunlit-wall/ground bounce GI and crisp grounded contact shadows under every vehicle, tire, foot, curb, and pole.
- Authentic sky & coastal/atmospheric depth matching image 2's sky saturation and luminance gradient; subtle aerial perspective desaturating distant towers/mountains.
- Authentic PBR material & roughness breakup: weathered pavement/brick/stone micro-texture with recessed dark mortar/expansion joints, foot-traffic or wheel-track sheen contrast, crisp metallic glints on rails/poles/trim, dark reflective architectural glass with natural interior depth (zero cartoon bright-green blobs), and translucent backlit foliage with waxy cuticle specular instead of opaque black silhouettes.
```

### 2. Golden Hour / Low Grazing Sun
```text
- Authentic low-sun grazing light: warm directional golden sunlight raking cleanly across upper facades, columns, edges, and terrain with smooth physical shadow penumbras (ZERO jagged stair-step shadow cutouts!), contrasted against deep cool blue-slate canyon/shadow fill and soft warm bounce wrapping onto shaded adjacent faces.
- Crystal-clear dark architectural/lobby glass reflecting realistic detailed leafy trees, buildings, and warm golden sky with subtle dark interior depth (and warm recessed interior lights if visible in image 2) — ZERO muddy orange veiling-glare wash across shaded glass.
- Tactile micro-beveled stone/concrete/wood edges catching warm raking highlights, weathered ground/roadbed textures with recessed joints and gritty base contact occlusion, and crisp metallic glints along rails, poles, and automotive clearcoats.
```

### 3. Overcast / Damp / Wet Rain
```text
- Physically accurate rain-soaked porous wetness: wet asphalt/stone/concrete deeply darkened to rich wet charcoal-slate (NEVER flat washed-out light grey!) with coherent glossy puddles and damp capillary roughness transitions; crisp mirror-like reflections of overcast sky, buildings, arches, vehicles, and glowing red brake/taillight vertical streaks across both road and wet promenade slabs.
- Deeply grounded dark near-black undercarriage, tire, foot, and recessed-arch/overhang contact shadows (ZERO floating objects and ZERO leaked sky reflections inside dark crevices!).
- Wet thermoplastic lane/crosswalk/bike markings reflecting sky and lights cleanly (never matte chalky pastel paint); damp masonry/sandstone joint darkening and vertical runoff streaks; glossy rain-slicked automotive clearcoats and dark wet foliage; soft misty atmospheric depth softening distant skyline/horizon.
```

### 4. Night / Urban Practicals
```text
- Authentic urban night lighting & color-temperature separation: deep near-pitch-black clear night sky and deep dark charcoal unlit upper facades (ZERO flat cold slate-blue night ambient wash!), lit naturally only by subtle upward street bounce.
- Generous, physically motivated practical light spill: warm tungsten/amber storefront and streetlamp light washing naturally across adjacent sidewalks, grass verges, tree trunks, curbs, and roads — creating rich longitudinal grazing specular reflections along brick, wet/worn wheel tracks, and steel rails instead of abrupt black cutoffs.
- Dimensional lit storefront and office interiors with realistic warm/cool Kelvin contrast (e.g., warm amber streetlights below vs crisp cool-white fluorescent office strips above — no flat solid-white glowing rectangles), smooth AgX highlight path-to-white on lamps/headlights with subtle bounded optical halation and clean high-ISO 35mm night grain.
```

### 5. Interior / Architectural Walkthrough
```text
- Physically bounded daylight entry through windows and doorways (strong directional window key + soft multi-bounce room GI color bleeding off sunlit floor/walls, deep authentic occlusion in ceiling corners, furniture undersides, and shelf lips — zero outdoor sky leaks through ceilings).
- Tactile interior roughness contrast: burnished handrails/door-push zones, satin wood/terrazzo floor specular reflections of bright windows and practical fixtures, matte chalky plaster/paint, subtle sheen on fabrics, and realistic multi-interface glass reflections.
```

### 6. Natural Biome / Foliage / Water
```text
- Layered multi-scale canopy lighting: deep dark interior crown self-occlusion contrasted against warm sunlit translucent backlit leaf clusters and subtle waxy cuticle sky glints (never uniform bright neon-green blobs or flat cardboard cards).
- Grounded organic transitions: dark moist soil/duff cavity AO around roots, rocks, and path verges; varied dry/damp roughness across bark, boulders, dirt trails, and wet shore stones; physically based water Fresnel reflections, Beer-Lambert depth absorption, and clean horizon haze.
```

---

## Single-Reference Fallback (No Real-World Photo Available)

If `--ref` is omitted and no matching real-world location photo applies (pure sci-fi / fantasy world), drop Reference 2 and replace the transfer section with explicit physical cues anchored to real-world materials (e.g., real basalt, rain-soaked slate, sodium-vapor lamps, 35mm Kodak Vision3 film stock) while keeping the **STRICT 1:1 LOCK RULES** unchanged.

---

## Target Rejection Checklist (Run Before Stage 4)

Reject and re-generate a target immediately if any of these occur:
- [ ] Camera angle, horizon height, or vertical FOV shifted noticeably (drag slider misaligns buildings/kerbs by >1–2%).
- [ ] Major buildings, trees, cars, or street lanes moved, vanished, or were newly invented.
- [ ] Foreign props from Image 2 leaked into Image 1 (e.g., street tents, different vehicles, banners, text signs).
- [ ] Time of day or weather contradicts the card (e.g., sunny blue sky painted onto an overcast drizzle card).
- [ ] Image generator applied heavy fake HDR halos, crushed all readable shadows to `0`, or blew highlights into solid white plateaus.
