# Parallel Multi-Agent / `/swarm` Playbook for `game-ref-audit`

When invoked with `--swarm` (or alongside `/swarm`), split the 6-stage pipeline into **6 lean, non-overlapping roles** (plus the stall monitor if `swarm_monitor` is enabled). Never put two authors in the same shader file.

---

## 1. Roster & Strict File Ownership

| Member | Workspace | Owns | Must Not Touch |
|---|---|---|---|
| `capture-ref` | `inherit` | Baseline captures, `existing-optin` A/B captures, baseline perf bench, `ref_audit.py` normalization & gap tables. Writes ONLY to its own scratch/artifact folder. | Any repository source file |
| `real-spot` | `inherit` | Reads exact GPS/pose manifests, runs `fetch_real_spot.py` (Wikimedia Commons / KartaView CC-BY-SA — zero Google Street View if forbidden), visually verifies eye-level photos, posts reality-check notes. Writes ONLY to its own scratch folder. | Any repository source file |
| `lookdev-post` | `share` | **First:** lands & commits the compile-time kill-switch contract (`SF_<SWITCH>`, `--<switch>` / `--no-<switch>`, lean-shader strip tags) and posts the contract to the board. **Then:** owns exposure, AgX + H&D toe, grade LUT, bloom/halation, vignette, post-TAA grain, and CLI switch files. | Lighting, AO, RT, sky, and surface PBR shaders |
| `lookdev-light` | `share` | Merges `lookdev-post`'s switch-plumbing commit, then owns core lighting, indirect fill removal, shadow cascades/PCSS, GTAO/SSGI, RT proxy/composite, volumetric fog/sky, and practical/wet-reflection lighting shaders. | Post-processing, CLI plumbing, and surface PBR shaders |
| `lookdev-surface` | `share` | Merges `lookdev-post`'s switch-plumbing commit, then owns street/terrain/facade/foliage/glass/prop/vehicle material & roughness shaders. Coordinates shared wet/puddle handoff values explicitly with `lookdev-light`. | Lighting, AO/GI, sky, post-processing, and CLI plumbing |
| `verifier` | `inherit` | Pure independent critic & integration gate. Merges the 3 non-overlapping lookdev commits cleanly when all 3 finish a round, builds once on the warm main target, captures matched frames (`--<switch>` and `--no-<switch>`), runs `ref_audit.py` + shader/unit tests + idle matched perf bench, runs visual critiques for Rounds 1–3 sending pixel-specific defects straight back to `@lookdev-light` / `@lookdev-surface` / `@lookdev-post`, and builds the final 4-way `report.html`. | Does NOT author lookdev shader fixes itself |

*(Coordinator note: in environments where swarm workers lack `invoke_subagent` / image-generation tools, the coordinator runs the parallel `image-generator` calls as soon as `capture-ref` posts baseline PNGs and again once `real-spot` posts the verified real-world photos, then posts the saved target paths back to the board.)*

---

## 2. Execution Sequence (Zero Wasted Idle Time)

1. **Wave 0 (Immediate parallel start):**
   - `capture-ref` captures standardized Baseline cards first and posts their paths immediately, *then* runs `existing-optin` captures + baseline perf bench in parallel with image generation.
   - `real-spot` reads baseline pose/GPS manifests the moment baseline finishes and fetches + visually verifies real-world street-level photos.
   - `lookdev-post` immediately implements and commits Step 1 kill-switch plumbing + shader validation tests and posts the commit hash + exact guard tag contract (`SF_<SWITCH>`, `// sf:<SWITCH>+`, `// sf:<SWITCH>_CITY+`).
   - `lookdev-light` and `lookdev-surface` audit raw shaders, claim any unowned shared lighting/wetness files via `@coordinator` (preventing overlap), and agree on shared-seam handoffs (e.g., who owns wet darkening vs puddle masks).
2. **Wave 1 (Dual-Conditioned Targets → Round 1 Implementation):**
   - Coordinator invokes parallel `image-generator` edits conditioned on **Baseline PNG + Verified Real-World Photo**, and posts the 4 official 1:1 targets to the board.
   - `capture-ref` normalizes targets to exact baseline dimensions (`ref_audit.py normalize`) and posts the complete Baseline vs Existing-OptIn vs 1:1 Target `ref_audit.py compare` table.
   - `lookdev-light`, `lookdev-surface`, and `lookdev-post` merge the Step 1 plumbing commit, implement Round 1 fixes in parallel isolated worktrees, validate all shaders + unit tests, commit cleanly, and ping `@verifier`.
3. **Wave 2 (Round 1 → Round 2 → Round 3 Critique Loop):**
   - `verifier` merges all 3 non-overlapping branches into the main checkout, builds incrementally, captures Round 1, inspects every frame vs Baseline, 1:1 Target, and Real Photo, and sends concrete defect bullets directly to the owning lookdev worker(s).
   - Lookdev workers commit Round 2 refinements on their branches; `verifier` fast-merges, rebuilds, re-captures, and inspects zoomed material/contact/reflection crops.
   - On Round 3, `verifier` verifies temporal/shimmer cleanliness, `--no-<switch>` bit-identical parity (`0.0 ms` delta), idle matched perf bench, full test suite, and generates the 4-way interactive `report.html`, then posts `@coordinator [done]`.

---

## 3. Hard-Won Swarm Guardrails

- **Standardize fast capture flags early:** If an off-camera world subsystem adds 8–10 minutes per capture run and is absent from the cards, standardize its `--no-*` switch across baseline, existing-optin, and all rounds from the start.
- **Coordinate shared shaders before editing:** Any file touching both lighting and surface roughness (like a shared wet-street helper) gets assigned to ONE owner explicitly on the board before code is written.
- **Never copy-paste worker reports:** Refer to earlier board posts by sequence number (`#16`, `#30`, `#32`).
- **Flag screenshots for the Swarm UI timeline:** Every worker capturing images outputs `Screenshot: <abs path> | <caption <= 10 words>` on its own line from its own artifact directory.
- **Land commits before killing `share` workers:** Killing a `share` worker permanently deletes its worktree; always merge/integrate final commits first.
