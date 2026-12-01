---
name: bird
description: >-
  Usage: /z-stack:bird [--style <style>] [--creator <off|tripo|meshy|fal>]
  [--animations <ask|preset|custom>] [--setup <check|tripo|meshy|fal|all>]
  <prompt> (defaults: --style photorealistic, --creator off, --animations ask).
  End-to-end 3D bird creation pipeline in Blender: generates two aligned 4-view
  orthographic turnaround sets (front, back, left, right) for both open-wing
  T-pose and closed-wing idle postures; creates or imports both GLB meshes
  (waiting for user meshes when --creator off, or calling Tripo AI, Meshy AI,
  or fal.ai via MCP or CLI); asks about skeleton and animation choices; rigs
  both meshes to a shared 52-bone universal avian skeleton (Bird_Rig) with
  blinking eyelids, split articulated beak, zero unweighted vertices, and
  optional audio sync; visually inspects critique sheets; and renders a final
  HD demo video. Use when the user invokes /z-stack:bird or asks to generate,
  rig, animate, and demo a 3D bird from a prompt.
---

# z-stack:bird

End-to-end dual-mesh 3D bird asset, rig, animation, and HD demo video pipeline.

**Usage:**
```text
/z-stack:bird [--style <style>] [--creator <off|tripo|meshy|fal>] [--animations <ask|preset|custom>] [--coo-audio <path>] [--flap-audio <path>] <prompt>
/z-stack:bird --setup <check|tripo|meshy|fal|all> [--mode <cli|mcp|both|zstack-mcp>]
```

Why dual-mesh? Folding a single solid AI-generated T-pose mesh into closed idle wings causes shoulder/armpit distortion and breaks the folded wing silhouette. Generating **both** an open-wing flight mesh and a matching closed-wing idle/walk mesh—and binding both to the **exact same 52-bone universal avian skeleton (`Bird_Rig`)**—gives photoreal closed wings on the ground, crisp full-span wingbeats in flight, and an instant seamless swap on takeoff and touchdown.

---

## 1. Parse Flags and Prompt

Parse the invocation before generating anything:

| Flag | Default | Accepted values | Behavior |
|---|---|---|---|
| `--style` | `photorealistic` | `photorealistic`, `stylized`, `hand-painted`, `low-poly`, `anime`, `cel-shaded`, `clay`, `voxel`, or any quoted custom phrase | Locks rendering style across all 8 turnaround views. |
| `--creator` (aliases: `--asset-creator`, `--3d`) | `off` | `off`, `tripo`, `meshy`, `fal` | `off`: generate all 8 turnaround PNGs, then **wait for the user** to supply both `.glb`/`.fbx` meshes. `tripo` / `meshy` / `fal`: auto-generate both GLBs via MCP or CLI. |
| `--fal-model` | `tripo3d/h3.1/multiview-to-3d` | Any fal.ai multiview-to-3D model ID (e.g. `fal-ai/hunyuan3d/v2/multi-view`, `meshy/v7/multi-image-to-3d`) | Only used when `--creator fal`. |
| `--animations` | `ask` | `ask`, `preset`, `custom` | `ask` (default): ask the user before rigging whether to use our bundled skeleton/animations or custom ones. |
| `--audio-creator` | `ask` | `ask`, `off`, `elevenlabs`, `fal` | `ask` (default): ask whether to generate bird call & wing-flap SFX via ElevenLabs or fal.ai (MCP or CLI), use uploaded files, or keep silent procedural timing. |
| `--height` | `0.55` | Float (meters) | Normalized standing crown height in Blender. |
| `--coo-audio` / `--flap-audio` | *(none)* | Paths to `.mp3` / `.wav` | Optional bird call & wing-flap SFX; enables FFT pitch/RMS beak sync and wing-clap peak lock. |
| `--setup` | *(none)* | `check`, `tripo`, `meshy`, `fal`, `elevenlabs`, `all` | Checks or installs 3D & audio provider CLIs/MCPs (see Section 2) and exits without running the bird pipeline if no `<prompt>` is given. |
| `<prompt>` | *(required unless `--setup`)* | Species & appearance description | e.g., `rock pigeon`, `American crow`, `blue jay`, `barn owl`. |

If the user gives a bare prompt with no flags (e.g. `/z-stack:bird snowy owl`), default to `--style photorealistic --creator off --animations ask`.

