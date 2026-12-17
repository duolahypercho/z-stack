---
name: game-ref-audit
description: >-
  Usage: /z-stack:game-ref-audit [--cards <day,golden,wet,night|auto>] [--spot <lat,lon[,heading]|place|biome>]
  [--ref <path>] [--generator <auto|image-generator|gemini|flux|manual>] [--rounds <N>]
  [--audit-only] [--swarm] [--switch <name>] [<target scene, spot, or goal>].
  Global, engine-agnostic real-world reference lookdev audit and enhancement workflow for any 3D game
  or renderer (WebGPU/wgpu, Unreal, Unity, Godot, Three.js, Blender, custom GLSL/WGSL/HLSL). Captures
  settled baseline game screenshots (plus A/B captures of existing opt-in switches), finds matching
  real-world eye-level street/location photography from openly licensed sources (Wikimedia Commons
  geosearch/search, KartaView CC-BY-SA, Mapillary, or user-supplied photos — respecting repository
  provenance rules), synthesizes dual-conditioned 1:1 photorealistic target images (game screenshot for
  strict 1:1 layout + real-world photo for lighting, materials, sky, and optics), performs a forensic
  pixel-to-shader root-cause audit across Lighting/GI/Shadows, Surface PBR/Roughness/Wetness/Foliage/Glass,
  and Camera/AgX Tone/Optics (`GAME-REF-AUDIT.md`), then implements switch-gated enhancements and iterates
  through multi-round visual critique (Rounds 1–3) with kill-switch parity, frame-budget benchmarks, and
  a 4-way interactive HTML comparison report. Use for /z-stack:game-ref-audit, /game-ref-audit,
  "gameref audit", "game ref audit", "screenshot + street view + image gen", "match real life 1:1",
  "nano banana photoreal audit", "compare game to real world photo", or making a 3D game match a
  real-world location and AI photoreal target 1:1.
---

# z-stack:game-ref-audit

Combine **settled game screenshots** + **matched real-world street-level photography** → synthesize **dual-conditioned 1:1 photorealistic targets** via image generation → run a **forensic pixel-to-shader audit** (`GAME-REF-AUDIT.md`) → **enhance the actual renderer behind a kill switch** across multi-round visual critiques until the live game converges toward the target 1:1.

```text
/z-stack:game-ref-audit                                        full 6-stage pipeline (capture -> real spot -> 1:1 target -> audit -> enhance -> 3 rounds)
/z-stack:game-ref-audit --audit-only                           capture + real spot + 1:1 target + GAME-REF-AUDIT.md & GAME-REF-PLAN.md (no code edits)
/z-stack:game-ref-audit --cards day,golden,wet,night           explicit lighting/weather matrix (default: auto-select 2-4 distinct regimes)
/z-stack:game-ref-audit --spot "37.7935,-122.3960,225"         explicit real-world GPS + compass heading (or place/biome description)
/z-stack:game-ref-audit --ref /path/to/real-photo.jpg          use a user-supplied real-world reference photo directly
/z-stack:game-ref-audit --swarm --rounds 3                     orchestrate parallel capture, real-spot, lighting, surface, post & verifier lanes
```

| Flag | Default | Behavior |
|---|---|---|
| `--cards` | `auto` | Comma-separated lighting/weather regimes to capture (default: 2–4 contrasting states such as `day`, `golden`, `wet`, `night` so fixes generalize physically instead of overfitting one angle). |
| `--spot` | `auto` | Real-world match anchor: GPS `lat,lon[,heading]` (auto-read from capture manifests when present), named place, or real-world biome/architecture analog for fictional worlds. |
| `--ref` | none | Path to one or more user-supplied real-world photos to pair with game captures (skips web search for those cards). |
| `--generator` | `auto` | Image-editing backend for dual-conditioned 1:1 targets: `auto` (prefers built-in `image-generator` / Nano Banana, else MCP image editor, else `manual` handoff), `image-generator`, `gemini`, `flux`, `manual`. |
| `--rounds` | `3` | Number of **Capture → Inspect → Critique → Refine** passes after Round 1 implementation (minimum 2 for non-trivial visual work). |
| `--switch` | `photoreal` | Kill-switch pair name (`--<switch>` / `--no-<switch>` or project equivalent); default stays opt-in until reviewed per house rules. |
| `--audit-only` | `off` | Stop after Stage 4 (`GAME-REF-AUDIT.md` + `GAME-REF-PLAN.md` + 4-way target report); touch zero product code. |
| `--swarm` | `off` | Run Stages 1–6 using the parallel zero-overlap lane architecture in [references/swarm-playbook.md](references/swarm-playbook.md). |

