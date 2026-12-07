---
name: game-cinematic
description: >-
  Usage: /z-stack:game-cinematic [--focus <all|lighting|composition|aging|wetness|atmosphere|tonemap|optics>]
  [--weather <auto|dry|damp|rain>] [--style <filmic|natural|noir|high-key|low-key|custom>]
  [--fps <auto|120|60|30>] [--rt <auto|on|off>] [--rounds <N>] [--audit-only]
  [<target scene, asset, shader, or complaint>]. Global, engine-agnostic
  physically based look-development and game cinematography skill that first
  analyzes the entire game to decide which lighting styles and rendering
  technologies are actually needed, implements them within high-FPS budgets
  (60–120+ FPS), and runs multiple visual critique-and-refinement iterations to
  dial in every detail across any renderer (WebGPU/wgpu, Three.js/WebGL,
  Blender, Unreal, Unity, Godot, custom GLSL/WGSL/HLSL). Covers hybrid baked
  lightmaps/probes, dynamic shadows/practicals, hardware ray tracing (RT
  shadows/reflections/RTAO/ReSTIR), real-time multi-bounce GI/color bleeding
  (radiance-cache/DDGI/Lumen), contact shadows, LTC area/emissive lights,
  SSSS skin & foliage translucency, clearcoat/anisotropy/sheen, light portals,
  caustics, EV100 auto-exposure, full film cinematography craft (three-point,
  hard/soft PCSS, raking side light, gobos/cookies, high-key/low-key
  chiaroscuro, motivated/practical lights, Rembrandt/Butterfly/Short/Broad
  portrait rigs, eye-guiding value hierarchy, narrative color theory),
  roughness-first micro-detail & NDF specular AA, anthropogenic aging and
  "scratches of time" (worn stair corridors, micro-beveled chipped nosings,
  riser scuffs, dusty corners) and street-level detritus (wind-trapped trash,
  accumulated dirt/grit, urban liquid/urine/oil stains, crack weeds),
  porosity-driven damp/rain reflections & multi-scale GTAO/specular occlusion, temporal froxel volumetric fog,
  shadow-carved godrays, local light cones, restrained lens flares, AgX/ACES 2.0
  path-to-white tone mapping with sensitometric H&D shadow toe/shoulder & 3D
  LUTs, and post-TAA density-dependent film grain, halation, and cos^4
  vignetting. Use for /z-stack:game-cinematic, /game-cinematic, "make this
  lighting cinematic", "turn flat lighting photoreal", "add roughness and
  aging", "stairs look too perfect", "add rainy reflections", "add ray tracing
  or multi-bounce GI", "add volumetric fog and godrays", "fix tone mapping and
  film grain", or whenever a 3D scene looks plastic, flat, or too clean.
---

# z-stack:game-cinematic

Analyze the whole game first, choose only the lighting craft and rendering technology it actually needs for **60–120+ FPS**, implement cleanly behind switches, then **iterate and harshly critique multiple runs** until macro lighting and micro details hold up together.

```text
/z-stack:game-cinematic                                                  full whole-game analysis -> build -> 3 critique rounds
/z-stack:game-cinematic --fps 120 --rt auto                              high-FPS cinematic pass with adaptive RT/multi-bounce
/z-stack:game-cinematic --focus lighting,composition,atmosphere          lighting tech, eye guidance, gobos, froxel fog & godrays
/z-stack:game-cinematic --focus aging "stairs look too perfect"          targeted human-wear, roughness & micro-bevel pass
/z-stack:game-cinematic --weather rain --rounds 3                        damp/rainy porosity wetness & reflections + 3 passes
/z-stack:game-cinematic --audit-only                                     whole-game analysis + tech selection plan only (no edits)
```