### Style guidance presets

Expand `--style` identically across all 8 images (4 open-wing + 4 closed-wing):

- **`photorealistic` (default):** Crisp photorealistic 3D-asset studio reference render, fine lifelike feather micro-detail, soft even diffuse neutral studio daylight, zero crushed blacks or harsh shadows.
- **`stylized` / `hand-painted`:** Clean stylized 3D game-art asset render with appealing simplified forms, crisp hand-painted PBR texture work, clear readable silhouettes, soft neutral studio lighting.
- **`low-poly`:** Crisp faceted low-poly 3D game model aesthetic with clean geometric planar faces and consistent polygon density across all views.
- **`anime` / `cel-shaded`:** Crisp anime/cel-shaded turnaround aesthetic with clean uniform ink linework and flat cel-shaded color bands.
- **`clay`:** Smooth matte neutral-gray 3D sculpt render with soft ambient occlusion and crisp sculpted feather forms (no albedo texture).
- **Custom phrase:** Follow the user's style phrase verbatim across all 8 views while keeping pure `#FFFFFF` studio background and even neutral lighting.

---

## 2. Provider Setup & Diagnostics (`--creator` / `--setup`)

Read [references/providers.md](references/providers.md) when setting up or troubleshooting providers.

1. If the user ran `--setup <target>` or passed `--creator tripo|meshy|fal`, run the preflight check first:

   ```bash
   python3 <this skill's base directory>/scripts/setup_providers.py --check
   ```

2. Resolution order when `--creator` is `tripo`, `meshy`, or `fal`:
   - **Active MCP server first:** If the matching MCP server (`tripo-mcp`, `meshy-ai`, or `fal`) is already connected in the current session, call its multiview-to-3D tool directly.
   - **Installed CLI or API key next:** Use `scripts/generate_3d.py --provider <tripo|meshy|fal>` (works with zero extra dependencies using `TRIPO_API_KEY`, `MESHY_API_KEY`, or `FAL_KEY`, or via `meshy-cli` / `tripo3d` / `fal-client` when installed).
   - **Not installed / not configured yet:** Offer to install it right away with `setup_providers.py`:

     ```bash
     # Install CLI/SDK and/or register the MCP server inside z-stack:
     python3 <this skill's base directory>/scripts/setup_providers.py --install tripo --mode both
     python3 <this skill's base directory>/scripts/setup_providers.py --install meshy --mode both
     python3 <this skill's base directory>/scripts/setup_providers.py --install fal --mode both
     # Or merge selected MCP server(s) directly into z-stack's plugin mcp_config.json:
     python3 <this skill's base directory>/scripts/setup_providers.py --install meshy --mode zstack-mcp
     ```

   Never block the user if they prefer not to install a provider—offer to fall back cleanly to `--creator off` (generate all 8 turnaround images and wait for their uploaded GLBs).

---

## 3. Generate Both 4-View Turnaround Sets (8 Aligned PNGs)

Create an output working folder (use the conversation artifact directory or a user-specified directory; never pollute a project git repository unless asked). Never generate views independently from text alone—style, markings, proportions, and beak shape will drift. Use strict anchor-first conditioning and visually inspect every image with your file-reading tool before proceeding.

**Universal studio rules for ALL 8 views:**
- Exact `<style>` locked across every view.
- Pure solid white `#FFFFFF` background, soft even diffuse neutral studio lighting, **zero cast shadows, zero ground plane, zero borders, zero text/labels**.
- Upright neutral standing stance on a flat invisible baseline, **~5–8% white margin** around the widest extremities (zero cropping).
- Strict orthographic elevations:
  - **Front (`0°`):** Facing dead-center straight toward camera.
  - **Back (`180°`):** Facing dead-center straight away (beak/face completely hidden).
  - **Left (`90°` left profile):** Bird's left side faces camera — beak points strictly **LEFT**, tail extends **RIGHT**.
  - **Right (`90°` right profile):** Bird's right side faces camera — beak points strictly **RIGHT**, tail extends **LEFT**.

### Set A — Open-Wing T-Pose (4 views: `FRONT` → `BACK` + `LEFT` → `RIGHT`)

