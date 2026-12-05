---
name: game-audit
description: "Professional game audit and improvement roadmap. Checks a game's codebase against a 308-term industry vocabulary in 19 disciplines (game feel, motivation, responsiveness, UI, multiplayer, systems correctness, testing, performance, lighting, shadows, materials, reflections, atmosphere and water, camera, anti-aliasing, geometry, nature, audio, production), grades every term HAVE / PARTIAL / MISSING / N/A with file:line evidence, then turns the gaps into a phased, budgeted build plan with kill switches, acceptance checks and owner decisions. Also runs a focused audit from one complaint (\"feels floaty\", \"looks fake\", \"stutters\"). Use for /z-stack:game-audit, \"audit my game\", \"what is my game missing\", \"how do I make this game better\", \"game improvement plan\", \"why does this feel off\", or before planning a game, sim or real-time 3D roadmap."
---

# z-stack:game-audit

Grade the game against the whole discipline, with evidence, then plan the work that closes the gaps.

```text
/z-stack:game-audit                         full audit + improvement plan
/z-stack:game-audit --sections light,camera only these disciplines
/z-stack:game-audit "driving feels floaty"  focused audit from one complaint
/z-stack:game-audit --plan-only <audit.md>  re-plan from an existing audit
```

Deliverables, written into the project's docs folder and left uncommitted:

| file | what it holds |
|---|---|
| `GAME-AUDIT.md` | Every term graded, with file:line evidence and the opportunity for this game, plus totals and the five headline findings. |
| `GAME-IMPROVEMENT-PLAN.md` | Phased roadmap: rules, exclusions with reasons, Phase 0, parallel lanes, an item table per phase, order and timing, decisions for the owner. |

The vocabulary is [references/vocabulary.md](references/vocabulary.md): each term with a one-line meaning and a check. The plan layout is [references/plan-template.md](references/plan-template.md). The auditor brief is [references/auditor-brief.md](references/auditor-brief.md).

## 1. Understand the game and its rules (do this yourself)

1. Read `CLAUDE.md` / `AGENTS.md`, the README, the play guide and any existing roadmap or plan docs. Read the memory index if there is one.
2. Note the **house rules** the plan must obey: frame budget, quality bars ("no cuts", "photoreal"), feature-flag conventions, commit rules, priorities the owner has stated ("world before people"), text rules (no commercial titles).
3. Map the code: engine or crates, where input, camera, UI, render, audio, net and tests live, and how features are switched on or off. List the play modes (on foot, vehicles, fly) and the mode players actually launch.
4. Note uncommitted work in the checkout and who may own it. The plan must not build over it unasked.

## 2. Audit, in parallel

Split the 19 sections into about five read-only tracks so each fits one agent:

| track | sections |
|---|---|
| Feel | Game feel, Responsiveness |
| Play and interface | Fun and motivation, Interface, Audio |
| Systems | Multiplayer, Systems correctness, Testing, Production and quality |
| Performance and nature | Performance, Geometry and detail, Nature |
| Image | Light, Shadows and darkness, Materials and surfaces, Reflections, Sky air and water, Camera, Anti-aliasing and temporal |

Launch one read-only search agent per track **in a single message**, each with the brief in [references/auditor-brief.md](references/auditor-brief.md) filled in with what step 1 found (paths, crates, flag docs, play modes). Skip sections that do not apply (no multiplayer → no Multiplayer track, say so). A `--sections` run launches only the tracks it needs.

While they run, read the existing plans so the new one builds on them instead of repeating them.

## 3. Write the audit

Merge the reports into `GAME-AUDIT.md`:

- Header: date, commit, "read-only, code reading only, no visual claims", status legend.
- One table per section: `| term | status | evidence | opportunity |`.
- Statuses exactly: `HAVE`, `HAVE (off)` (exists behind a switch that is off), `PARTIAL`, `MISSING`, `N/A`. A bug found while auditing is `MISSING + bug` or `PARTIAL + bug`.
- One line above Fun and motivation stating the **core loop as the code actually implements it**.
- Totals from the script, never estimated: `python3 <skill>/scripts/tally.py GAME-AUDIT.md --write`.

Check the agents' claims before they become headline findings: open the cited lines for every bug and every "the main mode does not do X". An agent's guess is not evidence.

## 4. Triage

For every PARTIAL and MISSING term decide one of:

- **Build**: fits the game and its rules → becomes a plan item.
- **Leave out**: say why in one line (style, platform cannot do it, conflicts with a house rule, no feature it applies to). Never drop silently.
- **Reframe**: the idea applies in another form (no combat, so hitstop becomes a crash freeze, aim assist becomes interaction magnetism).

Suggestions that conflict with a house rule are left out even when an agent recommends them (for example dynamic resolution under a "no quality cuts" rule).

