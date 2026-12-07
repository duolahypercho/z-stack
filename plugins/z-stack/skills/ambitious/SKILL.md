---
name: ambitious
description: >-
  Usage: /z-stack:ambitious [--rung <10x|100x|speed|backlog|funnel|bet|rival>]
  [--go] [--estimate <duration>] [--target-time <duration>] <goal or plan>
  (also --impossible [list|rerun] and --scorecard). Push a small, cautious
  goal into a validated 10x–100x outcome and compress timelines by 30x or task
  speed by 10x (10s -> 1s) without shipping slop. Overcomes both human and
  model under-estimation, separates real vs assumed vs missing-verification
  constraints, builds automated checks and kill criteria first, executes the
  chosen ambitious rung, and logs genuine walls to IMPOSSIBLE.md. Use for
  /z-stack:ambitious, /ambitious, "10x this", "100x this", "be more ambitious",
  "make it delusional", "why not tomorrow", "10s to 1s", "push this plan",
  "impossible list", or whenever a task feels artificially small or slow.
---

# z-stack:ambitious

Your ambition is the ceiling on what the agent can prove it can do.

Do not swap an electric motor into a steam-engine factory layout. When a goal asks for one small piece, push it 10x to 100x bigger; when a task takes 10 seconds or 3 months, aim for 1 second or 3 days. Pretend the agent is a superintelligence—overcome both the person's cautious estimate and your own inherited human modesty—then **earn every zero with automated verification** before touching product code.

10x production is easy. **10x validated production** is the target: verify it is right, decide fast whether it ships, and kill it on time when it misses.

**Usage:**
```text
/z-stack:ambitious [--rung <10x|100x|speed|backlog|funnel|bet|rival>] [--go] [--estimate <dur>] [--target-time <dur>] <goal or plan>
/z-stack:ambitious --impossible [list|rerun]
/z-stack:ambitious --scorecard
```

| Flag | Default | Behavior |
|---|---|---|
| `--rung` | *(interactive pick)* | Lock a specific ambition lens: `10x`, `100x`, `speed`, `backlog`, `funnel`, `bet`, or `rival`. |
| `--go` | `off` | Skip the confirmation pick: lock the highest **verifiable** ambitious rung, build checks first, and execute end-to-end. |
| `--estimate` | *(none)* | Current delivery estimate (e.g. `90d`, `3w`, `6mo`). Divided by 30 to force "Why not tomorrow?" constraint discovery. |
| `--target-time` | *(none)* | Current task/runtime latency (e.g. `10s`, `400ms`, `2m`). Divided by 10 (`10s -> 1s`) to force an architectural leap. |
| `--impossible` | *(none)* | `list` shows `IMPOSSIBLE.md` walls; `rerun` re-tests open entries with stronger specs, checks, or a newer model. |
| `--scorecard` | *(none)* | Compute the 3 bottleneck signals (revert rate, decision inventory, kill discipline) plus `IMPOSSIBLE.md` progress. |

Read [references/prompts.md](references/prompts.md) for the full multiplier ladder, backlog risk-vs-verifiability matrix, 5-stage experiment funnel, and domain push prompts.

---

## 1. Check the slop meter and diagnose the small ask

1. If inside a git repo, check the baseline signals first:
   ```bash
   python3 <this skill's base directory>/scripts/ambition.py scorecard --repo .
   ```
   **Revert rate is your slop meter.** If recent reverts are climbing (>5% or rising vs the prior window), say so up front: do not add another zero until verification catches up.
2. Read the codebase, docs, or current plan so every push is grounded in the real system—never abstract slogans.
3. Restate the current ask in one line and name the **two ceilings** holding it down:
   - **Human ceiling:** the bounded "intern task", safe 10% improvement, or "respectable 3x discount" (30 days instead of 90) inherited from when typing code was slow.
   - **Model ceiling:** the model's own trained modesty ("this is too big for one pass, let's just do a minimal slice"). Reject it until a real check proves it fails.

---

## 2. Push the goal on two axes (Scope × Speed)

Always expand **scope** (build the real system, not one tiny part) AND compress **time** (delivery ÷30 and task latency ÷10).

### Axis A — The Multiplier Ladder (Scope)

Map the current goal onto every rung, concrete to this repo:

| Rung | Question | What actually changes | New bottleneck |
|---|---|---|---|
| **2x** *(trap)* | Same small part, faster | Faster hands, old factory layout | Typing speed |
| **5x** | Clear the whole class of tasks | Batch execution + reusable checks | Spec clarity & review |
| **10x** | Redesign the plan from scratch | Move the machines: full end-to-end system or 10 working variants instead of one patch | Automated verification |
| **100x** *(delusional)* | Ask a different question | Make the original problem obsolete, or prototype the rival product that replaces us | Judgment, deciding, killing |

Pick the matching **Product Ambition Play** when relevant:
- **`backlog`** — Sort by **Risk × Verifiability**. Let automated checks carry low-risk/high-verifiability items in bulk (nightly habit) so human judgment goes to the 5 hard ones.
- **`funnel`** — When build time < meeting time, cancel the meeting. Build 5–10 real working prototypes (use `/z-stack:ui-demo` for UI options), then filter cheap-to-expensive: dogfood (cut half) → 5-user test → small cohort → A/B the final winner.
- **`bet`** — Build what you don't know. Separate *build for learning* from *build for maintaining* (code is cheap, promises aren't): lock an upfront success metric, cap blast radius behind a flag/cohort, and set a **default kill date**.
- **`rival`** — The Andy Grove / Intel move: prototype the AI-native startup or tool that would put the current product/workflow out of business, in real code instead of a slide deck.

### Axis B — Extreme Compression (÷30 Timeline & ÷10 Speed)

Run the deterministic compressor whenever an estimate or task time is given (or infer the current baseline from the repo/task):

```bash
python3 <this skill's base directory>/scripts/ambition.py compress \
  --goal "<goal>" [--estimate 90d] [--target-time 10s] [--out .ambitious/<date>-<slug>.md]
```

- **Timeline ÷30 ("Why not tomorrow?"):** 3 months → 3 days; 3 weeks → tomorrow; 1 week → 6 hours. Treat it as an experiment, not a promise—speed exists to get real evidence sooner.
- **Task / Runtime ÷10 ("10s → 1s"):** 10 seconds → 1 second; 500ms → 50ms; 10 manual steps → 1 click. Micro-optimizing the 10s path rarely reaches 1s; ask what *different architecture* (precomputation, streaming, local index, parallel fan-out, zero-roundtrip path) makes 1s natural.

Then sort **everything standing in the way** into exactly three buckets:

1. **Real constraints** (physics, security review, external IT/approvals, hardware limits) → start on them *today* or design around them.
2. **Assumed constraints** (design-doc committees, wireframes before prototypes, sequential handoffs left over from slow building) → **cut them**.
3. **Missing verification** (benchmarks, sandbox integration tests, visual diffs, invariant checks) → **build these first**.

---

## 3. Pick the rung (pause here unless `--go` is set)

Do not silently water down the ambition, and do not silently burn hours on a 100x rewrite the person didn't ask for.