1. **OPEN FRONT (Master Anchor):** Generate `1:1` square orthographic `0°` front T-pose matching `<style>` and `<prompt>`. Feet planted side-by-side; **both wings fully outstretched horizontally 90° left and right at shoulder height** (flat horizontal leading edge, neatly fanned primary/secondary feathers, NOT folded, NOT raised in a V). **Inspect visually before continuing.**
2. **OPEN BACK & OPEN LEFT (in parallel, conditioned STRICTLY on approved `OPEN FRONT`):**
   - Never pass a folded-wing image here—doing so causes phantom folded wings on the flank.
   - `OPEN BACK`: exact match to `OPEN FRONT` span, crown/feet height, dorsal plumage, rump, and tail.
   - `OPEN LEFT`: strict 90° left profile (beak **LEFT**, tail **RIGHT**). Left wing extends straight out 90° directly toward the camera (heavily foreshortened end-on at shoulder height), clean exposed side flank with **zero folded wing against the body** and **zero wing swept backward**.
   - **Inspect both visually**; regenerate either if a phantom folded wing or posture drift appears.
3. **OPEN RIGHT (conditioned on approved `OPEN LEFT`):** Exact opposite 180° side profile (beak **RIGHT**, tail **LEFT**), identical `<style>`, foreshortened outstretched right wing, clean flank. **Inspect visually.**
4. **Align Set A to pixel-matched `1024×1024` PNGs:**

   ```bash
   python3 <this skill's base directory>/scripts/align_turnaround.py \
     --front <open_front_raw> --back <open_back_raw> \
     --left <open_left_raw> --right <open_right_raw> \
     --out-dir <out_dir>/turnaround_open --prefix <slug>_open --size 1024
   ```

   Inspect `<slug>_open_align_check.png` visually to confirm crown, eye, wing-leading-edge, and foot baselines match across all 4 panels.

### Set B — Closed-Wing Idle/Walk (4 views: `LEFT` → `RIGHT` + `FRONT` + `BACK`)

Lock identity directly to Set A so both meshes represent the **exact same individual bird** (identical plumage palette, eye color, beak shape, markings, leg color, and `<style>`):

1. **CLOSED LEFT (Set B Anchor, conditioned on approved `OPEN FRONT` + `OPEN BACK`):** Strict 90° left side profile (beak **LEFT**, tail **RIGHT**), natural relaxed standing posture, **both wings neatly and smoothly folded flush against the sides of the body** (overlapping cleanly toward the rump/tail with species-accurate wing bars/markings, zero open/raised wing). **Inspect visually** to verify identical species identity and style with Set A.
2. **CLOSED RIGHT, CLOSED FRONT, CLOSED BACK (in parallel, conditioned on approved `CLOSED LEFT` + `OPEN FRONT`):**
   - `CLOSED RIGHT`: exact mirror 90° right profile (beak **RIGHT**, tail **LEFT**), identical folded wing contour and markings.
   - `CLOSED FRONT`: dead-center `0°` front view with wings snugly folded cleanly against both sides of the chest/body, identical breast/neck plumage and face as `OPEN FRONT`.
   - `CLOSED BACK`: dead-center `180°` rear view showing folded wingtips crossing/meeting cleanly over the rump and tail, face/beak hidden.
   - **Inspect all three visually**; regenerate any view with style drift, asymmetric wings, or mismatched markings.
3. **Align Set B to pixel-matched `1024×1024` PNGs:**

   ```bash
   python3 <this skill's base directory>/scripts/align_turnaround.py \
     --front <closed_front_raw> --back <closed_back_raw> \
     --left <closed_left_raw> --right <closed_right_raw> \
     --out-dir <out_dir>/turnaround_closed --prefix <slug>_closed --size 1024
   ```

   Inspect `<slug>_closed_align_check.png` visually.

---

## 4. Create or Collect Both 3D Meshes (`open.glb` & `closed.glb`)

### Path A — `--creator off` (Default)

Display **all 8 aligned turnaround PNGs directly inline** as rendered images (`![caption](/absolute/path/to/image.png)`), clearly grouped into **Open-Wing Flight Set** (`Front`, `Back`, `Left`, `Right`) and **Closed-Wing Idle Set** (`Front`, `Back`, `Left`, `Right`)—never as bare link-only bullets without rendering the images—alongside clickable `file://` paths for easy file access. Then **stop and wait for the user** to generate/export and provide both 3D meshes:
- Open-wing mesh (`.glb` / `.fbx`)
- Closed-wing mesh (`.glb` / `.fbx`)

