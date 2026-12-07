---
name: tpose-turnaround
description: >-
  Usage: /z-stack:tpose-turnaround [<style>] <prompt> (also /tpose-turnaround;
  defaults to photorealistic).
  Generate four consistent, aligned 1:1 orthographic T-pose turnaround images
  (front, back, left, right) of a character, animal, bird, creature, or riggable
  3D subject in the requested art style (default: photorealistic) on a pure
  white background. Uses an anchor-first conditioning sequence (front -> back +
  left -> right), visual inspection at each stage, and a deterministic alignment
  script so all four PNGs match in style, identity, anatomy, height, wing/arm
  elevation, and foot baseline. Use when the user invokes /z-stack:tpose-turnaround
  or /tpose-turnaround <style> <prompt> or asks for 4-view T-pose images, T-pose
  turnaround sheets, multi-view 3D rigging references (left, right, front, back),
  or "4 images with T-pose / T-post".
---

# T-Pose 4-View Turnaround

Usage: `/z-stack:tpose-turnaround [<style>] <prompt>` (or `/tpose-turnaround`; default `<style>`: `photorealistic`)

Generate four separate, pixel-aligned `1024x1024` orthographic **T-pose** PNGs (`<slug>_tpose_left.png`, `<slug>_tpose_right.png`, `<slug>_tpose_front.png`, `<slug>_tpose_back.png`) in the requested `<style>` (defaulting to **photorealistic** when omitted), ready for Blender/Maya orthographic image planes, 3D character/creature rigging, or multi-view 3D generators.

Never generate all four views independently from text alone — style, identity, markings, proportions, and scale will drift. Follow the anchor-first sequence below and inspect every generated image before moving on.

## 1. Parse `<style>` and `<prompt>`

Parse the user's invocation as **`[<style>] <prompt>`**:

- If the arguments start with a quoted phrase (e.g., `"hand painted" fox` or `"clay sculpt" eagle`), use the quoted phrase as `<style>` and the rest as `<prompt>`.
- Otherwise, if the first word/token names a visual style (such as `photorealistic`, `realistic`, `stylized`, `low-poly`, `lowpoly`, `anime`, `cel`, `cel-shaded`, `cartoon`, `hand-painted`, `clay`, `sculpt`, `voxel`, `pixel`, `watercolor`, `comic`, `ps1`, `retro`, `chibi`, `miniature`, `plastic`, `toy`, etc.), treat that token as `<style>` and the remainder as `<prompt>`.
- If the user omits `<style>` and passes only a subject (e.g., `/tpose-turnaround American crow`), default `<style>` to **`photorealistic`** and treat the full input as `<prompt>`.

### Style guidance presets

Expand `<style>` consistently across all four prompts (or follow any custom `<style>` phrase verbatim while keeping uniform neutral studio lighting and pure `#FFFFFF` background):

| `<style>` | Visual & rendering direction locked across all 4 views |
| --- | --- |
| `photorealistic` (default; alias: `realistic`) | Crisp photorealistic 3D-asset studio reference photograph/render, fine lifelike feather/fur/fabric/skin micro-detail, soft even diffuse neutral studio daylight, zero crushed blacks or harsh shadows. |
| `stylized` / `hand-painted` | Clean stylized 3D game-art asset render with appealing simplified forms, crisp hand-painted PBR texture work, clear readable silhouettes, soft even neutral studio lighting. |
| `low-poly` / `lowpoly` | Crisp faceted low-poly 3D game model aesthetic with clean geometric planar faces, flat-shaded or minimal color-blocked texture detail, consistent polygon density across all four views. |
| `anime` / `cel` / `cel-shaded` | Crisp anime/cel-shaded character/creature turnaround sheet aesthetic with clean uniform ink linework, flat cel-shaded base colors, minimal clean shadow bands, sharp readable shapes. |
| `clay` / `sculpt` | Smooth matte neutral-gray 3D ZBrush/Blender clay sculpt render with soft ambient occlusion and crisp sculpted anatomy/forms (no color albedo textures). |
| `voxel` / `pixel` | Crisp orthographic voxel 3D model or pixel-art turnaround look with consistent grid/voxel scale across all four views. |
| Any custom `<style>` | Apply the requested aesthetic faithfully (palette, brushwork/shading, material feel, proportions) and lock every later view directly to the approved Front image's exact rendering style. |

## 2. Lock down subject & T-pose geometry

Before generating, settle four specifics (ask the user only if genuinely ambiguous):

1. **Subject identity & details:** From `<prompt>`, nail down exact species/character, outfit/plumage/markings, colors, accessories, and proportions.
2. **Rigging pose by body type:**
   - **Humanoid / biped / robot (T-pose):** Upright neutral stance, head looking straight ahead, feet slightly apart and parallel on a flat baseline, **both arms stretched straight out horizontally 90° left and right at shoulder height**, palms facing down (or forward if requested), fingers relaxed and straight.
   - **Bird / winged creature (T-pose):** Upright neutral standing stance, feet planted squarely side-by-side on a flat baseline, **both wings fully outstretched horizontally 90° left and right at shoulder height** (flat horizontal leading edge, neatly fanned flight feathers, NOT folded, NOT raised in a V-shape).
   - **Quadruped / non-winged mammal (NO T-pose — neutral standing bind pose):** Never force a T-pose or splayed legs on dogs, cats, foxes, horses, or other quadrupeds. Use a clean, symmetrical four-legged standing bind pose: all four legs standing straight and evenly planted on a flat invisible baseline (front legs straight under shoulders, hind legs naturally angled under hips, not mid-stride, not sitting), head level looking straight ahead, mouth relaxed/closed (no tongue sticking out), tail centered naturally, and no collar/harness unless requested.