## 5. Write the plan

Follow [references/plan-template.md](references/plan-template.md):

1. **Five-line summary** of what the audit says.
2. **Rules** every item follows, from step 1.
3. **Left out on purpose**, with reasons.
4. **Phase 0, fix and measure**: real bugs, dead settings, missing CI, crash reporting, the measurements later items depend on.
5. **Lanes**: split the rest by code ownership so two lanes touch different files and can run in parallel (typically "the game" and "the world").
6. **Item tables** per phase: `id | terms | work | switch | check | size (S/M/L)`. Every runtime item names its kill switch and its cost measurement; every look item closes with matched before/after captures; every feel item with a frame-step capture or numbers.
7. **Order and timing**, labelled as an estimate with its confidence.
8. **Decisions for the owner**: the questions only they can answer, numbered.

Order inside a phase by value per cost. Put performance headroom before anything that adds density.

## 6. Report

Reply with: the totals table, the five headline findings (each with its evidence), the phase list in one line each, the exclusions in one line, and the owner decisions. Link both files. Offer to start Phase 0. Do not commit unless asked.

## Focused audit (one complaint)

When the argument is a symptom, not a whole-game request:

1. Quote the complaint. Pick 3 to 8 candidate terms from the symptom index below and open their glossary entries.
2. Check each in the code yourself (no agents needed): grep the usual spellings, read the hits, grade it.
3. Rank the likely causes, cheapest fix second. One line each: why it fits, where it lives, the check that proves the fix.
4. Return a precise, ready-to-run prompt naming the terms, starting values, the kill switch and the check. No files unless asked.

| complaint | reach for |
|---|---|
| Jumping feels unfair | coyote time, jump buffering, input buffering, ledge forgiveness, corner correction |
| Floaty | apex hang / gravity modulation, fast fall, variable jump height, acceleration curves |
| Sluggish | acceleration/deceleration curves, turn rate, animation cancelling, input-to-photon latency, dead zones |
| Slippery | friction curves, root motion, foot planting / IK, momentum preservation |
| Hits feel weak | hitstop, impact frame, screen shake / trauma, feedback layering, haptics |
| Robotic animation | animation principles, motion matching, procedural animation, IK, easing |
| Camera sick or lost | camera damping, camera lead, motion comfort, motion blur |
| Boring | core loop, meta loop, POI density, emergence, systemic design, variable reward, ambient life |
| Lost | weenies / landmarks, golden path, breadcrumbing, wayfinding, waypoints |
| Doesn't learn mechanics | FTUE, teach by doing, affordance, signifiers, contextual prompts |
| Too hard / too easy | difficulty curve, mastery curve, risk vs reward, telegraphing |
| UI cluttered | visual hierarchy, Gestalt, Hick's law, legibility, safe area |
| Laggy online | client-side prediction, reconciliation, interpolation, jitter buffer, tick rate |
| Desync | determinism, fixed timestep, float determinism, race conditions, idempotency |
| Jitter far from origin | large-world coordinates / origin rebasing |
| Stutter | frame pacing, p99, shader precompilation, streaming, alloc-free frames, time slicing |
| Low FPS | CPU- vs GPU-bound, draw calls, overdraw, LOD/HLOD, culling, instancing |
| Looks fake or plastic | PBR, GI, specular occlusion, multi-scatter, weathering, scanned materials, reference matching |
| Flat | multi-bounce GI, AO, contact shadows, aerial perspective, exposure |
| Objects float | contact shadows, AO, terrain blending, shadow bias / peter-panning |
| Shimmer | TAA, specular aliasing, mip mapping, temporal stability, blue noise |
| Smearing | ghosting, disocclusion, motion vectors |
| Washed out | tone mapping, exposure, white balance, physical sun/sky |
| Tiling | anti-tiling, detail maps, decals, texel density |
| Fake trees and grass | foliage translucency, wind, alpha to coverage, growth models, scattering |
| Dead or silent world | ambience beds, ambient life, spatial audio, reverb, occlusion |
| "Is it actually better?" | A/B captures, blind review, reference matching, visual regression, bisecting |

## Rules

- **Evidence or it did not happen.** Every grade cites a file:line, a flag or "none found". Prefer PARTIAL over a guessed HAVE.
- **Code reading is not a visual verdict.** The audit grades what exists. Whether it looks or feels good is proven later with captures, playtests and numbers.
- **The house rules outrank the vocabulary.** A textbook technique that breaks the owner's budget or quality rule is left out, with the reason.
- **Prefer tuning over adding.** If a mechanism exists, the item is its numbers or wiring, not a rewrite.
- **Every new feature gets a switch, a cost and a check.**
- **Stay neutral.** Describe techniques; never "make it like <commercial title>".
- **Read-only until asked.** The audit and plan change no product code and commit nothing.