Tell the user they can upload or paste both file paths (and optionally bird call / wing-flap `.mp3`/`.wav` audio files), or re-run with `--creator tripo|meshy|fal` to automate 3D generation.

### Path B — `--creator tripo | meshy | fal`

Generate both meshes from the aligned 4-view PNGs:
- If the provider's MCP server is active in this session, call its multiview-to-3D tool for Set A (`<slug>_open.glb`) and Set B (`<slug>_closed.glb`), passing views in strict **`[front, left, back, right]`** order (Tripo requires front first).
- Otherwise invoke the bundled CLI client:

  ```bash
  # Open-wing flight mesh
  python3 <this skill's base directory>/scripts/generate_3d.py \
    --provider <tripo|meshy|fal> \
    --front <out_dir>/turnaround_open/<slug>_open_front.png \
    --left  <out_dir>/turnaround_open/<slug>_open_left.png \
    --back  <out_dir>/turnaround_open/<slug>_open_back.png \
    --right <out_dir>/turnaround_open/<slug>_open_right.png \
    --out   <out_dir>/<slug>_open.glb

  # Closed-wing idle/walk mesh
  python3 <this skill's base directory>/scripts/generate_3d.py \
    --provider <tripo|meshy|fal> \
    --front <out_dir>/turnaround_closed/<slug>_closed_front.png \
    --left  <out_dir>/turnaround_closed/<slug>_closed_left.png \
    --back  <out_dir>/turnaround_closed/<slug>_closed_back.png \
    --right <out_dir>/turnaround_closed/<slug>_closed_right.png \
    --out   <out_dir>/<slug>_closed.glb
  ```

Confirm both `.glb` files exist and are non-empty before moving to Stage 5.

---

## 5. Ask Skeleton & Animation Preferences (Before Rigging)

Unless the user already passed `--animations preset` or `--animations custom` with explicit specs, **ask the user** (using `ask_question` when available) before running Blender:

1. **Skeleton:**
   - **(Recommended) Universal 52-Bone Avian Skeleton (`Bird_Rig`)** — auto-fitted to this bird's exact wingspan, body height, neck, beak, tail, feet, and eye sockets; reusable across species (pigeons, crows, seagulls, hawks, owls, etc.).
   - **Custom skeleton adjustments** — add or customize species-specific bones (e.g., head crest/plumes, extra-long neck segments, long tail fan, webbed feet).
2. **Animations:**
   - **(Recommended) Built-in Full Lifecycle Suite** — exports reusable `Bird_Idle`, `Bird_Walk`, `Bird_Fly`, `Bird_Land`, `Bird_Eat`, and the full `Bird_Walk_And_Fly` showcase (idle + natural blinking → walk + audio/procedural cooing → crouch → explosive takeoff mesh swap → banked soaring flight → air-braking flare landing → touchdown swap → ground crumb pecking/eating → chew/swallow & closing call).
   - **Custom animations** — ask what behaviors the user wants (e.g., perched singing, hovering, diving swoop, swimming, threat display), write a custom action script (`--custom-anim-script <path.py>`), and run it on `Bird_Rig`.
   - **Built-in suite + custom actions** — keep all 6 default actions and append custom ones.
3. **Audio SFX (ask whenever `--audio-creator ask` and no `--coo-audio` / `--flap-audio` were supplied):**
   - **Generate with ElevenLabs (Hosted OAuth MCP or API key)** — uses the official hosted OAuth MCP server (`https://api.elevenlabs.io/v1/mcp` — no local `uvx`/`node` or API key needed; just browser OAuth sign-in!) or `scripts/generate_audio.py --provider elevenlabs` (`ELEVENLABS_API_KEY`) to synthesize realistic species-matched call + takeoff wing-flap MP3s automatically.
   - **Generate with fal.ai** — uses connected `fal-ai` MCP or `scripts/generate_audio.py --provider fal` (`FAL_KEY`, `elevenlabs/sound-effects/v3` or `fal-ai/stable-audio-25/text-to-audio`) to synthesize both clips automatically.
   - **Use my own audio files** — user supplies `.mp3`/`.wav` paths for bird call and/or wing-flaps.
   - **Silent / procedural timing** — no audio needed; beak calls and 9.5 Hz takeoff wingbeats still animate cleanly.

   If the user picks **ElevenLabs** or **fal.ai**, call the active MCP sound-effects tool if connected, or run:

   ```bash
   python3 <this skill's base directory>/scripts/generate_audio.py \
     --provider <elevenlabs|fal> \
     --species "<prompt>" \
     --out-call <out_dir>/<slug>_call.mp3 \
     --out-flap <out_dir>/<slug>_flaps.mp3
   ```

   *(If ElevenLabs is not yet connected, offer the zero-key hosted OAuth MCP setup — `claude mcp add --transport http -s user elevenlabs https://api.elevenlabs.io/v1/mcp` or `{"url": "https://api.elevenlabs.io/v1/mcp"}` in `~/.gemini/config/mcp_config.json` — or `setup_providers.py --install elevenlabs --mode mcp`, or `export ELEVENLABS_API_KEY=...` / `FAL_KEY=...`.)*

