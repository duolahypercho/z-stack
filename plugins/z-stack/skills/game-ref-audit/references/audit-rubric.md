# Forensic Visual-to-Shader Audit Rubric & Templates

Use this rubric in **Stage 4** to translate every pixel-level discrepancy between **Baseline**, **Existing-OptIn**, **1:1 AI Target**, and **Real-World Photo** into a concrete `file:line` shader or engine root cause.

**Golden rule:** Never fix a lighting, proxy, AO, or roughness bug by slapping a post-process contrast/LUT filter on top of it.

---

## 1. Visual Symptom → Root-Cause Shader Map

### Lane A — Lighting, Shadows, GI, Reflections & Atmosphere

| Visual gap (Baseline vs Target & Real Photo) | First places to inspect in code | Physically grounded fix |
|---|---|---|
| Shadows look milky/grey; contrast ratio (`p95/p05`) far below target | Unoccluded `ambient` floor, unoccluded `hemisphere`, unshadowed world `rim` light, ad-hoc `shade_fill` / `night_indigo`, double-counted `ground_bounce` | Zero unmotivated world fill (`rim`, flat `shade_fill`, flat night wash); keep sky-visibility-modulated SH/probes + single-counted sunlit bounce + multi-bounce albedo AO |
| Cars, tires, pedestrians, curbs, or poles look slightly "floating" | Screen-space AO tangent bias hardcoded too wide (e.g., `3 cm` skips `4–30 mm` crevices), missing short-range screen-space contact shadows, coarse CSM depth bias | Distance-scale GTAO tangent bias down to `3–6 mm` up close (`smoothstep(1.5, 16.0, vd)`), enable short contact shadows, tighten near-cascade receiver bias |
| Wet road reads washed-out flat light grey instead of deep dark wet charcoal | Half-res rough RT reflections returning sky misses on wet film (`rough > 0.20`), weak specular occlusion in crevices (`spec_occ` using multi-bounce AO or a `0.45` floor), weak porous darkening | Keep RT reflection strictly on near-mirror puddles (`rough <= 0.20`), route damp film through SSR + env + vertical streaks, compute `spec_occ` from raw single-bounce AO with zero floor on wet streets |
| Jagged / stair-stepped shadow cutouts on grazing columns or walls | Grazing PCSS fallback snapping to narrow hardware tent (`N·L < 0.10`), coarse shadow proxy/caster geometry, RT-shadow vs CSM blend mismatch | Lower PCSS grazing cutoff & smooth penumbra floor; verify shadow-caster LOD/proxy silhouette; clamp RT shadow against raster shadow (`min`) when foliage/crowns aren't in BLAS |
| Glowing flat neon/lime blobs reflected inside architectural glass | Simplified RT scene / probe proxy shading using shadow floors (`mix(0.32, 1.0, sun_vis)`), unoccluded translucency, or unoccluded sky lift on foliage proxies | Gate RT proxy translucency & sky fill strictly by real `sun_vis` + canyon sky visibility; break flat proxy albedo with multi-octave leaf-cluster cavity darkening |
| Orange or milky haze smear over foreground shaded glass/buildings | Near-camera (`0..25 m`) crepuscular sun-shaft / volumetric fog scattering firing inside occluded urban canyons, or wide-octave bloom `silk` bleeding across dark edges | Gate clear-air crepuscular fog onset smoothly past near foreground (`smoothstep(12, 32, vd)`) and occlude by canyon visibility; remove wide-bloom `silk` haze |
| Night foreground sidewalk/road is a pitch-black void right outside glowing shop windows | Narrow storefront/practical spot cone, harsh inverse-square cutoff, low night GI bounce cap (`b_cap`), or aggressive bump-blunting `rough_loc` killing grazing sheen | Widen storefront/practical lobe & soft distance knee physically, raise night GI bounce cap (with firefly/pure-red spike guard), soften `rough_loc` normal-deviation blunting so brick/rails catch grazing reflections |
| Night unlit towers/sky carry flat cold slate-blue wash | Synthetic `night_indigo` fill or overly bright twilight sky floor | Drop `night_indigo` to near-zero sky-vis-gated trace only; deepen clear night sky zenith toward near-black while keeping subtle warm street-level urban bounce |
| Midday sky looks dull/pale grey-blue compared to real photo | Over-desaturated atmospheric spectral factor or compressed highlight shoulder | Restore luminance-preserving daytime Rayleigh azure richness + authentic sky-to-ground exposure separation |

### Lane B — Surface PBR, Roughness, Aging, Wetness, Glass, Foliage & Vehicles

