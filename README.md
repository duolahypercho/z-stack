# z-stack

Proof-first workflows for [Claude Code](https://claude.com/claude-code). Show the options before building, then show the change, don't describe it.

## Skills

### `/z-stack:car`

Build a photoreal Blender vehicle from a reference image. Generate a photo blueprint, match the body lines, find and repair bumps while keeping those lines, tune the materials against a real photo in the running game, test projected headlights and rear light functions, and rig independent doors, hood and trunk or hatch.

```text
/z-stack:car Match this vehicle and show the beam patterns, tail and brake lights and all panels open.
```

### `/z-stack:weapons`

Build a photoreal, game-ready weapon in Blender from a reference picture or a brief: rifle, pistol, sword, launcher or sci-fi gun. The outline is traced from the side view, moving parts are separate with their pivots in the right place, textures are painted with wear that has a cause, and the GLB is measured and re-imported before you get it. It makes game art only, never working or printable gun parts.

```text
/z-stack:weapons golden AK-47, walnut furniture, match this picture <image>
/z-stack:weapons --tris 12000 --finish blued pump shotgun for a pickup
```

1. **Model and paint:** `weapon_mesh.py` builds from picture coordinates and packs the UVs, `weapon_blender.py bake` and `weapon_paint.py` make the base colour, normal and occlusion-roughness-metal maps.
2. **Light and match:** `weapon_studio.py` sets up a charcoal studio with side, rear, first-person and far-side cameras. `match_reference.py` compares outline and tones with the picture, and shows from which direction light is missing.
3. **Check:** `weapon_check.py` tests a GLB against the brief (triangles, textures, size, part names, pivots, flipped faces, tangents) without Blender. `weapon_blender.py roundtrip` re-imports it, compares renders and moves the parts.

The worked example is a golden AK-47 (29,408 triangles, three 2048 materials), with its full build and paint code. The checker also runs on its own, on any weapon GLB:

```bash
python3 plugins/z-stack/skills/weapons/scripts/weapon_check.py --example-spec > spec.json
python3 plugins/z-stack/skills/weapons/scripts/weapon_check.py rifle.glb --spec spec.json
```

### `/z-stack:ambitious`

Pushes cautious, small goals into validated 10x–100x leaps—and compresses timelines by 30x or task/runtime speed by 10x (`10s → 1s`)—without shipping slop.

```text
/z-stack:ambitious [--rung <10x|100x|speed|backlog|funnel|bet|rival>] [--go] [--estimate <dur>] [--target-time <dur>] <goal or plan>
/z-stack:ambitious --impossible [list|rerun]
/z-stack:ambitious --scorecard
```

1. Checks the repo's **slop meter** (revert rate) first so you never add a zero faster than verification can hold.
2. Expands scope along the **2x → 5x → 10x → 100x** ladder (plus Backlog, Experiment Funnel, Build-for-Learning Bet, and Build-Your-Rival plays) and compresses delivery (`÷30`: 3 months → 3 days, 3 weeks → tomorrow) and task speed (`÷10`: 10s → 1s).
3. Sorts every blocker into **Real constraints** (start today), **Assumed constraints** (cut), and **Missing verification** (build first).
4. Lets you pick the rung (or pass `--go` to jump straight into the highest verifiable leap), builds automated checks and default kill dates *before* touching product code, executes end-to-end, and logs genuine walls in `IMPOSSIBLE.md` to re-run as models and checks improve.

The companion CLI also runs on its own:

```bash
python3 plugins/z-stack/skills/ambitious/scripts/ambition.py compress \
  --goal "Speed up search indexing" --estimate 90d --target-time 10s
python3 plugins/z-stack/skills/ambitious/scripts/ambition.py scorecard --repo .
python3 plugins/z-stack/skills/ambitious/scripts/ambition.py impossible list
python3 plugins/z-stack/skills/ambitious/scripts/ambition.py experiment list --status overdue
```

### `/z-stack:game-cinematic`

Global, engine-agnostic physically based lookdev and game cinematography workflow that turns flat, artificial 3D lighting into grounded, cinematic, lived-in imagery while keeping frame rates high (60–120+ FPS) across any renderer (WebGPU/wgpu, Three.js/WebGL, Blender, Unreal, Unity, Godot, or custom shaders).

```text
/z-stack:game-cinematic [--focus <all|lighting|composition|aging|wetness|atmosphere|tonemap|optics>] [--weather <auto|dry|damp|rain>] [--style <filmic|natural|noir|high-key|low-key|custom>] [--fps <auto|120|60|30>] [--rt <auto|on|off>] [--rounds <N>] [--audit-only] [<target>]
```

1. **Whole-game analysis & selective tech plan first:** inspects the entire game (genre, environments, cameras, hardware/FPS tier, existing passes) and builds a `NEEDED / TUNE EXISTING / SKIP` matrix before touching code.
2. **High-FPS hybrid lighting, RT & multi-bounce GI:** balances baked lightmaps/SH probes, dynamic shadows/contact shadows, hardware RT (shadows/reflections/RTAO/ReSTIR when supported), real-time radiance-cache multi-bounce GI/color bleeding, LTC area/emissive lights, light portals, and `EV100` auto-exposure while killing unmotivated world fill/rim.
3. **Full game cinematography craft:** guides the player's eye via value hierarchy, shapes hard/soft penumbras, raking side light, gobos/cookies, high-key/low-key contrast, narrative warm/cool color palettes, motivated practicals, and hero-character/cutscene three-point & portrait lighting (Rembrandt, Butterfly, Short/Broad, occlusion-gated silhouette rim).
4. **Roughness-first contrast, micro-BRDFs & human aging ("scratches of time"):** lifts flat roughness clamps with micro-detail + NDF specular AA, adds SSSS skin/foliage translucency and clearcoat/anisotropy/sheen, replaces razor-sharp 90° edges with 4–8 mm micro-bevels, and models usage wear (worn stair walking corridors, chipped nosings, riser scuffs, dusty inner corners).
5. **Damp ground, rain reflections, atmospherics, tone mapping & multi-round critique:** adds porosity wet darkening, near-field GTAO + specular occlusion, real-time rainy reflections & caustics, temporal froxel volumetric fog/godrays/local light cones, fused AgX + sensitometric H&D shadow toe/shoulder + post-TAA film grain/halation/cos⁴ vignetting, then runs **3 visual critique-and-refinement passes** (macro lighting → zoomed-in micro-details → motion/optics/kill-switches).

The companion diagnostic CLI also runs on its own:

```bash
python3 plugins/z-stack/skills/game-cinematic/scripts/cinematic_check.py compare \
  --before before.png --after after.png --json-out diag.json
python3 plugins/z-stack/skills/game-cinematic/scripts/cinematic_check.py curve-check
```

### `/z-stack:ui-demo`

Mocks up a UI change before any product code is touched, as one demo site with every design side by side, so people pick the design instead of reading about it.

1. Frames one open question and 2 to 4 options that differ in structure or behavior, each with trade-offs and a build cost in hours or days.
2. Draws every option live, with the project's own tokens, copy and window size, next to screenshots of the screen today in each theme.
3. Builds one site with three views over the same designs: **All side by side** with a "How they differ" table, **Compare two** side by side or with a slider, and **One at a time**. One click opens the same panel in every design at once.
4. Makes every design a working prototype with an interaction kit (`data-toggle`, `data-set`, `data-bind`, `data-busy`, `data-toast`): menus, dialogs, tabs, typing, loading and toasts work with no code. Scenarios (Typical, Empty, Error) flip every design at once, and `?audit=1` outlines any control that does nothing.
5. Opens the site live in the browser pane, and checks every view in light and dark, and at phone width, before anyone sees it.
6. Lets people choose: a question in the chat for one person, or a private Artifact with shared picks for a team.
7. Iterates in rounds (`<slug>-r2.html`), then writes the pick down in `<slug>.decision.md` as the build brief.

The site shell and the local server also run on their own:

```bash
python3 plugins/z-stack/skills/ui-demo/scripts/scaffold.py \
  --out docs/demos/settings-layout.html --title "Where Settings opens" \
  --option "a|Sidebar swaps|The sidebar turns into the Settings list." \
  --option "b|Tab with header|Settings opens in the card like any tab." \
  --recommend a --baseline-dark today-dark.png --baseline-light today-light.png
```

```bash
python3 -I plugins/z-stack/skills/ui-demo/scripts/serve.py "$PWD/docs/demos"
```

### `/z-stack:evidence`

Proves a change with before and after screenshots.

1. Finds the base ref (`HEAD` for uncommitted work, the merge-base for a branch).
2. Builds the **before** from a detached `git worktree`, so your working tree is never stashed or reset.
3. Captures the same screens, sizes and theme on both sides, using the project's own capture script when it has one (otherwise a browser, the iOS Simulator, or a Mac app screenshot).
4. Looks at every image and rejects blank or wrong frames.
5. Builds one `report.html` with side by side, a drag slider and a red pixel diff, plus a `manifest.json` with the sha256 of each image and the share of pixels changed.

The report generator also runs on its own:

```bash
python3 plugins/z-stack/skills/evidence/scripts/evidence.py \
  --out ./.evidence/my-change --title "New settings layout" --base main \
  --pair "settings-dark" before.png after.png "Groups moved into one column"
```

Pillow (`pip install pillow`) turns on the diff. Without it the report still builds.

### `/z-stack:pr-evidence`

Puts proof on a pull request, so a reviewer can trust it without checking out the branch.

- **Visible change:** before and after screenshots, made with `/z-stack:evidence`.
- **Change you measure** (speed, size, memory, failure rate): charts drawn from real runs on both sides. Every chart shows the median, the range of runs, the change in percent, and whether it moved the better way, the worse way, or stayed within noise. A regression is shown as plainly as a win.

The images go on an orphan branch, `z-stack-evidence`, one folder per PR, so the PR branch never carries them. The skill then writes an `## Evidence` section for the PR body.

With no PR yet, it makes the evidence first and opens the PR last, so the PR never shows up without its proof. Before the PR exists, the folder is named after the branch (`branch-<name>`).

```bash
python3 plugins/z-stack/skills/pr-evidence/scripts/chart.py metrics.json --out ./.evidence/pr-42
python3 plugins/z-stack/skills/pr-evidence/scripts/publish.py --dir ./.evidence/pr-42 --pr 42
python3 plugins/z-stack/skills/pr-evidence/scripts/section.py --dir ./.evidence/pr-42 --pr 42 > evidence.md

# No PR yet: leave out --pr, then open the PR with the section in its body
python3 plugins/z-stack/skills/pr-evidence/scripts/publish.py --dir ./.evidence/new
python3 plugins/z-stack/skills/pr-evidence/scripts/section.py --dir ./.evidence/new > evidence.md
```

`metrics.json` holds the raw samples and the command that made them. See the skill for the format.

### `/z-stack:game-audit`

A professional audit of your game against the whole craft, then a roadmap to close the gaps.

```text
/z-stack:game-audit                         full audit + improvement plan
/z-stack:game-audit --sections light,camera only these disciplines
/z-stack:game-audit "driving feels floaty"  focused audit from one complaint
```

1. Reads the project's own rules first (frame budget, quality bars, feature-flag conventions, owner priorities) so the plan never breaks them.
2. Runs five parallel read-only auditors over a **308-term industry vocabulary in 19 disciplines**: game feel, motivation, responsiveness, interface, multiplayer, systems correctness, testing, performance, lighting, shadows, materials, reflections, atmosphere and water, camera, anti-aliasing, geometry, nature, audio, production.
3. Grades every term **HAVE / PARTIAL / MISSING / N/A** with file:line evidence, verifies every headline bug itself, and counts totals with a script rather than estimating.
4. Triages each gap: build it, reframe it for this game (no combat, so hitstop becomes a crash freeze), or leave it out with the reason.
5. Writes `GAME-AUDIT.md` and `GAME-IMPROVEMENT-PLAN.md`: Phase 0 fixes and measurements, parallel lanes split by code ownership, and per-item work, kill switch, acceptance check and size, plus the decisions only the owner can make.

With a complaint instead of a whole-game request, it maps the symptom to the likely techniques, checks each in the code and returns a precise, testable prompt.

The tally script also runs on its own:

```bash
python3 plugins/z-stack/skills/game-audit/scripts/tally.py Docs/GAME-AUDIT.md --write
```

### `/z-stack:game-ref-audit`

Global, engine-agnostic real-world reference lookdev audit and enhancement loop: combine **settled game screenshots** + **matched real-world eye-level street/location photos** → generate **dual-conditioned 1:1 photoreal targets** → trace every visual gap to its exact shader `file:line` root cause → enhance the renderer behind a kill switch across 3 critique rounds.

```text
/z-stack:game-ref-audit                                        full 6-stage loop (capture -> real spot -> 1:1 target -> audit -> enhance -> 3 rounds)
/z-stack:game-ref-audit --audit-only                           capture + real spot + 1:1 target + GAME-REF-AUDIT.md & plan (no code edits)
/z-stack:game-ref-audit --cards day,golden,wet,night --swarm   multi-regime parallel swarm execution
```

1. **Multi-regime baseline + existing opt-in A/B first:** captures settled baseline frames across contrasting lighting/weather states (day, golden hour, wet rain, night) and tests existing opt-in switches upfront so legacy regressions aren't bundled blindly.
2. **Open-license real-world street-level matching:** pulls geotagged eye-level street/location photography from Wikimedia Commons & KartaView CC-BY-SA (honoring repository provenance rules and storing all calibration imagery strictly out-of-repo) and visually verifies each match.
3. **Dual-conditioned 1:1 target synthesis:** feeds both the game screenshot (strict 1:1 layout/camera lock) and verified real-world photo (lighting, material reflectance, sky, foliage, optics donor) into image generation (`image-generator` / Nano Banana, Gemini Image, Flux, etc.) and normalizes targets to exact baseline pixel dimensions.
4. **Forensic pixel-to-shader audit (`GAME-REF-AUDIT.md`):** dissects gaps into non-overlapping lanes — Lighting/Shadows/GI/Atmosphere, Surface PBR/Roughness/Wetness/Glass/Foliage/Vehicles, and Exposure/AgX Tone/Optics/Kill-Switch — fixing root causes rather than slapping on a LUT.
5. **Switch-gated enhancement & Rounds 1–3 critique:** iterates 3 visual rounds with kill-switch parity (`0.0 ms` off), idle frame-budget benchmarks, and an interactive 4-way HTML comparison report (`Baseline` | `Enhanced` | `1:1 AI Target` | `Real-World Photo` + 160 px squint strip).

The companion CLIs also run on their own:

```bash
python3 plugins/z-stack/skills/game-ref-audit/scripts/fetch_real_spot.py \
  --lat 37.7935 --lon -122.3960 --radius 250 --query "Market Street San Francisco" --kartaview --out /tmp/real-spot
python3 plugins/z-stack/skills/game-ref-audit/scripts/ref_audit.py normalize \
  --reference baseline.png --input target-raw.jpg --out target-1080p.png
python3 plugins/z-stack/skills/game-ref-audit/scripts/ref_audit.py compare \
  --baseline baseline.png --after after.png --target target-1080p.png --real real.jpg
python3 plugins/z-stack/skills/game-ref-audit/scripts/ref_audit.py report \
  --out /tmp/ref-report --title "Lookdev Audit" \
  --card "card1-day|baseline.png|after.png|target-1080p.png|real.jpg|Market St midday"
```

### `/z-stack:tpose-turnaround`

Generate aligned front, back, left and right reference views of a character for 3D modeling.

### `/z-stack:bird`

End-to-end 3D bird creation, rigging, animation, and HD demo video pipeline in Blender.

```text
/z-stack:bird [--style <style>] [--creator <off|tripo|meshy|fal>] [--animations <ask|preset|custom>] <prompt>
```

- **`--style`** (default: `photorealistic`): locks the art style across all 8 orthographic views (`photorealistic`, `stylized`, `low-poly`, `anime`, `clay`, or custom).
- **`--creator`** (default: `off`): choose `tripo` (Tripo AI), `meshy` (Meshy AI), or `fal` (fal.ai) via MCP or CLI to auto-generate both GLBs; when `off`, the skill generates all 8 aligned turnaround PNGs (4 open-wing + 4 closed-wing, displayed inline) and waits for your open-wing and closed-wing meshes.
- **`--animations`** (default: `ask`): asks before rigging whether to use the bundled 52-bone universal avian skeleton (`Bird_Rig`) and 6-action suite (`Bird_Idle`, `Bird_Walk`, `Bird_Fly`, `Bird_Land`, `Bird_Eat`, `Bird_Walk_And_Fly` with natural blinking, split beak, takeoff/landing mesh swaps, and ground pecking) or generate custom animations.
- **`--audio-creator`** (default: `ask`): asks whether to synthesize species-matched bird call & wing-flap SFX automatically via **ElevenLabs** (bundled directly in `z-stack` via hosted OAuth MCP `https://api.elevenlabs.io/v1/mcp` — zero API keys or local runtimes required — or `ELEVENLABS_API_KEY` REST CLI) or **fal.ai** (`FAL_KEY` / `elevenlabs/sound-effects/v3`), use your own `.mp3`/`.wav`, or run silent procedural timing.

Connect optional 3D & audio creators via **MCP** (Claude Code, `z-stack`, Antigravity, Cursor) or **CLI** in one command:

```bash
# Check installed CLIs, MCP configs, API keys, Blender & Pillow
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --check

# Connect CLI + MCP automatically (auto-detects Claude Code / z-stack / Antigravity)
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install tripo      --mode both
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install meshy      --mode both
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install fal        --mode both
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install elevenlabs --mode both

# Or connect MCP only into a specific client (`claude`, `zstack`, `antigravity`, `cursor`, `all`)
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install meshy --mode mcp --target claude
python3 plugins/z-stack/skills/bird/scripts/setup_providers.py --install tripo --mode mcp --target zstack
```

Even without installing an MCP server or third-party CLI, `scripts/generate_3d.py` talks directly to Tripo, Meshy, and fal.ai multiview-to-3D APIs using Python's standard library as soon as `TRIPO_API_KEY`, `MESHY_API_KEY`, or `FAL_KEY` is set. See [providers.md](plugins/z-stack/skills/bird/references/providers.md) for manual MCP configs and troubleshooting.

## Install

```bash
claude plugin marketplace add duolahypercho/z-stack
```

```bash
claude plugin install z-stack@z-stack
```

Then start a new session and run `/z-stack:car`, `/z-stack:weapons`, `/z-stack:ambitious`, `/z-stack:game-cinematic`, `/z-stack:game-ref-audit`, `/z-stack:ui-demo`, `/z-stack:evidence`, `/z-stack:pr-evidence`, `/z-stack:game-audit`, `/z-stack:bird`, or `/z-stack:tpose-turnaround`.

## Layout

```text
.claude-plugin/marketplace.json     marketplace entry
plugins/z-stack/
  .claude-plugin/plugin.json
  .mcp.json                         bundled ElevenLabs OAuth MCP (Claude Code)
  plugin.json                       native plugin manifest (Antigravity)
  mcp_config.json                   bundled ElevenLabs OAuth MCP (Antigravity)
  skills/ambitious/SKILL.md         10x–100x scope & ÷10–30x speed with verification first
  skills/ambitious/references/      prompts.md
  skills/ambitious/scripts/         ambition.py
  skills/game-audit/SKILL.md        308-term game audit and phased improvement plan
  skills/game-audit/references/     vocabulary.md, auditor-brief.md, plan-template.md
  skills/game-audit/scripts/        tally.py
  skills/car/SKILL.md               reference car, lighting and opening panels in Blender
  skills/weapons/SKILL.md           game-ready weapon from a reference picture, checked GLB
  skills/weapons/references/        modelling.md, surface.md, light-and-match.md, export-and-checks.md
  skills/weapons/scripts/           weapon_mesh.py, pack_uv.py, weapon_blender.py, weapon_paint.py, weapon_studio.py,
                                    match_reference.py, weapon_check.py
  skills/weapons/examples/          golden-ak47: the full build and paint code of a finished weapon
  skills/game-ref-audit/SKILL.md    real-world photo + 1:1 AI target lookdev audit & enhancement loop
  skills/game-ref-audit/references/ prompt-templates.md, audit-rubric.md, swarm-playbook.md
  skills/game-ref-audit/scripts/    fetch_real_spot.py, ref_audit.py
  skills/game-cinematic/SKILL.md    global cinematic lighting, roughness, aging, wetness & AgX tone mapping
  skills/game-cinematic/references/ lighting-and-tech-catalog.md, cinematography-and-atmospherics.md,
                                    lighting-and-wetness.md, aging-and-roughness.md,
                                    tonemapping-and-optics.md, engine-adapters.md
  skills/game-cinematic/scripts/    cinematic_check.py
  skills/ui-demo/SKILL.md           options to pick from, before building
  skills/ui-demo/scripts/           scaffold.py, template.html, serve.py
  skills/evidence/SKILL.md          the workflow
  skills/evidence/scripts/evidence.py   report builder
  skills/pr-evidence/SKILL.md       proof on a PR
  skills/pr-evidence/scripts/       chart.py, publish.py, section.py
  skills/tpose-turnaround/SKILL.md   four aligned character reference views
  skills/bird/SKILL.md              dual-mesh 3D bird turnaround, Blender rig & demo video
  skills/bird/references/           providers.md, mcp_providers.json
  skills/bird/scripts/              align_turnaround.py, setup_providers.py, generate_3d.py,
                                    generate_audio.py, analyze_audio.py, rig_bird_blender.py, render_bird_demo.py
```

## License

MIT