---

## 6. Rig, Animate & Visually Verify in Blender

Run everything deterministically in headless Blender (fast even on 2.5M-vertex meshes; works alongside or without Blender MCP—avoid relying on Blender MCP timeouts for multi-million-vertex binding/rendering).

1. **Optional audio analysis** (only if `--coo-audio` or `--flap-audio` were provided):

   ```bash
   python3 <this skill's base directory>/scripts/analyze_audio.py \
     --coo <coo_audio_path> \
     --flap <flap_audio_path> \
     --out <out_dir>/audio_analysis.json
   ```

2. **Run the universal dual-mesh Blender auto-rigger & critique sheet renderer:**

   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender --background --python \
     <this skill's base directory>/scripts/rig_bird_blender.py -- \
     --open-glb <out_dir>/<slug>_open.glb \
     --closed-glb <out_dir>/<slug>_closed.glb \
     --out-dir <out_dir> \
     --slug <slug> \
     --height <meters, default 0.55> \
     [--audio-json <out_dir>/audio_analysis.json] \
     [--coo-audio <coo_audio_path>] \
     [--flap-audio <flap_audio_path>] \
     [--custom-anim-script <custom_actions.py>] \
     [--demo-action <action_name, default Bird_Walk_And_Fly>]
   ```

   *(On Linux/Windows, substitute `blender` on `PATH` for `/Applications/Blender.app/Contents/MacOS/Blender`.)*

   What `rig_bird_blender.py` does automatically:
   - Normalizes and aligns `Bird_Mesh_Fly` (open wings) and `Bird_Mesh_Idle` (closed wings) onto matching crown height, facing `-Y`, `Z_min = 0.0`, aligned at head/eyes/beak.
   - Measures species landmarks (wingspan, torso, neck, beak tip, tail tip, eye socket coordinates, and surrounding head-feather linear RGB from the basecolor texture) and builds the **52-bone `Bird_Rig`** (`Root`, spine/neck/head, `Beak_Upper/Lower`, 4 `Eyelid_Upper/Lower.L/.R` bones, wings + feather fan, tail + fan, legs + 4-toe avian feet).
   - Exports the mesh-free reusable skeleton (`<slug>_skeleton.blend` and `<slug>_skeleton.glb`).
   - Binds `Bird_Mesh_Idle` with wing bones disabled (zero closed-wing distortion) and `Bird_Mesh_Fly` to all 47 deforming bones; fixes any out-of-envelope vertices (`0` unweighted vertices verified by assertion).
   - Applies C1-smooth rigid cranium `Head` weighting (zero eyelid drift during head turns, zero cheek seam), surgically splits upper/lower beak with tucked inner mouth/palate/tongue, and constructs pinch-free hinge-axis matte eyelids matched to the bird's sampled head plumage color.
   - Solves exact zero-foot-slip ground-pecking kinematics for this bird's leg/neck proportions and scatters golden bread crumbs/seeds directly under each peck strike (vanishing as the beak grabs them).
   - Saves `<slug>_rigged.blend` and renders **7 visual QA critique sheets**:
     - `critique_6angles.png` (6-angle closed-wing turnaround)
     - `critique_eye_blink.png` (macro eye open / half / closed + open beak)
     - `critique_takeoff.png` (pre-takeoff crouch → launch mesh swap → wingbeat)
     - `critique_flight.png` (**sharp, motion-blur-OFF 12-frame mid-flight strip** across climb, upstrokes, downstrokes, soaring glides, banking, and approach)
     - `critique_wing_deform.png` (**sharp, motion-blur-OFF close-up wing-stress sheet** across deep downstrokes & high upstrokes to expose any frozen/hijacked feathers or shoulder shelves)
     - `critique_landing.png` (flared air-braking descent → touchdown swap)
     - `critique_eating.png` (spot crumbs → peck contact → chew/swallow)

3. **Actively critique ALL 7 critique sheets** with your file-reading tool before rendering the video. Write down any defect you spot and fix it before proceeding (never gloss over flaws or ship defective renders):
   - **Wing skinning / frozen feathers (`critique_wing_deform.png` + `critique_flight.png`):** Check that EVERY leading-edge, shoulder, secondary, and primary feather curves continuously from torso to fingertip on both peak downstroke and peak upstroke—zero rigid coat-hanger shelf (verify `hijacked_by_head=0` and `0` unweighted vertices), zero primary/secondary V-split.
   - **Flight posture & legs (`critique_flight.png`):** Body should streamline horizontally into climb/cruise (not hovering upright vertically), wings should hold flat/wide during glides (not frozen mid-downstroke), and legs should tuck sleekly under the belly/tail in flight and extend smoothly on landing flare.
   - **Eyelids & beak (`critique_eye_blink.png`):** Eyelids dead-center on the real eyeball, zero poke-through when open, clean thick lower mandible, zero hanging inner palate or throat pinholes, zero overhanging upper-tip tear. Pass `--eye-offset dx,dy,dz`, `--eye-scale s`, or `--lid-color r,g,b` and re-run if needed.
   - **Ground contact & eating (`critique_6angles.png`, `critique_eating.png`, `critique_landing.png`):** Feet planted firmly with zero leg-splitting or floor penetration, beak tip gently kissing crumbs (`beakZ ≈ +10–20 mm`) rather than burying underground.
   - **Forward orientation:** If either mesh faces `+Y` instead of `-Y`, pass `--rotate-open-z 180` or `--rotate-closed-z 180` and re-run.

---

## 7. Render HD Demo Video & Hand Off

Once all 7 critique sheets pass visual inspection, render the full `1280×720 @ 24 fps` EEVEE demo video (with motion blur and optional synced stereo AAC audio) plus an uncropped 6-frame verification contact sheet:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python \
  <this skill's base directory>/scripts/render_bird_demo.py -- \
  --blend <out_dir>/<slug>_rigged.blend \
  --out-mp4 <out_dir>/<slug>_demo.mp4 \
  --contact <out_dir>/final_demo_contact.png \
  [--coo-audio <coo_audio_path>] \
  [--flap-audio <flap_audio_path>]
```