Read the references as you reach each stage:
- [references/prompt-templates.md](references/prompt-templates.md) — dual-conditioned 1:1 image-gen prompt templates (day, golden hour, wet/overcast, night, interior, nature) + strict geometry-lock & rejection rules.
- [references/audit-rubric.md](references/audit-rubric.md) — forensic pixel-to-shader root-cause map (Lighting/GI, Surface PBR/Wetness/Glass/Foliage, Exposure/AgX/Optics) + `GAME-REF-AUDIT.md` and `GAME-REF-PLAN.md` templates.
- [references/swarm-playbook.md](references/swarm-playbook.md) — parallel multi-agent / `/swarm` role split, compile-time switch contract, zero-overlap file ownership, and critique loop.

Deliverables:

| Location | Artifact | Purpose |
|---|---|---|
| Out-of-repo scratch (`<artifact-dir>/ref-audit/` or `/tmp/game-ref-audit/<slug>/`) | `baseline/`, `existing-optin/`, `real-life/`, `targets/`, `round1..N/`, `report.html` | Settled captures, real-world photos + `manifest.json` (source/URL/license), normalized 1:1 targets, regression JSONs, and interactive 4-way slider report. **Never committed to git.** |
| Project docs (uncommitted unless asked) | `GAME-REF-AUDIT.md`, `GAME-REF-PLAN.md` | Forensic visual + `file:line` root-cause tables, existing-switch A/B findings, kill-switch enhancement plan, and Round 1–N critique log. |

---

## Stage 0 — House Rules, Provenance & Capture Setup (Do This First)

Never jump straight into scraping photos or editing shaders. Lock the rules first:

1. **Read repository constraints:** `AGENTS.md`, `CLAUDE.md`, README, visual quality gates, frame-time budgets (e.g., `10 ms` / `16.6 ms` / `8.3 ms`), feature-switch conventions (`--no-<feature>`, quality tiers), and shader compiler limits (Apple Metal AGX IR, WebGL2 uniform/register limits, console wave occupancy). **House rules always outrank defaults.**
2. **Enforce imagery & data provenance rules:**
   - Check whether the project forbids **Google Maps, Google Earth, or Google Street View**, commercial game names, or committing third-party imagery.
   - Default strictly to **openly licensed street-level & location photography**: **Wikimedia Commons Geosearch/Search** (CC0 / CC-BY / CC-BY-SA / Public Domain), **KartaView / OpenStreetCam** (CC-BY-SA street-level), **Mapillary** (CC-BY-SA), **NPS / Library of Congress**, or user-supplied photos.
   - Store **all** real-world photos, AI targets, and capture frames strictly **outside the repository** (in your conversation artifact/scratch directory or `/tmp/`). Never commit or embed third-party or AI reference images in tracked folders.