3. **Orthographic camera convention:**
   - **Front (0°):** Dead-center straight-on; subject faces strictly toward the camera.
   - **Back (180°):** Dead-center straight-behind; subject faces strictly away from the camera (face/beak completely hidden).
   - **Left (90° left profile):** Subject's **left side** faces the camera — head/face/beak points strictly **LEFT**, tail/back faces **RIGHT**.
   - **Right (90° right profile):** Subject's **right side** faces the camera — head/face/beak points strictly **RIGHT**, tail/back faces **LEFT**.
4. **Studio lighting, background & output location:**
   - Soft, even, diffuse neutral studio lighting (zero harsh directional shadows so colors/materials read cleanly on all four sides) on a pure solid white `#FFFFFF` background with **zero cast shadows, zero ground plane, zero borders, and zero text or labels**.
   - Save final PNGs in the conversation artifact directory (or the folder the user named); keep workspace repositories clean unless asked to write into the repo.

## 3. Generate in anchor-first order

Use your image generation tool (in Antigravity, delegate to the `image-generator` subagent; in other harnesses, use the configured image generation tool) in the anchor-first sequence that matches the subject's body type:

- **T-pose subjects (humanoids, bipeds, robots, birds, winged creatures):** `FRONT` → `BACK` + `LEFT` → `RIGHT` (Front is widest due to outstretched arms/wings).
- **Quadrupeds (dogs, cats, foxes, horses, etc. — no T-pose):** `LEFT` → `RIGHT` + `FRONT` + `BACK` (Left side profile is widest and locks body length, muzzle/ear profile, topline, leg/hock angles, tail, and coat markings; then generate `RIGHT`, `FRONT`, and `BACK` in parallel conditioned directly on the approved `LEFT` image, and name outputs `<slug>_left.png`, `<slug>_right.png`, `<slug>_front.png`, `<slug>_back.png`).

### T-pose sequence (`FRONT` → `BACK` + `LEFT` → `RIGHT`)

### Step A — Canonical FRONT T-pose (the anchor)

Generate the `1:1` square **FRONT** 0° T-pose image first, applying both **`<style>`** and **`<prompt>`**. In T-pose, the outstretched arms/wings set the widest horizontal span, so Front locks the exact art style, wingspan/armspan, vertical proportions, face/head identity, clothing/plumage palette, and leg stance.

Include in the prompt:
- The chosen **`<style>`** direction from Section 1.
- Strict 0° dead-center symmetrical orthographic front elevation (no 3/4 turn, no head tilt).
- Full horizontal T-pose with ~5–8% pure white margin beyond both outstretched wingtips/fingertips (zero cropping) and generous top/bottom white margins.
- Pure `#FFFFFF` background, soft diffuse studio lighting, zero cast shadows/ground/text.

**Inspect FRONT immediately** (open the saved image with your file-reading tool). Do not proceed until FRONT matches `<style>` and `<prompt>`, is dead-center symmetrical, genuinely T-posed, uncropped, and free of background clutter or text.

### Step B — Matched BACK and LEFT T-pose (in parallel)

Condition **strictly on the approved T-pose FRONT image** (never pass a folded-arm or folded-wing reference photo into Step B — doing so tricks image generators into painting a phantom folded wing or second arm onto the torso!). Explicitly carry forward the exact **`<style>`** and visual rendering of `FRONT`.

1. **BACK (180°):** Reference the approved `FRONT` T-pose image. Require:
   - Identical `<style>`, linework/shading/materials, silhouette, outstretched horizontal span, wing/arm thickness, head crown height, torso width, leg stance, and vertical framing matching `FRONT`.
   - Facing strictly straight away (face/beak hidden), anatomically accurate rear details (back of head, dorsal markings/back of clothing, rump/tail, backs of legs/heels).
2. **LEFT (90° left profile):** Reference the approved `FRONT` T-pose image (and if generating sequentially, `BACK` too for accurate torso/tail angle). Require:
   - Identical `<style>` and rendering as `FRONT`.
   - Strict 90° eye-level side profile facing strictly **LEFT** (head/beak left, back/tail right), matching the exact upright torso posture, tail drop, and leg stance of `FRONT`/`BACK`.
   - **Outstretched left arm/wing viewed end-on:** Explicitly state that the left arm/wing is stretched straight out horizontally 90° directly toward the camera (heavily foreshortened end-on at shoulder height, matching the leading-to-trailing vertical span of `FRONT`), leaving the side flank/torso/hips cleanly visible with **ZERO folded arm/wing against the body**, **ZERO arm/wing swept backward behind the body**, and **ZERO arm/wing raised upward in a V-shape**.
   - Exact same vertical framing and crown-to-feet height as `FRONT`.