1. **Inspect `final_demo_contact.png`** visually (and verify audio stream with `afinfo` / `ffprobe` if audio was included).
2. **Open `<out_dir>/<slug>_rigged.blend` in Blender** on macOS (`open -n -a /Applications/Blender.app --args <blend>`) when the user is working locally on desktop so they can scrub or tweak poses directly.
3. **Present all deliverables** with clickable `file://` links AND inline image previews (`![caption](/absolute/path)`) for all generated turnaround PNGs and verification contact sheets:
   - Final HD demo video (`<slug>_demo.mp4`)
   - Rigged dual-mesh Blender scene (`<slug>_rigged.blend`)
   - Reusable bird-only universal skeleton (`<slug>_skeleton.blend` and `<slug>_skeleton.glb`)
   - Both 4-view turnaround sets (`8 PNGs` rendered inline) and the visual verification sheets (`critique_*.png` + `final_demo_contact.png`).

---

## Rules

- Never fold a single open-wing mesh for idle/walk when a dual-mesh closed-wing turnaround can be generated cleanly.
- Never pass a closed-wing image into open-wing T-pose side-view generation.
- Never guess or fabricate provider installations—always check with `setup_providers.py --check`, respect `--creator off` by waiting for the user's meshes, and ask before rigging whether they want the built-in animations or custom ones.
- Never claim visual quality without opening and visually inspecting every turnaround image, all 7 critique sheets (including sharp motion-blur-OFF `critique_flight.png` and `critique_wing_deform.png`), and the final video contact sheet.
- Keep user project git repositories clean unless explicitly asked to save assets into the repository.