| Visual gap (Baseline vs Target & Real Photo) | First places to inspect in code | Physically grounded fix |
|---|---|---|
| Wet asphalt/sidewalk has patchy sticker/confetti puddles or matte chalky markings | High-frequency noise puddle mask (`sky_w2_puddle`), un-wetted road paint (`sp_paint_wet`) bypassing wet street pass, weak sidewalk joint darkening | Drive coherent depression/wheel-rut and slab-aware rainwater sheets (`rough 0.015–0.05` puddles, `0.14–0.26` damp wheel tracks, `0.24–0.36` coarse asphalt), deepen saturated joint cavity AO, wet lane/crosswalk/bike paint with low roughness + specular streaks |
| Paved brick / stone / concrete looks flat, smudged, or polka-dotted | Single-octave blotch stain noise, flat high roughness clamp (`>= 0.80`), shallow mortar AO | Replace blotch noise with multi-scale organic dust/traffic mottle; deepen mortar/joint cavity AO; open worn foot-traffic roughness contrast (`0.35–0.55` satin worn crowns vs `0.85+` dusty crevices) paired with NDF specular AA |
| Architectural columns/curbs/stairs look mathematically razor-sharp CG | Pure 90° edges with no normal bevel or joint chamfer, uniform flat stone albedo | Add micro-bevel/chamfer highlight along arrises & panel seams, sharpen crystalline stone micro-grain & mortar relief, fold normal variance into GGX roughness (Tokuyoshi-Kaplanyan specular AA) |
| Architectural windows look chrome-mirrored or flat solid glowing blocks at night | Excessive `F0` (`0.18–0.24` on street glass), flat emissive interior room cards | Calibrate street-level double-pane IGU Fresnel (`F0 ~ 0.08–0.135`, higher only on coated mirror spandrels); add interior room depth & warm/cool Kelvin hierarchy at night |
| Trees & palm fronds read as opaque black silhouettes or cartoon lime plastic | Very dark leaf albedo (`< 0.04`), missing backlit chlorophyll translucency, weak inner-crown AO (`tone^1.0`), excessive ambient leaf sky-wrap wash | Raise frond albedo to physically measured chlorophyll values, add sunlit backlit & wrap subsurface translucency + waxy cuticle specular (wetter/glossier in rain), deepen inner-crown self-occlusion (`pow(tone, ~1.5)`), tone down synthetic sky-wrap wash |
| Rails, poles, and vehicles look matte/toy-like | Rail heads shaded as grey diffuse concrete/iron, poles lacking metallic roughness variation, muted vehicle clearcoat, overly bright grey tires | Burnish steel rail running heads (`metal -> 1.0`, low roughness + specular AA), give poles brushed galvanized / dark cast-iron satin PBR, boost wet/dry car clearcoat & tint glass deeper, ground tires to deep carbon-black rubber (`albedo ~ 0.025–0.04`) |

### Lane C — Exposure, Tone Mapping, Color Science, Optics & Switch Plumbing

| Visual gap (Baseline vs Target & Real Photo) | First places to inspect in code | Physically grounded fix |
|---|---|---|
| Sunlit daylight looks overcast/dim (`p50`/`p95` 0.5–0.8 EV below target) | Over-conservative daytime highlight room (`2.5 EV` ceiling), aggressive daytime stop-down meter, or compressed filmic shoulder | Restore authentic sunlit highlight headroom (`~3.4–3.8 EV` over middle grey) and clear-day exposure lift while keeping white clip `~0.00%` |
| Deep shadows sit on a milky floor (`p01 >= 12`) even after removing world fill | Post-process veiling-glare additive floor (`cam5.x` / `CAM_TONE_FLARE`), aggressive bilateral local-exposure shadow lifting (`k_shadow`), or lifted toe slope | Zero additive daytime veiling-glare floor (`f(0) = 0` strictly), restrain bilateral shadow compression (`shadow_contrast` closer to `1.0`), use deeper C¹ H&D sensitometric shadow toe |
| Bright lamps/headlights/sun clip into flat neon yellow/magenta plateaus ("Notorious Six") | Per-channel RGB clipping or naive Reinhard/ACES fit without inset gamut | Use AgX / inset-outset hue-preserving path-to-white + soft gamut compression after 3D LUT |
| Post-process grain smears in motion, aliases at 4K, or dirties pure black/clear skies | Grain placed before TAA, raw per-pixel white noise, no luminance envelope | Enforce strict pass order (`HDR+Vol → TAA → RCAS → Bloom/Halation/Flare → cos⁴ Vignette → Exposure → AgX+H&D → 3D LUT → Post-TAA Dye-Cloud Grain → Dither`), scale clusters resolution-independently, fade grain in pure black (`<0.02`) and bright skies (`>0.65`) |
| Heavy shared shaders fail GPU compiler limits (e.g., Apple Metal AGX IR) | Adding branchy lookdev code to shared `look_light` consumed by `agents` / `props-cutout` / `hlod` | Split compile-time tags (`SF_PHOTOREAL` everywhere vs `// sf:PHOTOREAL_CITY+` stripped from heavy secondary pipelines) and add automated shader/MSL validation unit tests |