3. **Pick a multi-regime card matrix (2–4 distinct lighting/weather states):**
   - One screenshot invites overfitting (a LUT that makes noon pop can ruin golden hour, rain, or night).
   - Standard 4-card set (adapt to the game's world):
     1. **Clear Daylight** (key-to-fill ratio, highlight headroom, sky chroma, foliage translucency, dry roughness).
     2. **Golden Hour / Low Grazing Sun** (raking edge relief, micro-bevels, shadow penumbra stability, warm-vs-cool canyon bounce, glare/fog leaks).
     3. **Overcast / Damp / Wet Rain** (porosity darkening, coherent puddle sheeting, near-field contact shadows, specular occlusion in crevices, wet reflections & streaks).
     4. **Night / Practicals** (light spill range, dark sky/facade floor without flat blue/grey wash, path-to-white highlight rolloff, halation, post-TAA film grain).
   - If the game has a single regime (e.g., indoor horror or stylized desert), pick 2–4 distinct camera angles covering wide framing + grazing hero material close-up + high-contrast practical light.
4. **Lock matched capture settings:** Record exact command line, build profile (release), resolution (e.g., `1920×1080`), camera pose, time of day, weather, and flags. If an unrelated slow subsystem (e.g., distant freeways/off-camera worlds) slows captures 10× and is absent from the cards, standardize its `--no-*` flag identically across baseline, existing-optin, and all rounds—never mix flags between before and after.

---

## Stage 1 — Capture Baseline, Existing Opt-In Switches & Perf Floor

1. **Capture Baseline (`baseline/`):** Render settled frames for every selected card using the project's capture command, test harness, Blender script, or browser/window screenshotter. Save accompanying pose/GPS/settings manifests beside each PNG.
2. **Capture Existing Opt-In Switches (`existing-optin/`, HIGH-VALUE STEP):**
   - Audit what lighting, reflection, atmosphere, or post-processing switches *already exist* off-by-default in the codebase.
   - Capture the exact same cards with candidate existing switches enabled and inspect them **before writing new code**.
   - *Why:* Existing opt-in switches frequently solve part of the gap **and** hide silent regressions (e.g., elevated black floor `p01`, milky veiling-glare wash, wide-bloom haze over dark glass, double-counted bounce). Catching those upfront stops you from bundling regressions into your new switch.
3. **Record baseline performance:** Run the project's benchmark/profiler (e.g., `--bench --check-max`) and save per-path GPU/CPU/wall timings (noting host load if non-idle).

---

## Stage 2 — Match the Real-World Eye-Level Street / Location Photo

Ground the AI target in real optical truth rather than generic "AI cinematic" imagination:

1. **Real-world / GPS-mapped games:** Read `(lat, lon, heading, street/landmark)` from each card's manifest (or `--spot`) and fetch candidate eye-level street photographs with the bundled script:
   ```bash
   python3 <this skill's base directory>/scripts/fetch_real_spot.py \
     --lat <LAT> --lon <LON> --radius 250 \
     --query "<street name> <city> <landmark>" \
     --kartaview \
     --out <scratch-dir>/real-life/<card> \
     --limit 12
   ```
   *(The script queries Wikimedia Commons Geosearch + Commons Search + optional KartaView CC-BY-SA street-level imagery, refuses Google Maps/Earth/Street View URLs, filters out SVGs/maps/tiny thumbnails, and records exact source URL, author, GPS, and license in `manifest.json`.)*
2. **Fictional or non-GPS games:** Use `--query` with the closest real-world architectural, weather, and biome analog (e.g., `"rainy neon narrow alley Tokyo night"`, `"sunlit limestone cathedral colonnade"`, `"Pacific Northwest redwood forest mist"`), or accept `--ref <path>`.
3. **Mandatory visual verification (never trust filenames):**
   - Inspect candidate photos with `read_file` side-by-side against the baseline game capture.
   - Reject plaques, aerials, maps, distorted panoramas, wrong angles, or heavily over-processed HDR photos.
   - Pick the best genuine **eye-level photographic match** per card (`real-life/<card>-real.jpg`) and log 3–5 concrete **real-world visual-truth notes** (actual stone/brick/asphalt reflectance, sky saturation & luminance, undercarriage/crevice shadow depth, night sky darkness, streetlamp vs interior Kelvin contrast).

---

## Stage 3 — Synthesize Dual-Conditioned 1:1 Photoreal Targets

Combine **Image 1 (Baseline Game Screenshot)** + **Image 2 (Verified Real-World Photo)** inside the image generator so geometry stays 100% locked to the game while light, materials, atmosphere, and optics come from real life:

1. **Invoke image editing with BOTH references** (using templates in [references/prompt-templates.md](references/prompt-templates.md)):
   - **Image 1 = strict 1:1 layout, camera, FOV, architecture, vehicles, foliage, props, and time/weather anchor.**
   - **Image 2 = real-world visual-truth donor** (sun/sky contrast ratio, true material reflectance & roughness, authentic wet porosity & reflections, real foliage translucency, authentic night color temperatures, full-frame 35mm camera optics).
   - **Explicit forbids:** Never insert foreign tents, vehicles, signs, buildings, or camera shifts from Image 2; never hallucinate architectural redesigns that a shader/lookdev pass cannot reproduce.
   - *Backend order (`--generator auto`):* Built-in `image-generator` subagent (Nano Banana / Gemini Image) → connected image-editing MCP tool → if no image-gen tool is available (or `--generator manual`), write the ready-to-paste dual-reference prompt + both paths and pause for the user's generated target paths.
   - *(Note for `/swarm` sessions: swarm workers often lack `invoke_subagent`; the coordinator invokes `image-generator` in parallel and posts the saved target paths back to the board.)*
2. **Normalize every target to exact baseline pixel dimensions:**
   ```bash
   python3 <this skill's base directory>/scripts/ref_audit.py normalize \
     --reference <scratch-dir>/baseline/<card>.png \
     --input <raw-generated-target.jpg> \
     --out <scratch-dir>/targets/<card>.png
   ```
3. **Visual 1:1 gate on every target:** Open each normalized target side-by-side with its baseline PNG via `read_file`. If geometry drifted, camera FOV shifted, or the generator invented new structures/props, tighten the lock wording and re-generate that card before auditing.

---

## Stage 4 — Forensic Pixel-to-Shader Audit (`GAME-REF-AUDIT.md`)

**Never treat the AI target as a global color LUT.** Decompose every visible gap down to its physical root cause in the renderer:

1. **Quantitative regression profiling (signals only — never visual approval):**
   ```bash
   python3 <this skill's base directory>/scripts/ref_audit.py compare \
     --baseline <scratch-dir>/baseline/<card>.png \
     --target <scratch-dir>/targets/<card>.png \
     --optin <scratch-dir>/existing-optin/<card>.png \
     --real <scratch-dir>/real-life/<card>-real.jpg \
     --json-out <scratch-dir>/diag-<card>.json
   ```
   Check `p01/p05/p50/p95/p99`, contrast ratio (`p95/p05`), shadow mass (`<25%`), near-black crush (`<2%`), highlight clip (`>98%`), dark/midtone RGB color cast, saturation, and edge micro-contrast across all cards.
2. **Visual & squint dissection:** Inspect full-res frames, ~160 px grayscale thumbnails (eye-guiding value hierarchy), and zoomed 1:1 crops of hero surfaces (road, sidewalk/joints, masonry/trim, glass reflections, trees/foliage, vehicles, contact crevices, light fixtures).
3. **Root-cause code tracing (`file:line`):** Using [references/audit-rubric.md](references/audit-rubric.md), map every visible discrepancy into three clean, non-overlapping engineering lanes:
   - **Lane A — Lighting, Shadows, GI, Reflections & Atmosphere:** Unmotivated world fill (`ambient`, `hemi`, unshadowed world `rim`, flat `shade_fill`, flat night blue wash), double-counted bounce, grazing shadow bias/cutouts, near-field GTAO tangent bias (missing 4–30 mm tire/shoe/curb/arch crevices), RT proxy/impostor lighting errors (e.g., glowing flat tree proxies in glass reflections), specular occlusion leaks in wet crevices, practical/storefront light spill falloff, near-camera volumetric haze leaks, sky chromaticity.
   - **Lane B — Surface PBR, Roughness, Aging, Wetness, Glass, Foliage & Vehicles:** Flat roughness clamps, uniform blotch noise, wet porosity darkening & coherent puddle sheeting (replacing speckle confetti), wet lane/crosswalk paint, mortar/expansion-joint cavity AO, architectural glazing Fresnel & interior depth, foliage crown self-shadowing + cuticle + backlit translucency, metallic rail/pole sheen, 4–8 mm micro-bevels, vehicle clearcoat & deep dark tires—all paired with NDF specular AA.
   - **Lane C — Exposure, Tone Mapping, Color Science, Optics & Switch Plumbing:** Compile-time switch/kill-switch contract (`SF_<SWITCH>` + lean shader stripping for compiler-limited passes like Metal AGX IR), strict `f(0)=0` black floor (killing veiling-glare lifts & wide-bloom silk), daylight highlight headroom + AgX path-to-white, C¹ H&D shadow toe, hour-appropriate white balance & chroma, restrained emulsion halation, `cos⁴` vignette, and post-TAA organic dye-cloud film grain + triangular dither.
4. **Write `GAME-REF-AUDIT.md`** (and `GAME-REF-PLAN.md` if `--audit-only`), separating:
   - **Physical/radiometric bugs** (always fix first).
   - **Experimental choices** (prototype & pick winner via matched A/B captures + ms delta).
   - **Pure taste choices** (shadow mood density, grain/halation strength, weathering heaviness — flag for user sign-off).

If `--audit-only` is set, build the initial baseline/target/real-photo HTML report (`scripts/ref_audit.py report`) and **stop without editing product code**.

---

## Stage 5 — Switch-Gated Enhancement Implementation

Pair seamlessly with **`/z-stack:game-cinematic`** physical craft while targeting the exact gaps logged in `GAME-REF-AUDIT.md`:

1. **Land the kill-switch contract first:**
   - Wire `--<switch>` / `--no-<switch>` (opt-in everywhere by default unless house rules explicitly approve promoting it) and compile-time shader guard (`SF_<SWITCH>` / conditional strip directives) so toggling it off compiles every change out (`0.0 ms` delta, bit-identical baseline output).
   - On compiler-constrained targets (e.g., Apple Metal AGX IR), split heavy city-only shader blocks from lean shared passes (`agents`, `props-cutout`, `hlod`).
   - Do **not** blindly bundle existing opt-in flags that Stage 1 proved regressed black floor or contrast—either exclude them or override their offending terms under the new switch.
2. **Coordinate shared surface/lighting seams explicitly:** Before writing shaders, lock who owns wet darkening vs puddle height masks, who owns night practical spill vs emission, and who owns shadow/AO terms so two lanes never double-darken or fight each other.
3. **Implement Lanes A, B, and C cleanly** (sequentially solo, or in parallel isolated worktrees via `--swarm` per [references/swarm-playbook.md](references/swarm-playbook.md)).
4. **Compile & validate shaders BEFORE rendering:** Run shader/MSL/SPIR-V/WGSL validators and unit tests for both switch `false` and `true` states (confirming `false` leaves baseline shader text intact and `true` passes compiler limits).

---

## Stage 6 — Multi-Round Capture → Critique → Refine Loop (`--rounds`, default 3)

**Never declare victory on Pass 1.** Run structured visual critique rounds against BOTH the **1:1 AI Target** and the **Real-World Photo**:

### Round 1 — Macro Lighting, Contrast Ratios, Black Floor & Runtime Sanity
1. Capture all cards with `--<switch>` ON using the exact Stage 0 standardized command. Check runtime GPU/driver logs for zero shader warnings or pipeline failures.
2. Run `scripts/ref_audit.py compare --baseline ... --after ... --target ... --real ...` on every card.
3. Visually inspect every card (full view + ~160 px grayscale squint strip) against Baseline, 1:1 Target, and Real-World Photo. Hunt ruthlessly for:
   - Washed-out shadows (`p01` still elevated) OR crushed dead blacks (`>2%` black crush hiding readable detail)?
   - Sunlit highlights still dim/compressed vs real daylight, or clipping into flat neon primaries?
   - Any proxy/RT reflection glitches, shadow cutouts, or fog/glare smears remaining?
   - Any GPU ms spike breaking the frame budget?
4. Fix macro lighting, exposure, black floor, and glaring bugs before touching micro-polish.

### Round 2 — Zoomed-In Material, Reflection, Wetness & Real-Spot Calibration
1. Inspect zoomed crops of key hero surfaces (road asphalt, sidewalk slabs/joints, brick/stone masonry, window glazing, trees/palms, cars/tires, wet puddles, night storefront spill) side-by-side with the 1:1 Target and Real-World Photo.
2. Hunt for remaining CG tells:
   - Wet streets still reading grey/matte instead of deep porous dark charcoal with coherent specular reflections & taillight streaks?
   - Objects/cars/feet still subtly floating (weak near-field contact AO/shadows)?
   - Architectural glass reflecting flat blobs or chalky sky instead of deep crisp Fresnel + real interior depth?
   - Foliage reading like flat dark silhouettes or cartoon neon green instead of layered canopy self-occlusion + backlit translucency?
   - Night facades carrying flat cold slate-blue wash instead of deep charcoal + warm practical bounce?
3. Tighten the top 2–4 defects per lane and re-capture the exact same cards.

### Round 3 — Temporal Stability, Kill-Switch Parity, Bench Gate & 4-Way Evidence
1. Check motion / multi-frame stability (zero 1-px specular shimmer on rails/bevels/puddles, clean post-TAA grain, clean skies, consistent exposure across hours).
2. **Kill-switch verification:** Capture `--no-<switch>` and verify exact restoration of baseline output + `0.0 ms` cost delta.
3. **Performance gate:** Run idle matched benchmarks with and without `--<switch>` and report exact median / p95 / max ms deltas per bench path against the project's frame budget.
4. **Tests & diff hygiene:** Run all touched crate/module test suites and `git diff --check`.
5. **Build the interactive 4-way visual report:**
   ```bash
   python3 <this skill's base directory>/scripts/ref_audit.py report \
     --out <scratch-dir>/report \
     --title "<Project> — Real-World + 1:1 Reference Lookdev Audit" \
     --card "<name>|<baseline.png>|<after.png>|<target.png>|<real.jpg>|<caption note>"
   ```
6. **Deliver concise handoff report:**
   - Matched real-world spots (GPS/place, source URL, license) & 1:1 target summary.
   - Audit & Critique Iteration Log (Rounds 1 → N: exact defects caught and fixed per round).
   - Interactive 4-way `report.html` link + per-card `ref_audit.py` metric progression (Baseline → Final → 1:1 Target).
   - Exact verified commands, test results, kill-switch parity, and idle matched FPS/ms deltas.
   - Pure aesthetic/taste choices left for the owner (mood shadow density, grain/halation intensity, weathering heaviness).
   - **Honest verification boundary:** Automated metrics and AI targets are lookdev guides and regression signals only; they never substitute for a project's independent blind human quality gate (carry forward any recorded project visual-gate status, e.g., `REJECT`).

---

## Rules

- **House rules outrank everything.** Never violate provenance rules (e.g., never use Google Maps/Earth/Street View when forbidden), never commit third-party photos or AI targets into the repository, never weaken failing tests or gates.
- **Dual-condition every 1:1 target.** Always ground image-gen edits with BOTH the game screenshot (strict 1:1 geometry lock) AND a visually verified real-world eye-level photo (true optical/material ground truth).
- **Test existing opt-in flags before writing new code.** Never blindly stack broken legacy switches into a new photoreal preset.
- **Fix radiometric & PBR root causes, never fake it with a LUT.** Subtract unmotivated world fill, tighten contact occlusion, calibrate roughness/porosity/glazing/foliage, and fix image formation cleanly in shaders.
- **One compile-time kill switch restores baseline bit-for-bit (`0.0 ms` delta).**
- **Never ship Pass 1.** Always iterate 2–3 visual critique rounds across multiple lighting regimes (day, golden, wet, night) and verify idle frame-time deltas before handing back.
- **Metrics and AI images are regression/lookdev guides, never final visual approval.**