- **Default (no `--go`):** Present the 2x / 10x / 100x ladder, the ÷30 / ÷10 compressed targets, the 3 constraint buckets, and your **recommended rung** (the highest rung that can be verified cleanly—usually **10x** or **Speed ÷10**, or **100x** when framed as a bounded experiment with a kill date). Ask the person to pick with one concise question:
  1. **Recommended** (highest verifiable leap, e.g. 10x redesign or 10s → 1s)
  2. **Delusional 100x** (full framework/product leap, with explicit verification + kill date)
  3. **Targeted 5x** (clear the whole class of tasks with automated checks)
  4. **Stay at 2x** (only when revert rate is high or checks don't exist yet)
- **With `--go` (or explicit `--rung` + `--go`):** State the chosen highest-verifiable target, its verification check, and its kill criterion in 4 lines, then go straight to Step 4.

---

## 4. Build verification first (earn the zero)

Never write product code before building the sensor that separates a 10x breakthrough from 10x slop.

1. **Write the verification contract** (definition of done + non-negotiable invariants + exact command):
   - **Speed (`10s → 1s`):** Measure the real baseline first (≥5 runs, discard cold warm-up, record median and spread in `metrics.json` format for `/z-stack:pr-evidence`), and lock the hard pass threshold (`≤ 1.0s`).
   - **Scope / System (10x–100x):** Write failing end-to-end, contract, or invariant tests first and confirm they fail before implementing.
   - **UI / Funnel (`funnel`):** Stand up live side-by-side prototypes with `/z-stack:ui-demo` before editing product UI; prove visual changes with `/z-stack:evidence`.
   - **Build-for-learning (`bet` / `rival` / `100x`):** Register the experiment *before* writing code so killing stays cheap:
     ```bash
     python3 <this skill's base directory>/scripts/ambition.py experiment add \
       --name "<experiment>" --metric "<e.g. >=15% weekly active after 30d>" \
       --kill-date YYYY-MM-DD --cohort "<flag or cohort>"
     ```
2. **Cut the assumed constraints** identified in Step 2 so the plan is built for speed (materials/fixtures ready, parallelizable slices, no artificial ceremony).

---

## 5. Execute like a superintelligence

1. Attack the redesigned architecture directly—give yourself the bigger goal, strict guardrails, and the live verification command rather than scripting timid baby steps.
2. Run an autonomous **build → verify → inspect → tighten** loop until the verification check passes, or until you hit a genuine, diagnosed wall.
3. For visible changes, prove before/after with `/z-stack:evidence`. For speed, size, or test-count leaps, graph real measured before/after runs with `/z-stack:pr-evidence` (`scripts/chart.py`).
4. Never soften the threshold mid-run to declare victory (if the target was `≤ 1.0s` and you hit `2.4s`, report `2.4s` honestly—show the bottleneck blocking `1.0s` instead of moving the goalpost).

---

## 6. Deliver proof, kill, or log to `IMPOSSIBLE.md`

### When the ambitious target passes
Reply in this order:
- **The leap:** original ask → ambitious target achieved (e.g. `10.4s → 0.84s`, or `1 widget → full workflow + 12 tests`).
- **Proof:** real command output, measured before/after table or chart, or `/z-stack:evidence` report link.
- **Assumed constraints cut** and **real constraints remaining**.
- **Experiment kill date** (if build-for-learning) so it cannot rot into unmaintained inventory.
- **Verified** vs **Not verified** (what the checks prove and what they don't).

### When it hits a wall
Never quietly downgrade to the 2x version and call it done. Classify the wall honestly:
- **`underspecified`** — "good" was vague; tighten the spec and retry.
- **`missing-check`** — agent had no reliable signal; build the check and retry.
- **`real-constraint`** — external approval, missing data, hardware/API boundary; ship what's unblocked and kick off the real constraint today.
- **`model-limit`** — clear spec + strong check, model genuinely could not clear it yet. Log it to **`IMPOSSIBLE.md`**:
  ```bash
  python3 <this skill's base directory>/scripts/ambition.py impossible add \
    --title "<short task title>" --ask "<original ask>" --target "<10x/100x/1s target>" \
    --failure-class model-limit --model "<model name>" \
    --check "<exact command that failed>" --observed "<what actually happened>" \
    --prompt "<exact goal + guardrails used>"
  ```

### Re-running `IMPOSSIBLE.md` (`--impossible rerun`)
Models and checks improve every few months. When invoked with `--impossible rerun`:
1. List open entries with `ambition.py impossible list --status open`.
2. For each targeted entry, check whether the prior wall was `underspecified` or `missing-check` (upgrade the spec/check first!) or `model-limit` (re-attempt with today's model).
3. Run the stored check command. When it passes, graduate it:
   ```bash
   python3 <this skill's base directory>/scripts/ambition.py impossible conquer \
     --id IMP-001 --model "<model>" --proof "<commit, benchmark, or evidence link>"
   ```

---

## Rules

- Never accept a 2x / 10%-better ask without first showing the 10x, 100x, and ÷10–30x versions.
- Never scale ambition faster than verification: no check first, no extra zero.
- Never invent timings or claim a 10x speedup from intuition—run real before and after measurements on the same machine and build mode.
- Never hide a failed moonshot by silently delivering a 2x patch; diagnose the wall and log genuine limits to `IMPOSSIBLE.md`.
- Never launch a build-for-learning feature without an upfront metric, a blast-radius cap, and a default kill date.
- If the repo's revert rate is climbing, drop a rung and harden checks before pushing bigger.