---

## 2. `GAME-REF-AUDIT.md` Template

Write `GAME-REF-AUDIT.md` into the project's docs folder (left uncommitted unless asked):

```markdown
# <Game> Real-World + 1:1 Reference Visual Audit

- **Date:** <YYYY-MM-DD>
- **Commit:** `<git rev-parse --short HEAD>`
- **Capture settings (locked across all runs):** `<exact command / resolution / flags>`
- **Out-of-repo scratch directory:** `<absolute path to scratch dir>` *(never committed)*
- **Visual-gate note:** Automated tone/contrast metrics and AI targets are lookdev guides and regression signals only; they do not substitute for independent blind human review.

## 1. Matched Spots & Reference Provenance

| Card | Lighting / Weather | Game Pose / GPS | Real-World Photo Source & License | 1:1 AI Target Lock Check |
|---|---|---|---|---|
| `card1` | Clear midday | `<lat, lon, heading>` | `<Commons/KartaView title + URL + license>` | Pass (1:1 geometry verified) |

## 2. Quantitative Regression Profile (Baseline vs Existing-OptIn vs 1:1 Target)

| Card | Baseline `p01/p05/p50/p95` (CR) | Existing-OptIn `p01/p05/p50/p95` (CR) | 1:1 AI Target `p01/p05/p50/p95` (CR) | Headline Signal |
|---|---|---|---|---|

### Existing Opt-In A/B Findings
- <Record what existing flags fixed AND what they regressed — e.g. elevated p01, haze smear, shadow lift — with file:line causes.>

## 3. Forensic Pixel-to-Shader Gap Table

| Card | Lane | Visual Gap (Baseline vs 1:1 Target & Real Photo) | Root Cause (`file:line`) | Severity | Switch-Gated Fix |
|---|---|---|---|---|---|
| `card5` | A (Light) | Wet asphalt washed-out light grey (`p01=30`) | `sky_light.wgsl:L...`, `look_light.wgsl:L...` | Critical | Porous wet darkening + wet-film RT cutoff + single-bounce `spec_occ` |

## 4. Real-World Visual Truth Notes (From Verified Photos)
- **Card 1:** <actual material colors, sky chroma, foliage translucency, shadow depth>
- **Card 2...:** <...>

## 5. Experimental vs Pure Taste Decisions
- **Settle via matched A/B experiments:** <e.g., whether to bundle RT shadows, GTAO near-field bias curve, bloom weights>
- **Leave for owner taste sign-off:** <shadow mood density, grain/halation strength, weathering heaviness>
```

---

## 3. `GAME-REF-PLAN.md` Template (Used for `--audit-only` or Multi-Lane Handoff)

```markdown
# <Game> Reference-Matched Enhancement Plan

- **Switch contract:** `--<switch>` / `--no-<switch>` (opt-in everywhere by default; off compiles out every change with `0.0 ms` delta and bit-identical baseline output).
- **Frame budget:** `<X> ms` at `<W>x<H>` (`<bench command>`).
- **Shared-seam contracts:** <explicitly name who owns wet darkening vs puddle height, night spill vs emission, etc.>

## Non-Overlapping Implementation Lanes

| Lane | Owns (exact files) | Must Not Touch | Primary Targets |
|---|---|---|---|
| Lane C (Post & Plumbing) | `<switch plumbing, tone/post shaders>` | Lighting & surface shaders | Switch contract, exposure, AgX + H&D toe, halation, grain |
| Lane A (Lighting & GI) | `<lighting, AO, GI, shadow, fog, sky, RT proxy shaders>` | Surface PBR & post shaders | Fill removal, contact AO, wet reflections, night spill, RT proxies |
| Lane B (Surfaces & PBR) | `<street, facade, terrain, foliage, glass, vehicle shaders>` | Lighting & post shaders | Wet porosity/puddles, mortar/roughness, bevels, glass F0, foliage |

## Verification & Critique Rounds
- **Round 1:** Macro lighting ratios, black floor, highlight headroom, glaring bugs, shader compilation/IR check.
- **Round 2:** Zoomed-in surface realism, reflections, contact grounding, real-spot color match.
- **Round 3:** Temporal stability, `--no-<switch>` bit-identical parity (`0.0 ms`), idle matched benchmarks, unit tests, 4-way HTML report.
```