**Inspect BACK and LEFT immediately.** Check for the common side-view T-pose failure modes:
- A phantom folded wing/arm drawn on the flank behind the foreshortened limb -> regenerate `LEFT` conditioning ONLY on T-pose `FRONT` + `BACK` (never a folded reference).
- The outstretched wing/arm swept backward behind the body -> tighten the prompt to emphasize end-on foreshortening pointing directly toward the camera lens.
- Style drift or posture/tail angle contradicting `BACK` -> explicitly match the `<style>` and dorsal/tail slope visible in `FRONT`/`BACK`.

### Step C — Matched RIGHT T-pose (anchored to approved LEFT)

Once `LEFT` passes visual inspection, generate **RIGHT** conditioning directly on the approved `LEFT` T-pose image:
- Exact opposite 180° side profile showing the subject's **RIGHT** side facing strictly **RIGHT** (tail/back extending **LEFT**).
- Identical `<style>`, posture, foreshortened outstretched right arm/wing at shoulder height, exposed clean flank, markings/clothing, vertical framing, lighting, and pure `#FFFFFF` background.

**Inspect RIGHT immediately** to confirm crisp mirror consistency with `LEFT` and zero artifacts.

## 4. Align all four views to exact orthographic scale

Even strong image generators vary crown-to-feet height by 5–10% across views. Run the bundled alignment script to normalize all four views onto identical `1024x1024` pure `#FFFFFF` PNGs with pixel-exact crown height and foot baseline, plus a horizontal guide-line verification strip:

```bash
python3 <this skill's base directory>/scripts/align_turnaround.py \
  --front <front_raw> \
  --back <back_raw> \
  --left <left_raw> \
  --right <right_raw> \
  --out-dir <output_dir> \
  --prefix <subject_slug>_tpose \
  --size 1024
```

What the script does:
- Flood-fills border-connected near-white JPEG compression noise (and faint ground contact shadows) to pure `(255, 255, 255)` without touching interior white feathers, eyes, or clothing.
- Measures the tight foreground bounding box of all four images and computes a single uniform target vertical height that guarantees the widest view (`front`/`back` outstretched span) fits cleanly inside the canvas with safe horizontal padding.
- Rescales all four views with Lanczos resampling so every view lands on the **exact same top-of-head pixel row and bottom-of-feet pixel row**, centered cleanly on `1024x1024` pure `#FFFFFF` PNGs:
  - `<prefix>_left.png`
  - `<prefix>_right.png`
  - `<prefix>_front.png`
  - `<prefix>_back.png`
- Writes `<prefix>_align_check.png` (a 4-panel horizontal strip with subtle guide lines across crown, eye/head, shoulder/wing-top, lower-wing/hip, and foot baseline).

Optional flags:
- `--bg-threshold <int>`: max RGB delta from `255` flood-filled as exterior white background (default `12` — safe for white feathers/clothing; raise to `45`–`60` on dark subjects if a faint light-gray floor shadow line persists beneath the feet).
- `--transparent`: export RGBA PNGs with exterior white background removed (keep default opaque pure white unless the user requests transparency).
- `--size <px>`: output square resolution (default `1024`).
- `--pad-x <frac>` / `--pad-y <frac>`: minimum horizontal/vertical margins (defaults `0.03` and `0.08`).
- `--check-strip <path>`: custom path for the alignment check strip (e.g., inside a `scratch/` folder so it doesn't clutter the final deliverables).

## 5. Final visual check and handoff

1. **Inspect `<prefix>_align_check.png`** (and spot-check an individual aligned PNG if floor shadows were cleaned) with your file-reading tool. Verify:
   - Crown top and foot bottom hit the top and bottom guide lines cleanly across all four views.
   - Eye level, shoulder/wing leading edge, and wing trailing edge / hip level align across `left`, `right`, `front`, and `back`.
   - Zero cropped wingtips/fingertips, zero phantom folded limbs, zero residual floor shadow specks, zero background seams, and consistent `<style>` across all four panels.
   - If any view still drifts noticeably in style, silhouette, or anatomy, regenerate just that single view and re-run `align_turnaround.py`.
2. **Present all four separate PNGs** clearly labeled (`Left`, `Right`, `Front`, `Back`) with clickable file links (and inline previews when supported), noting the style used. Offer optional follow-ups (top-down view, transparent PNGs, A-pose, or copying into a project asset folder).

## Rules

- Always inspect every generated image and the final alignment strip visually before delivering.
- Keep `<style>` strictly consistent across all four views; never mix photorealistic and stylized/cel-shaded views in the same turnaround.
- Never pass a folded-arm or folded-wing reference image into T-pose side-view generation.
- Never distort aspect ratio (always scale uniformly on X and Y when aligning).
- Never crop off outstretched wingtips, fingertips, or feet.
- Keep output files free of text labels, watermarks, divider borders, and cast shadows unless the user explicitly asks for a labeled sheet.