| Flag | Default | Behavior |
|---|---|---|
| `--focus` | `all` | Comma-separated pillars: `all`, `lighting`, `composition`, `aging`, `wetness`, `atmosphere`, `tonemap`, `optics`. |
| `--weather` | `auto` | `auto` (enable wet/rain reflections if the game has rain/wetness or the user asks), `dry`, `damp`, `rain`. |
| `--style` | `filmic` | Target contrast & image-formation style: `filmic`, `natural`, `noir`, `high-key`, `low-key`, `custom`. |
| `--fps` | `auto` | Performance budget tier: `auto` (uses the project's documented frame budget, defaulting to `60`), `120` (`≤ 8.3 ms`), `60` (`≤ 16.6 ms`), or `30` (`≤ 33.3 ms`). |
| `--rt` | `auto` | Ray-tracing & multi-bounce GI tier: `auto` (use hardware RT + radiance-cache multi-bounce when GPU/engine supports it within FPS budget; else raster fallback), `on`, or `off`. |
| `--rounds` | `3` | Number of **capture → critique → refine** passes after initial implementation (minimum 2 for any non-trivial visible change). |
| `--audit-only` | `off` | Run Step 1 + Step 2 (whole-game analysis, tech selection matrix, radiometric audit) and stop without editing code. |

Read only the references relevant to what Step 1 selects:
- [references/lighting-and-tech-catalog.md](references/lighting-and-tech-catalog.md) — whole-game tech selection matrix, hardware RT (`RT Shadows`, `RT Reflections`, `RTAO`, `ReSTIR`), real-time multi-bounce GI (radiance-cache / DDGI / Lumen), contact shadows, LTC area/emissive lights, SSSS skin & foliage translucency, clearcoat/anisotropy/sheen, light portals, caustics, `EV100` auto-exposure.
- [references/cinematography-and-atmospherics.md](references/cinematography-and-atmospherics.md) — 30–120+ FPS hybrid lighting ladder, full cinematography craft (Core 3-Point, Hard/Soft PCSS, Side/Raking, Gobos/Cookies, High-Key/Low-Key chiaroscuro, Motivated/Practical, Rembrandt/Butterfly/Short/Broad/Kicker, eye-guiding value hierarchy, narrative color theory), temporal froxel volumetric fog, shadow-carved godrays, local light cones, restrained lens flares.
- [references/lighting-and-wetness.md](references/lighting-and-wetness.md) — unmotivated fill elimination, physical sun/sky split, porosity wetness, rainy reflections, multi-scale GTAO + bent normals + specular occlusion.
- [references/aging-and-roughness.md](references/aging-and-roughness.md) — roughness-first lookdev, micro-detail maps, NDF specular AA, micro-beveled arrises, anthropogenic wear (stairs/stoops flagship + walls, curbs, doors, handrails, floors, roads, props).
- [references/tonemapping-and-optics.md](references/tonemapping-and-optics.md) — AgX / ACES 2.0 path-to-white, C¹ sensitometric H&D toe & shoulder, 3D LUTs, post-TAA stochastic density-dependent film grain, halation, cos⁴ vignetting, lens flares, TAA pass ordering.
- [references/engine-adapters.md](references/engine-adapters.md) — engine hooks across wgpu/WGSL, Three.js/WebGL/WebGPU, Blender Cycles/EEVEE, Unreal 5, Unity HDRP, Godot 4, and custom shaders.

---

## 1. Analyze the Whole Game & Select Only What Is Needed (Do This First)

Never blindly bolt every lighting technology onto every project. Understand the whole game first so every millisecond of GPU time goes where players actually feel it:

1. **Read house rules & constraints:** `AGENTS.md`, `CLAUDE.md`, README, visual gates, frame budgets (e.g., 10 ms / 16.6 ms / 8.3 ms), feature-switch conventions (`--no-<feature>`, compile defines, quality tiers), and GPU/shader limits (Metal AGX IR, WebGL2 limits, mobile bandwidth). House rules always win.
2. **Map the whole game across five axes:**
   - **Genre, mood & lighting style:** high-key daylight, low-key chiaroscuro/noir, natural photoreal, mixed day/night, stylized?
   - **What actually exists in the world:** open exteriors, enterable interiors/tunnels, stairs/stoops/architecture, rain/damp streets, oceans/pools/water, trees/foliage, close-up human characters, vehicles/metals, night storefronts/neon/flashlights?
   - **Cameras & gameplay:** free third/first-person traversal, close-up dialogue/cutscenes, isometric/top-down?
   - **Engine & hardware capabilities:** renderer/API ([references/engine-adapters.md](references/engine-adapters.md)), hardware RT support (`--rt`), current baseline frame time vs. `--fps` target, static vs. dynamic world geometry.
   - **Existing lighting & material inventory (`HAVE` / `PARTIAL` / `MISSING`):** audit what is *already* built (ambient, hemi, rim, shadow cascades, probes/lightmaps, GI, SSR/RT, AO, weathering, volumetrics, post-processing). **Prefer fixing and tuning existing systems over stacking duplicate passes.**
3. **Write a concrete Whole-Game Tech Selection Matrix (`NEEDED` / `TUNE EXISTING` / `SKIP + WHY`):**
   - Pick only the lighting styles and rendering tech from [references/lighting-and-tech-catalog.md](references/lighting-and-tech-catalog.md) and [references/cinematography-and-atmospherics.md](references/cinematography-and-atmospherics.md) that fit this game's content and FPS budget.
   - Example: *No oceans/pools → skip caustics. No close-up dialogue → skip Rembrandt/Butterfly portrait rigs. WebGL2 at 120 FPS → skip HWRT and use baked lightmaps + SH probes + contact shadows + Hi-Z SSR. Rainy urban night with stairs → prioritize fill removal, contact shadows, multi-bounce radiance-cache/SSGI, LTC storefront/neon lights, stair bevels/wear, porosity rain reflections + specular occlusion, local froxel cones, and AgX + H&D toe.*
   - Assign an explicit **GPU ms budget** per planned addition so total frame time stays under `--fps`.
4. **Capture the baseline (before any edit):** Identify the project's screenshot/capture command, Blender script, or browser capture route (or `/z-stack:evidence`), record baseline FPS/bench timings, and capture 3–6 matched shots covering:
   - Wide key-lit + deep shadow frame (lighting ratio, value hierarchy, tone curve).
   - Grazing-angle close-up on hero architecture/stairs (roughness, edge bevels, human wear, contact shadows).
   - Damp/rainy frame if weather/wetness applies (porosity darkening, crevice AO, wet reflections).
   - High-contrast bright-source / night practical frame (path-to-white, LTC/emissive response, halation, volumetric cones).
   - Hero character / foliage close-up if applicable (skin SSSS, translucency, silhouette rim).

---

## 2. Radiometric & Material Audit (Raw Inputs Before Tuning)

Before editing constants, inspect the raw lighting and material signals:

1. **Indirect fill decomposition:** List every term brightening shadowed geometry (`ambient`, `hemi`, unshadowed world `rim`, `shade_fill`, `night_indigo`, `veiling_glare`, local shadow lift). Flag every **unmotivated fill** washing out contrast.
2. **Roughness, albedo & geometry audit:** Inspect roughness buffers/clamps (flag flat clamps like stone ≥ 0.75 that kill worn sheen contrast), out-of-range dielectric albedos, and razor-sharp 90° edges on stairs, curbs, and plinths.
3. **Tone-map & pass-order audit:** Check for per-channel highlight clipping ("Notorious Six" / solid weird light), grey black-floor lifts, and broken TAA/grain ordering (grain running *before* TAA is a bug).

If `--audit-only` is set, deliver the Whole-Game Tech Selection Matrix, the `file:line` audit, and the budgeted implementation plan—then stop.

---

## 3. Implement the Selected Pillars (Switch-Gated & High-FPS)

Implement only what Step 1 marked **`NEEDED`** or **`TUNE EXISTING`** inside `--focus`, behind toggleable kill switches/flags so matched A/B visual and FPS comparisons run on the same build.

### Pillar A — Hybrid Lighting, Real-Time Multi-Bounce GI & Shader Light Tech (`lighting`)
*(Refs: [lighting-and-tech-catalog.md](references/lighting-and-tech-catalog.md), [lighting-and-wetness.md](references/lighting-and-wetness.md), [cinematography-and-atmospherics.md](references/cinematography-and-atmospherics.md))*
- **Match the hybrid tier to `--fps` and `--rt`:**
  - *Baked lighting:* lightmaps + directional SH probes for static multi-bounce & color bleeding at `< 0.2 ms`, sampled onto moving actors.
  - *Dynamic real-time lighting:* clustered/tiled local lights with physical units/IES profiles, cached static shadows, contact-hardening soft/hard penumbras (PCSS or RT area shadows), and **Screen-Space Contact Shadows** (8–16 short steps, ~0.2 ms) so small objects/feet/nosings never float.
  - *Real-time multi-bounce GI & RT:* when `--rt` is active, use half-res denoised RT shadows/reflections/RTAO/ReSTIR and **temporal radiance-cache multi-bounce feedback** (DDGI / surfels / surface cache reading last frame's lit indirect radiance → infinite-bounce color bleeding at 1-bounce cost); when `--rt off` or 120 FPS constrained, pair baked/SH volumes + sunlit ground bounce + half-res 1-bounce SSGI + multi-bounce albedo AO.
  - *Targeted high-ROI shader lights (only when Step 1 selects them):* **LTC area/emissive lights** (windows, neon, screens), **Light Portals / Sky Visibility Volumes** (clean indoor-outdoor transitions without sky leaks), and **physical `EV100` histogram auto-exposure** for dark-to-bright traversal.
- **Kill unmotivated world fill:** Zero flat `ambient` floors, unoccluded uniform `hemisphere` lifts, unshadowed **world** `rim` lights, and synthetic shadow-lift hacks; replace them with real sky visibility + bounce GI so dark spots stay authentically dark (-3 to -5 EV below key) without crushing open shade to dead `0.0` black.

### Pillar B — Game Cinematography & Light-Shaping Craft (`composition`)
*(Ref: [cinematography-and-atmospherics.md](references/cinematography-and-atmospherics.md))*
- **Guide the player's eye:** Shape a 3-level luminance hierarchy (bright motivated focal anchors → soft navigation rhythm → quiet negative space); check with a ~160 px grayscale thumbnail squint test.
- **Light quality, direction & motivation:** Match hard vs. soft penumbras to physical source size; use **raking/side light** to reveal worn relief; add **gobos/light cookies** (blinds, foliage, railings) to break sterile flat walls at ~0 ms; tie every fixture to a visible **practical** (with subtle temporal flicker/motion where real); apply **High-Key** vs. **Low-Key (chiaroscuro)** contrast and narrative warm-vs-cool color theory while keeping neutral greys/skin within `±4%`.
- **Hero character & cutscene three-point lighting (strictly isolated from world):** Use Key + soft bounce/negative Fill + **occlusion-gated silhouette Rim / Kicker** (and portrait recipes like **Rembrandt**, **Butterfly**, **Short vs. Broad** in dialogue/cutscenes) strictly on characters—never leaking rim light onto alley walls or wet puddles.

### Pillar C — Roughness-First Materials, Micro-BRDFs & Aged Wear ("Scratches of Time") (`aging`)
*(Refs: [aging-and-roughness.md](references/aging-and-roughness.md), [lighting-and-tech-catalog.md](references/lighting-and-tech-catalog.md))*
- **Roughness breakup & NDF specular AA:** Remove flat high-roughness clamps on worn surfaces; layer macro/meso/micro roughness and normal detail maps; fold normal derivatives into GGX roughness (Tokuyoshi–Kaplanyan NDF variance filtering) so micro-texture never shimmers in motion.
- **Micro-surface BRDFs (where selected):** **SSSS skin & thin foliage/cloth translucency** (so faces and leaves glow alive under backlight instead of reading as clay/cardboard), **Clearcoat** (cars, lacquer, wet films), **Anisotropy** (brushed metal, hair, wet streaks), and **Cloth Sheen**.
- **Break razor-sharp 90° edges:** Add 4–8 mm physical micro-chamfers or edge-distance normal bevels on stair nosings, curbs, and plinths.
- **Human-usage wear (never uniform noise):**
  - *Stairs & stoops (flagship):* drive from step-local coordinates (`u_across`, `d_nosing`, `h_riser`) — central 50–65% foot-traffic corridor polished lower roughness (~0.35–0.55) with subtle aggregate exposure; beveled/chipped nosings (5–25 mm irregular spalls); lower 6–10 cm riser toe-kick scuffs; dusty high-roughness (~0.84–0.96) inner tread-riser coves and outer cheek-wall margins with strong micro-cavity AO.
  - *Global surfaces:* burnished handrail tops, oily/scratched door push zones, chipped curbs + splash-back, drip streaks below sills, wheel lanes on roads.
  - *Environmental detritus & urban stains (context-gated by Step 1):* add wind-trapped micro-trash/leaves (curb gutters, doorway alcoves, stair corners, drain grates via distance-culled GPU instancing + contact shadows), accumulated plinth/joint dirt & grit, urban stains via cheap decals/anchored masks (dark capillary liquid/urine runoff in sheltered alley/stair/doorway corners with damp sheen or dried mineral rims, trodden gum, parking oil/grease blotches), and sparse crack weeds—always clustered in real wind/gravity traps, never scattered uniformly.
  - *Strict PBR rule:* wear and grime modify **albedo, roughness, normal, and cavity AO only**—never painted lighting or shadows.

### Pillar D — Damp Ground, Rainy Reflections, Water & Multi-Scale Occlusion (`wetness`)
*(Refs: [lighting-and-wetness.md](references/lighting-and-wetness.md), [lighting-and-tech-catalog.md](references/lighting-and-tech-catalog.md))*
- **Porosity-driven wetness:** Darken porous dielectrics (~40–55% diffuse drop on asphalt/concrete/stone), collapse roughness smoothly into height-masked cavity puddles (`F0 ≈ 0.02`, flattened puddle normals), and keep non-porous metals/glass diffuse-unchanged with thin water clearcoat.
- **Multi-scale AO + specular occlusion:** Scale GTAO tangent bias down (~3–6 mm) up close + combine micro-cavity height AO + **bent normals** + roughness-dependent **specular occlusion** so glossy damp crevices darken crisply without leaking bright sky.
- **Real-time rainy reflections & water:** Pair wet roughness with half-res denoised RT reflections / Hi-Z SSR / planar reflections + grazing anisotropic vertical light streaks + animated puddle raindrop ripples + vertical wall drip streaks. Where oceans/pools exist, add animated **caustics** and **Beer–Lambert depth absorption**.

### Pillar E — High-FPS Atmospherics & Restrained Lens Optics (`atmosphere`)
*(Ref: [cinematography-and-atmospherics.md](references/cinematography-and-atmospherics.md))*
- **Temporal froxel volumetric fog & godrays:** Height-exponential fog + Henyey–Greenstein forward scattering (`g ≈ 0.65–0.80`) inside a low-res temporal froxel grid (`~0.35–0.65 ms`); carve **sun godrays** and **local volumetric light cones** (streetlamps, headlamps, flashlights) inside the *same* pass by subtracting shadows from in-scatter (or half-res radial shaft fallback at 120 FPS).
- **Restrained physical lens flares:** Thresholded scene-linear diffraction spikes and faint coated-prime ghosts strictly on extreme emitters—never cluttered gameplay-blocking rainbow rings.

### Pillar F — Filmic Tone Mapping & Photochemical Optical Texture (`tonemap`, `optics`)
*(Ref: [tonemapping-and-optics.md](references/tonemapping-and-optics.md))*
- **Fused high-FPS post pass:** Combine scene-linear optical vignetting (`cos⁴`, ~6–12%), exposure, **AgX / ACES 2.0 path-to-white** (killing neon primary-hue clipping), **C¹ sensitometric H&D shadow toe & shoulder** (rich black without grey-floor lift, stable `0.18` middle grey, white point ~3–4.5 stops up), **3D LUT mood grade**, **post-TAA density-modulated stochastic film grain** (band-limited >1 px clusters, subtle dye-cloud RGB correlation, fading in pure black and bright skies), and **triangular 8-bit dither** into minimal full-screen passes.
- **Pass order invariant:** `HDR + Volumetrics → TAA/Upscale → RCAS (optional) → Energy-Conserving Bloom / Bounded Red-Orange Halation / Restrained Lens Flares → cos⁴ Vignette → Exposure → AgX + H&D Tone Map → 3D LUT → Post-TAA Stochastic Grain → Dither`.

---

## 4. Mandatory Multi-Run Critique & Refinement Loop (`--rounds`, default 3)

**Never treat the first render as done.** Run structured **Capture → Inspect → Harshly Critique → Refine** passes, logging what failed in each round and what changed in the next:

### Round 1 — Macro Architecture, Lighting Ratio, Eye Guidance & FPS Gate
1. Capture the matched shot set + run FPS benchmark and:
   ```bash
   python3 <this skill's base directory>/scripts/cinematic_check.py compare \
     --before <before.png> --after <after.png> --json-out <diag.json>
   python3 <this skill's base directory>/scripts/cinematic_check.py curve-check
   ```
2. Visually inspect every capture + a ~160 px grayscale thumbnail squint check. Critique ruthlessly:
   - *Are shadows still washed out (elevated `p01` / flat contrast), or crushed to dead `0.0` black because bounce GI isn't carrying shaded areas?*
   - *Does the eye jump straight to the intended focal anchor, or does flat light compete everywhere?*
   - *Did any new pass break the `--fps` budget?*
3. Fix macro lighting, bounce energy, exposure/tone-curve balance, and FPS bottlenecks **before** polishing micro-details.

### Round 2 — Zoomed-In Detail Critique (Stairs, Roughness, Edges, Contact, Wetness, Characters)
1. Capture close-up grazing-angle frames of hero surfaces (especially stairs, damp recessed ground, bright practicals, and characters/foliage if present) plus roughness/AO debug views where available.
2. Critique like a Lead Lookdev Artist—explicitly hunt for what still looks CG:
   - *Do stairs still look "too perfect" (sharp 90° edges, uniform noise, missing walking-corridor polish vs. dusty corner matte, missing nosing chips or riser scuffs), and do corners/gutters/doorways feel artificially scrubbed clean instead of holding setting-appropriate dirt, litter, and runoff stains?*
   - *Do shoes, curbs, stairs, or props visibly float (missing contact shadows)?*
   - *Do damp recessed pockets glow with leaked sky reflections (missing specular occlusion / overly wide GTAO tangent bias)?*
   - *Do intense lamps/neon clip into flat neon primary plateaus ("Notorious Six"), or does skin/foliage read like dead opaque plastic?*
3. Tighten the top 2–4 defects found and re-capture the exact same views.

### Round 3 — Temporal Stability, Optical Finish & Kill-Switch Verification
1. Inspect across camera motion / multiple lighting states (or multi-frame sequence):
   - *Any 1-px specular shimmer on beveled stair nosings, scratches, or rain ripples? (Tighten NDF specular AA / footprint filtering.)*
   - *Is film grain clean post-TAA (no smearing, no static screen-door lock, clean skies, consistent grain scale at 1080p/1440p/4K)?*
   - *Any froxel fog banding, shadow-cascade swimming, or harsh exposure-adaptation pops?*
2. Toggle every added kill switch off and confirm it restores baseline output cleanly and drops pass cost back to `0.0 ms`.

### Prototype vs. Taste Boundary
- **Prototype experimentally and recommend a winner** (using matched A/B captures + ms cost) whenever an experiment can settle the choice: fill-removal vs. bounce-GI method, RT vs. raster reflection/shadow fallback at target FPS, near-field GTAO + contact shadows, chamfer geometry vs. normal bevel on stairs, AgX + toe parameters, grain cluster scale.
- **Leave pure aesthetic/taste choices to the user** with matched A/B pairs: overall mood (high-key vs. low-key shadow density), print-stock warmth/coolness, how heavily worn/aged surfaces should look, and gameplay vs. cutscene/photo-mode intensity for grain, halation, vignette, and lens flares.

---

## 5. Deliver Matched Proof & Critique Log

1. Pair with **`/z-stack:evidence`** (or the project's capture harness) to build a side-by-side slider report for all matched before/after pairs.
2. Report concisely in order:
   - **Whole-Game Tech Selection:** what was `NEEDED`, `TUNE EXISTING`, or `SKIPPED` (and why).
   - **Critique Iteration Log (Rounds 1 → N):** exact defects caught in each round and the fix that resolved them.
   - **Matched Evidence & FPS Budget:** before/after slider report link, `cinematic_check.py` regression signals, and idle matched frame-time deltas against `--fps`.
   - **Open Taste Choices:** aesthetic options for the user to pick from the A/B frames.
   - **Verified vs. Not Verified:** honest boundary—automated metrics are regression signals only, never a visual approval gate.

---

## Rules

- **Analyze the whole game before writing a line of shader code.** Select only the lighting craft and rendering tech the game actually needs and can afford.
- **Never ship Pass 1 as final.** Always run at least 2–3 visual critique-and-refinement rounds focused on macro lighting first, then close-up details (roughness, stair edges, contact, wetness), then motion/optics.
- **Keep FPS high.** Prefer baked static bounce + light probes, cached shadows, half/quarter-res temporal GI/AO/SSR/RT/froxels, radiance-cache multi-bounce feedback, compiled-out switches, and fused single-pass post so games stay smooth at 60–120+ FPS.
- **Subtract fake world light before adding post-FX.** Keep world negative fill strictly separated from hero-character/cutscene occlusion-gated silhouette rim lighting.
- **Roughness, contact, and human usage geometry carry realism.** Never paint lighting into albedo; never fake stair aging with uniform noise on razor-sharp 90° boxes.
- **Grain runs after TAA and tone mapping.** Pre-TAA grain is a bug.
- **Image metrics are regression signals, never quality approval.** Only visual inspection of matched frames (and any project blind-review gate) approves the look.
